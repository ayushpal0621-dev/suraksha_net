# Frontend handler to backend endpoint mapping

| Existing frontend action | API replacement |
|---|---|
| `handleLogin` | `POST /api/v1/auth/login/`; persist short-lived access token; call `GET /auth/me/` after refresh. |
| `handleSubmitReport` | `POST /api/v1/reports/` with camelCase fields, optional image data URL, and `Idempotency-Key`; use server response as authoritative. |
| `handleRetryOne` | `POST /api/v1/reports/` with the original key; HTTP 200 plus `Idempotent-Replay: true` means original report returned. |
| `handleRetryAll` | `POST /api/v1/reports/sync/` with at most ten metadata-only queue entries; process each result independently. Image entries go through `/reports/` individually. |
| Report list/detail localStorage reads | `GET /api/v1/reports/` and `GET /api/v1/reports/{ref}/`; use the exact report ref, not a local array index. |
| `handleUpdateReportStatus` | `POST /api/v1/reports/{ref}/status/`; use `acknowledge/` for explicit acknowledgement. |
| Alert localStorage read/open | `GET /api/v1/alerts/`, `GET /api/v1/alerts/{id}/`, then `POST /api/v1/alerts/{id}/read/`. |
| Dashboard local aggregation | `GET /api/v1/dashboard/summary/`; server computes current counts and user-specific receipts. |
| Contact seed list | `GET /api/v1/contacts/`; only verified active contacts are public. |
| Zone seed list | `GET /api/v1/zones/`; active zones and adjacency are server-owned. |
| `handleResetDemo` | No reset API is exposed yet; the demo seed command currently idempotently seeds approved demo accounts and responder roster only. |
