"""Campus zone graph, routing policies, and emergency contact directory."""

from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.db import models


class Zone(models.Model):
    slug = models.SlugField(max_length=80, unique=True)
    short_name = models.CharField(max_length=80)
    full_name = models.CharField(max_length=160)
    display_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "campus"
        ordering = ["display_order", "slug"]

    def __str__(self) -> str:
        return self.short_name


class ZoneAdjacency(models.Model):
    zone = models.ForeignKey(Zone, on_delete=models.PROTECT, related_name="adjacency_links")
    adjacent_zone = models.ForeignKey(
        Zone, on_delete=models.PROTECT, related_name="reverse_adjacency_links"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "campus"
        constraints = [
            models.UniqueConstraint(
                fields=["zone", "adjacent_zone"], name="campus_zone_adj_pair_uniq"
            ),
            models.CheckConstraint(
                condition=~models.Q(zone=models.F("adjacent_zone")),
                name="campus_zone_not_self_adjacent",
            ),
        ]
        ordering = ["zone__display_order", "adjacent_zone__display_order"]


class CategoryPolicy(models.Model):
    class Category(models.TextChoices):
        FIRE = "fire", "Fire"
        MEDICAL = "medical", "Medical"
        SOS = "sos", "SOS"
        SECURITY = "security", "Security"
        CONFIDENTIAL = "confidential", "Confidential"

    class Severity(models.TextChoices):
        CRITICAL = "critical", "Critical"
        HIGH = "high", "High"
        MEDIUM = "medium", "Medium"
        LOW = "low", "Low"

    category = models.CharField(max_length=20, choices=Category.choices, unique=True)
    severity = models.CharField(max_length=10, choices=Severity.choices)
    zone_alert_enabled = models.BooleanField(default=True)
    include_adjacent = models.BooleanField(default=True)
    notify_roles = ArrayField(models.CharField(max_length=12), default=list)
    sms_to_responders = models.BooleanField(default=False)
    sms_to_zone_recipients = models.BooleanField(default=False)
    escalation_enabled = models.BooleanField(default=False)
    escalation_timeout_seconds = models.PositiveIntegerField(default=120)
    max_escalation_levels = models.PositiveSmallIntegerField(default=1)
    default_title = models.CharField(max_length=120)
    summary_template = models.CharField(max_length=240)
    body_template = models.CharField(max_length=1000)
    instructions = ArrayField(models.CharField(max_length=240), default=list)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "campus"
        ordering = ["category"]

    def __str__(self) -> str:
        return self.get_category_display()


class ZoneRoutingOverride(models.Model):
    category = models.CharField(max_length=20, choices=CategoryPolicy.Category.choices)
    zone = models.ForeignKey(Zone, on_delete=models.PROTECT, related_name="routing_overrides")
    affected_zones = models.ManyToManyField(Zone, related_name="targeted_by_overrides")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "campus"
        constraints = [
            models.UniqueConstraint(
                fields=["category", "zone"], name="campus_override_category_zone_uniq"
            )
        ]


class EmergencyContact(models.Model):
    slug = models.SlugField(max_length=32, primary_key=True)
    name = models.CharField(max_length=120)
    department = models.CharField(max_length=160)
    phone_e164 = models.CharField(max_length=16)
    phone_display = models.CharField(max_length=32)
    display_order = models.PositiveSmallIntegerField(default=0)
    owner_name = models.CharField(max_length=120, blank=True)
    verified = models.BooleanField(default=False)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_contacts",
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "campus"
        ordering = ["display_order", "slug"]

    def __str__(self) -> str:
        return self.name
