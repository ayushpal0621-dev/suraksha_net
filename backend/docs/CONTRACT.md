# Frontend contract inventory

This contract is transcribed from the read-only React frontend in `src/types.ts`, `src/data/campusData.ts`, `src/App.tsx`, and the screen components. The PRD PDF named `SURAKSHA_NET_PRD_v1.0.pdf` was not present in the workspace or the supplied attachment directory, so this inventory uses the complete backend master prompt and frontend source as the available ground truth. No frontend files have been changed.

## Types and enums

| Frontend type | Fields / enum values | API representation |
|---|---|---|
| `UserRole` | `student`, `faculty`, `responder`, `admin` | `DemoUser.role` |
| `DemoUser` | `id`, `name`, `email`, `role`, `roleLabel`, `zone`, `icon` | `POST auth/login/`, `GET auth/me/`, dashboard summary |
| `EmergencyCategory` | `fire`, `medical`, `sos`, `security`, `confidential` | Report and category metadata |
| `ReportStatus` | `alerting`, `acknowledged`, `in_progress`, `resolved` | Student report payload; internal `closed` serializes as `resolved` |
| `ZoneId` | Seed values `block-a`, `block-b`, `library`, `hostel`, `canteen`, `playground`; API accepts active slugs | `ZoneInfo.id`, `IncidentReport.zoneId`, report creation |
| `ZoneInfo` | `id`, `shortName`, `fullName`, `adjacentIds`, `routingNote` | Bare array from `GET zones/` |
| `TimelineEntry` | `id`, `status` (`reported` or `ReportStatus`), `label`, `description`, `time` | Newest-first `IncidentReport.timeline` |
| `IncidentReport` | `id`, `title`, `category`, `severity`, `zoneId`, `zoneLabel`, optional `locationDetail`, `description`, `photoDataUrl`, `photoName`, `idempotencyKey`, plus `status`, `submittedAt`, `createdAtMs`, `timeline` | Bare array from `GET reports/`; detail at `GET reports/{ref}/` |
| `AlertCategory` | `fire`, `medical`, `announcement`, `resolved`, `security`, `sos` | `AlertItem.category` |
| `AlertItem` | `id`, category/badges, title/summary/body, time labels, unread, affected zones, instructions, optional zone/dashboard fields | Bare array from `GET alerts/`; detail and read endpoints |
| `EmergencyContact` | `id`, `name`, `department`, `phoneDisplay`, `phoneHref`, `verified` | Bare array from `GET contacts/` |
| `OfflineSyncStatus` | `saved_locally`, `sync_failed`, `syncing` | Client-only queue state; not persisted server-side |
| `OfflineQueuedReport` | idempotency key, report fields, local status, attempt time and note | Client-only; submits via `POST reports/` or `POST reports/sync/` |
| `AppRoute` | login, access-denied, not-found, offline, dashboard, report, report-confirmation, reports, report-detail, alerts, alert-detail, contacts, offline-queue | Hash routes listed below; backend does not implement UI routes |

All frontend-facing keys use camelCase. Display times use `Asia/Kolkata`. List responses are bare arrays, bounded by `limit`/`offset`, and include `X-Total-Count`; errors use `{error:{code,message,details}}` and every response has `X-Request-ID`.

## Frontend screens and hash routes

