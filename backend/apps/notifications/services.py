"""Outbox state machine, delivery attempts, retries, and receipt sweepers."""

from datetime import timedelta
from random import SystemRandom

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.audit.models import AuditLog
from apps.awsx.metrics import emit_metric
from apps.notifications.models import NotificationAttempt, NotificationJob
from apps.notifications.providers import DeliveryError, send_notification
from apps.notifications.queue import enqueue_on_commit


def _audit_job(job, action, before, after):
    AuditLog.objects.create(
        action=action,
        object_type="notifications.notificationjob",
        object_id=str(job.pk),
        before={"state": before},
        after={"state": after},
    )


def process_job(job_id) -> bool:
    now = timezone.now()
    with transaction.atomic():
        job = NotificationJob.objects.select_for_update(skip_locked=True).filter(pk=job_id).first()
        if not job or job.state != NotificationJob.State.QUEUED or job.next_attempt_at > now:
            return False
        previous = job.state
        job.state = NotificationJob.State.PROCESSING
        job.started_at = now
        job.attempt_count += 1
        job.save(update_fields=["state", "started_at", "attempt_count", "updated_at"])
        attempt = NotificationAttempt.objects.create(
            job=job,
            attempt_number=job.attempt_count,
            provider=job.provider,
            started_at=now,
        )
        _audit_job(job, "notification_processing", previous, job.state)

    try:
        result = send_notification(job)
        final_state = (
            NotificationJob.State.DELIVERED
            if job.channel == NotificationJob.Channel.IN_APP
            else NotificationJob.State.PROVIDER_ACCEPTED
        )
        error_code = ""
    except DeliveryError as exc:
        result = None
        error_code = exc.code
        final_state = (
            NotificationJob.State.FAILED
            if not exc.retryable or job.attempt_count >= settings.NOTIFICATION_MAX_ATTEMPTS
            else NotificationJob.State.QUEUED
        )
    except Exception:
        result = None
        error_code = "provider_error"
        final_state = (
            NotificationJob.State.FAILED
            if job.attempt_count >= settings.NOTIFICATION_MAX_ATTEMPTS
            else NotificationJob.State.QUEUED
        )

    with transaction.atomic():
        locked = NotificationJob.objects.select_for_update().get(pk=job.pk)
        before = locked.state
        locked.state = final_state
        locked.last_error_code = error_code
        if result:
            locked.provider_message_id = result.message_id
            locked.is_simulated = result.simulated
            if final_state == NotificationJob.State.PROVIDER_ACCEPTED:
                locked.accepted_at = timezone.now()
        if final_state == NotificationJob.State.QUEUED:
            exponent = max(0, locked.attempt_count - 1)
            delay = min(3600, 2**exponent) + SystemRandom().uniform(0, min(30, 2**exponent))
            locked.next_attempt_at = timezone.now() + timedelta(seconds=delay)
        locked.save(
            update_fields=[
                "state",
                "last_error_code",
                "provider_message_id",
                "is_simulated",
                "accepted_at",
                "next_attempt_at",
                "updated_at",
            ]
        )
        attempt.completed_at = timezone.now()
        attempt.outcome = final_state
        attempt.error_code = error_code
        attempt.provider_message_id = result.message_id if result else ""
        attempt.save(update_fields=["completed_at", "outcome", "error_code", "provider_message_id"])
        _audit_job(locked, "notification_state_changed", before, locked.state)
        if locked.state == NotificationJob.State.QUEUED:
            transaction.on_commit(lambda: enqueue_on_commit(str(locked.pk)))
        elif final_state == NotificationJob.State.FAILED:
            emit_metric("NotificationFailed")
    return True


def process_pending(limit=100) -> int:
    now = timezone.now()
    job_ids = list(
        NotificationJob.objects.filter(
            state=NotificationJob.State.QUEUED, next_attempt_at__lte=now
        ).values_list("pk", flat=True)[:limit]
    )
    return sum(process_job(job_id) for job_id in job_ids)


def apply_receipt(job_id, delivered: bool, provider_message_id="", error_code="") -> bool:
    with transaction.atomic():
        job = NotificationJob.objects.select_for_update().filter(pk=job_id).first()
        if not job or job.channel != NotificationJob.Channel.SMS:
            return False
        if job.state not in {
            NotificationJob.State.PROVIDER_ACCEPTED,
            NotificationJob.State.UNKNOWN,
        }:
            return False
        previous = job.state
        job.state = NotificationJob.State.DELIVERED if delivered else NotificationJob.State.FAILED
        job.receipt_at = timezone.now()
        job.provider_message_id = provider_message_id or job.provider_message_id
        job.last_error_code = "" if delivered else error_code or "provider_delivery_failed"
        job.save(
            update_fields=[
                "state",
                "receipt_at",
                "provider_message_id",
                "last_error_code",
                "updated_at",
            ]
        )
        _audit_job(job, "notification_receipt", previous, job.state)
        return True


def requeue_stale_jobs(age_seconds=60) -> int:
    cutoff = timezone.now() - timedelta(seconds=age_seconds)
    stale_queued = NotificationJob.objects.filter(
        state=NotificationJob.State.QUEUED, queued_at__lt=cutoff
    )
    stale_processing = NotificationJob.objects.filter(
        state=NotificationJob.State.PROCESSING, started_at__lt=cutoff
    )
    stale_processing.update(
        state=NotificationJob.State.QUEUED,
        next_attempt_at=timezone.now(),
        last_error_code="worker_timeout",
    )
    jobs = list(stale_queued.values_list("pk", flat=True)) + list(
        stale_processing.values_list("pk", flat=True)
    )
    for job_id in jobs:
        enqueue_on_commit(str(job_id))
    return len(jobs)


def mark_unknown_receipts() -> int:
    cutoff = timezone.now() - timedelta(seconds=settings.SMS_RECEIPT_TIMEOUT_SECONDS)
    jobs = list(
        NotificationJob.objects.filter(
            channel=NotificationJob.Channel.SMS,
            state=NotificationJob.State.PROVIDER_ACCEPTED,
            accepted_at__lt=cutoff,
        )
    )
    for job in jobs:
        previous = job.state
        job.state = NotificationJob.State.UNKNOWN
        job.last_error_code = "receipt_timeout"
        job.save(update_fields=["state", "last_error_code", "updated_at"])
        _audit_job(job, "notification_state_changed", previous, job.state)
        emit_metric("NotificationUnknown")
    return len(jobs)
