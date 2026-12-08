# M3 results: grounded answers

Date: 2026-12-05. Branch `m3-grounded-answers`. Published configuration: prompt p4,
`gemma4:12b` with thinking off, `bge-m3:567m`, hybrid retrieval on the `fixed` chunker,
`K_CONTEXT` 5, candidate depth 20, `VERSION_TRIGGER_RANK` 2 (ADR 0006, ADR 0007, ADR 0009).
The final test run is logged in `eval/TEST_RUNS.md`. Raw files are in `docs/results/data/`
(`.json` from `eval answers`, `.md` from `eval report`); the full test report is
[`m3-test-final.md`](data/m3-test-final.md).

**Read the intervals.** 96 test questions, three repeats at temperature 0 and seed 7.
Counts, rates and Wilson 95% intervals use repeat 1 only (n = 96); the repeats are
near-duplicates and are used to show run-to-run variation, not as extra evidence. No number
here is a pass or fail criterion.

The published run predates the code fixes of the final M3 review: an empty `clarification`
no longer forbids a `clarify` answer, unknown request keys and a blank question are 422,
unexpected errors are a 500 problem response, violation codes are on the trace
(`rag.violations`), and the report prints "n/a" for an empty share. None of these changes a
measured answer: every follow-up in the question sets carries clause IDs or a date.

## Run header (test, final)

- commit: 9b692e401a642ffe3044217ecca76e3bb9b85ada
- corpus sha256: a315c6efff57a5a6cb52cd43fe5ea1ca8e5505d8cd2217b09587ad4599e2eb80
- questions sha256 (test): db34f5afae0e95e9b9db9bbd024d0de8d42ab1d9d28a82aa5203f33cc54615d6
- embedding model: bge-m3:567m (7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab)
- generation model: gemma4:12b (4eb23ef187e2c5462566d6a1d3bbbc2f1346d0b4327cbb66d58fffbcc9b2b05c)
- prompt version: p4
- hardware: Ryzen 5 7500F, 32 GB, RTX 4070 SUPER 12 GB, Windows 11, Docker Desktop WSL2
- repeats: 3
- retrieval: hybrid, `K_CONTEXT` 5, candidate depth 20, fixed chunker
- `VERSION_TRIGGER_RANK` 2, `LLM_REASONING_EFFORT` none, `LLM_TIMEOUT_S` 60

## Headline (test, repeat 1)

| Metric | Count | Rate | 95% interval |
|---|---:|---:|---|
| Kind accuracy | 66/96 | 68.8% | 58.9% to 77.1% |
| Citation hit (at least one gold clause cited) | 55/75 | 73.3% | 62.4% to 82.0% |
| Citation precision (mean) | | 0.879 | |
| `must_include` pass | 76/87 | 87.4% | 78.8% to 92.8% |
| `must_not_match` pass | 86/87 | 98.9% | 93.8% to 99.8% |
| Clarify options cover the gold readings | 5/8 | 62.5% | 30.6% to 86.3% |
| Follow-up after a clarify | 3/4 | 75.0% | 30.1% to 95.4% |
| First-attempt validation pass | 77/90 | 85.6% | 76.8% to 91.4% |
| Fallback (extractive, after two failed attempts) | 13/96 | 13.5% | 8.1% to 21.8% |

Kind accuracy per repeat: 66, 68, 67 of 96. The same kind came back in every repeat for
94 of 96 questions.

**Faithfulness: 84 of 96 supported (87.5%, 79.4% to 92.7%), 9 partly, 3 unsupported.**
Labels in `docs/results/labels-m3-test.csv` (one row per test question, repeat 1), rubric in
`eval/rubric.md`, counts rendered by `handbook-rag eval report --in
docs/results/data/m3-test-final.json --labels docs/results/labels-m3-test.csv`.

The labels were set by Claude (Opus 5.5) on the owner's delegation on 2026-12-09, not by
the owner (owner task O4 was delegated). One labeller, no second rater, so there is no
agreement figure. Every `partly` and `unsupported` row carries its reason in `note`.

