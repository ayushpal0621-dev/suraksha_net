"""Locked incident transitions, acknowledgements, notes, all-clear, and escalation."""

import uuid

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.accounts.models import ResponderRoster, User
from apps.alerts.models import Alert, AlertReceipt
from apps.audit.models import AuditLog
from apps.audit.services import record_audit
from apps.awsx.metrics import emit_metric
from apps.campus.models import CategoryPolicy, Zone
from apps.incidents.models import (
    Acknowledgement,
    Assignment,
    EscalationTimer,
    Incident,
    IncidentEvent,
    StaffNote,
)
from apps.incidents.services import _append_event, sanitize_text
from apps.notifications.messages import sms_confidential_body, sms_escalation_body
from apps.notifications.models import NotificationJob
from apps.notifications.queue import enqueue_on_commit

ACTIVE_STATES = {
    Incident.Status.ALERTING,
    Incident.Status.ACKNOWLEDGED,
    Incident.Status.IN_PROGRESS,
}
TRANSITIONS = {
    Incident.Status.ALERTING: {
        Incident.Status.ACKNOWLEDGED,
        Incident.Status.IN_PROGRESS,
        Incident.Status.RESOLVED,
    },
    Incident.Status.ACKNOWLEDGED: {Incident.Status.IN_PROGRESS, Incident.Status.RESOLVED},
    Incident.Status.IN_PROGRESS: {Incident.Status.RESOLVED},
}


def _audit_transition(request, incident, action, before, after, reason=""):
    return record_audit(
        request,
        action,
        incident,
        before={"status": before},
        after=after,
        reason=reason,
    )


def _record_ack(incident, actor, source):
    acknowledgement, created = Acknowledgement.objects.get_or_create(
        incident=incident,
        actor=actor,
        defaults={"acknowledged_at": timezone.now(), "source": source},
    )
    if created and incident.first_acknowledged_at is None:
        incident.first_acknowledged_at = acknowledgement.acknowledged_at
        incident.first_acknowledged_by = actor
        incident.save(
            update_fields=["first_acknowledged_at", "first_acknowledged_by", "updated_at"]
        )
        EscalationTimer.objects.filter(
            incident=incident, fired_at__isnull=True, canceled_at__isnull=True
        ).update(canceled_at=timezone.now())
    return acknowledgement, created


def _append_transition(incident, status_after, actor, visibility=IncidentEvent.Visibility.PUBLIC):
    return _append_event(
        incident,
        status_after,
        IncidentEvent.Kind(status_after).label,
        actor,
        timezone.now(),
        status_after=status_after,
        visibility=visibility,
    )


def _create_all_clear(incident, request):
    original = Alert.objects.filter(incident=incident, is_active=True).first()
    if original is None:
        return None
    original.is_active = False
    original.status_badge = "Resolved"
    original.save(update_fields=["is_active", "status_badge", "updated_at"])
    all_clear = Alert.objects.create(
        id=f"alt-clear-{incident.ref.lower()}-{uuid.uuid4().hex[:6]}",
        category=Alert.Category.RESOLVED,
        incident=incident,
        zone=incident.zone,
        title=f"All Clear · {incident.zone.short_name}"[:120],
        dashboard_title=f"All Clear · {incident.zone.short_name}"[:120],
        summary="The incident response is complete; normal access has resumed.",
        dashboard_summary="All Clear · Normal access has resumed.",
        full_body=(
            "Campus responders have resolved the incident. Follow any directions from campus staff."
        ),
        badge_label=f"All Clear · {incident.zone.short_name}"[:80],
        detail_badge_label="All Clear Notice",
        status_badge="Resolved",
        instructions=["Follow any directions from campus staff."],
        audience_zone_slugs=original.audience_zone_slugs,
        affected_zones=original.affected_zones,
        show_on_dashboard=False,
        is_simulated=incident.is_simulated,
        created_by=request.user,
        created_at=timezone.now(),
    )
    recipients = list(original.receipts.values_list("user_id", flat=True))
    AlertReceipt.objects.bulk_create(
        [AlertReceipt(alert=all_clear, user_id=user_id) for user_id in recipients],
        ignore_conflicts=True,
    )
    from apps.notifications.outbox import create_alert_jobs

    policy = CategoryPolicy.objects.get(category=incident.category)
    create_alert_jobs(
        all_clear,
        policy,
        list(User.objects.filter(pk__in=recipients, is_active=True, is_approved=True)),
    )
    return all_clear


