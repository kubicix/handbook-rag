# M2 Retrieval Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task by task.
> Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** BM25, dense and hybrid search run behind one service with collection,
version and clause filters, and one command produces a stamped retrieval report.

**Architecture:** `SearchService` issues one Elasticsearch query per method and fuses
rankings in Python. The evaluation harness calls the same service the API uses.
Chunker, embedding model and depth are chosen by dev-set experiments and written
down as ADRs; the test set is run afterwards and every run is logged.

**Tech stack:** Python 3.13, `elasticsearch` async client, httpx, pytest,
testcontainers; `sentence-transformers` only in the optional `rerank` group.

**Spec:** [docs/design.md](../design.md), sections 7, 9 and 10.

## Global Constraints

The list in [docs/roadmap.md](../roadmap.md#global-constraints) is binding. For this
milestone in particular: every query filters on `collection_id`; tuning uses dev
only; a test-set run needs `--final` and a line in `eval/TEST_RUNS.md`; no result is
a pass or fail criterion.

## Review Focus

- A question without Turkish diacritics. Task 2.
- A term that exists in both collections. Task 2 (BM25), Task 3 (dense, hybrid).
- A versioned question whose date lies on the first or last day of an interval. Task 2.
- A query that matches nothing in the selected collection: an empty list, not an error. Task 2.
- A question whose gold clause is split across two fixed windows: scored as a hit
  when either window is retrieved. Task 5.

---

### Task 1: Indexer for every language, chunker and embedder

**Files:**
- Modify: `api/src/handbook_rag/index/indexer.py`, `api/src/handbook_rag/cli.py`
- Test: `api/tests/integration/test_indexer.py`; Modify: `api/tests/integration/conftest.py`

**Interfaces:**
- Consumes: `load_collection`, `list_collections`, `chunk`, `build_mapping`, `index_name`, `ensure_index`, `Embedder`.
- Produces: `async ingest(settings, *, lang: str = "tr", chunker: str = "clause", embedder: Embedder | None = None) -> int`
  (all collections that have the language; documents carry every field of design
  section 7); CLI `handbook-rag ingest --lang tr|en --chunker clause|fixed`;
  session fixture `indexed` that ingests the real corpus with the stub embedder for
  `tr/clause`, `tr/fixed` and `en/clause` and yields `(es, settings)`.

- [x] **Step 1: Write the failing tests**

```python
@pytest.mark.integration
async def test_ingest_indexes_every_passage_with_metadata(indexed):
    es, settings = indexed
    name = index_name("tr", "clause", "stub64")
    expected = sum(len(load_collection(DATA, c.id, "tr")) for c in list_collections(DATA))
    assert (await es.count(index=name))["count"] == expected
    doc = (await es.get(index=name, id="egitim/2025/limit"))["_source"]
    assert doc["collection_id"] == "ornek-sirket" and doc["family"] == "egitim/limit"
    assert doc["valid_from"] == "2025-01-01" and doc["valid_to"] == "2025-12-31"
    assert doc["clause_ids"] == ["egitim/2025/limit"] and len(doc["embedding"]) == 64

@pytest.mark.integration
async def test_ingest_is_idempotent(indexed):
    es, settings = indexed
    before = (await es.count(index=index_name("tr", "clause", "stub64")))["count"]
    assert await ingest(settings, lang="tr", chunker="clause") == before

@pytest.mark.integration
async def test_english_index_holds_only_clef(indexed):
    es, _ = indexed
    agg = await es.search(index=index_name("en", "clause", "stub64"), size=0,
                          aggs={"c": {"terms": {"field": "collection_id"}}})
    assert [b["key"] for b in agg["aggregations"]["c"]["buckets"]] == ["clef"]
```

- [x] **Step 2: Run, extend `ingest`, run again.** Passage IDs are unique across
  collections because Clef IDs never start with an Örnek Şirket document slug; assert
  that in `ingest` and fail loudly if two collections share a passage ID.
  Expected: 3 passed.
- [x] **Step 3: Commit.** `git commit -m "feat: ingest all collections per language and chunker"`

---

### Task 2: BM25 with collection, date and clause filters

**Files:**
- Modify: `api/src/handbook_rag/retrieval/service.py`
- Create: `api/src/handbook_rag/retrieval/filters.py`
- Test: `api/tests/unit/test_filters.py`, `api/tests/integration/test_bm25.py`

**Interfaces:**
- Produces: `build_filters(collection_id: str, as_of: date | None, restrict_clause_ids: list[str] | None) -> list[dict]`;
  `SearchService.search(method="bm25", …)` with every parameter of design section 9.

- [x] **Step 1: Write the failing filter test**

```python
def test_filters():
    assert build_filters("clef", None, None) == [{"term": {"collection_id": "clef"}}]
    f = build_filters("ornek-sirket", date(2025, 12, 31), ["egitim/2025/limit"])
    assert {"terms": {"clause_ids": ["egitim/2025/limit"]}} in f
    assert {"bool": {"should": [
        {"bool": {"must_not": {"exists": {"field": "version"}}}},
        {"bool": {"filter": [
            {"bool": {"should": [{"range": {"valid_from": {"lte": "2025-12-31"}}},
                                 {"bool": {"must_not": {"exists": {"field": "valid_from"}}}}], "minimum_should_match": 1}},
            {"bool": {"should": [{"range": {"valid_to": {"gte": "2025-12-31"}}},
                                 {"bool": {"must_not": {"exists": {"field": "valid_to"}}}}], "minimum_should_match": 1}},
        ]}}], "minimum_should_match": 1}} in f
```

- [x] **Step 2: Run, implement `filters.py`, run again.** Expected: 1 passed.
- [x] **Step 3: Write the failing BM25 tests** (fixture `search` builds a `SearchService` over `indexed`)

```python
OS_IDS = {c.clause_id for c in load_collection(DATA, "ornek-sirket", "tr")}

async def top(search, q, **kw):
    return [h.clause_ids[0] for h in await search.search(collection_id=kw.pop("c", "ornek-sirket"),
                                                         query=q, method="bm25", top_n=kw.pop("n", 3), **kw)]

@pytest.mark.integration
async def test_sample_question_finds_its_clause(search):
    assert "bordro/erisim" in await top(search, "Maaş bordromu nereden indirebilirim?")

@pytest.mark.integration
async def test_question_without_diacritics(search):
    assert "bordro/erisim" in await top(search, "maas bordromu nereden indirebilirim")

@pytest.mark.integration
@pytest.mark.parametrize("query", ["yıllık izin", "referans primi", "uzaktan çalışma ekipman"])
async def test_only_the_selected_collection_is_returned(search, query):
    assert set(await top(search, query, n=10)) <= OS_IDS
    assert not set(await top(search, query, n=10, c="clef")) & OS_IDS

@pytest.mark.integration
@pytest.mark.parametrize("as_of, present, absent", [
    (date(2025, 12, 31), "egitim/2025/limit", "egitim/2026/limit"),
    (date(2026, 1, 1), "egitim/2026/limit", "egitim/2025/limit"),
    (date(2025, 1, 1), "egitim/2025/limit", "egitim/2026/limit"),
])
async def test_as_of_selects_the_version(search, as_of, present, absent):
    ids = await top(search, "eğitim desteği yıllık üst sınır", n=10, as_of=as_of)
    assert present in ids and absent not in ids and "egitim/basvuru" in ids

@pytest.mark.integration
async def test_without_as_of_both_versions_can_appear(search):
    ids = await top(search, "eğitim desteği yıllık üst sınır", n=10)
    assert {"egitim/2025/limit", "egitim/2026/limit"} <= set(ids)

@pytest.mark.integration
async def test_restrict_and_empty_result(search):
    assert set(await top(search, "Promosyon ne zaman?", restrict_clause_ids=["kariyer/terfi"])) == {"kariyer/terfi"}
    assert await top(search, "qqqxyz zzzqqq") == []
```

- [x] **Step 4: Run, implement, run again.** Query: `bool` with `filter: build_filters(…)`
  and `must: {multi_match: {query, fields: ["text", "text.folded"], type: "most_fields"}}`.
  With `restrict_clause_ids` the `multi_match` moves from `must` to `should`, so every
  restricted passage is returned even without a lexical match (the user already chose
  it) and matching ones rank first.
  Map each Elasticsearch hit to `Hit` with `rank` starting at 1. Expected: all pass.
  If a retrieval assertion fails because of ranking rather than a bug, do not tune the
  query to the test: widen `n` in that test to 5 and note it in `docs/progress.md`.
  Filter assertions (collection, version, restrict) must hold exactly.
- [x] **Step 5: Commit.** `git commit -m "feat: BM25 search with collection, date and clause filters"`

---

### Task 3: Dense search and reciprocal rank fusion

**Files:**
- Create: `api/src/handbook_rag/retrieval/fusion.py`; Modify: `retrieval/service.py`, `config.py` (`candidate_depth: int = 20`)
- Test: `api/tests/unit/test_fusion.py`, `api/tests/integration/test_dense_hybrid.py`

**Interfaces:**
- Produces: `rrf_fuse(rankings: list[list[str]], k: int = 60) -> list[tuple[str, float]]`
  (sorted by score descending; ties keep the order of first appearance, reading the
  rankings in the order given); `SearchService.search` for `"dense"` and `"hybrid"`;
  `SearchService.search_all(…same parameters without method…) -> dict[Method, list[Hit]]`
  that embeds the query once and runs both engine queries concurrently.

- [x] **Step 1: Write the failing fusion tests**

```python
def test_rrf_scores_and_order():
    fused = rrf_fuse([["a", "b", "c"], ["b", "a", "d"]])
    assert [pid for pid, _ in fused] == ["a", "b", "c", "d"]
    assert fused[0][1] == pytest.approx(1 / 61 + 1 / 62) == fused[1][1]
    assert fused[2][1] == pytest.approx(1 / 63)

def test_rrf_item_in_one_ranking_only_and_empty_input():
    assert rrf_fuse([["a"], []]) == [("a", pytest.approx(1 / 61))]
    assert rrf_fuse([[], []]) == []

def test_rrf_agreement_beats_a_single_top_rank():
    fused = dict(rrf_fuse([["x", "y"], ["z", "y"]]))
    assert fused["y"] > fused["x"]
```

- [x] **Step 2: Run, implement `fusion.py`, run again.** Expected: 3 passed.
- [x] **Step 3: Write the failing integration tests**

```python
@pytest.mark.integration
@pytest.mark.parametrize("method", ["dense", "hybrid"])
async def test_filters_hold_for_every_method(search, method):
    hits = await search.search(collection_id="ornek-sirket", query="yıllık izin", method=method, top_n=10)
    assert hits and {h.clause_ids[0] for h in hits} <= OS_IDS
    dated = await search.search(collection_id="ornek-sirket", query="eğitim desteği üst sınır",
                                method=method, top_n=10, as_of=date(2025, 6, 1))
    assert "egitim/2026/limit" not in {h.clause_ids[0] for h in dated}

@pytest.mark.integration
async def test_hybrid_is_the_fusion_of_the_two_rankings(search):
    q = dict(collection_id="ornek-sirket", query="Maaş bordromu nereden indirebilirim?")
    bm25 = await search.search(method="bm25", top_n=20, **q)
    dense = await search.search(method="dense", top_n=20, **q)
    hybrid = await search.search(method="hybrid", top_n=5, **q)
    expected = rrf_fuse([[h.passage_id for h in bm25], [h.passage_id for h in dense]])[:5]
    assert [h.passage_id for h in hybrid] == [pid for pid, _ in expected]
    assert [h.rank for h in hybrid] == [1, 2, 3, 4, 5]

@pytest.mark.integration
async def test_search_all_embeds_once(search, counting_embedder):
    out = await search.search_all(collection_id="clef", query="ücretli izin", top_n=3)
    assert set(out) == {"bm25", "dense", "hybrid"} and counting_embedder.calls == 1
```

- [x] **Step 4: Run, implement, run again.** Dense: top-level `knn` with `field: "embedding"`,
  `k: top_n`, `num_candidates: max(100, 5 * top_n)` and the same `filter` list.
  Hybrid: `candidate_depth` hits from each, fused, cut to `top_n`. Expected: all pass.
- [x] **Step 5: Commit.** `git commit -m "feat: dense search and reciprocal rank fusion"`

---

### Task 4: Collections, clause and compare endpoints

**Files:**
- Create: `api/src/handbook_rag/corpus/store.py`, `api/src/handbook_rag/api/models.py`
- Modify: `api/src/handbook_rag/api/app.py`
- Test: `api/tests/unit/test_store.py`, `api/tests/integration/test_search_api.py`

**Interfaces:**
- Produces: `CorpusStore(root: Path)` loaded once at start-up with
  `collections() -> list[CollectionInfo]`, `clause(collection_id, clause_id, lang="tr") -> Clause | None`,
  `document(collection_id, doc_id, lang="tr") -> list[Clause]`, `clause_ids(collection_id) -> set[str]`;
  `ClauseView(clause_id, collection_id, doc_id, doc_title, heading, text, lang, version, valid_from, valid_to, translation_status, license, source_path, source_commit, source_url: str | None, document: list[ClauseInDoc], original: OriginalText | None)`
  with `ClauseInDoc(clause_id, heading, text)` and `OriginalText(lang, heading, text)`;
  `CompareRequest(collection_id, question: 1..500 chars, top_n: int = 3 (1..10), as_of: date | None)`;
  `CompareResponse(bm25: list[Hit], dense: list[Hit], hybrid: list[Hit], timings_ms: dict[str, float])`;
  routes of design section 9: `GET /api/collections`, `POST /api/search/compare`,
  `GET /api/clauses/{collection_id}/{clause_id:path}`.
- `source_url` for Clef is `https://github.com/clef/handbook/blob/<commit>/<url-quoted path>`; for Örnek Şirket it is `None`.

- [x] **Step 1: Write the failing tests**

```python
def test_store_links_reviewed_translation_to_original():
    store = CorpusStore(DATA)
    tr = store.clause("clef", "vacation-sick/vacation")
    en = store.clause("clef", "vacation-sick/vacation", lang="en")
    assert tr.translation_status == "reviewed" and "15 days" in en.text
    assert store.clause("ornek-sirket", "vacation-sick/vacation") is None
    assert [c.clause_id for c in store.document("ornek-sirket", "bordro")][0] == "bordro/erisim"

@pytest.mark.integration
async def test_collections_endpoint(client):
    body = (await client.get("/api/collections")).json()
    assert [c["id"] for c in body] == ["clef", "ornek-sirket"]
    assert body[1]["kind"] == "fictional" and len(body[1]["sample_questions"]) == 4

@pytest.mark.integration
async def test_compare_returns_three_rankings(client):
    r = await client.post("/api/search/compare", json={"collection_id": "ornek-sirket",
                                                       "question": "Promosyon ne zaman?"})
    body = r.json()
    assert r.status_code == 200 and len(body["dense"]) == 3 == len(body["hybrid"])
    assert 0 <= len(body["bm25"]) <= 3                  # BM25 returns only passages that match a term
    assert body["hybrid"][0]["rank"] == 1 and "heading" in body["hybrid"][0]

@pytest.mark.integration
async def test_clause_endpoint(client):
    r = await client.get("/api/clauses/clef/vacation-sick/vacation")
    body = r.json()
    assert body["original"]["lang"] == "en" and body["license"] == "CC0-1.0"
    assert body["source_url"].startswith("https://github.com/clef/handbook/blob/a9a576eb")
    assert len(body["document"]) == 4
    assert (await client.get("/api/clauses/ornek-sirket/yok/yok")).json()["code"] == "unknown_clause"

@pytest.mark.integration
@pytest.mark.parametrize("payload", [{"collection_id": "clef", "question": ""},
                                     {"collection_id": "clef", "question": "x" * 501},
                                     {"collection_id": "clef", "question": "x", "top_n": 11}])
async def test_compare_rejects_bad_input(client, payload):
    r = await client.post("/api/search/compare", json=payload)
    assert r.status_code == 422 and r.json()["code"] == "invalid_request"
```

- [x] **Step 2: Run, implement, run again.** Register an exception handler that turns
  FastAPI's `RequestValidationError` into a problem response with code
  `invalid_request`. Expected: all pass.
- [x] **Step 3: Commit.** `git commit -m "feat: add collections, clause and compare endpoints"`

---

### Task 5: Retrieval evaluation harness

**Files:**
- Create: `api/src/handbook_rag/eval/metrics.py`, `eval/runinfo.py`, `eval/retrieval_eval.py`, `eval/report.py`
- Modify: `cli.py` (commands `eval retrieval`, `eval report`); Create: `eval/TEST_RUNS.md`; Modify: `.gitignore` (`eval/runs/`)
- Test: `api/tests/unit/test_metrics.py`, `api/tests/unit/test_report.py`, `api/tests/integration/test_retrieval_eval.py`

**Interfaces:**
- Consumes: `SearchService`, `Question`, `load_questions`, `file_sha256`, `corpus_tree_sha256`.
- Produces:
  - `first_relevant_rank(retrieved: list[list[str]], gold: set[str]) -> int | None` (each inner list is one passage's clause IDs; 1-based);
    `hit_at(rank: int | None, k: int) -> bool`; `reciprocal_rank(rank: int | None, cutoff: int = 10) -> float`;
    `wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]`;
    `paired_counts(a: list[bool], b: list[bool]) -> tuple[int, int, int]` (only a, only b, same).
  - `RunInfo(date, commit, dirty: bool, corpus_sha256, questions_sha256, split, embed_model, embed_digest, llm_model, llm_digest, prompt_version, hardware, repeats)`;
    `async collect_run_info(settings, split: str, repeats: int = 1) -> RunInfo`
    (digests from Ollama's `GET /api/tags` at the base URL without `/v1`; `"unknown"` when the endpoint is not Ollama; hardware from the environment variable `HANDBOOK_HARDWARE`).
  - `RetrievalRow(question_id, collection, family, tags, method, rank: int | None, top_ids: list[str])`;
    `RetrievalReport(info: RunInfo, config: dict, rows: list[RetrievalRow])`;
    `async run_retrieval_eval(search, questions, *, methods=("bm25", "dense", "hybrid"), lang="tr", chunker="clause", depth=10) -> list[RetrievalRow]`.
    Questions without gold clauses are skipped. The search call passes `as_of=question.as_of`.
  - `render_retrieval_markdown(report: RetrievalReport) -> str`: run header; a table
    with one row per method (n, Hit@1, Hit@3 with count and Wilson interval, MRR@10);
    the same table per collection, per family and per tag; paired counts for each
    pair of methods at Hit@3; a list of questions every method missed.
  - CLI `handbook-rag eval retrieval --split dev|test [--final] [--lang tr] [--chunker clause] [--depth 10] --out <file.json>`
    and `handbook-rag eval report --in <file.json>`. `--split test` without `--final`
    exits with code 2 and the message `test split needs --final and a line in eval/TEST_RUNS.md`.
    With `--final` the command appends `| <date> | <commit> | retrieval | <out file> |` to `eval/TEST_RUNS.md`.

- [x] **Step 1: Write the failing metric tests**

```python
def test_first_relevant_rank_uses_any_overlapping_clause():
    assert first_relevant_rank([["a"], ["b", "c"], ["d"]], {"c"}) == 2
    assert first_relevant_rank([["a"]], {"z"}) is None

def test_hit_and_reciprocal_rank():
    assert hit_at(3, 3) and not hit_at(4, 3) and not hit_at(None, 3)
    assert reciprocal_rank(4) == 0.25 and reciprocal_rank(11) == 0.0 and reciprocal_rank(None) == 0.0

def test_wilson_interval_known_values():
    lo, hi = wilson_interval(8, 10)
    assert (round(lo, 3), round(hi, 3)) == (0.490, 0.943)
    assert wilson_interval(0, 0) == (0.0, 0.0)
    assert wilson_interval(10, 10)[1] == 1.0

def test_paired_counts():
    assert paired_counts([True, True, False, False], [True, False, True, False]) == (1, 1, 2)
```

- [x] **Step 2: Run, implement `metrics.py`, run again.** Expected: 4 passed.
- [x] **Step 3: Write the failing report and harness tests**

```python
def test_markdown_report_has_counts_intervals_and_misses():
    md = render_retrieval_markdown(make_report(rows=[
        row("q1", "bm25", 1), row("q1", "dense", None), row("q1", "hybrid", 2),
        row("q2", "bm25", None), row("q2", "dense", None), row("q2", "hybrid", None)]))
    assert "| bm25 | 2 | 1/2 (50.0%)" in md and "[9.5%, 90.5%]" in md
    assert "bm25 vs dense: 1 / 0 / 1" in md
    assert "Missed by every method" in md and "q2" in md and "q1" not in md.split("Missed by every method")[1]
    assert "commit" in md and "corpus" in md and "hardware" in md

@pytest.mark.integration
async def test_harness_scores_fixed_chunks_against_clause_gold(search):
    qs = [q for q in load_questions(DEV) if q.gold_clause_ids][:6]
    clause_rows = await run_retrieval_eval(search, qs, chunker="clause")
    fixed_rows = await run_retrieval_eval(search, qs, chunker="fixed")
    assert len(clause_rows) == len(fixed_rows) == 18
    assert all(r.rank is None or 1 <= r.rank <= 10 for r in clause_rows + fixed_rows)

def test_cli_refuses_test_split_without_final(run_cli):
    code, out = run_cli("eval", "retrieval", "--split", "test", "--out", "x.json")
    assert code == 2 and "needs --final" in out
```

- [x] **Step 4: Run, implement, run again.** Expected: all pass.
- [x] **Step 5: Commit.** `git commit -m "feat: retrieval evaluation harness with stamped reports"`

---

### Task 6: Dev-set experiments, decisions, test-set run

This task produces measurements and three ADRs. It runs on the owner's machine with
the real models. Set `HANDBOOK_HARDWARE="Ryzen 5 7500F, 32 GB, RTX 4070 SUPER 12 GB, Windows 11, Docker Desktop WSL2"`.

**Files:**
- Create: `scripts/experiments-m2.sh`, `scripts/experiments-m2.ps1`
- Create: `docs/results/data/*.json` (one file per run), `docs/results/M2-retrieval.md`
- Create: `docs/adr/0002-elasticsearch-and-app-side-fusion.md`, `docs/adr/0004-chunking.md`, `docs/adr/0005-embedding-model.md`
- Modify: `api/src/handbook_rag/config.py` (defaults, if the ADRs change them), `README.md`

**Decision rules, fixed before any run:**
- Compare configurations by hybrid Hit@3 on dev. A difference counts only when the
  paired counts show at least 3 net wins. Otherwise the configurations are "not
  separated" and the simpler one stays: `clause` chunker, the smaller embedding
  model, depth 20.
- `K_CONTEXT` is the smallest of 3, 5, 8 at which hybrid recall on dev stops
  improving by more than one question.

- [x] **Step 1: Write the experiment script.** It ingests and evaluates on dev:
  (a) `clause` and `fixed` chunkers with `bge-m3:567m`; (b) `clause` with
  `embeddinggemma:300m` (pull it first; check its tag and licence and add them to
  ADR 0000); (c) hybrid with `--depth 3`, `5`, `8` for recall at each context size,
  and candidate depth 10, 20, 50 through the `CANDIDATE_DEPTH` variable. Each run
  writes `docs/results/data/m2-dev-<name>.json`.
- [x] **Step 2: Run it** with the stack up
  (`docker compose --profile app up -d --wait`, host Ollama). Expected: seven JSON
  files and no errors. Render each with `handbook-rag eval report`.
- [x] **Step 3: Apply the decision rules and write the ADRs.** ADR 0004 (chunking)
  and ADR 0005 (embedding model) each state the question, the dev numbers with
  counts and intervals, the rule, the decision and what was not separated. ADR 0002
  records Elasticsearch as the single engine, fusion in application code with the
  reason from design section 7, the analyzer chain, and any `xfail` noted in
  `docs/progress.md` during M0 Task 3. Change the defaults in `config.py` when a
  decision differs from them.
- [x] **Step 4: Run the test set once for the chosen configuration,** then once each
  for the rejected chunker and the rejected embedder so the ablation table can be
  published:
  `handbook-rag eval retrieval --split test --final --out docs/results/data/m2-test-<name>.json`.
  Expected: three lines added to `eval/TEST_RUNS.md`.
- [x] **Step 5: Write `docs/results/M2-retrieval.md`.** Run header; the main table
  (three methods on test); slices by collection, family and tag; paired counts; the
  ablation table (chunker, embedder) on test; the dev numbers the decisions used;
  the list of questions every method missed with one line each on why. State the
  corpus size and that intervals are wide. Report what did not go as expected.
- [x] **Step 6: Pick the failing example for the README.** From the dev misses, choose
  one question where a method retrieved a plausible but wrong clause (a wrong
  version or a lexical trap). Save its three top-3 lists under the heading
  "Example: why <method> missed" in the results file. M3 adds the after state if a
  later change fixes it.
- [x] **Step 7: Update the README** Status row for M2 with a link to the results file.
- [x] **Step 8: Commit.** `git commit -m "docs: record retrieval experiments, decisions and test results"`

---

### Task 7: Cross-lingual experiment and rerank ablation

This task can be dropped without affecting M3 to M6. If it is dropped, write ADR 0012
as "not run" with the reason and remove the rerank row from the README plan.

**Files:**
- Create: `api/src/handbook_rag/eval/rerank.py`; Modify: `api/pyproject.toml` (optional group `rerank`: `sentence-transformers`), `cli.py` (`eval retrieval --rerank`)
- Test: `api/tests/unit/test_rerank.py`
- Create: `docs/adr/0012-rerank-ablation.md`; Modify: `docs/results/M2-retrieval.md`

**Interfaces:**
- Produces: `Scorer = Callable[[str, list[str]], list[float]]`;
  `rerank(query: str, hits: list[Hit], scorer: Scorer, top_n: int) -> list[Hit]`
  (stable for equal scores, ranks renumbered from 1);
  `load_cross_encoder(model: str = "BAAI/bge-reranker-v2-m3") -> Scorer`;
  CLI flag `--rerank` that retrieves hybrid at `candidate_depth`, reranks, and reports
  the method as `hybrid+rerank` next to the other three, with added latency p50 and p95.

- [x] **Step 1: Write the failing test** _(not run: rerank dropped, ADR 0012)_

```python
def test_rerank_reorders_and_renumbers():
    hits = [hit("a", rank=1), hit("b", rank=2), hit("c", rank=3)]
    scorer = lambda q, texts: [0.1, 0.9, 0.9]
    out = rerank("q", hits, scorer, top_n=2)
    assert [(h.passage_id, h.rank) for h in out] == [("b", 1), ("c", 2)]
```

- [x] **Step 2: Run, implement `rerank`, run again.** _(not run: rerank dropped, ADR 0012)_ Expected: 1 passed.
- [x] **Step 3: Run the cross-lingual experiment.** `handbook-rag ingest --lang en --chunker clause`,
  then evaluate the Clef questions of dev and test against it with a new CLI option
  `--index-lang en` (Turkish questions, English passages; gold IDs are shared for the
  reviewed set). BM25 is expected to find almost nothing; publish the number as it is.
- [x] **Step 4: Run the rerank ablation.** _(not run: rerank dropped, ADR 0012)_ Verify the model ID and licence on
  Hugging Face and add them to ADR 0000. `uv sync --group rerank`, then
  `handbook-rag eval retrieval --split dev --rerank --out docs/results/data/m2-dev-rerank.json`.
  If the install fails on Python 3.13 or the model does not fit beside the other
  models in 12 GB, stop here and record that in ADR 0012.
- [x] **Step 5: Decide by the rule and write ADR 0012.** Reranking enters the serving
  path only with at least 3 net wins at Hit@1 on dev and at most 300 ms added p95.
  Otherwise it stays an evaluation-only result. When it is adopted, open a follow-up
  task; this plan does not wire it into the API.
- [x] **Step 6: Add both result sections** to `docs/results/M2-retrieval.md` (test-set
  runs with `--final` for the published rows).
- [x] **Step 7: Commit.** `git commit -m "docs: add cross-lingual and rerank experiments"`
