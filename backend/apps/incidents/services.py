"""Transactional incident creation, idempotency, and timeline persistence."""

import hashlib
import json
import re
from datetime import timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import APIException, ValidationError

from apps.audit.services import record_audit
from apps.awsx.metrics import emit_metric
from apps.campus.models import CategoryPolicy, Zone
from apps.incidents.models import (
    EscalationTimer,
    Incident,
    IncidentCounter,
    IncidentEvent,
)
from apps.incidents.state_machine import event_description

IST = ZoneInfo("Asia/Kolkata")
IDEMPOTENCY_PATTERN = re.compile(r"^[A-Za-z0-9._-]{8,128}$")
DEFAULT_TITLES = {
    "fire": "Fire / Smoke Hazard Reported",
    "medical": "Medical Assistance Requested",
    "sos": "Immediate SOS Distress Call",
    "security": "Security Concern Reported",
    "confidential": "Confidential Safety Report",
}


class IdempotencyConflict(APIException):
    status_code = 422
    default_detail = "The idempotency key was already used with a different report payload."
    default_code = "idempotency_key_conflict"


def sanitize_text(value: str) -> str:
    return "".join(char for char in value if char in "\n\t" or ord(char) >= 32).strip()


def validate_idempotency_key(key: str | None) -> str | None:
    if key is None:
        return None
    if not IDEMPOTENCY_PATTERN.fullmatch(key):
        raise ValidationError(
            {
                "idempotencyKey": "Key must contain 8–128 letters, digits, dots, "
                "underscores, or hyphens. Check the key format and try again."
            }
        )
    return key


def _allocate_reference() -> str:
    year = timezone.localtime(timezone.now(), IST).year
    initial = 419 if year == 2026 else 0
    IncidentCounter.objects.get_or_create(year=year, defaults={"last_seq": initial})
    counter = IncidentCounter.objects.select_for_update().get(year=year)
    counter.last_seq += 1
    counter.save(update_fields=["last_seq"])
    return f"INC-{year}-{counter.last_seq:04d}"


def _normalized_input(payload: dict, zone: Zone, policy: CategoryPolicy) -> dict[str, str]:
    category = payload["category"]
    description = sanitize_text(payload.get("description", ""))[:1000]
    location = sanitize_text(payload.get("locationDetail", ""))[:120]
    explicit_title = sanitize_text(payload.get("title", ""))[:120]
    if explicit_title:
        title = explicit_title
    elif description:
        first_line = description.splitlines()[0]
        title = f"{first_line[:51].rstrip()}..." if len(first_line) > 54 else first_line
    else:
        title = f"{policy.default_title or DEFAULT_TITLES[category]} — {zone.short_name}"
    return {
        "category": category,
        "zoneId": zone.slug,
        "description": description,
        "locationDetail": location,
        "title": title,
    }


def payload_fingerprint(normalized: dict[str, str]) -> str:
    encoded = json.dumps(
        normalized, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    ).encode()
    return hashlib.sha256(encoded).hexdigest()


def _matching_existing(reporter, key, fingerprint):
    if not key:
        return None
    incident = Incident.objects.filter(reporter=reporter, idempotency_key=key).first()
    if incident and incident.payload_fingerprint != fingerprint:
        raise IdempotencyConflict()
    return incident


def _append_event(incident, kind, label, actor, created_at, status_after="", visibility="public"):
    sequence = (
        incident.events.order_by("-sequence").values_list("sequence", flat=True).first() or 0
    ) + 1
    return IncidentEvent.objects.create(
        incident=incident,
        sequence=sequence,
        kind=kind,
        visibility=visibility,
        status_after=status_after,
        label=label,
        description=event_description(kind, incident, getattr(actor, "role", "")),
        actor=actor,
        actor_role=getattr(actor, "role", ""),
        created_at=created_at,
    )


def create_report(reporter, payload: dict, idempotency_key: str | None, request=None, photo=None):
    key = validate_idempotency_key(idempotency_key)
    zone = Zone.objects.filter(slug=payload["zoneId"], is_active=True).first()
    if zone is None:
        raise ValidationError({"zoneId": "Choose an active campus zone."})
    policy = CategoryPolicy.objects.filter(category=payload["category"]).first()
    if policy is None:
        raise ValidationError({"category": "This report category is not configured."})
    normalized = _normalized_input(payload, zone, policy)
    if photo:
        normalized["evidenceSha256"] = photo.sha256
        normalized["evidenceOriginalName"] = photo.original_name
    fingerprint = payload_fingerprint(normalized)

    existing = _matching_existing(reporter, key, fingerprint)
    if existing:
        return existing, True

    storage = None
    stored_key = ""
    try:
        with transaction.atomic():
            existing = _matching_existing(reporter, key, fingerprint)
            if existing:
                return existing, True
            submitted_at = timezone.now()
            incident = Incident.objects.create(
                ref=_allocate_reference(),
                reporter=reporter,
                category=payload["category"],
                severity=policy.severity,
                zone=zone,
                title=normalized["title"],
                location_detail=normalized["locationDetail"],
                description=normalized["description"],
                status=Incident.Status.ALERTING,
                is_confidential=payload["category"] == "confidential",
                is_simulated=settings.DEMO_MODE,
                idempotency_key=key,
                payload_fingerprint=fingerprint,
                submitted_at=submitted_at,
            )
            emit_metric("IncidentsCreated")
            if photo:
                from apps.incidents.storage import get_storage_backend

                storage = get_storage_backend()
                stored_key = storage.store(incident, photo)
                incident.evidence_key = stored_key
                incident.evidence_original_name = photo.original_name
                incident.evidence_content_type = photo.content_type
                incident.evidence_size = len(photo.content)
                incident.evidence_sha256 = photo.sha256
                incident.evidence_status = Incident.EvidenceStatus.VALIDATED
                incident.save(
                    update_fields=[
                        "evidence_key",
                        "evidence_original_name",
                        "evidence_content_type",
                        "evidence_size",
                        "evidence_sha256",
                        "evidence_status",
                        "updated_at",
                    ]
                )
            _append_event(
                incident, "reported", "Reported", reporter, submitted_at, status_after="reported"
            )
            _append_event(
                incident, "alerting", "Alerting", reporter, submitted_at, status_after="alerting"
            )
            from apps.alerts.routing import create_incident_alert

            create_incident_alert(incident, policy, actor=reporter)
            if incident.severity == "critical" or policy.escalation_enabled:
                EscalationTimer.objects.create(
                    incident=incident,
                    level=1,
                    due_at=submitted_at + timedelta(seconds=policy.escalation_timeout_seconds),
                )
            if request is not None:
                record_audit(
                    request,
                    "incident_reported",
                    incident,
                    after={"ref": incident.ref, "category": incident.category},
                )
            return incident, False
    except IntegrityError:
        if stored_key and storage:
            storage.delete(stored_key)
        existing = _matching_existing(reporter, key, fingerprint)
        if existing:
            return existing, True
        raise
    except Exception:
        if stored_key and storage:
            storage.delete(stored_key)
        raise
