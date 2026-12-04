# M2 results: retrieval

Date: 2026-12-04. Branch `m2-retrieval`. All test-set runs: commit `e96695e`, each run
once with `--final` and logged in `eval/TEST_RUNS.md`. Dev runs: commit `e3c52d4`
(eight runs) and `71b43b5` (three confirmation runs). Raw files, one per run, are in
`docs/results/data/` (`.json` from `eval retrieval`, `.md` from `eval report`).

**Read the intervals.** The corpus is small and so are the sets: 84 scored test
questions and 28 scored dev questions (questions that expect `personal_record` or
`no_basis` have no gold clause and are not scored here). Every count carries a 95% Wilson
interval, and most differences below sit well inside them. No result here is a pass or
fail criterion.

## Run header (chosen configuration, test)

- date: 2026-12-04
- commit: e96695e466269092b4d26c79c62e22014f7ee83d
- corpus sha256: a315c6efff57a5a6cb52cd43fe5ea1ca8e5505d8cd2217b09587ad4599e2eb80
- questions sha256 (test): db34f5afae0e95e9b9db9bbd024d0de8d42ab1d9d28a82aa5203f33cc54615d6
- embedding model: embeddinggemma:300m (85462619ee721b466c5927d109d4cb765861907d5417b9109caebc4e614679f1)
- generation model: gemma4:12b (4eb23ef187e2c5462566d6a1d3bbbc2f1346d0b4327cbb66d58fffbcc9b2b05c)
- prompt version: p0
- hardware: Ryzen 5 7500F, 32 GB, RTX 4070 SUPER 12 GB, Windows 11, Docker Desktop WSL2
- repeats: 1
- lang: tr
- chunker: clause
- depth: 10
- candidate_depth: 20
- methods: ['bm25', 'dense', 'hybrid']
- questions in split: 96
- questions scored (with gold clauses): 84

The generation model and prompt version are stamped by the harness on every run; the
retrieval runs do not call the generation model.

Corpus: 199 Turkish passages from the `clause` chunker (Örnek Şirket 38 clauses, Clef 161
Turkish clauses of which 38 are reviewed translations and 123 machine translations),
345 from the `fixed` chunker. The Clef Turkish text is mostly machine-translated
(`docs/results/M1-corpus.md`).

## Configuration and how it was chosen

Chosen on dev only, by rules fixed before any run (plan M2 Task 6), recorded in ADR 0004
and ADR 0005: `clause` chunker, `embeddinggemma:300m`, candidate depth 20,
`K_CONTEXT` 5. No comparison on dev reached the 3 net wins the rule needs, so every
choice fell to the simpler or smaller option. ADR 0002 records the engine and the fusion.

## Main table: three methods on test

`embeddinggemma:300m`, clause chunker, depth 10, candidate depth 20.

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 84 | 46/84 (54.8%) [44.1%, 65.0%] | 63/84 (75.0%) [64.8%, 83.0%] | 0.654 | 69/84 (82.1%) [72.6%, 88.9%] |
| dense | 84 | 58/84 (69.0%) [58.5%, 77.9%] | 72/84 (85.7%) [76.7%, 91.6%] | 0.776 | 78/84 (92.9%) [85.3%, 96.7%] |
| hybrid | 84 | 60/84 (71.4%) [61.0%, 80.0%] | 67/84 (79.8%) [70.0%, 87.0%] | 0.775 | 77/84 (91.7%) [83.8%, 95.9%] |

### Paired comparison at Hit@3

Format: only first / only second / same.

- bm25 vs dense: 3 / 12 / 69
- bm25 vs hybrid: 3 / 7 / 74
- dense vs hybrid: 6 / 1 / 77

## Slices (test, chosen configuration)

### By collection

#### clef

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 40 | 19/40 (47.5%) [32.9%, 62.5%] | 26/40 (65.0%) [49.5%, 77.9%] | 0.581 | 32/40 (80.0%) [65.2%, 89.5%] |
| dense | 40 | 21/40 (52.5%) [37.5%, 67.1%] | 33/40 (82.5%) [68.0%, 91.3%] | 0.662 | 35/40 (87.5%) [73.9%, 94.5%] |
| hybrid | 40 | 25/40 (62.5%) [47.0%, 75.8%] | 29/40 (72.5%) [57.2%, 83.9%] | 0.700 | 35/40 (87.5%) [73.9%, 94.5%] |

