# Progress

- M0 Task 1: scaffold, settings and ADR 0000 (api package, `Settings`, verified versions).
- M0 Task 3: Elasticsearch mappings, Turkish `tr_policy` and `tr_folded` analyzers, integration fixtures.
- M0 Task 4: walking skeleton from the fixture corpus through the ingest CLI, BM25 search and the
  answer pipeline to `POST /api/ask` (stub mode); readiness checks Elasticsearch and, with
  `openai_compat`, the model endpoint, but not the index.

## Notes for ADR 0002

- The built-in Turkish stemmer does not unify `izinlerim` and `izin`: on `text` the first
  becomes `izin` and the second becomes `iz` (the stemmer reads the bare noun as `iz` plus a
  possessive suffix). `bordromu` and `bordro` both reduce to `bordro`. The analyzer was not
  changed; the case is pinned by a strict `xfail` in `api/tests/integration/test_analyzer.py`.
  Dense retrieval and `text.folded` are the safety net, and M2 measures whether it matters.
