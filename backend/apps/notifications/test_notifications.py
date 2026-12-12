"""NOTIF delivery-state, retry, outbox, queue, and SMS content tests."""

import base64
import hashlib
import hmac
import json
import time
import uuid
from datetime import UTC, datetime, timedelta
from unittest.mock import Mock

import boto3
import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import NameOID
from django.core.management import call_command
from django.utils import timezone
from moto import mock_aws
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.alerts.models import Alert
from apps.campus.models import Zone
from apps.notifications.messages import is_gsm7, sms_alert_body
from apps.notifications.models import NotificationAttempt, NotificationJob, NotificationSetting
from apps.notifications.queue import enqueue, process_sqs_batch
from apps.notifications.services import (
    apply_receipt,
    mark_unknown_receipts,
    process_job,
    process_pending,
    requeue_stale_jobs,
)
from apps.notifications.sns_webhook import canonical_sns_message, verify_sns_message


def notification_fixture(channel="sms", provider="simulated"):
    suffix = uuid.uuid4().hex[:8]
    zone = Zone.objects.create(slug=f"block-b-{suffix}", short_name="Block B", full_name="Block B")
    user = User.objects.create_user(
        email=f"notify-{suffix}@example.test",
        password="Test!1234",  # noqa: S106 - test fixture account
        name="Notifier",
        role="responder",
        is_approved=True,
        phone_e164="+919800000001",
        sms_opt_in=True,
    )
    alert = Alert.objects.create(
        id=f"alt-notification-{suffix}",
        category="fire",
        zone=zone,
        title="Approved alert",
        summary="Approved summary",
        full_body="Approved body",
        badge_label="Fire · Block B",
        detail_badge_label="Fire Advisory",
        instructions=[],
        audience_zone_slugs=[zone.slug],
        affected_zones=[zone.short_name],
        created_at=timezone.now(),
    )
    return NotificationJob.objects.create(
        dedupe_key=f"test-{channel}-{provider}-{suffix}",
        recipient=user,
        alert=alert,
        channel=channel,
        provider=provider,
        message_body=sms_alert_body(alert) if channel == "sms" else "",
    )


@pytest.mark.django_db
@pytest.mark.unit
def test_notif_simulated_sms_is_provider_accepted_never_delivered():
    job = notification_fixture()
    assert process_job(job.pk) is True
    job.refresh_from_db()
    assert job.state == NotificationJob.State.PROVIDER_ACCEPTED
    assert job.is_simulated is True
    assert job.accepted_at is not None
    assert not job.receipt_at
    assert NotificationAttempt.objects.filter(job=job, outcome="provider_accepted").count() == 1
    assert process_job(job.pk) is False
    assert NotificationAttempt.objects.filter(job=job).count() == 1


@pytest.mark.django_db
@pytest.mark.unit
def test_notif_simulated_failure_retries_then_ends_failed_without_false_success(settings):
    settings.NOTIFICATION_MAX_ATTEMPTS = 2
    job = notification_fixture()
    NotificationSetting.objects.create(
        key="simulate_failure", value={"channel": "sms", "mode": "always", "percent": 100}
    )
    process_job(job.pk)
    job.refresh_from_db()
    assert job.state == NotificationJob.State.QUEUED
    assert job.last_error_code == "simulated_provider_failure"
    NotificationJob.objects.filter(pk=job.pk).update(next_attempt_at=timezone.now())
    process_job(job.pk)
    job.refresh_from_db()
    assert job.state == NotificationJob.State.FAILED
    assert job.last_error_code == "simulated_provider_failure"
    assert job.attempt_count == 2


@pytest.mark.django_db
@pytest.mark.unit
def test_notif_receipt_is_required_for_delivered_and_timeout_becomes_unknown(settings):
    job = notification_fixture()
    process_job(job.pk)
    job.refresh_from_db()
    assert job.state == NotificationJob.State.PROVIDER_ACCEPTED
    settings.SMS_RECEIPT_TIMEOUT_SECONDS = 0
    assert mark_unknown_receipts() == 1
    job.refresh_from_db()
    assert job.state == NotificationJob.State.UNKNOWN
    assert apply_receipt(job.pk, delivered=True, provider_message_id="provider-123") is True
    job.refresh_from_db()
    assert job.state == NotificationJob.State.DELIVERED
    assert job.receipt_at is not None


