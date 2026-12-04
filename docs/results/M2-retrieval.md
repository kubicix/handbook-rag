# M2 results: retrieval

Date: 2026-12-04. Branch `m2-retrieval`. Published configuration: `bge-m3:567m`,
`fixed` chunker, candidate depth 20, `K_CONTEXT` 3 (ADR 0004, ADR 0005). Its test-set
run and the ablation runs are logged in `eval/TEST_RUNS.md`. Raw files, one per run, are
in `docs/results/data/` (`.json` from `eval retrieval`, `.md` from `eval report`).

**Read the intervals.** The corpus is small and so are the sets: 84 scored test
questions and 28 scored dev questions (questions that expect only `no_basis` have no
gold clause and are not scored here: 4 on dev, 12 on test). Every count carries a 95% Wilson
interval, and most differences below sit well inside them. No result here is a pass or
fail criterion.

## Run header (published configuration, test)

- date: 2026-12-04
- commit: 2bfb2f59a909f36ad8483238a5778aed23c8a4d3
- corpus sha256: a315c6efff57a5a6cb52cd43fe5ea1ca8e5505d8cd2217b09587ad4599e2eb80
- questions sha256 (test): db34f5afae0e95e9b9db9bbd024d0de8d42ab1d9d28a82aa5203f33cc54615d6
- embedding model: bge-m3:567m (7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab)
- generation model: gemma4:12b (4eb23ef187e2c5462566d6a1d3bbbc2f1346d0b4327cbb66d58fffbcc9b2b05c)
- prompt version: p0
- hardware: Ryzen 5 7500F, 32 GB, RTX 4070 SUPER 12 GB, Windows 11, Docker Desktop WSL2
- repeats: 1
- lang: tr
- index_lang: tr
- chunker: fixed
- depth: 10
- candidate_depth: 20
- methods: ['bm25', 'dense', 'hybrid']
- questions in split: 96
- questions scored (with gold clauses): 84
- questions skipped (gold not in the English set): 0

The generation model and prompt version are stamped by the harness on every run; the
retrieval runs do not call the generation model.

Corpus: 199 Turkish clauses (Örnek Şirket 38, Clef 161, of which 38 are reviewed
translations and 123 machine translations; `docs/results/M1-corpus.md`). The `clause`
chunker gives 199 passages and the `fixed` chunker 346; 150 English Clef clauses for the
cross-lingual run.

## How the configuration was chosen

On dev only, by rules fixed before any run (plan M2 Task 6), in the plan's order: chunker
on `bge-m3:567m`, then the embedding model, candidate depth and `K_CONTEXT` on the chosen
chunker. A configuration counts as better only with at least 3 net wins in hybrid Hit@3
paired by question; otherwise the simpler or smaller option stays.

| comparison (a vs b), dev | Hit@3 a | Hit@3 b | only a / only b / same | separated |
|---|---|---|---|---|
| bge clause vs bge fixed | 20/28 | 23/28 | 0 / 3 / 25 | yes: fixed |
| bge fixed vs gemma fixed | 23/28 | 18/28 | 5 / 0 / 23 | yes: bge-m3 |
| bge fixed cd20 vs cd10 | 23/28 | 23/28 | 0 / 0 / 28 | no |
| bge fixed cd20 vs cd50 | 23/28 | 21/28 | 2 / 0 / 26 | no |

Hybrid recall on dev for `bge-m3:567m` with `fixed`: Hit@3 23, Hit@5 24, Hit@8 24, so
`K_CONTEXT` is 3. ADR 0002 records the engine and the fusion; ADR 0012 records that the
rerank ablation was not run.

## Main table: three methods on test

