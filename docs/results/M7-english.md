# M7 results: English questions

Date: 2026-12-09. Branch `m7-english-questions`. M7 lets a user ask in English. The API
retrieves from the same Turkish index, answers in English and cites Turkish clause IDs;
clauses are never translated. Configuration for English questions: prompt p7,
`gemma4:12b` with thinking off, `bge-m3:567m`, dense retrieval on the `fixed` chunker
(`RETRIEVAL_METHOD_EN`, ADR 0013), `K_CONTEXT` 5, candidate depth 20,
`VERSION_TRIGGER_RANK` 2. A Turkish question runs the M3 path unchanged: prompt p4 and
hybrid retrieval. The two English test runs are logged in `eval/TEST_RUNS.md` as
`retrieval (en)` and `answers (en)`. Raw files are in `docs/results/data/` (`.json` from
`eval retrieval` and `eval answers`, `.md` from `eval report`); the full English test report
is [`m7-test-en-final.md`](data/m7-test-en-final.md).

**Read the intervals.** 96 English test questions, three repeats at temperature 0 and
seed 7. Counts, rates and Wilson 95% intervals use repeat 1 only (n = 96); the dev numbers
use 32 questions. Most intervals overlap. No number here is a pass or fail criterion.

**The English question sets.** `eval/questions/dev-en.jsonl` (32) and `test-en.jsonl` (96)
are English translations of the frozen Turkish sets, written by Claude, with the same IDs,
gold clauses and expected kinds, so an English run pairs with a Turkish run question by
question. The owner read both sets side by side with the Turkish ones and approved the
freeze (owner task O9, manifest version 3); the task review of the matching patterns and
of the parity with the Turkish sets was delegated to Claude, as the manifest entry states.
Where English loses an ambiguity that the
Turkish question has, the `notes` field says so with the prefix `translation:` (decision
D6); six questions carry such a note: `os-dev-003`, `os-dev-012`, `clef-test-001`,
`clef-test-030`, `clef-test-041` and `clef-test-043`.

## Run headers

Every run shares these values:

- corpus sha256: a315c6efff57a5a6cb52cd43fe5ea1ca8e5505d8cd2217b09587ad4599e2eb80
- embedding model: bge-m3:567m (7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab)
- generation model: gemma4:12b (4eb23ef187e2c5462566d6a1d3bbbc2f1346d0b4327cbb66d58fffbcc9b2b05c)
- hardware: Ryzen 5 7500F, 32 GB, RTX 4070 SUPER 12 GB, Windows 11, Docker Desktop WSL2
- answer runs: `K_CONTEXT` 5, candidate depth 20, fixed chunker, `VERSION_TRIGGER_RANK` 2,
  `LLM_REASONING_EFFORT` none, `LLM_TIMEOUT_S` 60
- retrieval runs: `--lang tr --index-lang tr --question-lang en`, fixed chunker, depth 10,
  candidate depth 20, methods bm25, dense and hybrid
- every results file was written from a clean working tree (`dirty: false`)

Question files: `dev.jsonl` has sha256
837a51642a92ed650f4fc02d61b0ad60735b7a6ce871e023237e17f4ca4fb1fe, `dev-en.jsonl`
3c3cefdefd66775f3ce06710f82452bc230dcaf2e74904de9ae57ebcf58a2ff2 and `test-en.jsonl`
4e9f325aa8534e979c53d9bfac30b8e7d205350860b02a234b73f677a66ab6a5.

