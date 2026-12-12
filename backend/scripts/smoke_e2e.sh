#!/usr/bin/env bash
set -euo pipefail

base_url="${SURAKSHA_API_URL:-http://127.0.0.1:8000}"
curl --fail --silent --show-error "${base_url}/healthz"
curl --fail --silent --show-error "${base_url}/readyz"
"${VENV:-/private/tmp/suraksha-net-venv}/bin/python" manage.py spectacular --file /tmp/suraksha-openapi.yaml --validate
echo "API smoke checks passed."
