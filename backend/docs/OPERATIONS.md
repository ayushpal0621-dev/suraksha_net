# Operations runbooks

## Notification DLQ

1. Pause the worker if repeated poison messages are arriving.
2. Inspect job IDs in the DLQ; messages contain opaque IDs, not phone numbers or report text.
3. Inspect matching PostgreSQL job state and sanitized attempts through `/api/v1/admin/notifications/?failed=true`.
4. Fix the provider/configuration issue, then use the admin retry endpoint for individually reviewed jobs. Redrive only after verifying idempotency and queue policy.
5. Record the incident and verify the failure/lag alarms after workers resume.

## Failed or unknown notifications

An SNS publish acceptance is not delivery. Keep SMS jobs in `provider_accepted` until a signed receipt arrives; after the configured receipt timeout they become `unknown`. Review provider error code and sanitized attempts, check SMS enablement, opt-in and DLT configuration, and retry only after correcting the cause. Never describe failed/unknown messages as sent.

## Escalation misfire

Check timer due/fired/cancelled state, incident acknowledgement records and `escalated` event. Ensure the primary/backup responder roster is active and category-matched. Use the admin audit trail to identify configuration changes. Do not manually erase timer/audit history; adjust the policy and test with simulated data.

## Key rotation

Rotate Django signing and internal HMAC secrets through the deployment secret manager. Deploy a coordinated overlap only if the verification design supports it; otherwise invalidate active tokens and rotate both callback producers and API consumers in a planned window. Rotate KMS keys using AWS-managed key rotation and verify S3/DynamoDB/SQS key access before revoking old grants.

## Retention purge

Set an institution-approved positive `retention_days` through `/api/v1/admin/settings/`; `null` disables automatic deletion. Review the retention scope and backups first, then run `python manage.py purge_expired_data`. Confirm S3 lifecycle policy matches the approved duration. Audit records are append-only and are not deleted by this command.
