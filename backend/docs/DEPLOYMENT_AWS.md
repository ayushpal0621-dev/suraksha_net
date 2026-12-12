# AWS deployment runbook (design only)

This repository has not been deployed to AWS. Terraform files are a starting design and must be reviewed and validated in an AWS-connected environment before use. No resource IDs or credentials are committed.

1. Choose `ap-south-1` after confirming service availability and the institution's residency policy.
2. Create a dedicated AWS account or isolated workload account, set a budget alert, and use SSO/role credentials. Do not use long-lived access keys.
3. Register the institution, sender ID, SMS templates and telemarketer chain with TRAI DLT. Request production SMS access and verify destination numbers if the account is in the SNS sandbox.
4. Prepare approved incident wording, retention duration and escalation timeout with campus safety owners. Review IAM and threat model.
5. Run `terraform fmt -check` and `terraform validate`, review the plan, then apply the environment configuration through the institution's deployment process.
6. Set runtime secrets in Secrets Manager, including Django secret key and internal HMAC secret; scope each task role to only its required secrets.
7. Build the backend image and unchanged frontend artifact in CI; publish signed images, deploy migrations as a one-shot task, then deploy API and worker tasks.
8. Verify `/healthz`, `/readyz`, API Gateway throttling/CORS, database connectivity, evidence upload/read permissions, SQS DLQ alarms, receipt callbacks, and CloudWatch alarms.
9. Verify SMS only with approved test destinations and approved DLT template content. Confirm an accepted SMS remains `provider_accepted` until a delivery receipt arrives.
10. Record actual resource identifiers, test evidence, approved timeout/retention values, and rollback steps before enabling production traffic.

Terraform was not available in the build environment; `terraform fmt -check` and `terraform validate` were not run. LocalStack was unavailable because Docker was not installed. AWS deployment and live service verification were not performed.