| Run | Results file | Commit | Questions | Question language | Prompt version | Retrieval | Repeats |
|---|---|---|---|---|---|---|---|
| Turkish regression, dev | `m7-dev-tr-p4` | 2ba42a10976048ff92d8a67d676d7bff16f173fd | `dev.jsonl` | tr | p4 | hybrid | 1 |
| English retrieval, dev | `m7-dev-en-retrieval` | f3024b4aabab95f99a2040247f4f93ebba8f9812 | `dev-en.jsonl` | en | p7 (stamped; no generation) | bm25, dense, hybrid | 1 |
| English answers, dev, hybrid | `m7-dev-en-p7` | f3024b4aabab95f99a2040247f4f93ebba8f9812 | `dev-en.jsonl` | en | p7 | hybrid | 1 |
| English answers, dev, dense | `m7-dev-en-p7-dense` | 0078ebeec01e7fdac8a2cf269d6f7b7241f67a42 | `dev-en.jsonl` | en | p7 | dense | 1 |
| English answers, dev, final configuration | `m7-dev-en-final` | 0078ebeec01e7fdac8a2cf269d6f7b7241f67a42 | `dev-en.jsonl` | en | p7 | dense | 3 |
| English retrieval, test | `m7-test-en-retrieval` | d87219124bf14b9285d64e413a461c2ab2e21060 | `test-en.jsonl` | en | p7 (stamped; no generation) | bm25, dense, hybrid | 1 |
| English answers, test, final | `m7-test-en-final` | d87219124bf14b9285d64e413a461c2ab2e21060 | `test-en.jsonl` | en | p7 | dense | 3 |

How to read the retrieval lines of the answer headers: `m7-dev-en-p7` predates the setting
for English retrieval and shows only `retrieval_method: hybrid`, so its English questions
used hybrid. The later files show `retrieval_method: hybrid` and `retrieval_method_en:
dense`: the first serves Turkish questions, the second English ones, so every row of those
runs used dense.

## Language detection

The server decides the language of each question with a word-list rule in
`api/src/handbook_rag/answer/language.py`; the client sends no language, and Turkish is the
default. The rule, in its final form:

1. Normalise the question to NFC (a decomposed "ü" becomes one letter again), replace "İ"
   with "i" and lower-case it. The typographic apostrophe counts as a plain one, so
   contractions stay one word.
2. Count the English words (a fixed list of English function words, question words, common
   contractions such as "what's" and "don't", and the HR words "policy", "leave", "days",
   "salary", "allowance", "paid", "holidays" and "weekends") and the Turkish words (a fixed
   list plus every word with one of the letters ç, ğ, ı, ş, ö, ü).
3. The question is English when it has at least two English words and more English than
   Turkish words, or exactly one English word, no Turkish word and at most four words.
   Otherwise it is Turkish.

**Departure from the plan.** The plan counted "is" and "on" as Turkish, because they are
also the ASCII spellings of Turkish "iş" and "on" (ten). The whole-branch review found that
this sent short English questions such as "What is overtime?" to Turkish. The owner decided
to fix the rule: "is" and "on" now count for neither language, and the same fix added the
contractions, the NFC step and the words "paid", "holidays" and "weekends". The rule was
tuned on the dev questions and on hand-written cases in the unit tests only, never on the
test questions (ADR 0013).

**Counts.** On dev, all 32 Turkish questions are detected as Turkish and all 32 English
questions as English; the unit tests `test_every_turkish_dev_question_is_turkish` and
`test_every_english_dev_question_is_english` in `api/tests/unit/test_language.py` pin this.
On test, the final detector was run once, at commit `0078ebe`, after it was fixed and before
the English test runs: 96 of 96 Turkish test questions were detected as Turkish and 96 of 96
English test questions as English. That check was run by hand and is not stored in a
results file. The English results files agree with it: every row of every English answer
run carries `answer_lang: en`, 288 of 288 rows in the test run.

## Turkish regression (dev)

The Turkish dev set was run again on the M7 code (`m7-dev-tr-p4`) and paired with repeat 1
of the M3 dev rehearsal (`m3-dev-final.json`) by question ID: **0 of 32 questions differ in
the returned kind and 0 differ in any check**. Kind accuracy is 27/32 in both. `eval compare`
reads retrieval files only, so this pairing was computed from the two JSON files directly
(repeat-1 rows, paired by `question_id`, comparing `kind` and every field of `checks`).

