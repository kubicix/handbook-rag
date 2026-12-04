# ADR 0005: Embedding model, candidate depth and context size

Status: accepted. Date: 2026-12-04.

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

## Models

| Tag | Ollama ID | Digest | Size | Dimension | Licence |
|---|---|---|---|---|---|
| `bge-m3:567m` | 790764642607 | `7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab` | 1.2 GB, F16 | 1024 | MIT |
| `embeddinggemma:300m` | 85462619ee72 | `85462619ee721b466c5927d109d4cb765861907d5417b9109caebc4e614679f1` | 621 MB, BF16, 307.58M parameters, 2048-token context | 768 | Gemma Terms of Use (last modified 2025-03-24) |

**Prompt prefixes.** The EmbeddingGemma model card recommends task prompts (a query
prefix such as `task: search result | query: ` and a document prefix such as
`title: none | text: `). The Ollama image's template is the raw prompt (`{{ .Prompt }}`),
and this project's `Embedder` has one `embed` mode for passages and questions alike. The
model was therefore measured without those prefixes. If that handicaps it, the handicap
works against the model this ADR selects, not for it.

## Dev numbers

Dev split, 28 questions with gold clauses. Clause chunker, depth 10, candidate depth 20,
commit `e3c52d4`. Files: `docs/results/data/m2-dev-bge-clause.json`,
`m2-dev-gemma-clause.json`. Intervals are 95% Wilson.

| model | method | Hit@1 | Hit@3 | MRR@10 | Hit@10 |
|---|---|---|---|---:|---|
| bge-m3:567m | bm25 | 12/28 [26.5%, 60.9%] | 18/28 [45.8%, 79.3%] | 0.529 | 20/28 |
| bge-m3:567m | dense | 16/28 [39.1%, 73.5%] | 22/28 [60.5%, 89.8%] | 0.704 | 27/28 |
| bge-m3:567m | hybrid | 13/28 [29.5%, 64.2%] | 20/28 [52.9%, 84.7%] | 0.615 | 26/28 |
| embeddinggemma:300m | bm25 | 12/28 [26.5%, 60.9%] | 18/28 [45.8%, 79.3%] | 0.529 | 20/28 |
| embeddinggemma:300m | dense | 17/28 [42.4%, 76.4%] | 20/28 [52.9%, 84.7%] | 0.708 | 26/28 |
| embeddinggemma:300m | hybrid | 10/28 [20.7%, 54.2%] | 20/28 [52.9%, 84.7%] | 0.554 | 25/28 |

Hybrid Hit@3, paired by question: bge only 0, gemma only 0, same 28. Net wins: none.

Candidate depth (`bge-m3:567m`, clause, depth 10; files `m2-dev-bge-clause-cd10.json`,
`m2-dev-bge-clause.json`, `m2-dev-bge-clause-cd50.json`):

| candidate depth | hybrid Hit@3 | hybrid MRR@10 | hybrid Hit@10 | paired vs 20 (only 20 / only other / same) |
|---:|---|---:|---|---|
| 10 | 22/28 [60.5%, 89.8%] | 0.632 | 26/28 | 0 / 2 / 26 |
| 20 | 20/28 [52.9%, 84.7%] | 0.615 | 26/28 | — |
| 50 | 20/28 [52.9%, 84.7%] | 0.598 | 23/28 | 0 / 0 / 28 |

Candidate depth for the chosen model (`embeddinggemma:300m`, clause, depth 10; files
`m2-dev-gemma-clause-cd10.json`, `m2-dev-gemma-clause.json`, `m2-dev-gemma-clause-cd50.json`),
run after the model decision and before the test set:

| candidate depth | hybrid Hit@3 | hybrid MRR@10 | hybrid Hit@10 | paired vs 20 (only 20 / only other / same) |
|---:|---|---:|---|---|
| 10 | 22/28 [60.5%, 89.8%] | 0.562 | 26/28 | 0 / 2 / 26 |
| 20 | 20/28 [52.9%, 84.7%] | 0.554 | 25/28 | — |
| 50 | 20/28 [52.9%, 84.7%] | 0.544 | 24/28 | 0 / 0 / 28 |

Hybrid recall at context size, from the hybrid ranks of the depth-10 runs (fusion does
not depend on how many fused hits are kept; the separate `--depth 3/5/8` runs for
`bge-m3:567m` give the same counts: 20, 23, 25):

| model | Hit@3 | Hit@5 | Hit@8 |
|---|---|---|---|
| bge-m3:567m | 20/28 | 23/28 | 25/28 |
| embeddinggemma:300m | 20/28 | 23/28 | 24/28 |

## Decisions

1. **Embedding model: `embeddinggemma:300m`.** Not separated from `bge-m3:567m` (net 0;
   identical hybrid Hit@3 on every question), so the rule keeps the smaller model. It
   halves the download (621 MB against 1.2 GB) and uses 768-dimension vectors against
   1024. The default
   `EMBED_MODEL` changes in `config.py`, `.env.example` and `compose.yaml`.
2. **Candidate depth: 20.** With either model, depth 10 wins two questions and depth 50
   none; neither reaches 3 net wins, so the starting value stays.
3. **`K_CONTEXT`: 5.** For the chosen model, recall rises by 3 questions from 3 to 5 and
   by 1 from 5 to 8, so 5 is where it stops improving by more than one question. For
   `bge-m3:567m` the same rule would give 8 (5 to 8 adds 2). The default was already 5.

## What was not separated

- Dense alone: `bge-m3:567m` has the higher Hit@3 (22 against 20) and Hit@10 (27 against
  26); `embeddinggemma:300m` the higher Hit@1 (17 against 16). The rule is stated on
  hybrid, so these do not decide; they are in the results file.
- Hybrid Hit@1 is lower with `embeddinggemma:300m` (10 against 13). Hit@1 is not the
  decision metric; M3 measures whether it matters for answers.
- Candidate depth 10 against 20 differs by two questions in favour of 10.

The test set is run for both models once, after this decision, for the ablation table in
`docs/results/M2-retrieval.md`.