`bge-m3:567m`, fixed chunker, depth 10, candidate depth 20.

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 84 | 46/84 (54.8%) [44.1%, 65.0%] | 63/84 (75.0%) [64.8%, 83.0%] | 0.649 | 68/84 (81.0%) [71.3%, 87.9%] |
| dense | 84 | 65/84 (77.4%) [67.4%, 85.0%] | 77/84 (91.7%) [83.8%, 95.9%] | 0.853 | 83/84 (98.8%) [93.6%, 99.8%] |
| hybrid | 84 | 61/84 (72.6%) [62.3%, 81.0%] | 70/84 (83.3%) [73.9%, 89.8%] | 0.796 | 79/84 (94.0%) [86.8%, 97.4%] |

### Paired comparison at Hit@3

Format: only first / only second / same.

- bm25 vs dense: 3 / 17 / 64
- bm25 vs hybrid: 0 / 7 / 77
- dense vs hybrid: 10 / 3 / 71

## Slices (test, published configuration)

### By collection

#### clef

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 40 | 17/40 (42.5%) [28.5%, 57.8%] | 25/40 (62.5%) [47.0%, 75.8%] | 0.541 | 30/40 (75.0%) [59.8%, 85.8%] |
| dense | 40 | 24/40 (60.0%) [44.6%, 73.7%] | 34/40 (85.0%) [70.9%, 92.9%] | 0.739 | 39/40 (97.5%) [87.1%, 99.6%] |
| hybrid | 40 | 24/40 (60.0%) [44.6%, 73.7%] | 32/40 (80.0%) [65.2%, 89.5%] | 0.709 | 36/40 (90.0%) [76.9%, 96.0%] |

#### ornek-sirket

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 44 | 29/44 (65.9%) [51.1%, 78.1%] | 38/44 (86.4%) [73.3%, 93.6%] | 0.746 | 38/44 (86.4%) [73.3%, 93.6%] |
| dense | 44 | 41/44 (93.2%) [81.8%, 97.7%] | 43/44 (97.7%) [88.2%, 99.6%] | 0.956 | 44/44 (100.0%) [92.0%, 100.0%] |
| hybrid | 44 | 37/44 (84.1%) [70.6%, 92.1%] | 38/44 (86.4%) [73.3%, 93.6%] | 0.875 | 43/44 (97.7%) [88.2%, 99.6%] |

### By family

#### ambiguous

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 24 | 8/24 (33.3%) [18.0%, 53.3%] | 17/24 (70.8%) [50.8%, 85.1%] | 0.528 | 21/24 (87.5%) [69.0%, 95.7%] |
| dense | 24 | 14/24 (58.3%) [38.8%, 75.5%] | 20/24 (83.3%) [64.1%, 93.3%] | 0.710 | 23/24 (95.8%) [79.8%, 99.3%] |
| hybrid | 24 | 14/24 (58.3%) [38.8%, 75.5%] | 20/24 (83.3%) [64.1%, 93.3%] | 0.700 | 21/24 (87.5%) [69.0%, 95.7%] |

#### colloquial

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 24 | 7/24 (29.2%) [14.9%, 49.2%] | 11/24 (45.8%) [27.9%, 64.9%] | 0.366 | 12/24 (50.0%) [31.4%, 68.6%] |
| dense | 24 | 17/24 (70.8%) [50.8%, 85.1%] | 22/24 (91.7%) [74.2%, 97.7%] | 0.830 | 24/24 (100.0%) [86.2%, 100.0%] |
| hybrid | 24 | 13/24 (54.2%) [35.1%, 72.1%] | 15/24 (62.5%) [42.7%, 78.8%] | 0.642 | 22/24 (91.7%) [74.2%, 97.7%] |

#### direct

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 24 | 21/24 (87.5%) [69.0%, 95.7%] | 23/24 (95.8%) [79.8%, 99.3%] | 0.917 | 23/24 (95.8%) [79.8%, 99.3%] |
| dense | 24 | 22/24 (91.7%) [74.2%, 97.7%] | 23/24 (95.8%) [79.8%, 99.3%] | 0.946 | 24/24 (100.0%) [86.2%, 100.0%] |
| hybrid | 24 | 22/24 (91.7%) [74.2%, 97.7%] | 23/24 (95.8%) [79.8%, 99.3%] | 0.943 | 24/24 (100.0%) [86.2%, 100.0%] |

