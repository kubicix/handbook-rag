# ADR 0002: Elasticsearch as the single engine, fusion in application code

Status: accepted. Date: 2026-12-04.

## Context

The demo compares three retrieval methods on the same passages: BM25, dense kNN and a
hybrid of the two. Each method must apply the same filters (collection, `as_of` date,
restricted clauses), and the hybrid ranking must be explainable from the two rankings it
combines, because the UI shows all three side by side.

## Decision

**One engine.** Elasticsearch 9.5.7 holds one index per language, chunker and embedder
(`hb-{lang}-{chunker}-{embedder_slug}`). The same document carries the analysed `text`
field for BM25 and the `embedding` field (`dense_vector`, cosine) for kNN, so both methods
read the same passages, metadata and filters. There is no second vector store.

**One filter list.** `retrieval/filters.py` builds the filter list once:
`collection_id` always; with `as_of`, versioned passages whose validity interval does not
contain the date are dropped (open-ended bounds count as unbounded, unversioned passages
are kept); with `restrict_clause_ids`, only passages of those clauses remain. BM25 uses it
as the `bool` filter, dense as the top-level `knn.filter`.

**Fusion in Python.** Hybrid takes `CANDIDATE_DEPTH` hits (default 20) from BM25 and from
dense and fuses them with reciprocal rank fusion, `score = Σ 1 / (60 + rank)`, in
`retrieval/fusion.py`. Ties keep the order of first appearance, reading BM25 first. The
reasons, from design section 7: the demo shows the three rankings side by side, so the
hybrid list must be computable from the two lists the user sees; and application-side
fusion keeps the comparison independent of search-engine licence tiers. `search_all`
embeds the question once and runs the two engine queries concurrently.

**Analyzer chain.** Turkish indices analyse `text` with the custom analyzer `tr_policy`:
standard tokenizer, apostrophe filter, Turkish lowercase, Turkish stop words, Turkish
stemmer. The sub-field `text.folded` adds ASCII folding after lowercasing, so a question
typed without diacritics ("maas bordromu") still matches; BM25 is a `multi_match` of type
`most_fields` over both. English indices use the built-in `english` analyzer.

## Known limitation

The built-in Turkish stemmer does not unify `izinlerim` and `izin`: on `text` the first
becomes `izin` and the second becomes `iz` (the stemmer reads the bare noun as `iz` plus a
possessive suffix). The analyzer was not changed; the case is pinned by a strict `xfail`
in `api/tests/integration/test_analyzer.py`. Dense retrieval and `text.folded` are the
safety net. M2's dev runs do not isolate this case; it stays a known limitation.

## Observed in M2

On the dev set, hybrid did not beat dense alone at Hit@3 (`bge-m3:567m`, clause chunker:
dense 22/28, hybrid 20/28; paired 5 / 3 / 20, not separated). With `embeddinggemma:300m`
they tie on dev (dense 20/28, hybrid 20/28; paired 3 / 3 / 22). In the published configuration
(`bge-m3:567m`, `fixed`) they tie on dev (23/28 each) and dense leads on test (77/84
against 70/84; paired 10 / 3 / 71). The fusion design stays,
because the decision above rests on the side-by-side demo, not on a measured gain; the
results file reports the numbers as they are.

## Consequences

- Every query filters on `collection_id`; a test per method pins it.
- Changing the fusion constant or depth is a code and configuration change, not an
  engine reconfiguration.
- A re-ranker, if one is ever adopted, runs after fusion in the same process (ADR 0012).
