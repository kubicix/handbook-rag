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

- M1: corpus loader, validator and `corpus stats`; Clef handbook imported, 6 translations reviewed.
- M1: Örnek Şirket documents and catalogue, 14 documents with 38 clauses.
- M1: dev and test question sets (32 and 96) with validators, and `eval/README.md` matching rules.
- M1 Task 7: test set frozen by hash (manifest version 1), guard test in CI, ADR 0008
  ([results](results/M1-corpus.md)).

- M2: indexer, BM25, dense and hybrid (RRF) retrieval, the compare endpoint and the retrieval
  evaluation harness. Serving configuration: `bge-m3:567m`, the `fixed` chunker and candidate
  depth 20 (ADR 0004, ADR 0005, ADR 0012) ([results](results/M2-retrieval.md)).
- M3: clause expansion, the answer contract and prompt, validation with one retry and a fixed
  fallback, version selection, the `/api/ask` pipeline, tracing and the answer evaluation
  harness. Published configuration: prompt p4 with `gemma4:12b` (ADR 0006, ADR 0007,
  ADR 0009, ADR 0010) ([results](results/M3-answers.md)). Faithfulness labels (O4) were set by
  Claude on the owner's delegation on 2026-12-09: 84 of 96 supported, 9 partly, 3 unsupported.
- M4 Task 1: Angular workspace (`web/`, Angular 22.3.0, unit tests on Vitest 5.1) and typed API client.
- M4: ask form, signal store and answer view for the four kinds, source drawer, compare panel,
  run footer, web container, Playwright flows in CI and live screenshots; the clarify flow fails
  with the live model ([results](results/M4-ui.md)).
- M4 Task 7: Angular reading guide ([angular-notes](angular-notes.md)). O8 done on 2026-12-06:
  the owner read the guide next to the code and answered its eight questions, so M5 may list
  Angular as claimed.
- M5: clean-clone reproduction scripts with a stub and a live run that end in `REPRODUCE OK`;
  the dev retrieval counts matched M2 exactly and the dev answer kind accuracy matched M3 at
  27/32 ([results](results/M5-reproduction.md)). M5 also adds the failure-scenario table, the
  claims sheet, the README, the CI pipeline with caching, and CodeQL for Python and
  JavaScript/TypeScript. The history scan (gitleaks and a text search) found nothing on
  2026-12-09. The demo video (O6) follows from the owner; `docs/publishing.md` lists the
  remaining owner steps. The Deferred-from-M2 item on duplicate `timings_ms` keys is
  resolved: the keys are `retrieve`, `version`, `generate`, `validate` and `total`, summed
  per name. The `[M5]` items deferred from M1 are done: the README and the claims sheet state
  that the Clef translations and the M3 faithfulness labels were set by Claude on the owner's
  delegation.
- M6: a stdio MCP server (`handbook-rag-mcp`, MCP Python SDK 2.3.0 in the `mcp` dependency
  group) with three read-only tools over the search service: `list_collections`,
  `search_handbook` and `get_clause`. Tried from Claude Code: it called `search_handbook` and
  cited `egitim/2025/limit` ([results](results/M6-mcp.md)). ADR 0011 says how the server
  relates to the single-pass pipeline.
- M7: English questions. The server detects the question language with a word-list rule
  (default Turkish); English questions get prompt p7, dense retrieval over the Turkish index
  (`RETRIEVAL_METHOD_EN`, owner decision D12), English fallback and date-question texts, and
  English numeral readings, and the response carries `answer_lang`. The Turkish path is
  unchanged (prompt p4, hybrid). English dev and test sets, translated by Claude and approved
  by the owner (O9), are frozen in manifest version 3. English test kind accuracy 78/96;
  faithfulness 85 of 96 supported, labelled by Claude on the owner's delegation (ADR 0013)
  ([results](results/M7-english.md)).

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
- Done in M2: the English mapping is created against Elasticsearch (the `indexed`
  integration fixture builds en/clause).

## Deferred from M1

- M3: `must_include` applies to `answer` responses for questions whose `expected_kinds` are
  `answer` and `clarify`.
- M3: numeric grounding must accept numbers that the answer echoes from the question.
- M3: the matching conventions in `eval/README.md` are a spec the scorer must implement.
- [M2 or later] Nothing checks that `valid_to` is on or after `valid_from`.
- [M2 or later] A `tr/` directory that `collection.yaml` does not list under `languages` goes unvalidated.
- [M2 or later] A sidecar `file` entry that matches no file is silently ignored.
- [M2 or later] Required front-matter keys accept empty strings.
- [M2 or later] `.gitattributes` rules have no test (a fresh clone with autocrlf reproduced the corpus hash on 2026-12-04).
- [M5] README and claims must state that the six reviewed Clef translations were reviewed by Claude on the owner's delegation, not by the owner; `docs/design.md` §5.1 and `docs/plans/M5-showcase.md` still say "reviewed by the owner".
- [M5] README and claims must state that the M3 faithfulness labels (O4) were set by Claude on the owner's delegation, with one labeller and no agreement figure.
- Done in M5: both `[M5]` items above. The README and the claims sheet state that the Clef
  translations and the M3 faithfulness labels were set by Claude on the owner's delegation,
  and `docs/design.md` says the same.

## Deferred from M2

- M2 Task 7: the rerank ablation was not run (ADR 0012); the cross-lingual experiment was run (`--index-lang`).
- `search_all` runs kNN with `num_candidates` max(100, 5 × candidate depth), while
  `search(method="dense")` uses max(100, 5 × top_n); their dense lists can diverge once
  `CANDIDATE_DEPTH` is above 20.
- Duplicate `timings_ms` keys must be resolved before M4.
- Done in M5: the duplicate `timings_ms` keys are resolved. The keys are `retrieve`,
  `version`, `generate`, `validate` and `total`, summed per name.
- `restrict_clause_ids=[]` gives zero hits.
- The index does not record the corpus hash it was built from.

- M3 Task 0: fixed-window documents store the first clause's full text as `body` (and so as `Hit.text`), not the window; M3 Task 0 fixes it and adds clause expansion.

## Notes for ADR 0002

- The built-in Turkish stemmer does not unify `izinlerim` and `izin`: on `text` the first
  becomes `izin` and the second becomes `iz` (the stemmer reads the bare noun as `iz` plus a
  possessive suffix). `bordromu` and `bordro` both reduce to `bordro`. The analyzer was not
  changed; the case is pinned by a strict `xfail` in `api/tests/integration/test_analyzer.py`.
  Dense retrieval and `text.folded` are the safety net, and M2 measures whether it matters.
