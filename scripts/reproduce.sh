#!/usr/bin/env bash
# Clean-clone reproduction: start the Compose stack, ingest the Turkish corpus, run the dev retrieval
# and answer evaluations, render both reports and print the two summary tables.
# Run from the repository root.
# Usage: scripts/reproduce.sh [live|stub]   (default: live)
#   live  needs Docker, uv and Ollama on the host with EMBED_MODEL and LLM_MODEL pulled (defaults
#         bge-m3:567m and gemma4:12b). Writes eval/runs/reproduce-*.json and .md (git-ignored).
#   stub  needs Docker. Starts the stack with scripted answers and runs scripts/smoke.sh.
#         The evaluation CLI refuses stub mode (stub embeddings are trigram hashes, not meaning),
#         so no table is produced. If uv is on the host, the script checks that the refusal
#         happens; without uv it skips that check.
# Optional: HANDBOOK_HARDWARE="<machine description>" is recorded in the results files.
# The test split and --final are never used.
set -euo pipefail

MODE="${1:-live}"
case "$MODE" in live | stub) ;; *) echo "Usage: scripts/reproduce.sh [live|stub]" >&2; exit 2 ;; esac
[ -d eval ] && [ -d data/collections ] && [ -f compose.yaml ] \
  || { echo "REPRODUCE FAILED: run from the repository root." >&2; exit 1; }

BASE_URL=http://localhost:8000
OLLAMA_URL=http://localhost:11434
EMBED_MODEL="${EMBED_MODEL:-bge-m3:567m}"
LLM_MODEL="${LLM_MODEL:-gemma4:12b}"
RUNS=eval/runs
RETRIEVAL_JSON=$RUNS/reproduce-retrieval-dev.json
ANSWERS_JSON=$RUNS/reproduce-answers-dev.json
LIVE_TIMEOUT_S=180
WARMUP_TIMEOUT_S=300

if command -v python >/dev/null 2>&1; then PY=python; else PY=python3; fi

fail() { echo "REPRODUCE FAILED: $*" >&2; exit 1; }
run() { echo "+ $*"; "$@"; }

# Ollama runs on the host; the api container reaches it through host.docker.internal.
COMPOSE_LLM_BASE_URL=http://host.docker.internal:11434/v1
# Settings of the published configuration, set explicitly so an edited .env cannot change them.
if [ "$MODE" = live ]; then
  export LLM_PROVIDER=openai_compat K_CONTEXT=5 CANDIDATE_DEPTH=20 RETRIEVAL_METHOD=hybrid RETRIEVAL_METHOD_EN=dense
else
  export LLM_PROVIDER=stub K_CONTEXT=400 CANDIDATE_DEPTH=400 RETRIEVAL_METHOD=bm25
fi
export CHUNKER=fixed VERSION_TRIGGER_RANK=2 LLM_REASONING_EFFORT=none EMBED_MODEL LLM_MODEL
export PYTHONUTF8=1

# Posts one JSON body to the model endpoint on the host (warm-up, trap 16: the first request after
# a model load can exceed the normal timeout).
warm() { # warm NAME PATH BODY
  echo "+ warm-up $1: POST $OLLAMA_URL$2"
  printf '%s' "$3" | curl -fsS -o /dev/null --max-time "$WARMUP_TIMEOUT_S" \
    -H 'Content-Type: application/json' --data-binary @- "$OLLAMA_URL$2" \
    || fail "warm-up request for $1 failed"
}

if [ "$MODE" = live ]; then
  echo "== Checking the models at $OLLAMA_URL"
  tags="$(curl -fsS --max-time 10 "$OLLAMA_URL/api/tags")" \
    || fail "no model endpoint at $OLLAMA_URL (is Ollama running on the host?)"
  for model in "$EMBED_MODEL" "$LLM_MODEL"; do
    printf '%s' "$tags" | "$PY" -c '
import json, sys
names = {m.get("name") for m in json.loads(sys.stdin.buffer.read().decode("utf-8")).get("models", [])}
sys.exit(0 if sys.argv[1] in names else 1)
' "$model" || fail "model $model is not present at $OLLAMA_URL; run: ollama pull $model"
    echo "found $model"
  done
fi