@transaction.atomic
def acknowledge(request, incident_id):
    incident = Incident.objects.select_for_update().get(pk=incident_id)
    if incident.status not in ACTIVE_STATES:
        raise ValidationError({"status": "Only active incidents can be acknowledged."})
    before = incident.status
    acknowledgement, created = _record_ack(incident, request.user, Acknowledgement.Source.EXPLICIT)
    status_changed = incident.status == Incident.Status.ALERTING
    if status_changed:
        incident.status = Incident.Status.ACKNOWLEDGED
        incident.save(update_fields=["status", "updated_at"])
        _append_transition(incident, Incident.Status.ACKNOWLEDGED, request.user)
    if created:
        _audit_transition(
            request,
            incident,
            "incident_acknowledged",
            before,
            {
                "status": incident.status,
                "acknowledgedAt": acknowledgement.acknowledged_at.isoformat(),
            },
        )
    return incident, created


@transaction.atomic
def update_status(request, incident_id, next_status, note=""):
    incident = Incident.objects.select_for_update().get(pk=incident_id)
    if next_status not in Incident.Status.values or next_status in {
        "closed",
        "alerting",
        "acknowledged",
    }:
        raise ValidationError({"status": "Choose an allowed response status."})
    before = incident.status
    if next_status == before:
        return incident, False
    if next_status not in TRANSITIONS.get(before, set()):
        raise ValidationError({"status": f"Cannot move from {before} to {next_status}."})
    if next_status == Incident.Status.IN_PROGRESS:
        _record_ack(incident, request.user, Acknowledgement.Source.IMPLICIT)
        assignment = Assignment.objects.filter(incident=incident, is_active=True).first()
        if assignment and assignment.assignee_id == request.user.pk:
            assignment.accepted_at = timezone.now()
            assignment.save(update_fields=["accepted_at"])
    incident.status = next_status
    fields = ["status", "updated_at"]
    if next_status == Incident.Status.RESOLVED:
        incident.resolved_at = timezone.now()
        fields.append("resolved_at")
    incident.save(update_fields=fields)
    _append_transition(incident, next_status, request.user)
    if next_status == Incident.Status.RESOLVED:
        _create_all_clear(incident, request)
    _audit_transition(
        request,
        incident,
        "incident_status_changed",
        before,
        {"status": next_status},
        sanitize_text(note)[:500],
    )
    return incident, True


@transaction.atomic
def accept_incident(request, incident_id):
    incident = Incident.objects.select_for_update().get(pk=incident_id)
    if incident.status not in {Incident.Status.ALERTING, Incident.Status.ACKNOWLEDGED}:
        raise ValidationError({"status": "Only new or acknowledged incidents can be accepted."})
    before = incident.status
    _record_ack(incident, request.user, Acknowledgement.Source.IMPLICIT)
    assignment = Assignment.objects.filter(incident=incident, is_active=True).first()
    if assignment:
        if assignment.assignee_id != request.user.pk:
            raise ValidationError({"assignment": "This incident is assigned to another responder."})
        assignment.accepted_at = timezone.now()
        assignment.save(update_fields=["accepted_at"])
    else:
        assignment = Assignment.objects.create(
            incident=incident,
            assignee=request.user,
            assigned_by=request.user,
            accepted_at=timezone.now(),
        )
    incident.assigned_to = request.user
    incident.status = Incident.Status.IN_PROGRESS
    incident.save(update_fields=["assigned_to", "status", "updated_at"])
    _append_transition(incident, Incident.Status.IN_PROGRESS, request.user)
    _audit_transition(request, incident, "incident_accepted", before, {"status": incident.status})
    return incident


