# Testing

This page maps every failure scenario of [design section 11](design.md) to the test
that pins its expected behaviour. A guard test,
[api/tests/unit/test_docs_testing.py](../api/tests/unit/test_docs_testing.py), fails
when a row names a test that does not exist in the linked file, so the table cannot
drift from the code.

## Failure scenarios

A scenario that needs two tests (for example a retry and the final fallback) has one
row per test with the same scenario text. The `File` column is a link whose text is
the repository-relative path and whose target is that path prefixed with `../`, so it
works from `docs/` and the guard can resolve it. A test name is a Python function name
or the exact title string of a Playwright `test('...')`.

| Scenario | Test | Level | File |
|---|---|---|---|
| Model returns an unknown clause ID | `test_retry_carries_the_violation_and_succeeds` | unit | [api/tests/unit/test_generate_validated.py](../api/tests/unit/test_generate_validated.py) |
| Model returns an unknown clause ID | `test_second_failure_gives_the_fallback` | unit | [api/tests/unit/test_generate_validated.py](../api/tests/unit/test_generate_validated.py) |
| Model returns malformed JSON | `test_malformed_then_good_retries_once` | unit | [api/tests/unit/test_generate_validated.py](../api/tests/unit/test_generate_validated.py) |
| Model returns malformed JSON | `test_second_failure_gives_the_fallback` | unit | [api/tests/unit/test_generate_validated.py](../api/tests/unit/test_generate_validated.py) |
| Model invents a number | `test_validate_answer` | unit | [api/tests/unit/test_validation.py](../api/tests/unit/test_validation.py) |
| Model invents a number | `test_second_failure_gives_the_fallback` | unit | [api/tests/unit/test_generate_validated.py](../api/tests/unit/test_generate_validated.py) |
| Personal balance question | `test_personal_balance_gets_no_number` | integration | [api/tests/integration/test_ask.py](../api/tests/integration/test_ask.py) |
| Same term in both collections | `test_only_the_selected_collection_is_returned` | integration | [api/tests/integration/test_bm25.py](../api/tests/integration/test_bm25.py) |
| Same term in both collections | `test_filters_hold_for_every_method` | integration | [api/tests/integration/test_dense_hybrid.py](../api/tests/integration/test_dense_hybrid.py) |
| Clarification names a clause of another collection | `test_foreign_clause_in_clarification_is_rejected` | integration | [api/tests/integration/test_ask.py](../api/tests/integration/test_ask.py) |
| Event date in 2025, question asked in 2026 | `test_date_in_the_question_is_used` | integration | [api/tests/integration/test_ask.py](../api/tests/integration/test_ask.py) |
| Date on a version boundary (2025-12-31, 2026-01-01) | `test_date_follow_up_selects_the_version` | integration | [api/tests/integration/test_ask.py](../api/tests/integration/test_ask.py) |
| Date on a version boundary (2025-12-31, 2026-01-01) | `test_as_of_selects_the_version` | integration | [api/tests/integration/test_bm25.py](../api/tests/integration/test_bm25.py) |
| Versioned question without a date | `test_versioned_question_without_date_asks_for_it` | integration | [api/tests/integration/test_ask.py](../api/tests/integration/test_ask.py) |
| Versioned question without a date | `versioned question asks for a date and applies it` | browser | [web/e2e/flows.spec.ts](../web/e2e/flows.spec.ts) |
| Question without Turkish diacritics | `test_question_without_diacritics` | integration | [api/tests/integration/test_bm25.py](../api/tests/integration/test_bm25.py) |
| Instruction inside the question | `test_instruction_in_the_question_cannot_plant_a_number` | integration | [api/tests/integration/test_ask.py](../api/tests/integration/test_ask.py) |
| Model endpoint down or timing out | `test_model_down_is_503_with_retry_after` | unit | [api/tests/unit/test_pipeline_errors.py](../api/tests/unit/test_pipeline_errors.py) |
| Model endpoint down or timing out | `a failed request keeps the question and retry succeeds` | browser | [web/e2e/flows.spec.ts](../web/e2e/flows.spec.ts) |
| Elasticsearch down | `test_search_down_is_503` | unit | [api/tests/unit/test_pipeline_errors.py](../api/tests/unit/test_pipeline_errors.py) |
| Elasticsearch down | `test_unreachable_elasticsearch_is_503_search_unavailable` | integration | [api/tests/integration/test_slice.py](../api/tests/integration/test_slice.py) |
| Empty, 501-character or English question | `test_input_limits` | integration | [api/tests/integration/test_ask.py](../api/tests/integration/test_ask.py) |
| English question gets an English answer with clause citations | `test_english_question_gets_an_english_answer_with_clause_citations` | integration | [api/tests/integration/test_ask.py](../api/tests/integration/test_ask.py) |

## Test levels

- **Unit** tests run without Docker, Elasticsearch or a model. They use fakes and the
  stub clients, and live in `api/tests/unit/` (Python) and `web/src/**/*.spec.ts`
  (Angular).
- **Integration** tests carry the pytest marker `integration`. They start a real
  Elasticsearch 9.5.7 through testcontainers, so Docker must be running. They use the
  stub model and the stub embedder, and live in `api/tests/integration/`.
- **Browser** tests are Playwright specs in `web/e2e/`. They drive the Angular page
  against the Compose stack in stub mode (`LLM_PROVIDER=stub`, `K_CONTEXT=400`,
  `CANDIDATE_DEPTH=400`), so no GPU and no API key are needed. Stub mode checks
  behaviour; it never stands in for a retrieval measurement.

A fourth group, marked `live`, needs a real Ollama model or a GPU. It lives in
`api/tests/live/`, is excluded by default (`addopts = "-m 'not live'"` in
`api/pyproject.toml`) and is never run in CI. None of the failure scenarios above
depends on it.

## Running each level

From `api/`:

```
uv run pytest -m "not live and not integration"   # unit tests, no Docker
uv run pytest -m integration                      # integration tests, Docker required
uv run pytest -m live                             # live tests, real model, run by hand
uv run pytest -m "not live"                       # what CI runs: unit and integration
```

Angular unit tests, from `web/`:

```
npm ci
npm test -- --watch=false
```

Browser tests need the stack from the repository root first. This is the CI setup
(`.github/workflows/ci.yml`, job `e2e`):

```
LLM_PROVIDER=stub K_CONTEXT=400 CANDIDATE_DEPTH=400 RETRIEVAL_METHOD=hybrid VERSION_TRIGGER_RANK=4 \
  STUB_SCRIPT_FILE=./api/tests/fixtures/stub_script_samples.json \
  docker compose --profile app up --build -d --wait
docker compose exec -T api handbook-rag ingest --lang tr --chunker fixed
```

Then, from `web/`:

```
npm ci
npx playwright install --with-deps chromium
npx playwright test e2e/flows.spec.ts
```

Lint and types, from `api/`: `uv run ruff check . && uv run ruff format --check . && uv run mypy src`.
