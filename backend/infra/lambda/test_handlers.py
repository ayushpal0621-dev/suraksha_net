import base64
import gzip
import importlib
import json

validate_bytes = importlib.import_module("infra.lambda.evidence_validator.handler").validate_bytes
make_headers = importlib.import_module("infra.lambda.escalation_tick.handler").make_headers
receipt_handler = importlib.import_module("infra.lambda.sms_receipt_forwarder.handler").handler


def test_evidence_validator_accepts_supported_magic_and_rejects_bad_or_large():
    assert validate_bytes(b"\xff\xd8\xffjpeg")
    assert validate_bytes(b"\x89PNG\r\n\x1a\nimage")
    assert not validate_bytes(b"bad")
    assert not validate_bytes(b"\xff\xd8\xff" + b"x" * (5 * 1024 * 1024))


def test_escalation_lambda_hmac_headers_cover_body():
    body = b"{}"
    headers = make_headers(body, "lambda-test", "1000")
    assert headers["X-Internal-Timestamp"] == "1000"
    assert len(headers["X-Internal-Signature"]) == 64


def test_escalation_lambda_can_resolve_hmac_secret_from_secrets_manager(monkeypatch):
    module = importlib.import_module("infra.lambda.escalation_tick.handler")
    client = type(
        "Secrets",
        (),
        {"get_secret_value": lambda self, SecretId: {"SecretString": "managed-secret"}},
    )()
    monkeypatch.setenv("INTERNAL_HMAC_SECRET_ID", "arn:aws:secretsmanager:local:secret:test")
    monkeypatch.setattr(module.boto3, "client", lambda service: client)
    assert module.configured_secret() == "managed-secret"


def test_receipt_lambda_ignores_unrelated_logs(monkeypatch):
    record = {"message": "not-json"}
    encoded = base64.b64encode(gzip.compress(json.dumps({"logEvents": [record]}).encode())).decode()
    assert receipt_handler({"awslogs": {"data": encoded}}, None) == {"forwarded": 0}