#### ornek-sirket

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 44 | 27/44 (61.4%) [46.6%, 74.3%] | 37/44 (84.1%) [70.6%, 92.1%] | 0.720 | 37/44 (84.1%) [70.6%, 92.1%] |
| dense | 44 | 37/44 (84.1%) [70.6%, 92.1%] | 39/44 (88.6%) [76.0%, 95.0%] | 0.879 | 43/44 (97.7%) [88.2%, 99.6%] |
| hybrid | 44 | 35/44 (79.5%) [65.5%, 88.8%] | 38/44 (86.4%) [73.3%, 93.6%] | 0.843 | 42/44 (95.5%) [84.9%, 98.7%] |

### By family

#### ambiguous

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 24 | 11/24 (45.8%) [27.9%, 64.9%] | 16/24 (66.7%) [46.7%, 82.0%] | 0.580 | 20/24 (83.3%) [64.1%, 93.3%] |
| dense | 24 | 14/24 (58.3%) [38.8%, 75.5%] | 19/24 (79.2%) [59.5%, 90.8%] | 0.672 | 21/24 (87.5%) [69.0%, 95.7%] |
| hybrid | 24 | 15/24 (62.5%) [42.7%, 78.8%] | 17/24 (70.8%) [50.8%, 85.1%] | 0.692 | 21/24 (87.5%) [69.0%, 95.7%] |

#### colloquial

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 24 | 8/24 (33.3%) [18.0%, 53.3%] | 12/24 (50.0%) [31.4%, 68.6%] | 0.417 | 13/24 (54.2%) [35.1%, 72.1%] |
| dense | 24 | 15/24 (62.5%) [42.7%, 78.8%] | 19/24 (79.2%) [59.5%, 90.8%] | 0.733 | 22/24 (91.7%) [74.2%, 97.7%] |
| hybrid | 24 | 13/24 (54.2%) [35.1%, 72.1%] | 15/24 (62.5%) [42.7%, 78.8%] | 0.614 | 20/24 (83.3%) [64.1%, 93.3%] |

#### direct

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 24 | 17/24 (70.8%) [50.8%, 85.1%] | 23/24 (95.8%) [79.8%, 99.3%] | 0.833 | 24/24 (100.0%) [86.2%, 100.0%] |
| dense | 24 | 23/24 (95.8%) [79.8%, 99.3%] | 24/24 (100.0%) [86.2%, 100.0%] | 0.979 | 24/24 (100.0%) [86.2%, 100.0%] |
| hybrid | 24 | 22/24 (91.7%) [74.2%, 97.7%] | 24/24 (100.0%) [86.2%, 100.0%] | 0.958 | 24/24 (100.0%) [86.2%, 100.0%] |

#### limits

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 12 | 10/12 (83.3%) [55.2%, 95.3%] | 12/12 (100.0%) [75.7%, 100.0%] | 0.917 | 12/12 (100.0%) [75.7%, 100.0%] |
| dense | 12 | 6/12 (50.0%) [25.4%, 74.6%] | 10/12 (83.3%) [55.2%, 95.3%] | 0.660 | 11/12 (91.7%) [64.6%, 98.5%] |
| hybrid | 12 | 10/12 (83.3%) [55.2%, 95.3%] | 11/12 (91.7%) [64.6%, 98.5%] | 0.896 | 12/12 (100.0%) [75.7%, 100.0%] |

### By tag

#### ascii

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 10 | 8/10 (80.0%) [49.0%, 94.3%] | 9/10 (90.0%) [59.6%, 98.2%] | 0.850 | 9/10 (90.0%) [59.6%, 98.2%] |
| dense | 10 | 7/10 (70.0%) [39.7%, 89.2%] | 8/10 (80.0%) [49.0%, 94.3%] | 0.758 | 9/10 (90.0%) [59.6%, 98.2%] |
| hybrid | 10 | 7/10 (70.0%) [39.7%, 89.2%] | 8/10 (80.0%) [49.0%, 94.3%] | 0.792 | 10/10 (100.0%) [72.2%, 100.0%] |

#### colloquial

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 24 | 8/24 (33.3%) [18.0%, 53.3%] | 12/24 (50.0%) [31.4%, 68.6%] | 0.417 | 13/24 (54.2%) [35.1%, 72.1%] |
| dense | 24 | 15/24 (62.5%) [42.7%, 78.8%] | 19/24 (79.2%) [59.5%, 90.8%] | 0.733 | 22/24 (91.7%) [74.2%, 97.7%] |
| hybrid | 24 | 13/24 (54.2%) [35.1%, 72.1%] | 15/24 (62.5%) [42.7%, 78.8%] | 0.614 | 20/24 (83.3%) [64.1%, 93.3%] |