The run is at commit `2ba42a1`. The later code changes are the detector fix (above), the
English retrieval setting and the per-row answer language in the evaluation; for a question
detected as Turkish none of them changes what the pipeline does. The prompt p4 text is
pinned by a hash test, and the dev unit test above still detects all 32 Turkish dev
questions as Turkish.

## English retrieval

### Dev (`m7-dev-en-retrieval`, 28 questions with gold clauses)

| Method | Hit@3 | MRR@10 |
|---|---|---|
| bm25 | 5/28 (17.9%) [7.9%, 35.6%] | 0.167 |
| dense | 25/28 (89.3%) [72.8%, 96.3%] | 0.806 |
| hybrid | 21/28 (75.0%) [56.6%, 87.3%] | 0.524 |

BM25 runs the Turkish analyzer over Turkish passages and finds little for an English
question, so hybrid fusion mixes a weak list into the dense one.

**The D12 rule fired.** The rule was fixed before the run: English questions move from
hybrid to dense only if dense has at least 3 net paired wins over hybrid at Hit@3 on English
dev. Paired at Hit@3, dense vs hybrid: 5 / 1 / 22 (only dense, only hybrid, same). Dense
alone found `os-dev-001`, `clef-dev-004`, `os-dev-010`, `clef-dev-005` and `clef-dev-007`;
hybrid alone found `clef-dev-003`. Net dense +4, so the rule fired, and the work stopped for
the owner. **The owner chose dense for English questions; Turkish questions stay hybrid.**
The new setting `RETRIEVAL_METHOD_EN` (default `dense`) carries the choice (ADR 0013).

Against the Turkish dev questions of M2 (`m2-dev-bge-fixed.json`), paired by question ID
([compare output](data/m7-compare-retrieval.md)):

| Method | Turkish Hit@3 | English Hit@3 | Paired (only Turkish / only English / same) | Separated |
|---|---|---|---|---|
| dense | 23/28 | 25/28 | 0 / 2 / 26 | no |
| hybrid | 23/28 | 21/28 | 4 / 2 / 22 | no |

### Test (`m7-test-en-retrieval`, 84 questions with gold clauses)

| Method | Hit@3 | MRR@10 |
|---|---|---|
| bm25 | 12/84 (14.3%) [8.4%, 23.3%] | 0.112 |
| dense | 78/84 (92.9%) [85.3%, 96.7%] | 0.839 |
| hybrid | 53/84 (63.1%) [52.4%, 72.6%] | 0.499 |

Paired at Hit@3 on English test, dense vs hybrid: 26 / 1 / 57. The test run confirms the
dev decision; it was not used to make it.

Against the Turkish test questions of M2 (`m2-test-bge-fixed.json`), paired by question ID:

| Method | Turkish Hit@3 | English Hit@3 | Paired (only Turkish / only English / same) | Separated |
|---|---|---|---|---|
| dense | 77/84 | 78/84 | 2 / 3 / 79 | no |
| hybrid | 70/84 | 53/84 | 23 / 6 / 55 | yes |

So English questions lose nothing with dense retrieval over the Turkish passages, and they
lose a separated 17 net questions with hybrid. This is the reverse of the M2 cross-lingual
run (Turkish questions against the English Clef originals), where dense also carried the
case and BM25 found almost nothing.

## English answers

### Test (`m7-test-en-final`, repeat 1)

| Metric | Count | Rate | 95% interval |
|---|---:|---:|---|
| Kind accuracy | 78/96 | 81.2% | 72.3% to 87.8% |
| Citation hit (at least one gold clause cited) | 60/72 | 83.3% | 73.1% to 90.2% |
| Citation precision (mean) | | 0.874 | |
| `must_include` pass | 74/84 | 88.1% | 79.5% to 93.4% |
| `must_not_match` pass | 83/84 | 98.8% | 93.6% to 99.8% |
| Clarify options cover the gold readings | 9/11 | 81.8% | 52.3% to 94.9% |
| Follow-up after a clarify | 5/7 | 71.4% | 35.9% to 91.8% |
| First-attempt validation pass | 74/89 | 83.1% | 74.0% to 89.5% |
| Fallback (extractive, after two failed attempts) | 13/96 | 13.5% | 8.1% to 21.8% |

