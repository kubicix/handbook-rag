# Progress

- M0 Task 1: scaffold, settings and ADR 0000 (api package, `Settings`, verified versions).
- M0 Task 2: OpenAI-compatible and stub chat and embedding clients; live probe passed
  (ADR 0000, ADR 0003).
- M0 Task 3: Elasticsearch mappings, Turkish `tr_policy` and `tr_folded` analyzers, integration fixtures.
- M0 Task 4: walking skeleton from the fixture corpus through the ingest CLI, BM25 search and the
  answer pipeline to `POST /api/ask` (stub mode); readiness checks Elasticsearch and, with
  `openai_compat`, the model endpoint, but not the index.
- M0 final review: configuration aligned across `.env.example`, Compose and `Settings`.
- M0 Task 5: Dockerfile, Compose stack, smoke scripts and CI; stub and live smoke runs passed
  ([results](results/M0-skeleton.md)).

## Deferred from M0

- Readiness does not check the index yet (design section 9 names it). When M3 adds the
  check, the Compose healthcheck and `up --wait` run before ingest, so a fresh stack would
  never become healthy: M3 must ingest before waiting, point the healthcheck at
  `/api/health/live`, or add a one-shot ingest service.
- M3: map Elasticsearch `ApiError` with status 429 or 5xx to 503 `search_unavailable`;
  today it surfaces as a 500. A request body that is not valid UTF-8 gets FastAPI's plain
  400 instead of a problem response.
- M3: an `answer` whose citations were all dropped is still returned as `answer`; the
  answer-kind rules and a test of the fallback path arrive with validation.
- M3: the model clients own `httpx` clients without `aclose()`, and the 60-second timeout
  applies per phase, not as a total deadline.
- M1 Task 1: add `*.sh text eol=lf` and `*.ps1 text eol=lf` to `.gitattributes`; on a
  Windows clone with `core.autocrlf=true`, `scripts/smoke.sh` would otherwise check out
  with CRLF and fail in bash.
- M1 Task 1: the loader does not yet check `translation_status` or that the front-matter
  `lang` matches the directory.
- M2: the English mapping has not been created against Elasticsearch yet.

## Notes for ADR 0002

- The built-in Turkish stemmer does not unify `izinlerim` and `izin`: on `text` the first
  becomes `izin` and the second becomes `iz` (the stemmer reads the bare noun as `iz` plus a
  possessive suffix). `bordromu` and `bordro` both reduce to `bordro`. The analyzer was not
  changed; the case is pinned by a strict `xfail` in `api/tests/integration/test_analyzer.py`.
  Dense retrieval and `text.folded` are the safety net, and M2 measures whether it matters.
