"""Create deduplicated in-app and opted-in SMS outbox rows."""

from django.conf import settings
from django.db import transaction

from apps.notifications.messages import sms_alert_body
from apps.notifications.models import NotificationJob
from apps.notifications.queue import enqueue_on_commit


def _schedule(job_id):
    if settings.NOTIFICATIONS_INLINE:
        from apps.notifications.services import process_job

        transaction.on_commit(lambda: process_job(job_id))
    else:
        enqueue_on_commit(job_id)


def create_alert_jobs(alert, policy, recipients):
    for user in recipients:
        in_app, created = NotificationJob.objects.get_or_create(
            dedupe_key=f"{alert.pk}:{user.pk}:in_app",
            defaults={
                "recipient": user,
                "incident": alert.incident,
                "alert": alert,
                "channel": NotificationJob.Channel.IN_APP,
                "provider": "in_app",
            },
        )
        if created:
            _schedule(str(in_app.pk))
        should_sms = (
            user.sms_opt_in
            and bool(user.phone_e164)
            and (
                (policy.sms_to_responders and user.role in {"responder", "admin"})
                or (policy.sms_to_zone_recipients and user.role in {"student", "faculty"})
            )
        )
        if should_sms:
            sms, created = NotificationJob.objects.get_or_create(
                dedupe_key=f"{alert.pk}:{user.pk}:sms",
                defaults={
                    "recipient": user,
                    "incident": alert.incident,
                    "alert": alert,
                    "channel": NotificationJob.Channel.SMS,
                    "provider": settings.SMS_PROVIDER,
                    "message_body": sms_alert_body(alert),
                },
            )
            if created:
                _schedule(str(sms.pk))
