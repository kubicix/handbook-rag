#!/usr/bin/env bash
# Smoke test: wait for the API, ingest the sample collection, ask one question.
# Usage: scripts/smoke.sh [base-url]   (default http://localhost:8000)
set -euo pipefail

BASE_URL="${1:-http://localhost:8000}"
READY_TIMEOUT_S=120
ASK_TIMEOUT_S=180

if command -v python >/dev/null 2>&1; then PY=python; else PY=python3; fi

fail() { echo "SMOKE FAILED: $*" >&2; exit 1; }

echo "Waiting for $BASE_URL/api/health/ready (up to ${READY_TIMEOUT_S}s)"
deadline=$((SECONDS + READY_TIMEOUT_S))
until curl -fsS -o /dev/null "$BASE_URL/api/health/ready" 2>/dev/null; do
  [ "$SECONDS" -lt "$deadline" ] || fail "the API was not ready after ${READY_TIMEOUT_S}s"
  sleep 2
done

echo "Ingesting the sample collection"
docker compose exec -T api handbook-rag ingest --lang tr --chunker clause \
  || fail "ingest returned a non-zero exit code"

echo "Asking the sample question"
body='{"collection_id":"ornek-sirket","question":"Maaş bordromu nereden indirebilirim?"}'
response="$(printf '%s' "$body" | curl -fsS --max-time "$ASK_TIMEOUT_S" \
  -H 'Content-Type: application/json; charset=utf-8' --data-binary @- \
  "$BASE_URL/api/ask")" || fail "POST /api/ask failed"

model="$(docker compose exec -T api sh -c \
  'if [ "$LLM_PROVIDER" = stub ]; then echo stub; else echo "$LLM_MODEL"; fi' | tr -d '\r')"

printf '%s' "$response" | "$PY" -c '
import json, sys
model = sys.argv[1]
data = json.load(sys.stdin)
kind = data.get("kind")
citations = data.get("citations") or []
first = citations[0].get("clause_id") if citations else None
if kind != "answer" or first != "bordro/erisim":
    print(f"SMOKE FAILED: expected kind=answer and first citation bordro/erisim, "
          f"got kind={kind} first citation={first}", file=sys.stderr)
    sys.exit(1)
print(f"SMOKE OK: kind=answer cited=bordro/erisim model={model}")
' "$model"
