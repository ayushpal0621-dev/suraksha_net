# AWS data and event flows

## Emergency report with evidence

```mermaid
sequenceDiagram
  participant U as Client
  participant A as Django API
  participant P as PostgreSQL
  participant S as S3/KMS
  U->>A: POST /reports/ with idempotency key
  A->>P: Create incident, event, audit and outbox rows
  A->>S: Store validated evidence privately
  S-->>A: Object key / presigned URL
  A-->>U: Contract-shaped incident response
```

## Notification outbox

```mermaid
sequenceDiagram
  participant P as PostgreSQL outbox
  participant Q as SQS
  participant W as Worker
  participant N as SNS / EUM
  P->>Q: Opaque notification job ID
  Q->>W: Receive with visibility timeout
  W->>N: Publish approved, PII-safe payload
  N-->>W: Provider accepted
  W->>P: provider_accepted / failed / retry
  N-->>P: Signed receipt through webhook Lambda
  P->>P: delivered or unknown after timeout
```

## Evidence validation

S3 `ObjectCreated` invokes `evidence_validator`. The function reads only the new object, checks size and JPEG/PNG magic bytes, then writes a `validated=true|false` object tag. Django remains the source of truth and only serves evidence through an authorization check and short-lived URL.

## Escalation

EventBridge invokes `escalation_tick` once per minute. The Lambda signs `{}` with the shared HMAC and timestamp, calls `/internal/escalations/tick/`, and Django performs the transactional `select_for_update(skip_locked=True)` timer claim. The in-process worker remains the higher-precision local safety path.

## Monitoring

Django emits structured logs and `SurakshaNet` metrics. CloudWatch alarms watch failed/unknown notifications, queue lag, DLQ depth, escalations, unacknowledged critical incidents, and API errors. Local development writes metrics to the structured logger.
