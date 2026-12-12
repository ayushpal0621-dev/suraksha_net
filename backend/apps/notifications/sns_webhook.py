"""AWS SNS signature verification with strict certificate URL validation."""

import base64
import urllib.request
from urllib.parse import urlparse

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from django.conf import settings

FIELD_ORDER = {
    "Notification": ["Message", "MessageId", "Subject", "Timestamp", "TopicArn", "Type"],
    "SubscriptionConfirmation": [
        "Message",
        "MessageId",
        "SubscribeURL",
        "Timestamp",
        "Token",
        "TopicArn",
        "Type",
    ],
    "UnsubscribeConfirmation": [
        "Message",
        "MessageId",
        "SubscribeURL",
        "Timestamp",
        "Token",
        "TopicArn",
        "Type",
    ],
}


def canonical_sns_message(message: dict) -> bytes:
    fields = FIELD_ORDER.get(message.get("Type"))
    if not fields:
        raise ValueError("Unsupported SNS message type.")
    canonical = "".join(
        f"{key}\n{message[key]}\n" for key in fields if key in message and key != "Subject"
    )
    if "Subject" in fields and message.get("Subject"):
        canonical = canonical.replace(
            "MessageId\n" + str(message["MessageId"]) + "\n",
            "MessageId\n"
            + str(message["MessageId"])
            + "\nSubject\n"
            + str(message["Subject"])
            + "\n",
        )
    return canonical.encode()


def _certificate_url_allowed(url: str) -> bool:
    parsed = urlparse(url)
    allowed_hosts = {
        f"sns.{settings.AWS_REGION}.amazonaws.com",
        "sns.amazonaws.com",
    }
    return (
        parsed.scheme == "https"
        and parsed.hostname in allowed_hosts
        and parsed.port in {None, 443}
        and parsed.path.startswith("/SimpleNotificationService-")
        and parsed.path.endswith(".pem")
        and not parsed.query
        and not parsed.fragment
    )


def _fetch_certificate(url: str) -> bytes:
    if not _certificate_url_allowed(url):
        raise ValueError("SNS certificate URL is not trusted.")
    request = urllib.request.Request(url, headers={"User-Agent": "SURAKSHA-NET-SNS-Webhook"})  # noqa: S310 - URL already restricted to AWS HTTPS signing certificates
    with urllib.request.urlopen(request, timeout=3) as response:  # noqa: S310  # nosec B310
        if response.status != 200:
            raise ValueError("SNS certificate fetch failed.")
        content = response.read(64 * 1024 + 1)
    if len(content) > 64 * 1024:
        raise ValueError("SNS certificate is too large.")
    return content


def verify_sns_message(message: dict, certificate_fetcher=None) -> bool:
    if not _certificate_url_allowed(message.get("SigningCertURL", "")):
        return False
    version = message.get("SignatureVersion")
    digest = {"1": hashes.SHA1(), "2": hashes.SHA256()}.get(version)  # noqa: S303 - SNS SignatureVersion 1 mandates SHA-1
    if digest is None:
        return False
    try:
        certificate = (certificate_fetcher or _fetch_certificate)(message["SigningCertURL"])
        cert = x509.load_pem_x509_certificate(certificate)
        signature = base64.b64decode(message["Signature"], validate=True)
        cert.public_key().verify(
            signature,
            canonical_sns_message(message),
            padding.PKCS1v15(),
            digest,
        )
    except Exception:
        return False
    return True