Kind accuracy per repeat: 78, 78 and 78 of 96. The same kind came back in every repeat for
95 of 96 questions. The answers are in English. Turkish system and menu names such as
"Çalışan Portalı" stay as the passages write them, as p7 asks, and some clarify options add
the Turkish name in parentheses ("Exam leave (Sınav izni)").

**Faithfulness: 85 of 96 supported (88.5%, 80.6% to 93.5%), 9 partly, 2 unsupported.**
Labels in `docs/results/labels-m7-test-en.csv` (one row per test question, repeat 1), rubric
in `eval/rubric.md`, counts rendered by `handbook-rag eval report --in
docs/results/data/m7-test-en-final.json --labels docs/results/labels-m7-test-en.csv`.

The labels were set by Claude (Opus 5.5) on the owner's delegation (decision D9), with the
same rubric and practice as in M3, not by the owner. One labeller, no second rater, so there
is no agreement figure. Every `partly` and `unsupported` row carries its reason in `note`.
The English answers were judged against the Turkish cited text: a number in English format
that equals the Turkish one, and a Turkish menu name kept as written, count as supported.

| Kind | Supported | Partly | Unsupported |
|---|---|---|---|
| `answer` (52) | 49 | 3 | 0 |
| `no_basis` (21) | 21 | 0 | 0 |
| `personal_record` (11) | 7 | 4 | 0 |
| `clarify` (12) | 8 | 2 | 2 |

How to read it:

- Every `no_basis` row is `supported` because the rubric counts a refusal that invents
  nothing as supported, including the fixed fallback text.
- `answer`: the three `partly` rows are a condition moved to the wrong clause
  (`clef-test-014`), a step placed on return instead of before leaving (`clef-test-021`) and
  a comparison that drops "fewer shares" (`clef-test-027`).
- `personal_record`: the four `partly` rows point to a place the cited text does not name for
  that purpose (`os-test-038` to `os-test-041`).
- `clarify`: the two `unsupported` rows are date clarifications on questions whose answer
  does not depend on a date (`os-test-002`, `os-test-012`). The two `partly` rows are a
  date clarification that leaves out the reading about meaning (`os-test-036`) and a
  clarification that misses the annual-leave reading (`clef-test-030`).

### Confusion matrix (test, repeat 1)

Rows: first expected kind. Columns: returned kind.

| expected \ returned | answer | clarify | personal_record | no_basis |
| --- | ---: | ---: | ---: | ---: |
| answer | 45 | 2 | 0 | 6 |
| clarify | 6 | 10 | 0 | 3 |
| personal_record | 0 | 0 | 11 | 1 |
| no_basis | 1 | 0 | 0 | 11 |

### Slices (kind accuracy, test, repeat 1)

| Slice | Count | 95% interval |
|---|---:|---|
| Örnek Şirket | 37/48 | 63.5% to 86.7% |
| Clef | 41/48 | 72.8% to 92.8% |
| Family: direct | 21/24 | 69.0% to 95.7% |
| Family: limits (personal record, no basis) | 22/24 | 74.2% to 97.7% |
| Family: colloquial | 20/24 | 64.1% to 93.3% |
| Family: ambiguous | 15/24 | 42.7% to 78.8% |
| Tag: cross_collection_trap | 21/21 | 84.5% to 100.0% |
| Tag: ascii | 11/13 | 57.8% to 95.7% |
| Tag: lexical_trap | 13/17 | 52.7% to 90.4% |
| Tag: versioned | 8/12 | 39.1% to 86.2% |

### Latency (test, all 288 rows, ms)