| Screen component | Hash route | Contract data / replacement endpoint |
|---|---|---|
| `LoginScreen` | `#/login` | `POST auth/login/`, then `GET auth/me/`; auth config from `GET auth/config/` |
| `AccessDeniedScreen` | `#/access-denied` and denied `/admin*`, `/responder*` routes | Backend role checks return 403; staff workflows use REST APIs and Django Admin |
| `NotFoundScreen` | Unmatched hash | No endpoint; frontend navigation state only |
| `OfflineScreen` | `#/offline` | Connectivity remains client state; queued sends use `POST reports/sync/` |
| `DashboardScreen` | `#/dashboard` | `GET dashboard/summary/` |
| `ReportEmergencyScreen` | `#/report` | `GET zones/`, `POST reports/` |
| `ReportConfirmationScreen` | `#/report/confirmation/:id` | `GET reports/{ref}/` |
| `MyReportsScreen` | `#/reports` | `GET reports/` |
| `MyReportDetailScreen` | `#/reports/:id` | `GET reports/{ref}/`; authorized staff status action via `POST reports/{ref}/status/` |
| `AlertsScreen` | `#/alerts` | `GET alerts/`, `POST alerts/{id}/read/`, `POST alerts/read-all/`, `GET alerts/unread-count/` |
| `AlertDetailScreen` | `#/alerts/:id` | `GET alerts/{id}/`, read endpoint |
| `EmergencyContactsScreen` | `#/contacts` | `GET contacts/` |
| `OfflinePendingScreen` | `#/offline-queue` | Client-only display; `POST reports/sync/` or individual `POST reports/` retries |

The app also parses `/` as dashboard/login depending on local user state. `/admin*` and `/responder*` are currently access-denied frontend routes; staff capability is supplied by protected APIs and Django Admin.

## Local storage keys

| Key in `src/App.tsx` | Current local value | Server replacement |
|---|---|---|
| `suraksha_net_user_v1` | Current `DemoUser` | Access/refresh tokens plus `GET auth/me/` |
| `suraksha_net_reports_v1` | `IncidentReport[]` | `GET reports/` and report create/detail/status APIs |
| `suraksha_net_alerts_v1` | `AlertItem[]` | `GET alerts/` and receipt read APIs |
| `suraksha_net_offline_queue_v1` | `OfflineQueuedReport[]` | Remains browser-local; replay is idempotent via report sync API |
| `suraksha_net_report_seq_v1` | Next client incident sequence (default 420) | Server `IncidentCounter`; client must use returned `ref` |

## Local handler mapping

| Frontend handler | Current behavior | API that replaces it |
|---|---|---|
| `handleLogin` | Accepts selected demo user and navigates to dashboard; current credential lookup is in `LoginScreen` | `POST auth/login/` returns token pair and `DemoUser`; `POST auth/logout/` replaces local sign-out |
| `handleSubmitReport` | Builds title; queues locally while offline, otherwise allocates local ref, stores report and synthetic alert | `POST reports/` with category, zone, optional details/photo; server returns authoritative report/ref. Offline submits remain local until retry |
| `handleRetryOne` | Retries one local item, suppresses duplicate locally | `POST reports/` with its `Idempotency-Key`; remove from queue after success/replay |
| `handleRetryAll` | Replays local queue and empties it | `POST reports/sync/` for eligible payloads; client reconciles per-item `created`, `duplicate`, or `rejected` outcomes |
| `handleOpenAlert` | Marks local alert unread=false, navigates to detail | `POST alerts/{id}/read/`, then `GET alerts/{id}/` |
| `handleUpdateReportStatus` | Prepends a local timeline event and changes status | `POST reports/{ref}/status/` with requested status; server validates role, scope, and state machine |
| `handleResetDemo` | Restores in-memory seeded reports, alerts, queue, counter and online state | `POST admin/demo/reset/` only in `DEMO_MODE`; this does not change browser connectivity or queue |

Other directly wired frontend actions: contact display → `GET contacts/`; alert open/feed → `GET alerts/`; report confirmation/detail → `GET reports/{ref}/`; dashboard → `GET dashboard/summary/`. Offline connectivity and queued photo preview remain local concerns.

## Display and privacy constraints

- Incident IDs are server-assigned refs. The browser's current local sequence starts at 420, and the server seed counter begins at 419 for 2026.
- API report status equals the newest public timeline status; `closed` is shown as `resolved` to this UI.
- Zone routing notes and adjacent IDs are ordered by display order. `submittedAt`, alert labels, and timeline times are IST strings.
- Alerts use approved templates; reporter identity, free text, and evidence never appear in alert fields.
- `photoDataUrl` and `photoUrl` are authorized, short-lived image URLs on reports; they are omitted for unauthorized viewers.
- Offline queue data is intentionally not an API resource or server-side persisted queue.
