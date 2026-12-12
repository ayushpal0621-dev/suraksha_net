# AWS service integration map

This document describes the local, AWS-shaped MVP. Nothing in this project provisions or deploys AWS resources automatically. `AWS_ENDPOINT_URL` selects LocalStack; an empty value selects the normal AWS endpoint, but local tests use moto or mocks and do not require credentials.

| Service | Why SURAKSHA NET uses it | Application code | Workflow | Expected resource | Required permissions | Local verification | Status |
|---|---|---|---|---|---|---|---|
| Cognito | Validate access tokens and map groups to approved local users | `apps/accounts/cognito.py`, `apps/accounts/authentication.py` | Request authentication and Cognito login/refresh | User pool, public app client, role groups | `cognito-idp:InitiateAuth`, `GlobalSignOut`, JWKS HTTPS read | RSA/JWKS unit tests with generated keys | SDK adapter + mocked locally |
| S3 | Store private JPEG/PNG evidence | `apps/incidents/storage.py` | Report evidence upload, confirm, authorized short-lived GET | Private evidence bucket | `s3:PutObject`, `GetObject`, `DeleteObject`; KMS grant | Moto S3/KMS metadata and presign tests | SDK adapter + moto locally |
| KMS | Encrypt evidence, queues, secrets, and audit data | S3/Terraform configuration | Encryption at rest | Customer-managed KMS key | `kms:Encrypt`, `Decrypt`, `GenerateDataKey` scoped by resource | Moto SSE-KMS request assertions | IaC configuration |
| SQS | Durable notification outbox transport | `apps/notifications/queue.py`, `services.py` | DB outbox → queue → worker; poison messages → DLQ | Main queue and DLQ | `sqs:SendMessage`, `ReceiveMessage`, `DeleteMessage`, `ChangeMessageVisibility` | Moto retry, duplicate, poison/DLQ tests | SDK adapter + moto locally |
| SNS | PII-free incident events and optional SMS provider | `apps/notifications/providers.py`, `alerts/routing.py`, `webhooks.py` | Incident event fan-out; SMS provider acceptance; signed callbacks | Event topic and SMS account configuration | `sns:Publish`, `sns:Subscribe` where needed | Moto publish and signature tests | SDK adapter + moto locally |
| Lambda | Validate evidence and call internal escalation/receipt endpoints | `infra/lambda/*/handler.py` | S3 event validation; scheduled escalation; delivery receipt forwarding | Three Python functions | `logs:*` plus only the triggering resource and callback secret | `infra/lambda/test_handlers.py` | Handler code + tests |
| EventBridge | Trigger the escalation safety tick | Terraform schedule/target | Every-minute Lambda → signed Django endpoint | Scheduler/rule and Lambda target | `events:PutTargets`, Lambda invoke permission | HMAC handler test and Django internal endpoint test | IaC design; no scheduler locally |
| CloudWatch | Central logs and operational metrics | `apps/awsx/metrics.py`, Lambda handlers | Failure, escalation, queue lag, and worker metrics | Log groups, alarms, dashboard | `logs:CreateLogStream`, `PutLogEvents`, `cloudwatch:PutMetricData` | Mocked metric emission test | Log/metric adapter locally |
| Secrets Manager | Keep runtime secrets out of images and source | `apps/awsx/secrets.py` | Resolve configured secret IDs with cached reads | Secret objects | `secretsmanager:GetSecretValue` | Mocked cached-loader test | SDK adapter locally |

## Configuration switches

```env
AUTH_PROVIDER=local                 # cognito in AWS
STORAGE_BACKEND=local               # s3 in AWS
QUEUE_BACKEND=db                    # sqs in AWS
SMS_PROVIDER=simulated              # sns or eum after approval
METRICS_BACKEND=log                 # cloudwatch in AWS
SECRETS_BACKEND=env                 # secretsmanager in AWS
NOTIFICATIONS_INLINE=true           # false with an AWS worker
AWS_ENDPOINT_URL=http://127.0.0.1:4566  # LocalStack only; blank for AWS
```

The local fallback is explicit in configuration and test output; simulated delivery is never reported as real SMS delivery.
