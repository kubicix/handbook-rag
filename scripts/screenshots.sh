#!/usr/bin/env bash
# Capture the README screenshots with Playwright against the live stack (real model, not the stub).
# Starts nothing: bring the stack up and ingest first. Checks that the API answers ready and that a
# sample answer comes from a model other than "stub", then runs web/e2e/screenshots.spec.ts.
# Usage: scripts/screenshots.sh [base-url]   (default http://localhost:8080, the web container)
set -euo pipefail

BASE_URL="${1:-http://localhost:8080}"
ASK_TIMEOUT_S=240

if command -v python >/dev/null 2>&1; then PY=python; else PY=python3; fi

fail() { echo "SCREENSHOTS FAILED: $*" >&2; exit 1; }

echo "Checking $BASE_URL/api/health/ready"
curl -fsS -o /dev/null "$BASE_URL/api/health/ready" \
  || fail "the API was not ready at $BASE_URL (start the stack and ingest first)"

echo "Checking that the model is not the stub (one sample question, up to ${ASK_TIMEOUT_S}s)"
body='{"collection_id":"ornek-sirket","question":"Maaş bordromu nereden indirebilirim?"}'
response="$(printf '%s' "$body" | curl -fsS --max-time "$ASK_TIMEOUT_S" \
  -H 'Content-Type: application/json; charset=utf-8' --data-binary @- \
  "$BASE_URL/api/ask")" || fail "POST /api/ask failed"
model="$(printf '%s' "$response" | "$PY" -c '
import json, sys
print(json.loads(sys.stdin.buffer.read().decode("utf-8")).get("model", ""))
')"
[ -n "$model" ] || fail "the answer carried no model name"
[ "$model" != "stub" ] || fail "the stack runs the stub model; start it with LLM_PROVIDER=openai_compat"
echo "Model: $model"

echo "Running the screenshot spec"
cd "$(dirname "$0")/../web"
E2E_LIVE=1 E2E_BASE_URL="$BASE_URL" npx playwright test e2e/screenshots.spec.ts \
  || fail "the screenshot spec failed"
echo "SCREENSHOTS OK: see docs/img/"
