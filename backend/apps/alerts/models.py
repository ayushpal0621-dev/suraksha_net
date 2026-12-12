"""Approved, PII-free campus alerts and per-user read receipts."""

from django.conf import settings
from django.db import models


class Alert(models.Model):
    class Category(models.TextChoices):
        FIRE = "fire", "Fire"
        MEDICAL = "medical", "Medical"
        ANNOUNCEMENT = "announcement", "Announcement"
        RESOLVED = "resolved", "Resolved"
        SECURITY = "security", "Security"
        SOS = "sos", "SOS"

    id = models.SlugField(max_length=80, primary_key=True)
    category = models.CharField(max_length=16, choices=Category.choices)
    incident = models.ForeignKey(
        "incidents.Incident",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="alerts",
    )
    zone = models.ForeignKey("campus.Zone", on_delete=models.PROTECT, related_name="alerts")
    title = models.CharField(max_length=120)
    dashboard_title = models.CharField(max_length=120, blank=True)
    summary = models.CharField(max_length=240)
    dashboard_summary = models.CharField(max_length=240, blank=True)
    full_body = models.CharField(max_length=1000)
    badge_label = models.CharField(max_length=80)
    detail_badge_label = models.CharField(max_length=80)
    status_badge = models.CharField(max_length=40, default="Active")
    instructions = models.JSONField(default=list)
    audience_zone_slugs = models.JSONField(default=list)
    affected_zones = models.JSONField(default=list)
    audience_all = models.BooleanField(default=False)
    show_on_dashboard = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    is_simulated = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "alerts"
        ordering = ["-created_at", "id"]
        indexes = [models.Index(fields=["is_active", "category", "created_at"])]


class AlertReceipt(models.Model):
    alert = models.ForeignKey(Alert, on_delete=models.CASCADE, related_name="receipts")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="alert_receipts"
    )
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "alerts"
        constraints = [
            models.UniqueConstraint(fields=["alert", "user"], name="alerts_receipt_alert_user_uniq")
        ]
        indexes = [models.Index(fields=["user", "read_at"])]
