# ADR 0004: Chunking

Status: accepted. Date: 2026-12-04.

## Question

Should passages be whole clauses (`clause` chunker: one passage per clause, document
title and heading prepended) or fixed windows (`fixed`: 400 characters with 80 overlap
over the document body)? Both are scored against the same clause-level gold: a window
counts as a hit when any clause it overlaps by at least 50 characters is gold.

Windows never cross a version boundary. A passage carries one validity interval, so the
`fixed` chunker first splits each document into runs of consecutive clauses that share one
interval (unversioned clauses form their own runs) and windows each run separately; passage
IDs `{doc_id}#f{n}` keep counting across the runs of a document. This narrows design §7's
"over the document body". Before this rule, a window could hold the 2025 and 2026 clauses
of one family and carry only the 2025 interval, which hid the 2026 clause from `as_of`
filtering.

## Rule (fixed before any run, plan M2 Task 6)

Compare configurations by hybrid Hit@3 on dev. A difference counts only when the paired
counts show at least 3 net wins. Otherwise the configurations are "not separated" and the
simpler one stays: the `clause` chunker.

## Dev numbers

Dev split, 28 questions with gold clauses (of 32). Embedding model `bge-m3:567m`,
depth 10, candidate depth 20, commit `e3c52d4`. Files:
`docs/results/data/m2-dev-bge-clause.json` and `m2-dev-bge-fixed.json` (rendered `.md`
beside them). Intervals are 95% Wilson.

| chunker | passages | method | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
|---|---:|---|---|---|---:|---|
| clause | 199 | bm25 | 12/28 [26.5%, 60.9%] | 18/28 [45.8%, 79.3%] | 0.529 | 20/28 |
| clause | 199 | dense | 16/28 [39.1%, 73.5%] | 22/28 [60.5%, 89.8%] | 0.704 | 27/28 |
| clause | 199 | hybrid | 13/28 [29.5%, 64.2%] | 20/28 [52.9%, 84.7%] | 0.615 | 26/28 |
| fixed | 345 | bm25 | 12/28 [26.5%, 60.9%] | 16/28 [39.1%, 73.5%] | 0.518 | 20/28 |
| fixed | 345 | dense | 21/28 [56.6%, 87.3%] | 23/28 [64.4%, 92.1%] | 0.791 | 26/28 |
| fixed | 345 | hybrid | 15/28 [35.8%, 70.5%] | 22/28 [60.5%, 89.8%] | 0.651 | 26/28 |

Hybrid Hit@3, paired by question (`handbook-rag eval compare`): clause only 1, fixed only
3, same 24. Net wins: fixed +2.

After the embedding decision (ADR 0005), the chunker comparison was repeated with
`embeddinggemma:300m` before the test set (`m2-dev-gemma-clause.json`,
`m2-dev-gemma-fixed.json`): hybrid Hit@3 clause 20/28 [52.9%, 84.7%], fixed 18/28
[45.8%, 79.3%]; paired clause only 3, fixed only 1, same 24; net wins clause +2. Not
separated either way.

## Decision

Not separated (net 2 < 3 with `bge-m3:567m`, and net 2 the other way with
`embeddinggemma:300m`). The `clause` chunker stays the default.

## What was not separated

- With `bge-m3:567m`, hybrid Hit@3 favours `fixed` by two questions; with
  `embeddinggemma:300m`, `clause` by two. Both are inside the noise the rule allows
  for at n = 28.
- Dense Hit@1 favours `fixed` more clearly (21/28 against 16/28). The rule is stated on
  hybrid Hit@3, so this does not change the decision; it is published in the results
  file and is worth re-checking if the dev set grows.
- `clause` passages carry one clause each, so citations map one-to-one to passages; a
  window can span two clauses. That simplicity is why `clause` is the tie-breaker.

The test set is run for both chunkers once, after this decision, for the ablation table
in `docs/results/M2-retrieval.md`.