echo "== Starting the stack ($MODE mode)"
# Recreate every service so the api container takes the settings above and nginx in web
# re-resolves api (trap: a stale web container answers 502).
LLM_BASE_URL="$COMPOSE_LLM_BASE_URL" run docker compose --profile app up -d --build --force-recreate

echo "== Waiting for $BASE_URL/api/health/live (up to ${LIVE_TIMEOUT_S}s)"
deadline=$((SECONDS + LIVE_TIMEOUT_S))
until curl -fsS -o /dev/null "$BASE_URL/api/health/live" 2>/dev/null; do
  [ "$SECONDS" -lt "$deadline" ] || fail "the API was not live after ${LIVE_TIMEOUT_S}s"
  sleep 2
done

if [ "$MODE" = stub ]; then
  echo "== Smoke check against the stub stack (waits, ingests, checks ready, asks one question)"
  run bash scripts/smoke.sh "$BASE_URL"
  echo "== Checking that the evaluation CLI refuses stub mode"
  if command -v uv >/dev/null 2>&1; then
    set +e
    echo "+ uv run --project api handbook-rag eval retrieval --split dev --out $RETRIEVAL_JSON"
    refusal="$(uv run --project api handbook-rag eval retrieval --split dev --out "$RETRIEVAL_JSON" 2>&1)"
    code=$?
    set -e
    echo "$refusal"
    [ "$code" -eq 2 ] || fail "expected exit code 2 from eval retrieval in stub mode, got $code"
    case "$refusal" in
      *"stub mode cannot measure"*) ;;
      *) fail "eval retrieval exited with code 2 but did not print the stub-mode refusal" ;;
    esac
  else
    echo "skipped: uv not found"
  fi
  echo "REPRODUCE OK (stub: stack, ingest and smoke passed; no evaluation tables in stub mode)"
  exit 0
fi

# Warm each model right before its first use: Ollama unloads an idle model after 5 minutes.
warm embedding /v1/embeddings "{\"model\":\"$EMBED_MODEL\",\"input\":\"warm-up\"}"
echo "== Ingesting the Turkish corpus (fixed chunker)"
run docker compose exec -T api handbook-rag ingest --lang tr --chunker fixed
echo "+ GET $BASE_URL/api/health/ready"
curl -fsS -o /dev/null "$BASE_URL/api/health/ready" || fail "the API was not ready after ingest"

# The evaluation runs on the host, as the M2 and M3 runs did: Elasticsearch on localhost:9200
# (published by Compose) and Ollama on localhost:11434.
export ES_URL=http://localhost:9200 LLM_BASE_URL="$OLLAMA_URL/v1" EMBED_BASE_URL="$OLLAMA_URL/v1"
cli() { echo "+ uv run --project api handbook-rag $*"; uv run --project api handbook-rag "$@"; }

mkdir -p "$RUNS"
echo "== Retrieval evaluation, dev split"
cli eval retrieval --split dev --lang tr --chunker fixed --depth 10 --out "$RETRIEVAL_JSON"
warm generation /v1/chat/completions \
  "{\"model\":\"$LLM_MODEL\",\"messages\":[{\"role\":\"user\",\"content\":\"ok\"}],\"max_tokens\":8,\"reasoning_effort\":\"none\"}"
echo "== Answer evaluation, dev split, one repeat"
cli eval answers --split dev --repeats 1 --out "$ANSWERS_JSON"

echo "== Rendering the reports"
for json in "$RETRIEVAL_JSON" "$ANSWERS_JSON"; do
  md="${json%.json}.md"
  echo "+ uv run --project api handbook-rag eval report --in $json > $md"
  uv run --project api handbook-rag eval report --in "$json" > "$md"
done

# Prints the "All questions" section of a rendered report.
summary() { awk '/^## All questions/ {on=1; print; next} /^## / {on=0} on' "$1"; }
echo
echo "== Summary: retrieval, dev ($RUNS/reproduce-retrieval-dev.md)"
summary "${RETRIEVAL_JSON%.json}.md"
echo "== Summary: answers, dev, repeat 1 ($RUNS/reproduce-answers-dev.md)"
summary "${ANSWERS_JSON%.json}.md"
echo "REPRODUCE OK"