@pytest.mark.django_db
@pytest.mark.unit
def test_notif_sms_template_is_gsm7_and_within_segment_limit():
    job = notification_fixture()
    assert len(job.message_body) <= 160
    assert is_gsm7(job.message_body)
    assert is_gsm7("SURAKSHA NET: Safety alert")
    assert not is_gsm7("Alert — café")


@pytest.mark.django_db
@pytest.mark.integration
@pytest.mark.django_db
@mock_aws
def test_notif_sqs_backend_queues_only_opaque_job_id(settings):
    job = notification_fixture(channel="in_app", provider="in_app")
    settings.QUEUE_BACKEND = "sqs"
    settings.AWS_ENDPOINT_URL = ""
    sqs = boto3.client("sqs", region_name=settings.AWS_REGION)
    queue_url = sqs.create_queue(QueueName="notifications-test")["QueueUrl"]
    settings.SQS_QUEUE_URL = queue_url
    enqueue(str(job.pk))
    response = sqs.receive_message(QueueUrl=queue_url, WaitTimeSeconds=0)
    assert response["Messages"][0]["Body"] == str(job.pk)
    assert "phone" not in response["Messages"][0]["Body"].lower()
    sqs.delete_message(
        QueueUrl=queue_url,
        ReceiptHandle=response["Messages"][0]["ReceiptHandle"],
    )
    enqueue(str(job.pk))
    assert process_sqs_batch() == 1
    job.refresh_from_db()
    assert job.state == NotificationJob.State.DELIVERED


@pytest.mark.integration
@pytest.mark.django_db
@mock_aws
def test_notif_sns_provider_acceptance_is_not_delivery(settings):
    job = notification_fixture(provider="sns")
    settings.SMS_PROVIDER = "sns"
    settings.SMS_ENABLED = True
    settings.SMS_DLT_ENTITY_ID = "test-entity"
    settings.SMS_DLT_TEMPLATE_ID = "test-template"
    client = boto3.client("sns", region_name=settings.AWS_REGION)
    client.create_topic(Name="notification-events")
    assert process_job(job.pk) is True
    job.refresh_from_db()
    assert job.state == NotificationJob.State.PROVIDER_ACCEPTED
    assert job.provider_message_id
    assert job.state != NotificationJob.State.DELIVERED


@pytest.mark.django_db
@pytest.mark.unit
def test_notif_process_pending_command_and_stale_outbox_sweeper():
    job = notification_fixture(channel="in_app", provider="in_app")
    call_command("process_pending", once=True)
    job.refresh_from_db()
    assert job.state == NotificationJob.State.DELIVERED
    stale = notification_fixture(channel="in_app", provider="in_app")
    NotificationJob.objects.filter(pk=stale.pk).update(
        queued_at=timezone.now() - timedelta(seconds=61)
    )
    assert requeue_stale_jobs() == 1
    assert process_pending() == 1
    stale.refresh_from_db()
    assert stale.state == NotificationJob.State.DELIVERED


@pytest.mark.django_db
@pytest.mark.unit
def test_notif_eum_provider_uses_transactional_message(settings, monkeypatch):
    job = notification_fixture(provider="eum")
    settings.SMS_PROVIDER = "eum"
    settings.SMS_ENABLED = True
    settings.EUM_ORIGINATION_IDENTITY = "identity-test"
    settings.SMS_DLT_ENTITY_ID = "test-entity"
    settings.SMS_DLT_TEMPLATE_ID = "test-template"
    client = Mock()
    client.send_text_message.return_value = {"MessageId": "eum-accepted-1"}

    def fake_client(service):
        assert service == "pinpoint-sms-voice-v2"
        return client

    monkeypatch.setattr("apps.notifications.providers._aws_client", fake_client)
    process_job(job.pk)
    job.refresh_from_db()
    assert job.state == NotificationJob.State.PROVIDER_ACCEPTED
    assert client.send_text_message.call_args.kwargs["MessageType"] == "TRANSACTIONAL"
    assert client.send_text_message.call_args.kwargs["DestinationPhoneNumber"] == "+919800000001"


