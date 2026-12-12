"""EventBridge safety tick that signs a bounded internal request to Django."""

import hashlib
import hmac
import os
import time
import urllib.request

import boto3


def make_headers(body: bytes, secret: str, timestamp: str) -> dict[str, str]:
    digest = hmac.new(secret.encode(), timestamp.encode() + b"." + body, hashlib.sha256).hexdigest()
    return {
        "Content-Type": "application/json",
        "X-Internal-Timestamp": timestamp,
        "X-Internal-Signature": digest,
    }


def configured_secret() -> str:
    secret_id = os.environ.get("INTERNAL_HMAC_SECRET_ID")
    if secret_id:
        return boto3.client("secretsmanager").get_secret_value(SecretId=secret_id)["SecretString"]
    return os.environ["INTERNAL_HMAC_SECRET"]


def handler(event, context):
    endpoint = os.environ["INTERNAL_TICK_URL"]
    if not endpoint.startswith("https://"):
        raise ValueError("Internal callback URL must use HTTPS.")
    secret = configured_secret()
    body = b"{}"
    headers = make_headers(body, secret, str(int(time.time())))
    request = urllib.request.Request(  # noqa: S310 - HTTPS enforced above
        endpoint, data=body, headers=headers, method="POST"
    )
    with urllib.request.urlopen(request, timeout=8) as response:  # noqa: S310 - HTTPS enforced above
        return {"statusCode": response.status, "body": response.read().decode("utf-8")}
