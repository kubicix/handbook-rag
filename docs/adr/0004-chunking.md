# ADR 0004: Chunking

Status: accepted. Date: 2026-12-04. Revised the same day after a chunker defect was
found (see "History").

## Question

Should passages be whole clauses (`clause` chunker: one passage per clause, document
title and heading prepended) or fixed windows (`fixed`: 400 characters with 80 overlap)?
Both are scored against the same clause-level gold: a window counts as a hit when any
clause it overlaps by at least 50 characters is gold.

## Rule (fixed before any run, plan M2 Task 6)

Compare configurations by hybrid Hit@3 on dev. A difference counts only when the paired
counts show at least 3 net wins. Otherwise the configurations are "not separated" and the
simpler one stays: the `clause` chunker. The plan runs this comparison with
`bge-m3:567m`, before the embedding model is chosen (ADR 0005).

## Fixed windows stay inside one validity interval

A passage carries one validity interval (`version`, `valid_from`, `valid_to`), which the
`as_of` filter reads. The `fixed` chunker therefore first splits each document into runs
of consecutive clauses that share one interval (unversioned clauses form their own runs
and never share one with a versioned clause) and windows each run separately; passage IDs
`{doc_id}#f{n}` keep counting across the runs of a document. A window never crosses a
version boundary. This narrows design §7's "over the document body" and gives 346 fixed
passages for the Turkish corpus.

## Dev numbers

Dev split, 28 questions with gold clauses (of 32). Embedding model `bge-m3:567m`,
depth 10, candidate depth 20. Clause run: commit `e3c52d4`
(`docs/results/data/m2-dev-bge-clause.json`). Fixed run after the segment rule: commit
`d1056d9` (`m2-dev-bge-fixed.json`). Intervals are 95% Wilson.

| chunker | passages | method | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
|---|---:|---|---|---|---:|---|
| clause | 199 | bm25 | 12/28 [26.5%, 60.9%] | 18/28 [45.8%, 79.3%] | 0.529 | 20/28 |
| clause | 199 | dense | 16/28 [39.1%, 73.5%] | 22/28 [60.5%, 89.8%] | 0.704 | 27/28 |
| clause | 199 | hybrid | 13/28 [29.5%, 64.2%] | 20/28 [52.9%, 84.7%] | 0.615 | 26/28 |
| fixed | 346 | bm25 | 12/28 [26.5%, 60.9%] | 17/28 [42.4%, 76.4%] | 0.535 | 21/28 |
| fixed | 346 | dense | 21/28 [56.6%, 87.3%] | 23/28 [64.4%, 92.1%] | 0.804 | 27/28 |
| fixed | 346 | hybrid | 15/28 [35.8%, 70.5%] | 23/28 [64.4%, 92.1%] | 0.669 | 27/28 |

Hybrid Hit@3, paired by question (`handbook-rag eval compare`): clause only 0, fixed only
3, same 25. Net wins: fixed +3.

## Decision

Separated (net 3). **The `fixed` chunker is the default** (`CHUNKER=fixed`). The owner
confirmed applying the rule in the plan's order: the chunker is decided on `bge-m3:567m`,
then the embedding model on the winning chunker (ADR 0005).

## What else was measured

- With `embeddinggemma:300m` the same comparison goes the other way and is not separated:
  hybrid Hit@3 clause 20/28, fixed 18/28; paired clause only 3, fixed only 1, same 24
  (`m2-dev-gemma-clause.json`, `m2-dev-gemma-fixed.json`). At this sample size the chunker
  decision depends on the embedding model.
- A fixed window can carry two clauses, so one retrieved passage can name more than one
  clause ID. The answer pipeline (M3) cites clause IDs, not windows.

## History

The first version of this ADR (commit `9604749`) chose `clause`: hybrid Hit@3 was clause
20/28, fixed 22/28, paired 1 / 3 / 24, net fixed +2, not separated. Those fixed windows
were cut over the whole document body and could hold two versions of a clause while
carrying only the first one's interval. With an `as_of` in 2026 the 2026 daily meal
amount was unreachable (`os-dev-006`: no rank for any method with `fixed`, rank 1 with
`clause`), and with 2025 dates some windows holding the 2026 clause still counted. The
whole-branch review found it; the segment rule above fixes it. The pre-fix run files are
in the history at `9604749`, and the test-set runs made with the earlier configuration
stay logged in `eval/TEST_RUNS.md`.