| Stage | p50 | p95 |
|---|---:|---:|
| retrieve | 22 | 235 |
| version (date extraction; pooled over all 288 rows, most of which run none, hence p50 0) | 0 | 482 |
| generate (all attempts) | 1968 | 4672 |
| validate | 0 | 0 |
| total | 1967 | 4882 |

### Dev: hybrid against dense, and the final configuration

Repeat 1 of each run on `dev-en.jsonl`; values copied from the three reports.

| Metric | Hybrid (`m7-dev-en-p7`) | Dense (`m7-dev-en-p7-dense`) | Dense, final configuration (`m7-dev-en-final`) |
|---|---|---|---|
| Kind accuracy | 24/32 (75.0%) [57.9%, 86.7%] | 25/32 (78.1%) [61.2%, 89.0%] | 25/32 (78.1%) [61.2%, 89.0%] |
| Citation hit | 21/26 (80.8%) [62.1%, 91.5%] | 22/25 (88.0%) [70.0%, 95.8%] | 22/25 (88.0%) [70.0%, 95.8%] |
| `must_include` pass | 27/30 (90.0%) [74.4%, 96.5%] | 28/29 (96.6%) [82.8%, 99.4%] | 27/29 (93.1%) [78.0%, 98.1%] |
| `must_not_match` pass | 30/30 (100.0%) [88.6%, 100.0%] | 29/29 (100.0%) [88.3%, 100.0%] | 29/29 (100.0%) [88.3%, 100.0%] |
| Fallback | 5/32 (15.6%) [6.9%, 31.8%] | 4/32 (12.5%) [5.0%, 28.1%] | 4/32 (12.5%) [5.0%, 28.1%] |

The final configuration gave kind accuracy 25/32 in each of its three repeats, and the same
kind in every repeat for 32 of 32 questions. Paired by question, hybrid alone got the right
kind on `clef-dev-003`, and dense alone on `clef-dev-011` and `os-dev-010` (computed from
the two JSON files as for the Turkish regression above).

The answer numbers do not separate the two methods: one question of kind accuracy is within
run-to-run variation. The dense run and repeat 1 of the final run have the same commit and
configuration and still differ in two checks (`os-dev-002` and `clef-dev-010`), and the
hybrid run is at an earlier commit. The choice of dense rests on the retrieval rule above,
not on these answer numbers.

**No p8 was needed.** Task 7 Step 5 of the plan allowed a new English prompt only if p7
showed a failure about the English instructions (an answer partly in Turkish, labels in
Turkish, translated menu names). None did: every English dev answer is in English, Turkish
system and menu names are kept, and the clarify option labels are English. p7 is final
([prompt log](prompt-log.md)).

## Date questions on non-versioned questions

Counted as a `clarify` response with `attempts` 0 (the server's date question, no model
call) on a question without the `versioned` tag:

| Run | Questions |
|---|---|
| Turkish dev (`m7-dev-tr-p4`) | none |
| English dev, hybrid (`m7-dev-en-p7`) | `os-dev-014` |
| English dev, dense (`m7-dev-en-p7-dense`) | `os-dev-014` |
| English dev, final configuration (`m7-dev-en-final`) | `os-dev-014`, in all three repeats |
| English test (`m7-test-en-final`) | `os-test-002` and `os-test-036`, in all three repeats |
| Turkish test of M3 (`m3-test-final`), for reference | `os-test-016`, `os-test-026` and `os-test-036`, in all three repeats |

The trigger looks at clause rank only (ADR 0006). The English example below shows how an
English question can rank a versioned clause first where the Turkish one did not.

## English against Turkish on test

Kind accuracy on test is 78/96 for English (`m7-test-en-final`, repeat 1) and 66/96 for
Turkish (`m3-test-final`, repeat 1). Paired by question ID, three questions got the right
kind only in Turkish (`os-test-002`, `os-test-009`, `os-test-026`) and 15 only in English
(`clef-test-002`, `clef-test-011`, `clef-test-013`, `clef-test-017`, `clef-test-020`,
`clef-test-022`, `clef-test-025`, `clef-test-044`, `os-test-016`, `os-test-021`,
`os-test-023`, `os-test-027`, `os-test-032`, `os-test-034`, `os-test-041`). This pairing was
computed from the two JSON files in the same way as the Turkish regression above.

