"""Per-user short-lived authorization for local evidence image URLs."""

import hashlib
import hmac
import time

from django.conf import settings
from django.utils.crypto import constant_time_compare

from apps.incidents.models import Incident


def can_view_evidence(user, incident: Incident) -> bool:
    if not user or not user.is_authenticated or not user.is_active or not user.is_approved:
        return False
    if user.pk == incident.reporter_id:
        return True
    if incident.is_confidential:
        return user.is_confidential_authority
    if user.role in {"admin", "responder"}:
        return True
    if user.role == "faculty":
        return Incident.objects.visible_to(user).filter(pk=incident.pk).exists()
    return False


def _signature(incident_id: str, user_id: str, expires: int) -> str:
    message = f"{incident_id}:{user_id}:{expires}".encode()
    return hmac.new(settings.SECRET_KEY.encode(), message, hashlib.sha256).hexdigest()


def local_evidence_url(request, incident: Incident, user) -> str:
    expires = int(time.time()) + 300
    signature = _signature(str(incident.pk), str(user.pk), expires)
    path = f"/api/v1/reports/{incident.ref}/evidence/local/"
    query = f"uid={user.pk}&expires={expires}&signature={signature}"
    return request.build_absolute_uri(f"{path}?{query}")


def verify_local_evidence_token(incident: Incident, uid: str, expires: str, signature: str) -> bool:
    try:
        expires_at = int(expires)
        user_id = int(uid)
    except (TypeError, ValueError):
        return False
    if expires_at < int(time.time()) or expires_at > int(time.time()) + 300:
        return False
    expected = _signature(str(incident.pk), str(user_id), expires_at)
    return constant_time_compare(expected, signature)
