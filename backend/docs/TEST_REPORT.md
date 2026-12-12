# Test report

## Latest full suite

Command: `make test`

Result: **64 passed**, 0 failed, **85% overall line coverage** (local PostgreSQL 16, Django test settings). The suite includes PostgreSQL concurrency and audit trigger checks, moto AWS adapter checks, four-worker escalation tests, Secrets Manager-backed Lambda configuration, seeded demo data, and the E2E simulated API workflow. Django emits a non-fatal warning that the configured `staticfiles/` directory does not exist in the test checkout.

## PRD requirement mapping

| Requirement | Evidence |
|---|---|
| Frontend report, zone, contact, alert contract | `apps/incidents/test_incidents.py`, `apps/campus/test_campus.py`, `apps/alerts/test_alerts.py` |
| Duplicate idempotency and concurrent requests | `apps/incidents/test_incidents.py` (10-thread race) |
| Role scoping, confidential visibility, evidence privacy | `apps/incidents/test_incidents.py`, `apps/incidents/test_evidence.py`, `apps/incidents/test_workflow.py` |
| Notification honest states, SQS DLQ, SNS/EUM signatures | `apps/notifications/test_notifications.py` |
| Escalation acknowledgement and concurrent tick | `apps/incidents/test_workflow.py` |
| Audit append-only and analytics access | `apps/analytics/test_analytics.py` |
| AWS metric/secrets adapters and Lambda functions | `apps/awsx/test_adapters.py`, `infra/lambda/test_handlers.py` |
| Demo seed and HTTP API walkthrough | `apps/accounts/test_demo_seed.py`, `tests/e2e/test_demo_walkthrough.py` |
| Retention disabled/invalid settings | `apps/incidents/test_retention.py` |
| Hindi/English copy selection | `apps/core/test_i18n.py` |

## Gate observations

- `make openapi`: clean, zero warnings/errors.
- `ruff check` and `ruff format --check`: pass.
- `makemigrations --check --dry-run`: no model changes detected; migration-history database query was blocked by the sandbox network permission.
- `manage.py check --deploy --settings=config.settings.prod`: with explicit example-only key/host values, one warning remains for HTTPS redirection handled at trusted proxy.
- `bandit -r apps`: medium B303 for SNS SignatureVersion 1 SHA-1, protocol-required and documented in `SECURITY.md`; low B101 findings are test asserts.
- `pip-audit -r requirements/base.txt --no-deps --disable-pip`: no known vulnerabilities after upgrading Pillow to 13.0.0.
- Terraform and LocalStack checks were not run: Terraform and Docker are unavailable.
- Frontend guard: `FRONTEND-GUARD: PASS (43 baseline files unchanged; no additions outside backend)`.

The required 95% per-module thresholds are not met: alerts/routing and notifications are below 95%, and total suite coverage is 85%. Gaps remain in Part G admin endpoints, AWS/Terraform wiring, the full SMS-failure E2E sequence, and live load testing.
