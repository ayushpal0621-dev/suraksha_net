# SURAKSHA NET

**The right alert. The right people. At the right time.**

A low-connectivity, role-based campus emergency communication network for Indian colleges. Students report incidents, the backend routes alerts by campus zone, responders acknowledge and respond, and admins get a full audit trail.

> [!IMPORTANT]
> SURAKSHA NET is a software aid. It does not replace police, fire, ambulance, medical services or official campus procedures. In a life-threatening emergency, call **112**.

## Workflow

```
Report → Incident → Zone-Based Routing → Targeted Alert → Acknowledge → Assign → Respond → Resolve → Audit Trail
```

Delivery, acknowledgement, assignment, resolution and closure are tracked as separate events.

## Roles

| Role | What they do |
|---|---|
| Student | Report emergencies, track reports, see zone-relevant alerts, work offline |
| Faculty Coordinator | Acknowledge alerts and add coordination notes in authorised zones |
| Security Responder | Acknowledge, accept assignment, update status, add internal notes |
| Administrator | Manage incidents, users, zones, routing, rosters, notifications, audit and analytics |

The app has 44 screens across these four roles.

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite, Tailwind CSS, React Router, Framer Motion, React Three Fiber, React Hook Form, Zod, Axios, Recharts |
| Backend | Django, Django REST Framework, PostgreSQL, JWT auth with role-based access control |
| Cloud | AWS services integrated into the backend <!-- TODO: list them, e.g. S3, SNS, SES, RDS --> |

## Run locally

**Prerequisites:** Node.js 18+, Python 3.10+, PostgreSQL, and AWS credentials configured for local use.

### 1. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # fill in values below
python manage.py migrate
python manage.py runserver         # http://127.0.0.1:8000
```

### 2. Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev                        # http://localhost:5173
```

### Environment variables

| File | Variable | Purpose |
|---|---|---|
| `frontend/.env` | `VITE_API_BASE_URL` | Backend API URL, e.g. `http://127.0.0.1:8000/api` |
| `backend/.env` | `DJANGO_SECRET_KEY` | Django secret key |
| `backend/.env` | `DATABASE_URL` | PostgreSQL connection string |
| `backend/.env` | `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_DEFAULT_REGION` | AWS access for the integrated services |
| `backend/.env` | `AWS_*` service settings | Bucket, topic or sender names <!-- TODO: add exact variable names --> |

> [!WARNING]
> Never commit `.env` files or AWS credentials. Use an IAM user or role with least-privilege permissions.

## Security notes

- The backend is authoritative for RBAC, routing, status transitions and audit records.
- Confidential reporter details never appear in general alert feeds.
- Evidence is never served through public URLs.
- Notification states stay separate from incident states, and provider acceptance is never shown as "delivered".

## Status

MVP in active development. Features not yet backed by the API appear as disabled, unavailable or **SIMULATED** in the UI.

## License

<!-- TODO: choose a license and add a LICENSE file -->