@transaction.atomic
def assign_incident(request, incident_id, user_id):
    incident = Incident.objects.select_for_update().get(pk=incident_id)
    assignee = User.objects.filter(
        pk=user_id, role=User.Role.RESPONDER, is_active=True, is_approved=True
    ).first()
    if assignee is None:
        raise ValidationError({"userId": "Choose an active, approved responder."})
    previous = incident.assigned_to_id
    Assignment.objects.filter(incident=incident, is_active=True).update(is_active=False)
    try:
        with transaction.atomic():
            assignment = Assignment.objects.create(
                incident=incident, assignee=assignee, assigned_by=request.user
            )
    except IntegrityError:
        raise ValidationError({"assignment": "Could not assign this incident; retry."}) from None
    incident.assigned_to = assignee
    incident.save(update_fields=["assigned_to", "updated_at"])
    _append_event(
        incident,
        IncidentEvent.Kind.ASSIGNED,
        "Assigned",
        request.user,
        timezone.now(),
        visibility=IncidentEvent.Visibility.STAFF,
    )
    record_audit(
        request,
        "incident_assigned",
        incident,
        before={"userId": str(previous) if previous else None},
        after={"userId": str(assignee.pk), "assignmentId": str(assignment.pk)},
    )
    return assignment


@transaction.atomic
def change_severity(request, incident_id, severity, reason):
    incident = Incident.objects.select_for_update().get(pk=incident_id)
    if severity not in Incident.Severity.values:
        raise ValidationError({"severity": "Choose a supported severity."})
    reason = sanitize_text(reason)[:500]
    if not reason:
        raise ValidationError({"reason": "A reason is required."})
    previous = incident.severity
    if previous == severity:
        return incident
    incident.severity = severity
    incident.save(update_fields=["severity", "updated_at"])
    _append_event(
        incident,
        IncidentEvent.Kind.SEVERITY_CHANGED,
        "Severity Changed",
        request.user,
        timezone.now(),
        visibility=IncidentEvent.Visibility.STAFF,
    )
    record_audit(
        request,
        "incident_severity_changed",
        incident,
        before={"severity": previous},
        after={"severity": severity},
        reason=reason,
    )
    return incident


@transaction.atomic
def add_staff_note(request, incident_id, body):
    incident = Incident.objects.select_for_update().get(pk=incident_id)
    body = sanitize_text(body)[:2000]
    if not body:
        raise ValidationError({"body": "Note cannot be empty."})
    note = StaffNote.objects.create(incident=incident, author=request.user, body=body)
    _append_event(
        incident,
        IncidentEvent.Kind.NOTE,
        "Staff Note Added",
        request.user,
        note.created_at,
        visibility=IncidentEvent.Visibility.STAFF,
    )
    record_audit(request, "incident_note_added", incident, after={"noteId": str(note.pk)})
    return note


@transaction.atomic
def flag_incident(request, incident_id, reason):
    incident = Incident.objects.select_for_update().get(pk=incident_id)
    reason = sanitize_text(reason)[:500]
    if not reason:
        raise ValidationError({"reason": "A reason is required."})
    incident.flagged_misuse = True
    incident.flagged_by = request.user
    incident.flag_reason = reason
    incident.flagged_at = timezone.now()
    incident.save(
        update_fields=["flagged_misuse", "flagged_by", "flag_reason", "flagged_at", "updated_at"]
    )
    _append_event(
        incident,
        IncidentEvent.Kind.FLAGGED,
        "Flagged for Review",
        request.user,
        incident.flagged_at,
        visibility=IncidentEvent.Visibility.STAFF,
    )
    record_audit(request, "incident_flagged", incident, after={"flagged": True}, reason=reason)
    return incident


@transaction.atomic
def close_incident(request, incident_id):
    incident = Incident.objects.select_for_update().get(pk=incident_id)
    if incident.status != Incident.Status.RESOLVED:
        raise ValidationError({"status": "Only resolved incidents can be closed."})
    incident.status = Incident.Status.CLOSED
    incident.closed_at = timezone.now()
    incident.save(update_fields=["status", "closed_at", "updated_at"])
    _append_event(
        incident,
        IncidentEvent.Kind.CLOSED,
        "Closed",
        request.user,
        incident.closed_at,
        visibility=IncidentEvent.Visibility.STAFF,
    )
    _audit_transition(
        request, incident, "incident_closed", Incident.Status.RESOLVED, {"status": "closed"}
    )
    return incident