@pytest.mark.integration
@mock_aws
def test_notif_poison_sqs_message_is_left_for_configured_dlq(settings):
    settings.QUEUE_BACKEND = "sqs"
    settings.AWS_ENDPOINT_URL = ""
    settings.SQS_VISIBILITY_TIMEOUT = 0
    settings.SQS_LONG_POLL_SECONDS = 0
    sqs = boto3.client("sqs", region_name=settings.AWS_REGION)
    dead_url = sqs.create_queue(QueueName="notification-dlq")["QueueUrl"]
    dead_arn = sqs.get_queue_attributes(QueueUrl=dead_url, AttributeNames=["QueueArn"])[
        "Attributes"
    ]["QueueArn"]
    main_url = sqs.create_queue(
        QueueName="notifications-poison",
        Attributes={
            "RedrivePolicy": json.dumps({"deadLetterTargetArn": dead_arn, "maxReceiveCount": "2"})
        },
    )["QueueUrl"]
    settings.SQS_QUEUE_URL = main_url
    sqs.send_message(QueueUrl=main_url, MessageBody="not-a-uuid")
    for _ in range(4):
        try:
            process_sqs_batch()
        except ValueError:
            continue
        break
    dead = sqs.receive_message(QueueUrl=dead_url, WaitTimeSeconds=0)
    assert dead.get("Messages")


@pytest.mark.unit
def test_notif_sns_signature_v2_verifies_canonical_message_and_rejects_tampering(settings):
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "SNS test signer")])
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.now(UTC) - timedelta(minutes=1))
        .not_valid_after(datetime.now(UTC) + timedelta(days=1))
        .sign(private_key, hashes.SHA256())
        .public_bytes(serialization.Encoding.PEM)
    )
    settings.AWS_REGION = "ap-south-1"
    message = {
        "Type": "Notification",
        "MessageId": "sns-message-1",
        "TopicArn": "arn:aws:sns:ap-south-1:123456789012:topic",
        "Message": "safe event",
        "Timestamp": "2026-12-11T10:00:00Z",
        "SigningCertURL": "https://sns.ap-south-1.amazonaws.com/SimpleNotificationService-test.pem",
        "SignatureVersion": "2",
    }
    signature = private_key.sign(
        canonical_sns_message(message), padding.PKCS1v15(), hashes.SHA256()
    )
    message["Signature"] = base64.b64encode(signature).decode()

    def fetch(_url):
        return cert

    assert verify_sns_message(message, fetch)
    message["Message"] = "tampered event"
    assert not verify_sns_message(message, fetch)


@pytest.mark.django_db
@pytest.mark.api
def test_notif_internal_receipt_requires_fresh_hmac_and_updates_accepted_sms(settings):
    job = notification_fixture()
    process_job(job.pk)
    payload = {
        "jobId": str(job.pk),
        "delivered": True,
        "providerMessageId": "provider-delivery-1",
    }
    body = json.dumps(payload, separators=(",", ":")).encode()
    sent_at = str(int(time.time()))
    settings.INTERNAL_HMAC_SECRET = "test-secret"  # noqa: S105 - test-only HMAC key
    signature = hmac.new(
        settings.INTERNAL_HMAC_SECRET.encode(), sent_at.encode() + b"." + body, hashlib.sha256
    ).hexdigest()
    client = APIClient()
    response = client.post(
        "/internal/sms-receipts/",
        body,
        content_type="application/json",
        HTTP_X_SIGNATURE_TIMESTAMP=sent_at,
        HTTP_X_SIGNATURE=signature,
    )
    assert response.status_code == 200
    job.refresh_from_db()
    assert job.state == NotificationJob.State.DELIVERED
    stale = client.post(
        "/internal/sms-receipts/",
        body,
        content_type="application/json",
        HTTP_X_SIGNATURE_TIMESTAMP=str(int(time.time()) - 301),
        HTTP_X_SIGNATURE=signature,
    )
    assert stale.status_code == 401
