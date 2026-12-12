# Frontend integration kit

The current React app remains unchanged. When integration is approved, run the Django service and point the Vite development proxy at `http://127.0.0.1:8000`; do not enable cross-origin credentials because the API uses bearer tokens. The backend CORS defaults already allow `http://localhost:3000` and `http://127.0.0.1:3000`.

Use `suraksha-api-client.ts.txt` as a copy-ready client reference and `HANDLER_MAPPING.md` to replace each localStorage handler one at a time. `vite-proxy-snippet.md` is reference text only. Offline report queue persistence remains in the browser; send each image-bearing report individually and use `/reports/sync/` for metadata-only retries. Send the stable idempotency key both in body and `Idempotency-Key` header.

Demo accounts use `Demo@1234` only when `DEMO_MODE=true`; all demo data and messages are simulated — no real emergency is triggered.
