"""Delivery adapters. Provider acceptance is never treated as delivery."""

import json
import logging
from dataclasses import dataclass
from secrets import randbelow

from django.conf import settings

from apps.awsx.clients import client as _aws_client
from apps.notifications.models import NotificationSetting

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ProviderResult:
    message_id: str = ""
    simulated: bool = False


class DeliveryError(Exception):
    def __init__(self, code: str, retryable: bool = True):
        self.code = code
        self.retryable = retryable
        super().__init__(code)


def _simulate_failure(channel="sms") -> bool:
    row = NotificationSetting.objects.filter(key="simulate_failure").first()
    if not row or row.value.get("channel", "sms") != channel:
        return False
    mode = row.value.get("mode", "off")
    return mode == "always" or (mode == "percent" and randbelow(100) < row.value.get("percent", 0))


def send_notification(job) -> ProviderResult:
    if job.channel == "in_app":
        return ProviderResult(message_id=f"in-app:{job.id}")
    provider = job.provider
    if provider == "simulated":
        if _simulate_failure(job.channel):
            raise DeliveryError("simulated_provider_failure")
        return ProviderResult(message_id=f"simulated:{job.id}", simulated=True)
    if not settings.SMS_ENABLED:
        raise DeliveryError("sms_disabled", retryable=False)
    phone = job.recipient.phone_e164
    if not phone:
        raise DeliveryError("recipient_phone_missing", retryable=False)
    if provider == "sns":
        attributes = {
            "AWS.SNS.SMS.SMSType": {"DataType": "String", "StringValue": "Transactional"},
            "AWS.SNS.SMS.SenderID": {
                "DataType": "String",
                "StringValue": settings.SMS_SENDER_ID,
            },
        }
        if phone.startswith("+91"):
            if not settings.SMS_DLT_ENTITY_ID or not settings.SMS_DLT_TEMPLATE_ID:
                raise DeliveryError("india_dlt_ids_not_configured", retryable=False)
            attributes["AWS.MM.SMS.EntityId"] = {
                "DataType": "String",
                "StringValue": settings.SMS_DLT_ENTITY_ID,
            }
            attributes["AWS.MM.SMS.TemplateId"] = {
                "DataType": "String",
                "StringValue": settings.SMS_DLT_TEMPLATE_ID,
            }
        result = _aws_client("sns").publish(
            PhoneNumber=phone,
            Message=job.message_body,
            MessageAttributes=attributes,
        )
        return ProviderResult(message_id=result.get("MessageId", ""))
    if provider == "eum":
        if not settings.EUM_ORIGINATION_IDENTITY:
            raise DeliveryError("eum_identity_not_configured", retryable=False)
        result = _aws_client("pinpoint-sms-voice-v2").send_text_message(
            DestinationPhoneNumber=phone,
            OriginationIdentity=settings.EUM_ORIGINATION_IDENTITY,
            MessageBody=job.message_body,
            MessageType="TRANSACTIONAL",
            EntityId=settings.SMS_DLT_ENTITY_ID,
            TemplateId=settings.SMS_DLT_TEMPLATE_ID,
        )
        return ProviderResult(message_id=result.get("MessageId", ""))
    raise DeliveryError("unknown_sms_provider", retryable=False)


def publish_incident_event(incident, event: str) -> str:
    if not settings.SNS_TOPIC_ARN:
        return ""
    message = {
        "event": event,
        "ref": incident.ref,
        "category": incident.category,
        "zoneId": incident.zone.slug,
        "timestamp": incident.submitted_at.isoformat(),
    }
    result = _aws_client("sns").publish(
        TopicArn=settings.SNS_TOPIC_ARN,
        Message=json.dumps(message, separators=(",", ":")),
        MessageAttributes={
            "event": {"DataType": "String", "StringValue": event},
        },
    )
    return result.get("MessageId", "")


def publish_incident_event_safely(incident, event: str) -> None:
    try:
        publish_incident_event(incident, event)
    except Exception:
        logger.exception(
            "sns_incident_event_publish_failed",
            extra={"incident_ref": incident.ref, "event": event},
        )
