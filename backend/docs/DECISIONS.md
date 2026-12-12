# Decision log

| ID | Conflict / gap | Decision |
|---|---|---|
| D1 | PRD lists DynamoDB as the primary store; the project mandates PostgreSQL | PostgreSQL = system of record. DynamoDB is an optional append-only audit mirror (Part H). |
| D2 | PRD status `Closed` has no frontend equivalent | `closed` exists internally and for staff APIs; student contract serialises it as `resolved`. |
| D3 | PRD severities Critical/High/Medium/Low vs frontend labels Critical/Urgent/High/Restricted | Internal enum per PRD; display labels per E2 (`medium→Urgent`, confidential→`Restricted`). |
| D4 | Frontend copies the report description into the zone alert | Alerts use admin-approved templates only (PRD §6.2/§9.1 privacy). Reporter text stays on the incident. |
| D5 | Frontend `createdAtMs` seed values contradict seed date labels; seed `INC-2026-0419.status` contradicts its timeline | Derive `createdAtMs` from real datetimes; seed status from the latest timeline entry. |
| D6 | Frontend login accepts any email as a "student preview" | Only when `DEMO_MODE=true` (+ demo password). Production = pre-approved accounts (PRD §15). |
| D7 | Frontend sends photos as base64 `photoDataUrl` | Accept it (5 MiB decoded) and offer presigned upload. Return a short-lived presigned URL in the same `photoDataUrl` key so the unchanged UI still renders it. |
| D8 | Frontend lets faculty change status | Allowed within zone scope, non-confidential; `resolved` gated by `faculty_can_resolve` (default `true`). |
| D9 | Frontend has no admin/responder UI | REST APIs + Django Admin only; the frontend is not touched. |
| D10 | Acknowledgement timeout unspecified (PRD §15: "choose after consultation") | Configurable; demo seed 120 s; documented as requiring institutional sign-off. |
| D11 | SMS in India needs DLT registration and SNS SMS sandbox | SMS disabled by default (`SMS_ENABLED=false`); simulated provider default; real-send runbook documented. |
| D12 | Offline queue is browser-local | Server stays stateless about it; guarantees idempotent acceptance and a batch `sync` endpoint. |
| D13 | Escalation precision vs EventBridge's 1-minute minimum | In-process worker ticks every 5 s (primary); EventBridge→Lambda tick is a safety net. |
| D14 | Alert recipients are created asynchronously | Incident creation is synchronous and immediate (`status=alerting`); alert receipts appear when the worker processes jobs (immediately when `NOTIFICATIONS_INLINE=true`). |
| D15 | Private local storage has no S3 presigned POST mechanism | A short-lived authenticated local upload adapter accepts the same 5 MiB JPEG/PNG constraints; its upload route gets a 5 MiB + 64 KiB multipart allowance while other non-report routes stay at 64 KiB. The signed URL endpoint re-checks authorization before serving. |

## Source availability

The supplied `SURAKSHA_NET — BACKEND MASTER PROMPT (v1.0)` requests the PRD PDF, but `SURAKSHA_NET_PRD_v1.0.pdf` was not found in the workspace or attachment directory during Phase 0. Until the source is supplied, implementation decisions follow the detailed master prompt and frontend contract; PRD-specific statements are not independently verified against the PDF.
