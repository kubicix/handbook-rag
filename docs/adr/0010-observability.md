# ADR 0010: Observability

Status: accepted. Date: 2026-12-05.

## Question

How do we see where the time and the tokens of one answer go, without making a collector a
requirement for running the demo?

## Decision

Each `/api/ask` request is one OpenTelemetry trace. The root span `rag.ask` has the stage
spans of design section 12 as children:

| Span | Where | Meaning |
|---|---|---|
| `retrieve.bm25`, `retrieve.dense` | `retrieval/service.py` | One engine query each (concurrent for hybrid) |
| `embed.query` | `retrieval/service.py` | The query embedding call |
| `fuse.rrf` | `retrieval/service.py` | Reciprocal rank fusion |
| `version.extract_date` | `answer/versioning.py` | The date-extraction model call; absent when no versioned family is in play |
| `generate`, `validate` | `answer/validation.py` | Each model call and each validation; two of each after a retry |

The root span carries `rag.collection`, `rag.kind`, `rag.fallback`, `rag.attempts`,
`rag.prompt_version`, `rag.passage_ids`, `llm.model`, `llm.prompt_tokens` and
`llm.completion_tokens` (summed over attempts; omitted when the provider reports none).

### Timings without a collector

`telemetry.stage(name, timings, **attributes)` opens a span and adds the elapsed
milliseconds to `timings[name]`. The response's `timings_ms` has `retrieve` (both searches
when a date triggers a second one), `version`, `generate`, `validate` and `total`.
`generate` and `validate` are summed over attempts. `AskResponse.trace_id` is the 32-character
hex ID of the root span and is set even when nothing is exported.

### Export

`OTEL_EXPORTER_OTLP_ENDPOINT` (empty means unset) turns on OTLP over HTTP to
`<endpoint>/v1/traces` with a batch processor. Without it, spans are created and dropped.
Compose profile `obs` starts `grafana/otel-lgtm` (Grafana on 3000, OTLP HTTP on 4318); to
send traces to it, start the stack with `OTEL_ENDPOINT=http://lgtm:4318`.

### Provider ownership

OpenTelemetry's global tracer provider can be set only once per process. The module
therefore keeps its own `TracerProvider`; `setup_telemetry` replaces it (and shuts the old
one down), so tests can install an in-memory exporter repeatedly. Before any setup, a
provider without processors is used, so spans and trace IDs still exist.

## Consequences

Instrumentation libraries that rely on the global provider (FastAPI or httpx
auto-instrumentation) would not join these traces; none is used. Stage spans are cheap but
not free: the retrieval spans exist even when tracing is not exported. The `compare`
endpoint is not traced.