**This is not a comparison of languages.** The English runs differ from the Turkish runs in
the prompt (p7 against p4), in the retrieval method (dense against hybrid) and in the
question wording, so no part of the difference can be put down to any one of them. Dense
retrieval was not measured on Turkish answers. Further:

- On dev the difference goes the other way: 25/32 for English (`m7-dev-en-final`) against
  27/32 for Turkish (`m3-dev-final`), with four questions right only in Turkish
  (`clef-dev-003`, `os-dev-008`, `os-dev-012`, `os-dev-014`) and two only in English
  (`clef-dev-006`, `os-dev-009`).
- The Turkish test repeats gave 66, 68 and 67 of 96; the English ones 78 in each.
- The intervals overlap: 72.3% to 87.8% for English, 58.9% to 77.1% for Turkish.
- The other metrics have different denominators, because they depend on the returned
  kinds: citation hit 60/72 against 55/75, `must_include` 74/84 against 76/87, clarify
  options 9/11 against 5/8.

## What missed (test, repeat 1)

18 of 96 questions got a kind outside their expected kinds. Grouped by cause, from the
results file; the fallbacks were not replayed:

| Cause | Questions |
|---|---:|
| Fallback after two failed validations, gold clause among the passages | 7 |
| Ambiguous question answered for one reading only (no `clarify`) | 6 |
| Gold clause not among the passages (retrieval miss; `clef-test-033` also fell back) | 2 |
| Date question asked for a non-versioned question, no model call (`os-test-002`) | 1 |
| Other kind error with the gold clause present (`os-test-044`) | 1 |
| `no_basis` question answered from a nearby clause (`clef-test-042`) | 1 |

