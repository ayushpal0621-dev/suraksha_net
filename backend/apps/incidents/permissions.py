"""Single source of truth for incident object/action permissions."""

from rest_framework.exceptions import NotFound, PermissionDenied

from apps.campus.models import Zone


def faculty_in_scope(user, incident) -> bool:
    if not user.home_zone_id:
        return incident.reporter_id == user.pk
    scope = [user.home_zone_id]
    scope.extend(
        Zone.objects.filter(reverse_adjacency_links__zone_id=user.home_zone_id).values_list(
            "pk", flat=True
        )
    )
    return incident.zone_id in scope and not incident.is_confidential


def can_view_incident(user, incident) -> bool:
    if user.pk == incident.reporter_id:
        return True
    if incident.is_confidential:
        return bool(user.is_confidential_authority)
    if user.role in {"admin", "responder"}:
        return True
    if user.role == "faculty":
        return faculty_in_scope(user, incident)
    return False


def require_view(user, incident):
    if not can_view_incident(user, incident):
        raise NotFound("Report not found.")


def require_staff(user, incident, action: str):
    if user.role == "student":
        raise PermissionDenied("Your role cannot perform this action.")
    if incident.is_confidential and not user.is_confidential_authority:
        raise NotFound("Report not found.")
    if user.role == "faculty":
        if action in {"assign", "severity", "flag", "reissue", "close", "reopen", "override"}:
            raise PermissionDenied("Your role cannot perform this action.")
        if not faculty_in_scope(user, incident):
            raise NotFound("Report not found.")
        return
    if user.role not in {"responder", "admin"}:
        raise PermissionDenied("Your role cannot perform this action.")
    if user.role == "responder" and action in {"close", "reopen", "reissue", "override"}:
        raise PermissionDenied("Your role cannot perform this action.")
