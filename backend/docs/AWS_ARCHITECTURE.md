# AWS architecture and service status

Prototype region default: `ap-south-1` (Mumbai). Use `ap-south-2` only after confirming every selected service and India SMS route there. PostgreSQL remains the source of truth; the local operating mode uses PostgreSQL, private filesystem storage, DB outbox and simulated SMS.

## Service classification

| Service | (a) Implemented and tested locally | (b) Designed, not deployed | (c) Deployed and tested |
|---|---|---|---|
| Cognito | JWT verifier, JWKS rotation path and mocked InitiateAuth adapter tests | User pool, app client and groups in Terraform design | None |
| S3 | Moto evidence upload, KMS metadata and presigned URL tests | Private versioned evidence bucket and lifecycle | None |
| KMS | — | Customer managed encryption key configuration | None |
| SQS | Moto outbox queue and DLQ poison/duplicate tests | Main queue and DLQ | None |
| SNS | Moto notification/event publishing and signed callback tests | Incident event topic, SMS configuration and subscriptions | None |
| AWS End User Messaging SMS | Mocked adapter with DLT EntityId/TemplateId fields | India local route configuration | None |
| DynamoDB | — | Optional append-only audit mirror table | None |
| CloudWatch | Log metrics adapter and unit tests | Log groups, dashboards and alarms | None |
| Secrets Manager | Cached loader adapter | Secret references and IAM policy | None |
| API Gateway | Proxy/header settings and direct Django endpoint | HTTP API front door | None |
| CloudFront | — | Static site and `/api/*` routing | None |
| Lambda | Handler unit tests for validation, signed tick and receipt parsing | Deployment packages, triggers and least-privilege roles | None |
| RDS/ECS/VPC/Budgets | Local PostgreSQL runtime | AWS production topology | None |

**(c) deployed and tested:** None yet — fill after a real deployment. Verify account and region, provisioned resource IDs, CloudWatch alarms, a sandbox SMS destination, successful private evidence round trip, failover/recovery, and cost budget notifications before changing this status.

## Data flow

```mermaid
flowchart LR
  Browser[Unmodified React client] --> CF[CloudFront]
  CF -->|static frontend| Site[S3 private origin]
  CF -->|/api/*| APIGW[HTTP API Gateway]
  APIGW --> API[Django API on ECS]
  API --> PG[(PostgreSQL / RDS)]
  API --> S3[S3 evidence / KMS]
  API --> Outbox[PostgreSQL outbox]
  Outbox --> SQS[SQS + DLQ]
  SQS --> Worker[Notification worker]
  Worker --> SNS[SNS or End User Messaging]
  API --> Events[SNS PII-free event topic]
  API --> Audit[DynamoDB optional audit mirror]
  Scheduler[EventBridge] --> Tick[Escalation Lambda]
  Tick -->|timestamped HMAC| API
  Logs[CloudWatch delivery logs] --> Receipt[Receipt Lambda]
  Receipt -->|timestamped HMAC| API
```

## IAM and network boundaries

API and worker task roles are separate. API access is limited to configured S3 evidence prefixes, queue send, configured SNS topics, secret reads and metrics. The worker gets queue receive/delete, SNS SMS publish and metrics. Lambda roles are scoped to the triggering S3 object tags, their log group or the EventBridge invocation and the receipt callback secret. PostgreSQL, ECS tasks and cache/data services belong in private subnets; only the ALB/API Gateway ingress is public. Evidence buckets block all public access and require TLS and SSE-KMS. Audit mirror writes are asynchronous/best-effort and never replace PostgreSQL.

## Cost, region, SMS

Use AWS Budgets alerts before enabling public traffic. RDS, NAT gateways, ALB, CloudWatch retention, SMS and data transfer are the main recurring cost drivers; choose small development sizes and destroy dev after use. Check service availability and data residency with the institution before selecting a region. For India local-route SMS, TRAI DLT entity and template IDs, sender ID registration, telemarketer chain and exact message-template matching are required. SNS delivery acceptance is not proof of delivery; receipts must update the job. SNS SMS sandbox may restrict recipients until verified and production access is approved. SMS stays disabled by default.

The SNS SMS message attributes were checked against the AWS SNS publishing guide: `AWS.MM.SMS.EntityId` and `AWS.MM.SMS.TemplateId` are required for India; End User Messaging `SendTextMessage` uses `EntityId` and `TemplateId`. Values are environment configuration, not repository secrets. [SNS publishing guide](https://docs.aws.amazon.com/sns/latest/dg/sms_sending-overview.html), [India DLT parameters](https://docs.aws.amazon.com/sms-voice/latest/userguide/registrations-sms-senderid-india-specify-ids.html).
