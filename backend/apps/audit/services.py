"""Audit record creation helpers."""

from apps.audit.models import AuditLog


def record_audit(
    request, action: str, instance, before=None, after=None, reason: str = ""
) -> AuditLog:
    actor = getattr(request, "user", None)
    authenticated = bool(actor and actor.is_authenticated)
    forwarded = request.META.get("REMOTE_ADDR")
    return AuditLog.objects.create(
        actor=actor if authenticated else None,
        actor_role=getattr(actor, "role", "") if authenticated else "",
        action=action,
        object_type=instance._meta.label_lower,
        object_id=str(
            getattr(instance, "ref", None)
            or getattr(instance, "slug", None)
            or getattr(instance, "category", None)
            or instance.pk
        ),
        before=before or {},
        after=after or {},
        reason=reason,
        request_id=getattr(request, "request_id", ""),
        ip=forwarded,
        user_agent=request.META.get("HTTP_USER_AGENT", "")[:512],
    )
