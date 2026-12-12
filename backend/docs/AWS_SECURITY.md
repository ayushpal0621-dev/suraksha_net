# AWS security controls

- No AWS keys are stored in source, fixtures, `.env.example`, images, or Terraform variables.
- Boto3 uses the default credential chain and a centralized client factory with standard retries, three-second connect timeout, five-second read timeout, and optional LocalStack endpoint.
- Evidence S3 is private, TLS-only, versioned, SSE-KMS encrypted, and accessed through authorization-checked presigned URLs.
- SQS contains opaque job IDs only. Notification text, phone numbers, descriptions, evidence, and tokens are not placed in queue messages.
- SNS incident events contain only incident reference, category, zone ID, event type, and timestamp; reporter identity and free text are excluded.
- Cognito JWTs are checked for signature, issuer, expiry, token use, audience/client ID, and approved role group. Local users must already be approved unless demo mode is explicitly enabled.
- Internal Lambda callbacks use a timestamped HMAC with a five-minute replay window and constant-time comparison.
- CloudWatch logs and metrics are structured without report descriptions, phone numbers, tokens, or presigned URLs.
- Secrets Manager values are cached in-process and read by configured secret ID; database/KMS/SQS/S3 access is assigned to separate task roles.
- Retention is configuration-controlled. Evidence lifecycle and application purge settings must agree.
- SMS is disabled by default. Indian DLT IDs and approved templates are configuration values, never source values.

The Terraform files describe these boundaries but are documentation/IaC only. Review policies with the institution before any future deployment.