#### limits

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 12 | 10/12 (83.3%) [55.2%, 95.3%] | 12/12 (100.0%) [75.7%, 100.0%] | 0.917 | 12/12 (100.0%) [75.7%, 100.0%] |
| dense | 12 | 12/12 (100.0%) [75.7%, 100.0%] | 12/12 (100.0%) [75.7%, 100.0%] | 1.000 | 12/12 (100.0%) [75.7%, 100.0%] |
| hybrid | 12 | 12/12 (100.0%) [75.7%, 100.0%] | 12/12 (100.0%) [75.7%, 100.0%] | 1.000 | 12/12 (100.0%) [75.7%, 100.0%] |

### By tag

#### ascii

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 10 | 8/10 (80.0%) [49.0%, 94.3%] | 9/10 (90.0%) [59.6%, 98.2%] | 0.850 | 9/10 (90.0%) [59.6%, 98.2%] |
| dense | 10 | 8/10 (80.0%) [49.0%, 94.3%] | 10/10 (100.0%) [72.2%, 100.0%] | 0.900 | 10/10 (100.0%) [72.2%, 100.0%] |
| hybrid | 10 | 10/10 (100.0%) [72.2%, 100.0%] | 10/10 (100.0%) [72.2%, 100.0%] | 1.000 | 10/10 (100.0%) [72.2%, 100.0%] |

#### colloquial

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 24 | 7/24 (29.2%) [14.9%, 49.2%] | 11/24 (45.8%) [27.9%, 64.9%] | 0.366 | 12/24 (50.0%) [31.4%, 68.6%] |
| dense | 24 | 17/24 (70.8%) [50.8%, 85.1%] | 22/24 (91.7%) [74.2%, 97.7%] | 0.830 | 24/24 (100.0%) [86.2%, 100.0%] |
| hybrid | 24 | 13/24 (54.2%) [35.1%, 72.1%] | 15/24 (62.5%) [42.7%, 78.8%] | 0.642 | 22/24 (91.7%) [74.2%, 97.7%] |

#### cross_collection_trap

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 16 | 8/16 (50.0%) [28.0%, 72.0%] | 11/16 (68.8%) [44.4%, 85.8%] | 0.604 | 12/16 (75.0%) [50.5%, 89.8%] |
| dense | 16 | 12/16 (75.0%) [50.5%, 89.8%] | 15/16 (93.8%) [71.7%, 98.9%] | 0.846 | 16/16 (100.0%) [80.6%, 100.0%] |
| hybrid | 16 | 11/16 (68.8%) [44.4%, 85.8%] | 13/16 (81.2%) [57.0%, 93.4%] | 0.775 | 16/16 (100.0%) [80.6%, 100.0%] |

#### lexical_trap

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 12 | 8/12 (66.7%) [39.1%, 86.2%] | 12/12 (100.0%) [75.7%, 100.0%] | 0.819 | 12/12 (100.0%) [75.7%, 100.0%] |
| dense | 12 | 10/12 (83.3%) [55.2%, 95.3%] | 12/12 (100.0%) [75.7%, 100.0%] | 0.903 | 12/12 (100.0%) [75.7%, 100.0%] |
| hybrid | 12 | 10/12 (83.3%) [55.2%, 95.3%] | 12/12 (100.0%) [75.7%, 100.0%] | 0.903 | 12/12 (100.0%) [75.7%, 100.0%] |

#### versioned

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 12 | 9/12 (75.0%) [46.8%, 91.1%] | 10/12 (83.3%) [55.2%, 95.3%] | 0.778 | 10/12 (83.3%) [55.2%, 95.3%] |
| dense | 12 | 11/12 (91.7%) [64.6%, 98.5%] | 12/12 (100.0%) [75.7%, 100.0%] | 0.944 | 12/12 (100.0%) [75.7%, 100.0%] |
| hybrid | 12 | 10/12 (83.3%) [55.2%, 95.3%] | 10/12 (83.3%) [55.2%, 95.3%] | 0.845 | 11/12 (91.7%) [64.6%, 98.5%] |

