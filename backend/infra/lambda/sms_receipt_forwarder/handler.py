"""CloudWatch Logs subscription forwarder for provider delivery receipts."""

import base64
import gzip
import hashlib
import hmac
import json
import os
import time
import urllib.request

import boto3


def configured_secret() -> str:
    secret_id = os.environ.get("INTERNAL_HMAC_SECRET_ID")
    if secret_id:
        return boto3.client("secretsmanager").get_secret_value(SecretId=secret_id)["SecretString"]
    return os.environ["INTERNAL_HMAC_SECRET"]


def handler(event, context):
    decoded = gzip.decompress(base64.b64decode(event["awslogs"]["data"]))
    envelope = json.loads(decoded)
    records = []
    for message in envelope.get("logEvents", []):
        try:
            payload = json.loads(message.get("message", ""))
        except json.JSONDecodeError:
            continue
        notification = payload.get("notification", {})
        message_id = notification.get("messageId")
        delivery = payload.get("delivery", {})
        if message_id and delivery:
            records.append(
                {
                    "providerMessageId": message_id,
                    "delivered": 200 <= int(delivery.get("status", 0) or 0) < 300,
                    "errorCode": str(delivery.get("providerResponse", "delivery_failed"))[:80],
                }
            )
    if not records:
        return {"forwarded": 0}
    endpoint = os.environ["INTERNAL_RECEIPTS_URL"]
    if not endpoint.startswith("https://"):
        raise ValueError("Internal callback URL must use HTTPS.")
    forwarded = 0
    for record in records:
        body = json.dumps(record, separators=(",", ":")).encode()
        timestamp = str(int(time.time()))
        signature = hmac.new(
            configured_secret().encode(),
            timestamp.encode() + b"." + body,
            hashlib.sha256,
        ).hexdigest()
        request = urllib.request.Request(  # noqa: S310 - HTTPS enforced above
            os.environ["INTERNAL_RECEIPTS_URL"],
            data=body,
            headers={
                "Content-Type": "application/json",
                "X-Internal-Timestamp": timestamp,
                "X-Internal-Signature": signature,
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=8) as response:  # noqa: S310 - HTTPS enforced above
            if not 200 <= response.status < 300:
                raise RuntimeError("Receipt endpoint rejected provider receipt.")
            forwarded += 1
    return {"forwarded": forwarded}
