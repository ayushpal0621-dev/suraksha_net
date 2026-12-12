"""Incident records, public/staff events, acknowledgements, and notes."""

import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.incidents.querysets import IncidentQuerySet


class IncidentCounter(models.Model):
    year = models.PositiveSmallIntegerField(primary_key=True)
    last_seq = models.PositiveIntegerField(default=0)

    class Meta:
        app_label = "incidents"


class Incident(models.Model):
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

    class Status(models.TextChoices):
        ALERTING = "alerting", "Alerting"
        ACKNOWLEDGED = "acknowledged", "Acknowledged"
        IN_PROGRESS = "in_progress", "Response In Progress"
        RESOLVED = "resolved", "Resolved"
        CLOSED = "closed", "Closed"

    class EvidenceStatus(models.TextChoices):
        NONE = "none", "None"
        PENDING = "pending", "Pending"
        VALIDATED = "validated", "Validated"
        REJECTED = "rejected", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ref = models.CharField(max_length=24, unique=True, db_index=True)
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="incidents"
    )
    category = models.CharField(max_length=20, choices=Category.choices)
    severity = models.CharField(max_length=10, choices=Severity.choices)
    zone = models.ForeignKey("campus.Zone", on_delete=models.PROTECT, related_name="incidents")
    location_detail = models.CharField(max_length=120, blank=True)
    description = models.CharField(max_length=1000, blank=True)
    title = models.CharField(max_length=120)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.ALERTING, db_index=True
    )
    is_confidential = models.BooleanField(default=False, db_index=True)
    is_simulated = models.BooleanField(default=False)
    idempotency_key = models.CharField(max_length=128, null=True, blank=True)
    payload_fingerprint = models.CharField(max_length=64)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_incidents",
    )
    first_acknowledged_at = models.DateTimeField(null=True, blank=True)
    first_acknowledged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="first_acknowledged_incidents",
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    escalated = models.BooleanField(default=False)
    audience_overridden = models.BooleanField(default=False)
    flagged_misuse = models.BooleanField(default=False)
    flagged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="flagged_incidents",
    )
    flag_reason = models.CharField(max_length=500, blank=True)
    flagged_at = models.DateTimeField(null=True, blank=True)
    evidence_key = models.CharField(max_length=512, blank=True)
    evidence_original_name = models.CharField(max_length=180, blank=True)
    evidence_content_type = models.CharField(max_length=80, blank=True)
    evidence_size = models.PositiveIntegerField(null=True, blank=True)
    evidence_sha256 = models.CharField(max_length=64, blank=True)
    evidence_status = models.CharField(
        max_length=12, choices=EvidenceStatus.choices, default=EvidenceStatus.NONE
    )
    submitted_at = models.DateTimeField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = IncidentQuerySet.as_manager()

    class Meta:
        app_label = "incidents"
        ordering = ["-submitted_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["reporter", "idempotency_key"],
                condition=Q(idempotency_key__isnull=False),
                name="incidents_reporter_idempotency_uniq",
            )
        ]
        indexes = [
            models.Index(
                fields=["status", "severity", "submitted_at"],
                name="inc_status_sev_age_idx",
            ),
            models.Index(fields=["zone", "category", "submitted_at"], name="inc_zone_cat_age_idx"),
        ]

    def __str__(self) -> str:
        return self.ref


class IncidentEvent(models.Model):
    class Kind(models.TextChoices):
        REPORTED = "reported", "Reported"
        ALERTING = "alerting", "Alerting"
        ACKNOWLEDGED = "acknowledged", "Acknowledged"
        IN_PROGRESS = "in_progress", "Response In Progress"
        RESOLVED = "resolved", "Resolved"
        CLOSED = "closed", "Closed"
        ESCALATED = "escalated", "Escalated"
        SEVERITY_CHANGED = "severity_changed", "Severity Changed"
        ASSIGNED = "assigned", "Assigned"
        AUDIENCE_OVERRIDE = "audience_override", "Audience Override"
        ALERT_REISSUED = "alert_reissued", "Alert Re-issued"
        REOPENED = "reopened", "Reopened"
        FLAGGED = "flagged", "Flagged"
        EVIDENCE_ADDED = "evidence_added", "Evidence Added"
        NOTE = "note", "Note"

    class Visibility(models.TextChoices):
        PUBLIC = "public", "Public"
        STAFF = "staff", "Staff"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name="events")
    sequence = models.PositiveIntegerField()
    kind = models.CharField(max_length=24, choices=Kind.choices)
    visibility = models.CharField(
        max_length=8, choices=Visibility.choices, default=Visibility.PUBLIC
    )
    status_after = models.CharField(max_length=16, blank=True)
    label = models.CharField(max_length=80)
    description = models.CharField(max_length=500)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="incident_events",
    )
    actor_role = models.CharField(max_length=12, blank=True)
    metadata = models.JSONField(default=dict)
    created_at = models.DateTimeField(db_index=True)

    class Meta:
        app_label = "incidents"
        ordering = ["-sequence"]
        constraints = [
            models.UniqueConstraint(
                fields=["incident", "sequence"], name="incident_event_sequence_uniq"
            )
        ]


class Acknowledgement(models.Model):
    class Source(models.TextChoices):
        EXPLICIT = "explicit", "Explicit"
        IMPLICIT = "implicit", "Implicit"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    incident = models.ForeignKey(
        Incident, on_delete=models.CASCADE, related_name="acknowledgements"
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="acknowledgements"
    )
    acknowledged_at = models.DateTimeField()
    source = models.CharField(max_length=8, choices=Source.choices, default=Source.EXPLICIT)

    class Meta:
        app_label = "incidents"
        constraints = [
            models.UniqueConstraint(fields=["incident", "actor"], name="incident_ack_actor_uniq")
        ]


class Assignment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name="assignments")
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="assignments"
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_assignments"
    )
    accepted_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "incidents"
        constraints = [
            models.UniqueConstraint(
                fields=["incident"],
                condition=Q(is_active=True),
                name="incident_one_active_assignment_uniq",
            )
        ]


class StaffNote(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name="staff_notes")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="staff_notes"
    )
    body = models.CharField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "incidents"
        ordering = ["created_at"]


class EscalationTimer(models.Model):
    incident = models.ForeignKey(
        Incident, on_delete=models.CASCADE, related_name="escalation_timers"
    )
    level = models.PositiveSmallIntegerField(default=1)
    due_at = models.DateTimeField(db_index=True)
    fired_at = models.DateTimeField(null=True, blank=True)
    canceled_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "incidents"
        constraints = [
            models.UniqueConstraint(
                fields=["incident", "level"], name="incident_escalation_level_uniq"
            )
        ]
        indexes = [models.Index(fields=["due_at", "fired_at", "canceled_at"])]
