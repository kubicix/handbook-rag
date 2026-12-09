# Prompt log

Every prompt change is run on the dev set (32 questions, one repeat, temperature 0, seed 7)
and judged by kind accuracy first, then the `must_not_match` pass count, then the
`must_include` pass count. A change is kept only when it helps by that order. Iteration stops
after two consecutive changes that do not help. The test set was not opened during this log.

Setup for every row: `gemma4:12b` with thinking off (`LLM_REASONING_EFFORT=none`, ADR 0009),
`bge-m3:567m`, hybrid retrieval, fixed chunker, `K_CONTEXT` 3, trigger rank 2. Results files
are `docs/results/data/m3-dev-<version>.json` with a rendered `.md` beside each.

| Version | Change | Kind | must_not_match | must_include | Kept |
|---|---|---:|---:|---:|---|
| p1 | Baseline: eleven numbered rules (design section 8) | 21/32 | 31/31 | 23/31 | baseline |
| p2 | `clarify`: leave `answer_text` and `citations` empty; the IDs go only in the options | 22/32 | 29/29 | 21/29 | yes |
| p3 | `personal_record` defined by the employee's own data (balance, pay, deductions, days used), even when the passages state the general rule | 24/32 | 29/29 | 21/29 | yes |
| p4 | A question about the entitlement every employee has is `answer`, not `personal_record` | 25/32 | 29/29 | 22/29 | yes |
| p5 | A word naming two things covered by different passages is two readings (with a worked example) | 23/32 | 27/27 | 20/27 | no |
| p6 | p4 plus: before `no_basis`, check whether two passages answer different meanings | 25/32 | 29/29 | 22/29 | no (tie) |

From p2 on, `must_include` and `must_not_match` are not scored on `clarify` responses (M3
Task 6 fix), so their denominators change with the number of `clarify` answers.

Final prompt: **p4**. p5 also named a pattern taken from a dev question, which would have
fitted the prompt to the dev set; it lost anyway. After p6 the prompt text was restored to p4
(commit `f2ef9b0`).

## What the prompt did not fix

At `K_CONTEXT` 3, five of the dev failures had no gold clause among the passages
(`os-dev-009`, `os-dev-011`, `clef-dev-004`, `clef-dev-007`, `clef-dev-009`). These are
retrieval misses, not prompt failures. At `K_CONTEXT` 5 (ADR 0006) `clef-dev-004` passes,
and `clef-dev-007` and `clef-dev-009` get the right kind but still miss the gold citation.

## Parameters tuned after the prompt (p4)

| Setting | Values | Kind accuracy | Chosen |
|---|---|---|---|
| `VERSION_TRIGGER_RANK` | 1 / 2 / 3 | 25 / 25 / 25 | 2 (not separated) |
| `K_CONTEXT` | 3 / 4 / 5 / 6 | 25 / 25 / 27 / 26 | 5 (not worse; the gap is within run-to-run variation, ADR 0006) |
| Generation model (K 5) | `gemma4:12b` / `qwen3:14b` | 27 / 21 | `gemma4:12b` (ADR 0009) |
| Thinking (K 5) | off / on | 27 / 17 | off (ADR 0009) |

## English prompt (M7)

English questions (`eval/questions/dev-en.jsonl`) use p7: p4 with only the output language
changed (Task 3 of the M7 plan). The Turkish prompt stays p4, byte for byte, and a hash test
pins it. Same setup as above with `K_CONTEXT` 5; each row names its retrieval method.
Results files are `docs/results/data/m7-dev-en-*.json` with a rendered `.md` beside each.

The rule is the one at the top of this page, run on English dev only. An English iteration
would be p8, then p9 and so on (p5 and p6 are taken), and a rejected iteration keeps its
number. A new version was to be written only if the English dev answers showed a failure
about the English instructions: an answer not in English, a Turkish system or menu name
translated, or clarify options not in English.

| Version | Change | Retrieval | Kind | must_not_match | must_include | Kept |
|---|---|---|---:|---:|---:|---|
| p7 | p4 with English output; system, menu and document names kept as the passages write them | hybrid | 24/32 | 30/30 | 27/30 | baseline |
| p7 | Same prompt; English questions retrieve with dense (D12) | dense | 25/32 | 29/29 | 28/29 | yes |

The second row changes the retrieval method, not the prompt. Dense was chosen by the
retrieval rule of decision D12 on English dev (dense vs hybrid at Hit@3: 5 / 1 / 22), not by
these answer numbers, which differ by one question of kind accuracy, within run-to-run
variation ([M7 results](M7-english.md)).

Final English prompt: **p7**. No p8 was written: every English dev answer was in English,
Turkish system and menu names were kept as the passages write them, and the clarify option
labels were English, so no failure pointed at the English instructions.
