# ADR 0003: One OpenAI-compatible protocol for model calls

Status: accepted. Date: 2026-12-04.

## Context

The project calls two models: one that embeds passages and questions, and one that
generates a structured answer. By default both run locally in Ollama, so the demo,
the evaluation and CI need no paid API key. A reader may still want to run the same
code against a hosted provider. Tests and CI have no GPU and must not depend on a
model at all.

Ollama offers two HTTP interfaces: its native `/api/chat` and `/api/embed`, and an
OpenAI-compatible interface under `/v1`. Hosted providers and most other local
servers accept the OpenAI-compatible form.

## Decision

All model calls use one wire protocol: OpenAI-compatible `POST /chat/completions` and
`POST /embeddings`, sent with `httpx`. No vendor SDK is used. Chat requests carry
`response_format` of type `json_schema` with `strict: true`, `temperature` 0 and
`seed` 7. The base URL, key and model names come from configuration, so a hosted
endpoint is a configuration change.

Ollama is the default endpoint. Two deterministic stubs replace both clients when
`LLM_PROVIDER=stub`: a chat stub that answers from a script file, and an embedder
that hashes character trigrams into 64 dimensions.

The decision was checked live before it was accepted (ADR 0000, "Live probe
results"): `gemma4:12b` returned schema-valid JSON through `/v1`, and `bge-m3:567m`
returned 1024-dimension vectors whose similarities order a Turkish paraphrase pair
above an unrelated pair. Ollama's native `/api/chat` was therefore not needed.

## Consequences

- Provider features outside this protocol, such as tool calling, native Ollama
  options and provider-specific caching, are not used.
- `gemma4:12b` reasons before it answers. Over `/v1` the reasoning arrives in a
  separate field and only the JSON is in `content`, which the client reads. The
  reported completion token count includes the reasoning tokens.
- The first request after the model loads can take longer than the 60-second
  timeout, so live runs send one warm-up request first.
- Every failure of the endpoint (connection error, timeout, non-2xx status) is
  reported as "model unavailable"; a 2xx answer that is not JSON is reported as an
  output error. The API maps the first to 503 and the answer pipeline handles the
  second.
- Tests and CI run on the stubs. A stub-mode result never stands in for a retrieval
  or answer-quality measurement.
