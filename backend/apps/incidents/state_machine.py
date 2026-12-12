"""Incident display mappings and public timeline event construction."""

from zoneinfo import ZoneInfo

from django.utils import timezone

IST = ZoneInfo("Asia/Kolkata")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

STATUS_LABELS = {
    "reported": "Reported",
    "alerting": "Alerting",
    "acknowledged": "Acknowledged",
    "in_progress": "Response In Progress",
    "resolved": "Resolved",
}


def format_submitted_at(value) -> str:
    local = timezone.localtime(value, IST)
    return f"{local.day:02d} {MONTHS[local.month - 1]}, {local.hour:02d}:{local.minute:02d}"


def format_time(value) -> str:
    local = timezone.localtime(value, IST)
    return f"{local.hour:02d}:{local.minute:02d}"


def role_label(role: str) -> str:
    return {
        "student": "Student",
        "faculty": "Faculty",
        "responder": "Responder",
        "admin": "Admin",
    }.get(role, "Staff")


def event_description(kind: str, incident, actor_role: str = "") -> str:
    if kind == "reported":
        return f"Report received and assigned reference {incident.ref}."
    if kind == "alerting":
        if incident.is_confidential:
            return "Routed privately to Campus Admin and designated safety officers."
        from apps.campus.services import adjacent_zones

        adjacent = ", ".join(zone.short_name for zone in adjacent_zones(incident.zone))
        if adjacent:
            return f"Routed to {incident.zone.short_name} and adjacent zones ({adjacent})."
        return f"Routed to {incident.zone.short_name}."
    if kind == "acknowledged":
        return f"{role_label(actor_role)} acknowledgement recorded."
    if kind == "in_progress":
        return f"{role_label(actor_role)} accepted assignment and response is actively underway."
    if kind == "resolved":
        return f"{role_label(actor_role)} marked the incident resolved and area cleared."
    if kind == "alert_reissued":
        return "Alert broadcast re-issued to assigned zone responders."
    return "Incident update recorded."
