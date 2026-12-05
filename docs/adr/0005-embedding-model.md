# ADR 0005: Embedding model, candidate depth and context size

Status: accepted. Date: 2026-12-04. Revised the same day after the chunker decision
changed (ADR 0004, "History").

## Questions

1. Which local embedding model: `bge-m3:567m` (the starting default) or
   `embeddinggemma:300m` (smaller)?
2. Candidate depth for hybrid fusion: 10, 20 or 50 hits from each method?
3. Context size `K_CONTEXT`: 3, 5 or 8 passages in the prompt?

## Rules (fixed before any run, plan M2 Task 6)

- Compare configurations by hybrid Hit@3 on dev. A difference counts only when the
  paired counts show at least 3 net wins. Otherwise the configurations are "not
  separated" and the simpler one stays: the smaller embedding model, depth 20.
- `K_CONTEXT` is the smallest of 3, 5, 8 at which hybrid recall on dev stops improving
  by more than one question.

All three are decided on the chunker chosen in ADR 0004 (`fixed`).

## Models

| Tag | Ollama ID | Digest | Size | Dimension | Licence |
|---|---|---|---|---|---|
| `bge-m3:567m` | 790764642607 | `7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab` | 1.2 GB, F16 | 1024 | MIT |
| `embeddinggemma:300m` | 85462619ee72 | `85462619ee721b466c5927d109d4cb765861907d5417b9109caebc4e614679f1` | 621 MB, BF16, 307.58M parameters, 2048-token context | 768 | Gemma Terms of Use (last modified 2025-03-24) |

**Prompt prefixes.** The EmbeddingGemma model card recommends task prompts (a query
prefix such as `task: search result | query: ` and a document prefix such as
`title: none | text: `). The Ollama image's template is the raw prompt (`{{ .Prompt }}`),
and this project's `Embedder` has one `embed` mode for passages and questions alike. The
model was measured without those prefixes, which may understate it.

## Dev numbers

Dev split, 28 questions with gold clauses. Fixed chunker (346 passages), depth 10,
candidate depth 20, commit `d1056d9`. Files: `docs/results/data/m2-dev-bge-fixed.json`,
`m2-dev-gemma-fixed.json`. Intervals are 95% Wilson.

| model | method | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
|---|---|---|---|---:|---|
| bge-m3:567m | bm25 | 12/28 [26.5%, 60.9%] | 17/28 [42.4%, 76.4%] | 0.535 | 21/28 |
| bge-m3:567m | dense | 21/28 [56.6%, 87.3%] | 23/28 [64.4%, 92.1%] | 0.804 | 27/28 |
| bge-m3:567m | hybrid | 15/28 [35.8%, 70.5%] | 23/28 [64.4%, 92.1%] | 0.669 | 27/28 |
| embeddinggemma:300m | bm25 | 12/28 [26.5%, 60.9%] | 17/28 [42.4%, 76.4%] | 0.535 | 21/28 |
| embeddinggemma:300m | dense | 16/28 [39.1%, 73.5%] | 23/28 [64.4%, 92.1%] | 0.726 | 28/28 |
| embeddinggemma:300m | hybrid | 12/28 [26.5%, 60.9%] | 18/28 [45.8%, 79.3%] | 0.588 | 28/28 |

Hybrid Hit@3, paired by question: bge only 5, gemma only 0, same 23. Net wins: bge +5.

Candidate depth (`bge-m3:567m`, fixed, depth 10; files `m2-dev-bge-fixed-cd10.json`,
`m2-dev-bge-fixed.json`, `m2-dev-bge-fixed-cd50.json`):

| candidate depth | hybrid Hit@3 | hybrid MRR@10 | hybrid Hit@10 | paired vs 20 (only 20 / only other / same) |
|---:|---|---:|---|---|
| 10 | 23/28 [64.4%, 92.1%] | 0.690 | 27/28 | 0 / 0 / 28 |
| 20 | 23/28 [64.4%, 92.1%] | 0.669 | 27/28 | — |
| 50 | 21/28 [56.6%, 87.3%] | 0.649 | 25/28 | 2 / 0 / 26 |

Hybrid recall at context size, from the hybrid ranks of the depth-10 runs (fusion does
not depend on how many fused hits are kept; for the clause chunker the separate
`--depth 3/5/8` runs gave question-for-question the same counts):

| model (fixed) | Hit@3 | Hit@5 | Hit@8 |
|---|---|---|---|
| bge-m3:567m | 23/28 | 24/28 | 24/28 |
| embeddinggemma:300m | 18/28 | 24/28 | 26/28 |

## Decisions

1. **Embedding model: `bge-m3:567m`.** Separated from `embeddinggemma:300m` on the fixed
   chunker (net 5). The default `EMBED_MODEL` stays `bge-m3:567m`.
2. **Candidate depth: 20.** Depth 10 ties; depth 50 loses two questions. Not separated,
   so the starting value stays.
3. **`K_CONTEXT`: 3.** Recall rises by one question from 3 to 5 and not at all from 5 to
   8, so it stops improving by more than one question at 3. The default changes from 5
   to 3. Fixed windows are about 400 characters, so three of them are shorter than three
   clauses usually are.

   **Superseded for answers by M3 (ADR 0006):** measured on answer quality instead of
   retrieval recall, `K_CONTEXT` 5 was not worse than 3, 4 or 6 (27/32 right kinds on dev
   against 25, 25 and 26, prompt p4, one repeat; the gap is within run-to-run variation,
   ADR 0006) and was chosen. The default is now 5.

## What was not separated

- Candidate depth 10 against 20 on the fixed chunker (identical hybrid Hit@3 per
  question).
- On the clause chunker, before the chunker decision changed, the two models were not
  separated (hybrid Hit@3 20/28 each, paired 0 / 0 / 28; `m2-dev-bge-clause.json`,
  `m2-dev-gemma-clause.json`) and candidate depth 10, 20 and 50 were not separated for
  either model.

## History

The first version of this ADR (commit `9604749`) was decided on the clause chunker and
chose `embeddinggemma:300m` (not separated, smaller model), candidate depth 20 and
`K_CONTEXT` 5. When the chunker defect in ADR 0004 was fixed, the chunker decision moved
to `fixed`, and the owner confirmed re-deciding these three on it. The test-set runs made
with the earlier configuration stay logged in `eval/TEST_RUNS.md`.