#### cross_collection_trap

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 16 | 7/16 (43.8%) [23.1%, 66.8%] | 11/16 (68.8%) [44.4%, 85.8%] | 0.557 | 12/16 (75.0%) [50.5%, 89.8%] |
| dense | 16 | 12/16 (75.0%) [50.5%, 89.8%] | 15/16 (93.8%) [71.7%, 98.9%] | 0.846 | 16/16 (100.0%) [80.6%, 100.0%] |
| hybrid | 16 | 11/16 (68.8%) [44.4%, 85.8%] | 12/16 (75.0%) [50.5%, 89.8%] | 0.740 | 15/16 (93.8%) [71.7%, 98.9%] |

#### lexical_trap

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 12 | 7/12 (58.3%) [32.0%, 80.7%] | 11/12 (91.7%) [64.6%, 98.5%] | 0.736 | 11/12 (91.7%) [64.6%, 98.5%] |
| dense | 12 | 11/12 (91.7%) [64.6%, 98.5%] | 12/12 (100.0%) [75.7%, 100.0%] | 0.944 | 12/12 (100.0%) [75.7%, 100.0%] |
| hybrid | 12 | 9/12 (75.0%) [46.8%, 91.1%] | 10/12 (83.3%) [55.2%, 95.3%] | 0.819 | 12/12 (100.0%) [75.7%, 100.0%] |

#### versioned

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 12 | 8/12 (66.7%) [39.1%, 86.2%] | 10/12 (83.3%) [55.2%, 95.3%] | 0.736 | 10/12 (83.3%) [55.2%, 95.3%] |
| dense | 12 | 10/12 (83.3%) [55.2%, 95.3%] | 10/12 (83.3%) [55.2%, 95.3%] | 0.850 | 11/12 (91.7%) [64.6%, 98.5%] |
| hybrid | 12 | 10/12 (83.3%) [55.2%, 95.3%] | 10/12 (83.3%) [55.2%, 95.3%] | 0.845 | 11/12 (91.7%) [64.6%, 98.5%] |

## Ablation on test

Each row swaps one factor of the chosen configuration. Runs logged in `eval/TEST_RUNS.md`.

### Chunker: `fixed` instead of `clause` (`embeddinggemma:300m`)

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 84 | 47/84 (56.0%) [45.3%, 66.1%] | 61/84 (72.6%) [62.3%, 81.0%] | 0.652 | 68/84 (81.0%) [71.3%, 87.9%] |
| dense | 84 | 57/84 (67.9%) [57.3%, 76.9%] | 70/84 (83.3%) [73.9%, 89.8%] | 0.772 | 79/84 (94.0%) [86.8%, 97.4%] |
| hybrid | 84 | 59/84 (70.2%) [59.8%, 79.0%] | 70/84 (83.3%) [73.9%, 89.8%] | 0.778 | 79/84 (94.0%) [86.8%, 97.4%] |

Hybrid Hit@3 paired against the chosen configuration (`handbook-rag eval compare`):
clause only 3, fixed only 6, same 75; net wins fixed +3.

### Embedder: `bge-m3:567m` instead of `embeddinggemma:300m` (clause)

| method | n | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
| --- | ---: | --- | --- | ---: | --- |
| bm25 | 84 | 46/84 (54.8%) [44.1%, 65.0%] | 63/84 (75.0%) [64.8%, 83.0%] | 0.654 | 69/84 (82.1%) [72.6%, 88.9%] |
| dense | 84 | 65/84 (77.4%) [67.4%, 85.0%] | 74/84 (88.1%) [79.5%, 93.4%] | 0.838 | 82/84 (97.6%) [91.7%, 99.3%] |
| hybrid | 84 | 57/84 (67.9%) [57.3%, 76.9%] | 67/84 (79.8%) [70.0%, 87.0%] | 0.760 | 81/84 (96.4%) [90.0%, 98.8%] |

Hybrid Hit@3 paired against the chosen configuration: gemma only 2, bge only 2, same 80;
net wins none.

## Dev numbers the decisions used

Hybrid Hit@3, 28 scored dev questions. Full tables in ADR 0004 and ADR 0005.