@transaction.atomic
def reopen_incident(request, incident_id):
    incident = Incident.objects.select_for_update().get(pk=incident_id)
    if incident.status not in {Incident.Status.RESOLVED, Incident.Status.CLOSED}:
        raise ValidationError({"status": "Only resolved or closed incidents can be reopened."})
    before = incident.status
    incident.status = Incident.Status.IN_PROGRESS
    incident.resolved_at = None
    incident.closed_at = None
    incident.save(update_fields=["status", "resolved_at", "closed_at", "updated_at"])
    Alert.objects.filter(
        incident=incident, category=Alert.Category.RESOLVED, is_active=True
    ).update(is_active=False)
    Alert.objects.filter(incident=incident).exclude(category=Alert.Category.RESOLVED).update(
        is_active=True, status_badge="Active"
    )
    _append_event(
        incident,
        IncidentEvent.Kind.REOPENED,
        "Reopened",
        request.user,
        timezone.now(),
        visibility=IncidentEvent.Visibility.STAFF,
    )
    _audit_transition(request, incident, "incident_reopened", before, {"status": incident.status})
    return incident


@transaction.atomic
def reissue_alert(request, incident_id):
    incident = Incident.objects.select_for_update().get(pk=incident_id)
    original = (
        Alert.objects.filter(incident=incident).exclude(category=Alert.Category.RESOLVED).first()
    )
    if original is None:
        raise ValidationError({"alert": "No incident alert is available to reissue."})
    alert = Alert.objects.create(
        id=f"alt-reissue-{incident.ref.lower()}-{uuid.uuid4().hex[:6]}",
        category=original.category,
        incident=incident,
        zone=original.zone,
        title=original.title,
        dashboard_title=original.dashboard_title,
        summary=original.summary,
        dashboard_summary=original.dashboard_summary,
        full_body=original.full_body,
        badge_label=original.badge_label,
        detail_badge_label=original.detail_badge_label,
        status_badge=original.status_badge,
        instructions=original.instructions,
        audience_zone_slugs=original.audience_zone_slugs,
        affected_zones=original.affected_zones,
        show_on_dashboard=True,
        is_simulated=incident.is_simulated,
        created_by=request.user,
        created_at=timezone.now(),
    )
    AlertReceipt.objects.bulk_create(
        [
            AlertReceipt(alert=alert, user_id=user_id)
            for user_id in original.receipts.values_list("user_id", flat=True)
        ],
        ignore_conflicts=True,
    )
    from apps.notifications.outbox import create_alert_jobs

    policy = CategoryPolicy.objects.get(category=incident.category)
    create_alert_jobs(
        alert,
        policy,
        list(
            User.objects.filter(
                pk__in=original.receipts.values_list("user_id", flat=True),
                is_active=True,
                is_approved=True,
            )
        ),
    )
    _append_event(
        incident,
        IncidentEvent.Kind.ALERT_REISSUED,
        "Alert Re-issued",
        request.user,
        timezone.now(),
        visibility=IncidentEvent.Visibility.STAFF,
    )
    record_audit(request, "incident_alert_reissued", incident, after={"alertId": alert.pk})
    return alert


@transaction.atomic
def override_audience(request, incident_id, zone_slugs, reason):
    incident = Incident.objects.select_for_update().get(pk=incident_id)
    reason = sanitize_text(reason)[:500]
    if not reason:
        raise ValidationError({"reason": "A reason is required."})
    if incident.is_confidential:
        raise ValidationError({"audience": "Confidential reports cannot have a zone audience."})
    requested = set(zone_slugs)
    zones = list(Zone.objects.filter(slug__in=requested, is_active=True))
    if len(zones) != len(requested):
        raise ValidationError({"zoneIds": "Choose active campus zones without duplicates."})
    original = Alert.objects.filter(incident=incident, is_active=True).first()
    if original is None:
        raise ValidationError({"alert": "No active alert is available to override."})
    original.is_active = False
    original.save(update_fields=["is_active", "updated_at"])
    zones.sort(key=lambda zone: (zone.display_order, zone.slug))
    alert = Alert.objects.create(
        id=f"alt-override-{incident.ref.lower()}-{uuid.uuid4().hex[:6]}",
        category=original.category,
        incident=incident,
        zone=incident.zone,
        title=original.title,
        dashboard_title=original.dashboard_title,
        summary=original.summary,
        dashboard_summary=original.dashboard_summary,
        full_body=original.full_body,
        badge_label=original.badge_label,
        detail_badge_label=original.detail_badge_label,
        status_badge=original.status_badge,
        instructions=original.instructions,
        audience_zone_slugs=[zone.slug for zone in zones],
        affected_zones=[zone.short_name for zone in zones],
        show_on_dashboard=True,
        is_simulated=incident.is_simulated,
        created_by=request.user,
        created_at=timezone.now(),
    )
    policy = CategoryPolicy.objects.get(category=incident.category)
    from apps.alerts.routing import _recipients

    recipients = list(_recipients(policy, zones, incident.severity))
    AlertReceipt.objects.bulk_create([AlertReceipt(alert=alert, user=user) for user in recipients])
    from apps.notifications.outbox import create_alert_jobs

    create_alert_jobs(alert, policy, recipients)
    incident.audience_overridden = True
    incident.save(update_fields=["audience_overridden", "updated_at"])
    _append_event(
        incident,
        IncidentEvent.Kind.AUDIENCE_OVERRIDE,
        "Audience Overridden",
        request.user,
        timezone.now(),
        visibility=IncidentEvent.Visibility.STAFF,
    )
    record_audit(
        request,
        "incident_audience_overridden",
        incident,
        before={"zoneIds": original.audience_zone_slugs},
        after={"zoneIds": alert.audience_zone_slugs, "alertId": alert.pk},
        reason=reason,
    )
    return alert


