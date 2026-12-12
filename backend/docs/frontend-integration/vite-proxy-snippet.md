# Vite proxy reference (do not apply automatically)

For a future approved integration, a local Vite config can proxy `/api` to the Django development server on port 8000. Keep the browser-facing frontend route/hash behavior unchanged. The backend is independently reachable at `http://127.0.0.1:8000/api/v1/` during development; a reverse proxy can route `/api/*` in a deployed environment.
