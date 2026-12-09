# ADR 0011: Single pass, no agent loop

Status: accepted. Date: 2026-12-05.

## Question

Should answers come from one retrieval and one generation call, or from an agent loop in
which the model decides to search again, read more clauses or call tools?

## Decision

One pass. The pipeline retrieves once (twice when a date selects a clause version, ADR 0006),
generates once, and retries generation at most once when validation fails (ADR 0007). The
model never chooses what to retrieve. English questions (M7, ADR 0013) take the same single
pass: a server rule picks the language before retrieval, with no extra model call.

The MCP server (`handbook_rag.mcp_server`, milestone M6) is how an agent uses this project.
It offers read-only search and clause tools, and the agent that calls them brings its own
model and its own loop. The demo's own pipeline stays single-pass.

## Measured cost of the single pass

Final test run (`docs/results/M3-answers.md`, 288 answers, `gemma4:12b` on an RTX 4070
SUPER): total latency p50 2.1 s, p95 5.4 s; retrieval p50 18 ms; generation, all attempts,
p50 2.1 s and p95 5.1 s. Mean attempts 1.14 over the 90 answers of repeat 1 that made a
generation call (the other six were date questions with no model call).

An agent loop multiplies the generation term by the number of steps. With thinking on,
the same model already took 68 s at p50 per question on dev (total including retries,
ADR 0009), and a loop would run several steps.

## When a loop would help

- **Multi-hop questions**, where the answer needs a fact from one clause to find another
  ("which limit applies to the training my manager approved last year?"). The question sets
  contain none: every question has its answer in one clause, or in two readings that the
  `clarify` kind handles.
- **Retrieval misses.** Eight test failures had no gold clause among the passages
  (`M3-answers.md`, "What missed"). A loop could reformulate the query; a larger
  `K_CONTEXT` or better retrieval addresses the same misses without giving the model control
  over the search.

## Consequences

Latency is bounded: at most two retrievals, one date extraction and two generation calls.
Every step is a fixed stage with its own span (ADR 0010). If multi-hop questions are added
to the sets later, this decision is revisited with measured numbers.
