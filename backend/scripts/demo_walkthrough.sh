#!/usr/bin/env bash
set -euo pipefail

if [ "${DEMO_MODE:-true}" != "true" ]; then
  echo "Refusing simulated walkthrough while DEMO_MODE is false." >&2
  exit 2
fi
cd "$(dirname "$0")/.."
make migrate
make seed
"${VENV:-/private/tmp/suraksha-net-venv}/bin/pytest" -q tests/e2e/test_demo_walkthrough.py
echo "SIMULATED walkthrough complete — no real emergency is triggered."
