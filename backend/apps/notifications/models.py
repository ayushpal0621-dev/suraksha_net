"""Transactional notification outbox, attempts, and runtime delivery setting."""

import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class NotificationJob(models.Model):
    class Channel(models.TextChoices):
        IN_APP = "in_app", "In app"
        SMS = "sms", "SMS"

    class State(models.TextChoices):
        QUEUED = "queued", "Queued"
        PROCESSING = "processing", "Processing"
        PROVIDER_ACCEPTED = "provider_accepted", "Provider accepted"
        DELIVERED = "delivered", "Delivered"
        FAILED = "failed", "Failed"
        UNKNOWN = "unknown", "Unknown"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dedupe_key = models.CharField(max_length=180, unique=True)
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="notification_jobs"
    )
    incident = models.ForeignKey(
        "incidents.Incident",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notification_jobs",
    )
    alert = models.ForeignKey(
        "alerts.Alert",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notification_jobs",
    )
    channel = models.CharField(max_length=8, choices=Channel.choices)
    provider = models.CharField(max_length=16, default="in_app")
    state = models.CharField(
        max_length=20, choices=State.choices, default=State.QUEUED, db_index=True
    )
    message_body = models.CharField(max_length=160, blank=True)
    is_simulated = models.BooleanField(default=False)
    attempt_count = models.PositiveSmallIntegerField(default=0)
    next_attempt_at = models.DateTimeField(default=timezone.now, db_index=True)
    queued_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    receipt_at = models.DateTimeField(null=True, blank=True)
    last_error_code = models.CharField(max_length=80, blank=True)
    provider_message_id = models.CharField(max_length=160, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "notifications"
        ordering = ["queued_at", "id"]
        indexes = [models.Index(fields=["state", "next_attempt_at"])]


class NotificationAttempt(models.Model):
    job = models.ForeignKey(NotificationJob, on_delete=models.CASCADE, related_name="attempts")
    attempt_number = models.PositiveSmallIntegerField()
    provider = models.CharField(max_length=16)
    started_at = models.DateTimeField()
    completed_at = models.DateTimeField(null=True, blank=True)
    outcome = models.CharField(max_length=24, blank=True)
    error_code = models.CharField(max_length=80, blank=True)
    provider_message_id = models.CharField(max_length=160, blank=True)
    metadata = models.JSONField(default=dict)

    class Meta:
        app_label = "notifications"
        ordering = ["attempt_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["job", "attempt_number"], name="notifications_attempt_job_no_uniq"
            )
        ]


class NotificationSetting(models.Model):
    key = models.CharField(max_length=64, primary_key=True)
    value = models.JSONField(default=dict)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "notifications"