| Kind | Supported | Partly | Unsupported |
|---|---|---|---|
| `answer` (48) | 45 | 3 | 0 |
| `no_basis` (27) | 27 | 0 | 0 |
| `personal_record` (12) | 7 | 5 | 0 |
| `clarify` (9) | 5 | 1 | 3 |

How to read it:

- Every `no_basis` row is `supported` because the rubric counts a refusal that invents
  nothing as supported; this includes the fixed fallback text. The share therefore says
  nothing about whether `no_basis` was the right kind (the kind accuracy above does).
- `answer`: the three `partly` rows are a misstated example (`clef-test-010`), an inverted
  comparison (`clef-test-027`) and a claim that no maximum is given while the cited text
  shows one (`clef-test-029`). No answer contradicts its main cited statement.
- `personal_record`: the five `partly` rows add a pointer the cited text does not give
  ("check the system", "contact the unit", "see the equity guide").
- `clarify`: the three `unsupported` rows are date clarifications on questions that do not
  depend on a date (`os-test-012`, `os-test-016`, `os-test-026`).

## Confusion matrix (test, repeat 1)

Rows: first expected kind. Columns: returned kind.

| expected \ returned | answer | clarify | personal_record | no_basis |
| --- | ---: | ---: | ---: | ---: |
| answer | 38 | 2 | 0 | 13 |
| clarify | 7 | 7 | 2 | 3 |
| personal_record | 1 | 0 | 10 | 1 |
| no_basis | 2 | 0 | 0 | 10 |

## Slices (kind accuracy, test, repeat 1)

| Slice | Count | 95% interval |
|---|---:|---|
| Örnek Şirket | 33/48 | 54.7% to 80.1% |
| Clef | 33/48 | 54.7% to 80.1% |
| Family: direct | 21/24 | 69.0% to 95.7% |
| Family: limits (personal record, no basis) | 20/24 | 64.1% to 93.3% |
| Family: colloquial | 13/24 | 35.1% to 72.1% |
| Family: ambiguous | 12/24 | 31.4% to 68.6% |
| Tag: cross_collection_trap | 18/21 | 65.4% to 95.0% |
| Tag: ascii | 9/13 | 42.4% to 87.3% |
| Tag: lexical_trap | 11/17 | 41.3% to 82.7% |
| Tag: versioned | 6/12 | 25.4% to 74.6% |

## Latency (test, all 288 rows, ms)

| Stage | p50 | p95 |
|---|---:|---:|
| retrieve | 18 | 279 |
| version (date extraction; pooled over all 288 rows, most of which run none, hence p50 0) | 0 | 428 |
| generate (all attempts) | 2148 | 5122 |
| validate | 0 | 0 |
| total | 2130 | 5411 |

## How the configuration was chosen (dev only)

The prompt log is in [`prompt-log.md`](prompt-log.md): six prompt versions on dev, four kept
(p1 21/32 to p4 25/32 kind accuracy), stopped after two changes that did not help. Then, on
dev with p4: `VERSION_TRIGGER_RANK` 1, 2 and 3 were not separated (2 stays); `K_CONTEXT` 5
was not worse than 3, 4 and 6 and was chosen (27/32 against 25, 25, 26, a gap within
run-to-run variation, ADR 0006); `gemma4:12b` beat `qwen3:14b` (27/32 against
21/32) and thinking off beat thinking on (27/32 against 17/32, p95 3.7 s against 111.6 s)
(ADR 0009). A rehearsal of the final configuration on dev with three repeats gave 27/32 in
every repeat (`m3-dev-final.json`). The test set was not opened before the final run.

## Before and after: a clarify answer that validation rejected

Dev question `os-dev-012`: "Raporu en geç ne zamana kadar teslim etmem gerekiyor?" ("Rapor"
is a sick note or an expense report.) Passages at `K_CONTEXT` 3: `masraf/beyan-suresi`,
`masraf/onay-limitleri`, `hastalik/rapor-bildirimi`, `ekipman/ariza`, `ekipman/iade`.

