# Security review (STRIDE-lite)

## Threats and controls

| Threat | Controls in this prototype |
|---|---|
| Spoofing | Approved accounts, lowercased unique email, short-lived JWTs, rotating/blacklisted refresh tokens, Cognito RS256 issuer/audience/token-use checks. |
| Tampering | Serializer validation, PostgreSQL transactions/constraints, HMAC timestamp and replay window for internal callbacks, immutable audit ORM guard and PostgreSQL trigger. |
| Repudiation | Request IDs and append-only audit actions on state-changing workflows; notification attempts are separate records. |
| Information disclosure | Role and object scope, non-disclosure 404, confidential redaction, PII-free approved alert copy, private evidence storage, short-lived authorized evidence URLs, small-cell analytics suppression. |
| Denial of service | DRF throttles, body limits, image byte/pixel limits, queue retry bounds and SQS DLQ design. |
| Elevation of privilege | Central incident permission module, admin-only control endpoints, role from validated local account/Cognito groups, no user self-role endpoint. |

Uploads are decoded and re-encoded to remove EXIF/GPS, hashed, and stored under unpredictable keys. Logs avoid report descriptions, phone numbers, tokens, and presigned URLs. SMS provider acceptance remains distinct from delivery receipts. Demo data and accounts are simulated — no real emergency is triggered.

## Residual risks and current limitations

- This is a prototype and does not replace official emergency services.
- Terraform is only a core resource foundation; VPC/network, RDS/ECS, API Gateway/CloudFront, Lambda deployment wiring, alarms and budgets still need implementation and validation.
- Live AWS resources, IAM policies, TLS termination, secret rotation, backup/restore and disaster recovery have not been tested.
- Bandit reports B303 because SNS `SignatureVersion=1` verification must use SHA-1 per the signed-message protocol; SHA-256 is used for version 2. This use is protocol-mandated and signature verification also validates the trusted AWS certificate chain.
- Bandit reports low-severity B101 for pytest assertions; they are test assertions and are not production control logic.
- Pillow 12.1.0 was flagged by the current PyPI advisory feed; it was upgraded to 13.0.0 and `pip-audit -r requirements/base.txt --no-deps --disable-pip` now reports no known vulnerabilities.
- `check --deploy` reports missing strict deployment values for `ALLOWED_HOSTS` and a long random `SECRET_KEY`; these must be supplied in deployment configuration. HTTPS redirection is expected at the trusted load balancer, with `SECURE_PROXY_SSL_HEADER` configured.
- DLT registration, SMS sandbox permissions, approved message templates, retention duration and escalation timeout require institutional decisions.