def tick_escalations(now=None) -> int:
    now = now or timezone.now()
    fired = 0
    with transaction.atomic():
        timers = list(
            EscalationTimer.objects.select_for_update(skip_locked=True)
            .filter(due_at__lte=now, fired_at__isnull=True, canceled_at__isnull=True)
            .select_related("incident", "incident__zone")
        )
        for timer in timers:
            incident = Incident.objects.select_for_update().get(pk=timer.incident_id)
            if incident.first_acknowledged_at or incident.acknowledgements.exists():
                timer.canceled_at = now
                timer.save(update_fields=["canceled_at"])
                continue
            timer.fired_at = now
            timer.save(update_fields=["fired_at"])
            emit_metric("EscalationsFired")
            incident.escalated = True
            incident.save(update_fields=["escalated", "updated_at"])
            _append_event(
                incident,
                IncidentEvent.Kind.ESCALATED,
                "Escalated",
                None,
                now,
                visibility=IncidentEvent.Visibility.STAFF,
            )
            backups = (
                User.objects.filter(
                    role=User.Role.RESPONDER,
                    is_active=True,
                    is_approved=True,
                    roster_assignments__tier=ResponderRoster.Tier.BACKUP,
                    roster_assignments__is_active=True,
                )
                .filter(
                    Q(roster_assignments__zone__isnull=True)
                    | Q(roster_assignments__zone_id=incident.zone_id)
                )
                .distinct()
            )
            admins = User.objects.filter(role=User.Role.ADMIN, is_active=True, is_approved=True)
            if incident.is_confidential:
                recipients = User.objects.filter(
                    is_active=True, is_approved=True, is_confidential_authority=True
                )
            else:
                recipients = list(backups) + list(admins)
            for user in recipients:
                for channel in [NotificationJob.Channel.IN_APP] + (
                    [NotificationJob.Channel.SMS] if user.sms_opt_in and user.phone_e164 else []
                ):
                    key = f"escalation:{timer.pk}:{user.pk}:{channel}"
                    if channel == NotificationJob.Channel.SMS:
                        body = (
                            sms_confidential_body()
                            if incident.is_confidential
                            else sms_escalation_body(incident)
                        )
                    else:
                        body = ""
                    job, created = NotificationJob.objects.get_or_create(
                        dedupe_key=key,
                        defaults={
                            "recipient": user,
                            "incident": incident,
                            "channel": channel,
                            "provider": "in_app"
                            if channel == NotificationJob.Channel.IN_APP
                            else settings.SMS_PROVIDER,
                            "message_body": body,
                        },
                    )
                    if created:
                        transaction.on_commit(lambda job_id=str(job.pk): enqueue_on_commit(job_id))
            AuditLog.objects.create(
                action="incident_escalated",
                object_type="incidents.incident",
                object_id=incident.ref,
                after={"level": timer.level, "dueAt": timer.due_at.isoformat()},
            )
            fired += 1
    return fired
