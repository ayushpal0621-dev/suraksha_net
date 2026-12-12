"""Policy driven, PII-free incident alert creation and recipient routing."""

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.alerts.models import Alert, AlertReceipt
from apps.campus.models import CategoryPolicy, Zone
from apps.campus.services import adjacent_zones
from apps.notifications.outbox import create_alert_jobs
from apps.notifications.providers import publish_incident_event_safely


def target_zones(incident, policy: CategoryPolicy) -> list[Zone]:
    override = incident.zone.routing_overrides.filter(category=incident.category).first()
    if override:
        return list(
            override.affected_zones.filter(is_active=True).order_by("display_order", "slug")
        )
    zones = [incident.zone]
    if policy.include_adjacent:
        zones.extend(adjacent_zones(incident.zone))
    return zones


def _alert_category(category: str) -> str:
    return category if category in Alert.Category.values else Alert.Category.SECURITY


def _recipients(policy, zones, severity):
    roles = set(policy.notify_roles)
    if severity == "low":
        roles.intersection_update({"responder", "admin"})
    zone_ids = [zone.pk for zone in zones]
    users = User.objects.filter(is_active=True, is_approved=True, role__in=roles)
    return users.filter(
        # Administrators and responders coordinate across campus; students/faculty are zoned.
        (models_q_all_staff()) | (models_q_zone_roles(zone_ids))
    ).distinct()


def models_q_all_staff():
    from django.db.models import Q

    return Q(role__in=["admin", "responder"])


def models_q_zone_roles(zone_ids):
    from django.db.models import Q

    return Q(role__in=["student", "faculty"], home_zone_id__in=zone_ids)


@transaction.atomic
def create_incident_alert(incident, policy: CategoryPolicy, actor=None) -> Alert | None:
    if incident.is_confidential or not policy.zone_alert_enabled:
        return None
    existing = Alert.objects.filter(incident=incident, is_active=True).first()
    if existing:
        return existing
    zones = target_zones(incident, policy)
    if not zones:
        zones = [incident.zone]
    label = incident.zone.short_name
    is_override = incident.zone.routing_overrides.filter(category=incident.category).exists()
    if is_override:
        affected = [zone.short_name for zone in zones]
    else:
        adjacent_labels = [
            f"{zone.short_name} (Adjacent)" for zone in zones if zone.pk != incident.zone_id
        ]
        affected = [incident.zone.short_name, *adjacent_labels]
    summary = policy.summary_template.format(zone=label)[:240]
    body = policy.body_template.format(zone=label)[:1000]
    alert = Alert.objects.create(
        id=f"alt-{incident.ref.lower()}",
        category=_alert_category(incident.category),
        incident=incident,
        zone=incident.zone,
        title=policy.default_title,
        dashboard_title=policy.default_title,
        summary=summary,
        dashboard_summary=f"Status: Alerting · Routed to {label} responders."[:240],
        full_body=body,
        badge_label=f"{incident.get_category_display()} · {label}"[:80],
        detail_badge_label=f"{incident.get_category_display()} Advisory"[:80],
        status_badge="Active",
        instructions=policy.instructions,
        audience_zone_slugs=[zone.slug for zone in zones],
        affected_zones=affected,
        show_on_dashboard=True,
        is_simulated=incident.is_simulated,
        created_by=actor,
        created_at=incident.submitted_at or timezone.now(),
    )
    recipients = list(_recipients(policy, zones, policy.severity))
    AlertReceipt.objects.bulk_create([AlertReceipt(alert=alert, user=user) for user in recipients])
    create_alert_jobs(alert, policy, recipients)
    transaction.on_commit(lambda: publish_incident_event_safely(incident, "incident.created"))
    return alert