## Ablation on test

Each block swaps one factor of the published configuration.

### Chunker: `clause` instead of `fixed` (`bge-m3:567m`; run at `e96695e`)

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 84 | 46/84 (54.8%) [44.1%, 65.0%] | 63/84 (75.0%) [64.8%, 83.0%] | 0.654 | 69/84 (82.1%) [72.6%, 88.9%] |
| dense | 84 | 65/84 (77.4%) [67.4%, 85.0%] | 74/84 (88.1%) [79.5%, 93.4%] | 0.838 | 82/84 (97.6%) [91.7%, 99.3%] |
| hybrid | 84 | 57/84 (67.9%) [57.3%, 76.9%] | 67/84 (79.8%) [70.0%, 87.0%] | 0.760 | 81/84 (96.4%) [90.0%, 98.8%] |

Hybrid Hit@3 paired against the published configuration (`handbook-rag eval compare`):
fixed only 3, clause only 0, same 81; net wins fixed +3.

### Embedder: `embeddinggemma:300m` instead of `bge-m3:567m` (`fixed`)

File `m2-test-gemma-fixed-segmented.json`.

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 84 | 46/84 (54.8%) [44.1%, 65.0%] | 63/84 (75.0%) [64.8%, 83.0%] | 0.649 | 68/84 (81.0%) [71.3%, 87.9%] |
| dense | 84 | 57/84 (67.9%) [57.3%, 76.9%] | 70/84 (83.3%) [73.9%, 89.8%] | 0.770 | 79/84 (94.0%) [86.8%, 97.4%] |
| hybrid | 84 | 61/84 (72.6%) [62.3%, 81.0%] | 70/84 (83.3%) [73.9%, 89.8%] | 0.792 | 79/84 (94.0%) [86.8%, 97.4%] |

Hybrid Hit@3 paired against the published configuration: bge only 2, gemma only 2, same
80; net wins none. Dense alone favours `bge-m3:567m` (Hit@3 77/84 against 70/84).

## Cross-lingual: Turkish questions, English passages

The Clef questions were run against the English Clef index (`--index-lang en`,
`bge-m3:567m`, `clause` chunker, 150 passages). The Clef English clauses share their IDs
with the Turkish ones, so every Clef question with gold is scored; the Örnek Şirket
questions have no English index and are skipped (the report labels them "gold not in the
English set": 14 on dev, 44 on test).

Dev (`m2-dev-xling.json`, 14 questions):

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 14 | 0/14 (0.0%) [0.0%, 21.5%] | 1/14 (7.1%) [1.3%, 31.5%] | 0.036 | 1/14 (7.1%) [1.3%, 31.5%] |
| dense | 14 | 9/14 (64.3%) [38.8%, 83.7%] | 12/14 (85.7%) [60.1%, 96.0%] | 0.744 | 14/14 (100.0%) [78.5%, 100.0%] |
| hybrid | 14 | 8/14 (57.1%) [32.6%, 78.6%] | 11/14 (78.6%) [52.4%, 92.4%] | 0.685 | 14/14 (100.0%) [78.5%, 100.0%] |

Test (`m2-test-xling.json`, 40 questions):

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 40 | 0/40 (0.0%) [0.0%, 8.8%] | 0/40 (0.0%) [0.0%, 8.8%] | 0.010 | 2/40 (5.0%) [1.4%, 16.5%] |
| dense | 40 | 28/40 (70.0%) [54.6%, 81.9%] | 33/40 (82.5%) [68.0%, 91.3%] | 0.787 | 39/40 (97.5%) [87.1%, 99.6%] |
| hybrid | 40 | 26/40 (65.0%) [49.5%, 77.9%] | 32/40 (80.0%) [65.2%, 89.5%] | 0.754 | 39/40 (97.5%) [87.1%, 99.6%] |

For reference, the same 40 Clef test questions against the Turkish index in the published
configuration (`fixed` chunker, so not a like-for-like chunker comparison): bm25 Hit@3
25/40, dense 34/40, hybrid 32/40. BM25 finds almost nothing across languages, as
expected; dense retrieval carries the cross-lingual case, and fusing it with BM25's mostly
wrong lists costs it little (hybrid Hit@3 32/40 against dense 33/40).

## Questions every method missed (test, published configuration)

- `clef-test-033` (clef, ambiguous): "Kullanmazsam hakkım yanar mı?" The question names
  no benefit; gold is spread over three clauses (learning budget, new-parent leave, sick
  leave), and the question expects a clarification rather than a direct answer.

## Example: why every method missed, before and after the fix

Dev question `os-dev-006` (ornek-sirket, direct, tag `versioned`): "Yılbaşı günü (1 Ocak
2026) ofisteydim, o gün için karta ne kadar yemek parası gelir?" `as_of` 2026-01-01.
Gold: `yemek/2026/gunluk-tutar`. Configuration: `bge-m3:567m`, `fixed`, candidate depth 20.

