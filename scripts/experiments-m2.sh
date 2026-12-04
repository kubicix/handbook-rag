#!/usr/bin/env bash
# M2 retrieval experiments on the dev split: chunker, embedding model, depth, candidate depth.
# Run from the repository root with Elasticsearch on localhost:9200 and Ollama on the host.
# Usage: HANDBOOK_HARDWARE="RTX 4070 12 GB" scripts/experiments-m2.sh
# Writes docs/results/data/m2-dev-<name>.json and .md for each run, then prints the comparisons.
# Stops on the first failing command.
set -euo pipefail

if [ -z "${HANDBOOK_HARDWARE:-}" ]; then
  echo "Set HANDBOOK_HARDWARE to the machine description (for example 'RTX 4070 12 GB')." >&2
  exit 1
fi
[ -d eval ] && [ -d data/collections ] || { echo "Run from the repository root." >&2; exit 1; }

export HANDBOOK_HARDWARE
export LLM_PROVIDER=openai_compat
export PYTHONUTF8=1
OUT=docs/results/data
mkdir -p "$OUT"

BGE=bge-m3:567m
GEMMA=embeddinggemma:300m

cli() { uv run --project api handbook-rag "$@"; }

# run NAME EMBED_MODEL CHUNKER DEPTH CANDIDATE_DEPTH INGEST(yes|no)
run() {
  local name=$1 embed=$2 chunker=$3 depth=$4 cdepth=$5 ingest=$6
  echo "== $name: embed=$embed chunker=$chunker depth=$depth candidate_depth=$cdepth"
  export EMBED_MODEL=$embed CANDIDATE_DEPTH=$cdepth
  if [ "$ingest" = yes ]; then
    cli ingest --lang tr --chunker "$chunker"
  fi
  cli eval retrieval --split dev --lang tr --chunker "$chunker" --depth "$depth" \
    --out "$OUT/m2-dev-$name.json"
  cli eval report --in "$OUT/m2-dev-$name.json" > "$OUT/m2-dev-$name.md"
}

run bge-clause      "$BGE"   clause 10 20 yes
run bge-fixed       "$BGE"   fixed  10 20 yes
run gemma-clause    "$GEMMA" clause 10 20 yes
# The clause index for bge-m3 was built by the first run; the next runs only change query settings.
run bge-clause-k3   "$BGE"   clause 3  20 no
run bge-clause-k5   "$BGE"   clause 5  20 no
run bge-clause-k8   "$BGE"   clause 8  20 no
run bge-clause-cd10 "$BGE"   clause 10 10 no
run bge-clause-cd50 "$BGE"   clause 10 50 no

for other in bge-fixed gemma-clause bge-clause-cd10 bge-clause-cd50; do
  echo
  echo "### bge-clause (a) vs $other (b)"
  cli eval compare --a "$OUT/m2-dev-bge-clause.json" --b "$OUT/m2-dev-$other.json"
done
