"""Timestamped HMAC authentication for private event-driven endpoints."""

import hashlib
import hmac
import time

from django.utils.crypto import constant_time_compare


def verify_internal_hmac(request, secret: str, replay_window=300) -> bool:
    timestamp = request.headers.get("X-Signature-Timestamp", "")
    signature = request.headers.get("X-Signature", "")
    try:
        sent_at = int(timestamp)
    except (TypeError, ValueError):
        return False
    if abs(int(time.time()) - sent_at) > replay_window:
        return False
    signed = timestamp.encode() + b"." + request.body
    expected = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    return constant_time_compare(expected, signature)