Before (commit `e3c52d4`, file at `9604749:docs/results/data/m2-dev-bge-fixed.json`): the
window `yemek#f0` held the 2025 amount, the 2026 amount and the usage clause, and carried
the 2025 interval. The `as_of` filter dropped it, so the 2026 amount was in no passage the
query could see. Every method put `yemek#f1` (only `yemek/kullanim`, plausible but without
the amount) first.

| method | rank of gold | top 3 |
|---|---|---|
| bm25 | not in top 10 | `yemek#f1`, `bordro#f1`, `uzaktan#f0` |
| dense | not in top 10 | `yemek#f1`, `masraf#f0`, `hastalik#f1` |
| hybrid | not in top 10 | `yemek#f1`, `bordro#f1`, `izin#f0` |

After (commit `d1056d9`, `m2-dev-bge-fixed.json`): windows stay inside one validity
interval (ADR 0004), so `yemek#f1` is now the 2026 amount alone, stamped 2026.

| method | rank of gold | top 3 |
|---|---|---|
| bm25 | 1 | `yemek#f1`, `egitim#f1`, `yemek#f2` |
| dense | 1 | `yemek#f1`, `yemek#f2`, `egitim#f1` |
| hybrid | 1 | `yemek#f1`, `egitim#f1`, `yemek#f2` |

## What did not go as expected

- **The configuration changed after a defect, and after the test set had been run.** The
  first decision (`embeddinggemma:300m`, `clause`, `K_CONTEXT` 5) was made on dev with
  fixed windows that could span two versions of a clause. The whole-branch review found
  the defect; after the fix the dev comparison separated in favour of `fixed`, and the
  owner chose to apply the rule in the plan's order. By then three test-set runs of the
  earlier configuration had been made (`e96695e`, logged in `eval/TEST_RUNS.md`; files
  `m2-test-gemma-clause.json`, `m2-test-gemma-fixed.json` with the defective windows,
  `m2-test-bge-clause.json`). The new decision rests on dev numbers only, but the earlier
  test results had been seen; that is stated here rather than hidden.
- **Hybrid did not beat dense.** On test, dense has the higher Hit@3 (77/84 against
  70/84; paired dense only 10, hybrid only 3). On dev they tie with the published
  configuration (23/28 each). Hybrid stays the method the answer pipeline is planned
  around because of the side-by-side demo (ADR 0002); M3 measures answers, not only
  retrieval.
- **The chunker decision depends on the embedder at this sample size.** With
  `embeddinggemma:300m` the dev comparison went the other way (clause +2, not
  separated; ADR 0004).
- **Embedder on test:** hybrid ties (70/84 each) although dev separated them by 5 net
  wins. `embeddinggemma:300m` was measured without the query and document prompts its
  model card recommends (ADR 0005).
- The Turkish stemmer limitation (`izinlerim` against `izin`, ADR 0002) is not isolated
  by these sets.