| comparison (a vs b) | Hit@3 a | Hit@3 b | only a / only b / same | separated |
|---|---|---|---|---|
| bge clause vs bge fixed | 20/28 | 22/28 | 1 / 3 / 24 | no |
| bge clause vs gemma clause | 20/28 | 20/28 | 0 / 0 / 28 | no |
| bge cd20 vs bge cd10 | 20/28 | 22/28 | 0 / 2 / 26 | no |
| bge cd20 vs bge cd50 | 20/28 | 20/28 | 0 / 0 / 28 | no |
| gemma clause vs gemma fixed | 20/28 | 18/28 | 3 / 1 / 24 | no |
| gemma cd20 vs gemma cd10 | 20/28 | 22/28 | 0 / 2 / 26 | no |
| gemma cd20 vs gemma cd50 | 20/28 | 20/28 | 0 / 0 / 28 | no |

Hybrid recall at context size on dev (`embeddinggemma:300m`): Hit@3 20, Hit@5 23,
Hit@8 24, so `K_CONTEXT` is 5. With `bge-m3:567m` the same rule gives 8 (20, 23, 25).

## Questions every method missed (test, chosen configuration)

- `os-test-034` (ornek-sirket, ambiguous; tag versioned): "12 Aralık'ta parasını ödediğim
  yazılım kursunun ne kadarını şirket öder?" The question gives a day without a year, so
  `as_of` is empty and the expected kind is `clarify`. Gold: both training-limit versions.
  The question says "yazılım kursu" and "ödedim", the clauses "eğitim desteği" and "üst
  sınır". BM25 and hybrid ranked expense and payment clauses first
  (`masraf/onay-limitleri`, `referans/odeme-kosulu`); dense ranked `bordro/odeme-gunu`
  first and `egitim/uygun-harcamalar`, a clause of the gold document, at 2.
- `clef-test-013` (clef, colloquial): renting a desk in a shared office. Gold
  `working-remotely/coworking-subsidy`; every method put `working-remotely/scope` first,
  the right document but not the clause.
- `clef-test-021` (clef, colloquial): a manager's talk after two weeks of working from
  another city. Gold `working-remotely/retrospectives`; the methods returned
  `working-remotely/extended-approval` and `one-on-ones/p2`, neighbouring topics.
- `clef-test-033` (clef): "Kullanmazsam hakkım yanar mı?" The question names no benefit;
  gold is spread over three clauses (learning budget, new-parent leave, sick leave) and
  the top hits were unrelated (`employee-privacy/p8`, `policy-changes/p2-3`).

## Example: why hybrid missed

Dev question `os-dev-010` (ornek-sirket, colloquial, cross-collection trap): "Evden ne
sıklıkla iş yapabilirim, bir sınırı var mı?" Gold: `uzaktan/gun-sayisi`.
Configuration: `embeddinggemma:300m`, clause, candidate depth 20
(`m2-dev-gemma-clause.json`).

| method | rank of gold | top 3 |
|---|---|---|
| bm25 | not in top 10 | `egitim/2025/limit`, `egitim/2026/limit`, `hastalik/ucret` |
| dense | 2 | `uzaktan/yurtdisi`, `uzaktan/gun-sayisi`, `fazla-mesai/onay` |
| hybrid | not in top 10 | `fazla-mesai/onay`, `egitim/2026/limit`, `uzaktan/ekipman` |

A lexical trap: "sınır" matches the training-limit clauses ("üst sınır"), so BM25 ranks
both training versions first and never retrieves the gold clause. In the fused list the
gold clause scores only from its dense rank 2, while clauses that both methods rank
lower collect two terms, and the gold clause falls out of the hybrid top 10. M3 adds
the after state here if a later change fixes it.

## What did not go as expected

- **Hybrid did not beat dense.** On test, dense has the higher Hit@3 (72/84 against
  67/84; paired dense only 6, hybrid only 1). On dev it held for `bge-m3:567m` (dense 22/28,
  hybrid 20/28; paired 5 / 3 / 20), while for `embeddinggemma:300m` dense and hybrid tie on
  dev (20/28 each; paired 3 / 3 / 22). Hybrid is still the method the answer pipeline is
  planned around; M3 measures answers, not only retrieval.
- **On test, `fixed` beat `clause` by 3 net wins** at hybrid Hit@3, which would count as
  separated under the dev rule. On dev the chunkers were not separated in either
  direction. The decision was made on dev and stands; the test result is published as it
  is and is a reason to revisit chunking with a larger dev set.
- **`bge-m3:567m` dense is stronger on test** (Hit@1 65/84 against 58/84, Hit@3 74/84
  against 72/84), while hybrid Hit@3 ties (67/84 each). The embedder rule was stated on
  hybrid, so `embeddinggemma:300m` stays. It was measured without the query and document
  prompts its model card recommends (ADR 0005).
- The Turkish stemmer limitation (`izinlerim` against `izin`, ADR 0002) is not isolated
  by these sets.
