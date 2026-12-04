# ADR 0012: Rerank ablation

Status: accepted (not run). Date: 2026-12-04.

## Context

Plan M2 Task 7 proposed a cross-encoder rerank of the hybrid candidates
(`BAAI/bge-reranker-v2-m3` through `sentence-transformers`) as an evaluation-only
ablation. It would enter the serving path only with at least 3 net wins at Hit@1 on dev
and at most 300 ms added p95. The plan marks the task as droppable without effect on
M3 to M6.

## Decision

The rerank ablation was **not run** in M2. The owner chose to drop it, and the same day
asked for a better option than dropping all of Task 7; the cross-lingual experiment of
Task 7 was run instead (results in `docs/results/M2-retrieval.md`).

Reasons:

- It needs a new optional dependency group (`sentence-transformers`, which pulls in
  PyTorch) and a model download of about 2 GB from Hugging Face, outside the
  OpenAI-compatible model path every other model call uses (ADR 0003).
- Ollama, the default model server, has no rerank endpoint, so a reranker could not run
  behind the same protocol.
- Nothing in M3 to M6 depends on it.

## Consequences

- Retrieval serves hybrid fusion without a reranker (ADR 0002).
- No `rerank` code or dependency group exists. If a reranker is reconsidered, the plan's
  rule above still applies, and the run is measured on dev before any test-set run.
