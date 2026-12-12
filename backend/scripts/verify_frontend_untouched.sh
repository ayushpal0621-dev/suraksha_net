#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
WORKSPACE_ROOT="$(cd "${BACKEND_DIR}/.." && pwd)"
BASELINE="${BACKEND_DIR}/docs/frontend.sha256"

python3 - "${WORKSPACE_ROOT}" "${BACKEND_DIR}" "${BASELINE}" <<'PY'
import hashlib
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
backend = pathlib.Path(sys.argv[2])
baseline_file = pathlib.Path(sys.argv[3])

def files():
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(root)
        if relative.parts[0] in {"backend", "node_modules", ".git"}:
            continue
        yield relative.as_posix(), hashlib.sha256(path.read_bytes()).hexdigest()

expected = {}
for line in baseline_file.read_text(encoding="utf-8").splitlines():
    digest, relative = line.split("  ", 1)
    expected[relative] = digest
actual = dict(files())
changed = sorted(path for path in expected.keys() & actual.keys() if expected[path] != actual[path])
added = sorted(actual.keys() - expected.keys())
removed = sorted(expected.keys() - actual.keys())
for label, entries in (("changed", changed), ("added outside backend", added), ("removed", removed)):
    for entry in entries:
        print(f"{label}: {entry}")

for path in backend.rglob("*"):
    if any(part in {".venv", "var", "__pycache__"} for part in path.parts):
        continue
    if path.is_file() and path.suffix.lower() in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}:
        print(f"forbidden backend file: {path.relative_to(backend).as_posix()}")
        raise SystemExit(1)

if changed or added or removed:
    raise SystemExit(1)
print(f"FRONTEND-GUARD: PASS ({len(expected)} baseline files unchanged; no additions outside backend)")
PY