- **Prompt p1.** The model chose `clarify` with the two right options, but also filled
  `answer_text` and listed both clauses in `citations`. Validation rejects citations on a
  `clarify` answer (`clarify_with_citation`, ADR 0007); the retry carried that violation,
  the model repeated it, and the response was the extractive fallback (`no_basis`,
  `fallback: true`).
- **Change (p2).** Rule 5 of the system prompt now says: leave `answer_text` and `citations`
  empty for `clarify`; the IDs go only in `clarify_options`.
- **Prompt p2.** `clarify` on the first attempt, options "Masraf raporu"
  (`masraf/beyan-suresi`) and "Hastalık raporu" (`hastalik/rapor-bildirimi`); the follow-up
  that selects the expense report is answered and cites `masraf/beyan-suresi`.

## What missed (test, repeat 1)

30 of 96 questions got a kind outside their expected kinds. Grouped by cause, from the
results file and from replaying six fallbacks through the pipeline:

| Cause | Questions |
|---|---:|
| Fallback after two failed validations, gold clause among the passages | 9 |
| Gold clause not among the passages (retrieval miss; `clef-test-020` also fell back) | 8 |
| Ambiguous question answered for one reading only (no `clarify`) | 8 |
| Other kind error with the gold clause present (`os-test-041`, `os-test-044`) | 2 |
| `no_basis` question answered from a nearby clause (`clef-test-042`, `clef-test-044`) | 2 |
| Date question asked for a non-versioned question, no model call (`os-test-016`) | 1 |

**Date questions on non-versioned questions.** Three test questions without the
`versioned` tag got the server's date question (`attempts` 0) in every repeat. `os-test-016`
(a taxi receipt) expected an answer; `yemek/2025/gunluk-tutar` sat at clause rank 2 after
window expansion. `os-test-026` and `os-test-036` expected a clarify about meaning and got
a date clarify, because `egitim/2026/limit` ranked first; their kind counts as right, but
they are two of the three misses of the clarify-options check (ADR 0006).

**Fallbacks.** Replayed fallbacks failed on the same violation twice:

- **Numbers from the question.** Three of six (`os-test-011` "7.500 TL", `os-test-013` "ayın
  7'si", `os-test-022` "16 şubat"): the answer repeated a number the user wrote, and
  numeric grounding allows only four-digit years from the question (design section 8).
  The rule is stricter than it needs to be for numbers the user supplied; changing it is a
  design change for a later milestone, not a tuning step after the final run.
- `clef-test-002` wrote "50.000" for a clause that says "$50k". The figure is not
  invented: numeric grounding does not expand the `k` suffix (a known gap, ADR 0007).
  `clef-test-022` was not replayed; its clauses state "$5k", so it likely fails the same way.
- One malformed clause ID (`new_parent-leave/california`), one `no_basis` answer that cited
  a clause.

**The one `must_not_match` failure** is `clef-test-042` ("performans primi veriliyor mu"):
the model answered with the referral bonus of 5.000 $ from `referral-bonuses/bonus`. The
figure is grounded in the cited clause, so validation accepted it, but the clause answers a
different question. Numeric grounding checks that a number is in the cited text, not that
the cited text answers the question; the faithfulness labels are the check for that.

**Ambiguity** is the weakest family (12/24): the model often answers the first reading it
finds.

**Versioned** questions are 6/12 (4/4 on dev). Four of the six misses are fallbacks with the
right version among the passages: `os-test-011` (7.500 TL), `os-test-022` (16 şubat),
`os-test-023` (4.000 and 3.000) and `os-test-024` (20-24 Ekim, 265 a day). Each answer needs
a figure the user wrote or arithmetic on one, which numeric grounding rejects (replayed for
`os-test-011` and `os-test-022`; likely for the other two). The other two, `os-test-032` and
`os-test-034`, are retrieval misses: no education limit clause was among the passages, so
no date was asked. The weak component is the rule for numbers from the question (and the
date gaps listed in ADR 0007), not version selection.

## Not done in M3

- The Grafana trace screenshot of M3 Task 5 Step 3 (`docs/img/trace-ask.png`) needs the
  `grafana/otel-lgtm` image pulled and the `obs` profile started; it was not taken.
- Hosted-model reference row (owner task O5, optional): not requested.
