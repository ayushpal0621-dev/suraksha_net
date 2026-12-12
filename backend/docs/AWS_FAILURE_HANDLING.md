# AWS failure handling

| Failure | Application behavior | Operator evidence |
|---|---|---|
| Cognito/JWKS unavailable | Authentication fails closed; cached keys may validate already-known key IDs | API auth error logs and CloudWatch 5xx/auth alarm |
| S3 upload failure | Incident transaction does not claim validated evidence; request returns an error | Evidence status, request ID, S3/API logs |
| Invalid evidence object | Lambda tags `validated=false`; Django authorization still controls reads | S3 object tag and Lambda log |
| SQS unavailable | PostgreSQL outbox remains the source of truth; sweeper retries queued jobs | Job state, queue lag metric, audit event |
| Provider retryable error | Exponential backoff with jitter until max attempts, then `failed` | Notification attempts and `last_error_code` |
| SQS poison message | Message is left for redrive; after five receives it reaches the DLQ | DLQ depth alarm and opaque job ID |
| SNS acceptance without delivery receipt | SMS remains `provider_accepted`; timeout sweep changes it to `unknown` | Provider message ID, receipt timeout, audit record |
| SNS/EUM disabled or unconfigured | Job becomes an honest terminal `failed` state; no false delivery | `sms_disabled`/configuration error code |
| Escalation Lambda duplicate invocation | Django timer row is claimed once under a row lock; later invocation is a no-op | Single `escalated` event and fired timer |
| HMAC replay/tampering | Internal endpoint returns 401 and performs no workflow change | Request ID and security log |
| CloudWatch unavailable | Application continues with structured local logging; metric emission is best effort | Local log and adapter exception |
| Secrets Manager unavailable | Startup/secret resolution fails closed for required values; cached values remain available in-process | Secret loader error and task health status |

Every failure path preserves idempotency, auditability, and a truthful notification state. No local mock is described as a successful AWS delivery.
