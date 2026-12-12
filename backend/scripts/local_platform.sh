#!/usr/bin/env bash
set -euo pipefail

BACKEND_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATA_DIR="${BACKEND_DIR}/var/postgres"
PG_PORT=55432
PG_BIN="$(pg_config --bindir)"
mkdir -p "${BACKEND_DIR}/var"

case "${1:-}" in
  up)
    if [[ ! -s "${DATA_DIR}/PG_VERSION" ]]; then
      "${PG_BIN}/initdb" -D "${DATA_DIR}" --username=suraksha_net --pwfile=<(printf '%s' 'suraksha_net_local_only') --auth-local=trust --auth-host=scram-sha-256
    fi
    if ! "${PG_BIN}/pg_ctl" -D "${DATA_DIR}" status >/dev/null 2>&1; then
      "${PG_BIN}/pg_ctl" -D "${DATA_DIR}" -l "${BACKEND_DIR}/var/postgres.log" -o "-p ${PG_PORT} -h 127.0.0.1" start
    fi
    PGPASSWORD=suraksha_net_local_only "${PG_BIN}/createdb" -h 127.0.0.1 -p "${PG_PORT}" -U suraksha_net suraksha_net_dev 2>/dev/null || true
    if [[ -x "${BACKEND_DIR}/.venv/bin/python" ]]; then
      PYTHON="${BACKEND_DIR}/.venv/bin/python"
    else
      PYTHON="/private/tmp/suraksha-net-venv/bin/python"
    fi
    cd "${BACKEND_DIR}"
    "${PYTHON}" scripts/start_api.py
    if command -v docker >/dev/null 2>&1; then
      docker compose -f "${BACKEND_DIR}/docker-compose.yml" up -d localstack
    else
      echo "LocalStack not started: Docker is not installed; local AWS adapters use their configured fallbacks."
    fi
    ;;
  down)
    if [[ -f "${BACKEND_DIR}/var/api.pid" ]]; then
      kill "$(cat "${BACKEND_DIR}/var/api.pid")" 2>/dev/null || true
      rm -f "${BACKEND_DIR}/var/api.pid"
    fi
    "${PG_BIN}/pg_ctl" -D "${DATA_DIR}" stop -m fast >/dev/null 2>&1 || true
    if command -v docker >/dev/null 2>&1; then
      docker compose -f "${BACKEND_DIR}/docker-compose.yml" down
    fi
    ;;
  *)
    echo "Usage: $0 {up|down}" >&2
    exit 2
    ;;
esac
