# SURAKSHA NET backend

SURAKSHA NET is a prototype that does not replace official emergency services. Demo records are simulated — no real emergency is triggered.

The backend uses Django REST Framework and PostgreSQL 16. From this directory, install Python 3.12 dependencies with `make install`, start local services with `make up`, apply schema with `make migrate`, and run the suite with `make test`. Docker Compose is provided for PostgreSQL and LocalStack. If Docker is unavailable, the local platform script starts the installed PostgreSQL 16 in `backend/var/postgres`; AWS integrations then use local adapters.

Copy `.env.example` to `.env` for local overrides. Do not put real secrets in this repository.

AWS architecture references are in `docs/AWS_SERVICE_INTEGRATION.md`, `docs/AWS_DATA_FLOW.md`, `docs/AWS_SECURITY.md`, and `docs/AWS_FAILURE_HANDLING.md`. The Compose stack provides PostgreSQL, Redis, and LocalStack for local-only demonstrations; no AWS account, credentials, Terraform apply, or resource provisioning is required.
