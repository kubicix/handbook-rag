# ADR 0001: No orchestration framework

Status: accepted. Date: 2026-12-05.

## Question

Should the answer pipeline be built on an orchestration framework (LangChain, LlamaIndex,
Haystack) or written by hand?

## Decision

Hand-written. `AnswerPipeline` (`api/src/handbook_rag/answer/pipeline.py`) runs five stages
in a fixed order: retrieve (hybrid search, then window-to-clause expansion), select version,
generate, validate, respond. Model calls go through httpx to an OpenAI-compatible endpoint
(ADR 0003). No vendor SDK is in the serving path.

## What it costs

- No ready integrations: the retriever, the RRF fusion, the prompt builder, the JSON-schema
  call, the retry and the fallback are project code (about 1,000 lines in `answer/`, `retrieval/` and the chat client, before
  tests).
- Features a framework ships (streaming chains, memory, tool routing) would have to be
  written if they were ever needed. None is needed for one retrieval and one generation call
  (ADR 0011).

## What it buys

- **Every stage is typed.** Each stage has pydantic or dataclass inputs and outputs fixed in
  design section 9 (`Hit`, `LlmAnswer`, `VersionDecision`, `Generated`, `AskResponse`).
- **Every rule is tested without a model.** Validation, version selection and numeric
  grounding are plain functions with unit tests; the pipeline runs end to end in stub mode
  against a real Elasticsearch in CI.
- **Every stage is visible in a trace.** Each stage opens its own OpenTelemetry span with
  the names of design section 12 (ADR 0010) and adds its time to `timings_ms`. Nothing runs
  inside a framework callback that the trace cannot see.
- **The safety rules sit in one place.** "Never return text that failed validation" is one
  `if` in `generate_validated`, not a property of a chain configuration.

## Consequences

Adding a stage means editing `AnswerPipeline.ask` and its tests. The M3 evaluation harness
drives the same object as the API, so a new stage is measured the moment it exists.
