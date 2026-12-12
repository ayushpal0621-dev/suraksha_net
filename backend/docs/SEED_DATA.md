# Simulated campus fixture data

`fixtures/zones.json`, `fixtures/contacts.json`, and `fixtures/category_policies.json` are seeded by `manage.py seed_campus`. The zone names, ordering, adjacency, contact names/departments/display numbers, and policy defaults mirror the frontend contract. All phone values are test data. The fixtures are simulated — no real emergency is triggered.

`manage.py seed_demo` is available only when `DEMO_MODE=true`; it idempotently creates the six approved demo accounts, primary/backup responder roster, and three simulated frontend-reference incidents with seeded public timelines and acknowledgements. Demo account phone values are simulated test values and SMS opt-in is false. The current command does not yet create the three frontend sample alerts/receipts or provide an exact full demo reset; those are known Phase 11 gaps. The E2E test generates its own simulated incident over the API.