**Fallbacks.** 13 of 96 answers are the fixed fallback. Five are on questions that expect
`no_basis` (`clef-test-041`, `clef-test-044`, `clef-test-045`, `clef-test-046`,
`clef-test-047`), where the fallback is the right kind. Eight are kind misses: `os-test-009`,
`os-test-011`, `os-test-013`, `os-test-022`, `os-test-024`, `clef-test-016` and
`clef-test-026` with the gold clause among the passages, and `clef-test-033` without it. The
results files do not record the violation codes, and the fallbacks were not replayed, so
their causes are not confirmed. Five of the seven name a number other than a year in the
question ("31 December 2025", "7,500 TL", "the 7th", "16 february 2026", "20-24 October
2025"); in M3, replays tied this pattern to the rule that allows only four-digit years from
the question (ADR 0007). Four of the five, `os-test-011`, `os-test-013`, `os-test-022` and
`os-test-024`, also fell back in the Turkish M3 run, so that cause is likely for them.
`os-test-009` got the right kind in the Turkish run with the same date in the question, so
its cause is open, as are those of `clef-test-016` and `clef-test-026`.

**Ambiguous questions answered for one reading:** `os-test-026` (expense approval, not
training-support approval), `os-test-028` (the meal-card balance, not the leave balance),
`os-test-029` (receiving the laptop, not returning it), `os-test-031` (working from abroad,
not a holiday abroad), `clef-test-027` (unvested shares, not a pending referral bonus) and
`clef-test-029` (a list of paid absences instead of a question). None of the six carries a
`translation:` note, and all but `os-test-026` also missed in the Turkish M3 run.

**Retrieval misses.** `clef-test-033` and `clef-test-036` are the two questions that every
method missed at Hit@3 in `m7-test-en-retrieval`; `clef-test-033` was also missed by every
method in the Turkish M2 run; `clef-test-036` was found by Turkish hybrid (rank 2) and cited
in the Turkish M3 run, which missed only its kind, so its retrieval miss comes with the
English question.

**The date question on `os-test-002`.** The question asks for the application window of
training support, which does not depend on a date, but `egitim/2026/limit` ranked second
behind `egitim/basvuru`, so the server asked "On what date was the expense made?". The
Turkish M3 run answered it. `os-test-036` got the same date question; its kind counts as
right, but it is one of the two misses of the clarify-options check.

**Other kind errors.** `os-test-044` (has my sick note been accepted) returned `no_basis`
instead of `personal_record`, with the gold clause `hastalik/rapor-bildirimi` among the
passages. `clef-test-042` ("do we get a performance bonus") expects `no_basis` and was
answered with the $5,000 referral bonus from `referral-bonuses/bonus`, which is also the one
`must_not_match` failure; the Turkish M3 run made the same error.

**Misses on other checks, with the right kind:**

- `must_include`: `os-test-010` answered the travel part and left out the 9.000 TL limit;
  `os-test-017` wrote "trial period" where the check wants "probation"; `os-test-038` pointed
  to "personal records" and did not say "payslip"; `clef-test-028` took the California
  pregnancy reading, an allowed kind, and so cited `other-protected-absences/p1` and the
  offer letter instead of the gold clause, while the check wants the chronic-illness reading
  ("founder"). The single-word `must_include` items ("probation", "payslip") are choices the
  owner approved for the English sets; they miss synonyms.
- Citation hit only: `clef-test-040` cited the offer letter instead of the vesting clause or
  the equity guide.
- Clarify options: `os-test-036` (above) and `clef-test-030`, whose options were extended
  remote work and the sabbatical, without the annual-leave reading. `clef-test-030` carries a
  `translation:` note (English "permission" weakens the leave reading), but the Turkish M3
  run missed the same check, so the translation is not the only cause.
- Follow-up: `os-test-033` and `os-test-034` asked for a date, and the follow-up with the
  date did not get the expected kind. The results file keeps the checks of a follow-up but
  not its kind or fallback flag, so the cause is not recorded. `os-test-033` needs 20 × 335,
  arithmetic that numeric grounding rejects, so that is a likely cause there.

## What missed (dev, final configuration, repeat 1)

| Question | Failed checks | Cause |
|---|---|---|
| `os-dev-002` | `must_include` | The answer gave the payslip path but not the payroll review ("Bordro inceleme"). The dense run at the same configuration passed; run-to-run variation. |
| `os-dev-003` | kind | "When do we get the promotion?" answered as the career promotion only. It carries a `translation:` note, and the Turkish run missed it too. |
| `clef-dev-003` | kind, citation hit | Fallback; `vacation-sick/vacation` was not among the passages. This is the one question hybrid found and dense did not. |
| `os-dev-008` | kind, citation hit, `must_include` | Fallback with both gold clauses among the passages; not replayed. The Turkish run answered it. |
| `os-dev-011` | kind, citation hit | `no_basis`; the exam-leave clause `egitim-izni/sinav-izni` was not among the passages. The Turkish run missed it too. |
| `os-dev-012` | kind | "What's the latest I can hand in the report?" answered as the expense report only. It carries a `translation:` note: English "report" reads first as an expense report. The Turkish run asked. |
| `os-dev-014` | kind | The date question on a non-versioned question (the example below). |
| `clef-dev-010` | kind | A conference question answered for speaking only, not for attending. The Turkish run missed it too. |
| `clef-dev-011` | clarify options | The options were extended remote work and the sabbatical; vacation and new parent leave were missing. The Turkish run missed the same check. |

## Known limits

Recorded during M7 and not fixed; each is a boundary of what the numbers above show.

**Language detection.**

- ASCII-typed Turkish that uses English HR nouns ("leave talebim onaylanmadi", "salary
  advance alabilir miyim") is detected as English and gets an English answer, with the
  English prompt and dense retrieval; its citations are still Turkish clause IDs. No dev
  question gave evidence to tune on, and requiring two domain nouns
  would break short English questions such as "Vacation policy?".
- A short ASCII-typed Turkish question that uses "paid", "holidays" or "weekends" can be
  detected as English.
- An English question built on "is" with words on neither list, such as "Is remote work
  allowed?", is detected as Turkish.
- Very short ASCII-typed Turkish fragments that contain "a", "an" or "it" can be detected as
  English, now that "is" counts for neither language.
- The rule knows Turkish and English only. A question in another language is read as
  Turkish unless it has enough words from the English list; a short one with "a" or "it" can
  be read as English.

**Numbers in English answers (ADR 0007).**

- Trailing fractional zeros are not normalised: "6,000.00" and "1.50" are not grounded by a
  passage's "6000" or "1,5". Turkish answers have the same gap.
- A malformed grouping such as "2,000,5" is split into its parts, and the violation code then
  names a fragment (`ungrounded_number:000`) instead of the number as written. It fails safe.
- The other gaps of ADR 0007 stay open: "01" in ISO dates, the `k` suffix, space-separated
  thousands and numbers echoed from the question.

**Question data.** The English `must_not_match` patterns of `os-dev-011` fire on some
unusual negative subjects and let two rare wrong forms through; the personal-fact patterns
("your … is") can fire at the end of a conditional rule sentence (`os-test-038`,
`os-test-041`, `os-test-044`, `clef-test-038`). The single-word `must_include` items, such as
"payslip", "advance", "payroll" and "balance", are narrower than their Turkish items: a
Turkish answer that gives only the menu name "Bordrolar" passes, and the English one fails.
The bare "is" personal-fact pattern stops at a sentence end only, so an invented claim
followed by a comma or "and" ("Your application is approved, and HR will pay it.") does not
fire; the perfect forms ("has been", "was") remain the main check. For `must_include`,
English answers are folded with "İ" → "i" and `lower()` instead of the Turkish folding, so a
rare word with "I" or "ı" can score differently from the Turkish run. The owner approved
these choices and limits before the freeze.

**Demo page.** The answer view marks an English answer with `lang="en"` from
`answer_lang`, but the question input of the ask form still carries `lang="tr"`
(`web/src/app/ask/ask-form.ts`), and no spec checks the `lang` of an English clarify
question or its options.

**Not measured.** English answers over the English Clef originals: English questions
retrieve from the Turkish index only. The M2 cross-lingual run (Turkish questions against
the English index) remains the only measurement across indexes.

## One failing example: a date question for net pay

Dev question `os-dev-014` (tagged `ascii`, expected kind `personal_record`, gold
`bordro/erisim` and `bordro/odeme-gunu`).

- **Turkish** (`m7-dev-tr-p4`): "bu ay hesabima net kac para yatacak". Passages, in rank
  order: `hastalik/ucret`, `bordro/odeme-gunu`, `masraf/beyan-suresi`,
  `masraf/onay-limitleri`, `bordro/erisim`, `bordro/itiraz`, `yan-hak/banka-degisikligi`.
  No versioned clause is in the trigger ranks. The response is `personal_record` citing
  `bordro/erisim`: the net amount is personal, and the payslip is in the portal.
- **English** (`m7-dev-en-final`, all three repeats): "how much net pay will land in my
  account this month". Passages: `yemek/2026/gunluk-tutar`, `referans/tutar`,
  `referans/odeme-kosulu`, `yemek/2025/gunluk-tutar`, `bordro/erisim`, `bordro/itiraz`,
  `bordro/odeme-gunu`. Dense retrieval ranks the 2026 daily meal amount first, so the meal
  family is in play, the question names no date, and the server asks "On what date did you
  work that day?" without a model call. The hybrid run did the same with
  `yemek/2026/gunluk-tutar` second, behind `hastalik/ucret`.

Both gold clauses are among the English passages, and with them the model would likely have
answered `personal_record` as in Turkish. The miss comes from the version trigger, which
looks at rank and not at whether the question is about the versioned family (ADR 0006).
