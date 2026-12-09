# ADR 0008: Evaluation method

Status: Accepted. Date: 2026-12-04.

## Context

The project's claims rest on numbers a reader can reproduce. A number is only worth
publishing if the questions behind it were fixed before anyone tuned the system, and if a
reader can check that they were not changed afterwards. Design section 10 sets the method;
this record states it and the reasons.

## Decision

**Question families.** Every question belongs to one of four families: a direct policy
query, a need expressed in everyday language, an ambiguity of meaning or date, and a
personal record or a question with no basis in the documents. The families are present in
equal numbers. Within the last family, half of the questions expect `personal_record` and
half expect `no_basis`. Tags mark slices: `ascii`, `colloquial`, `versioned`,
`cross_collection_trap` and `lexical_trap`.

**Set sizes.** The dev set has 32 questions (8 per family, 16 per collection). The test
set has 96 (24 per family, 48 per collection). The brief planned 20 and 40. The sets are
larger because the corpus is larger, and because 40 questions cannot separate three
retrieval methods. Even at 96 the intervals are wide, and they are published as such.

**Freeze rule.** The test set is written and reviewed before any retrieval work, and
all tuning of prompts, parameters and models uses the dev set only. `eval/MANIFEST.json`
holds a list of entries. Each entry records a version number, the date, the SHA-256 of
`eval/questions/test.jsonl`, the SHA-256 of `eval/questions/dev.jsonl`, a tree hash of
`data/collections/`, a reason and the name of the owner who approved the change. An entry
made while the English question sets exist also records `dev_en_sha256` and
`test_en_sha256`, the SHA-256 of `eval/questions/dev-en.jsonl` and
`eval/questions/test-en.jsonl`; these two keys are optional, so older entries without them
stay valid, and an English file that exists without a key in the last entry is reported as
not frozen. The tree hash is a SHA-256 over every file under `data/collections/`, taken in order of
relative POSIX path: the path in UTF-8, a NUL byte, the file's bytes, a NUL byte. Bytes are
hashed as stored, so a change of line endings counts as a change. A change to the test
set, the dev set, an English set or the corpus is allowed only with a new entry that has a reason and the
owner's approval. The command `handbook-rag eval freeze` writes the entry, and
`handbook-rag eval check-frozen` compares the files with the last entry and lists what
changed.

**Retrieval metrics.** On questions with gold clauses, per method and chunker: Hit@1,
Hit@3, MRR@10, the raw counts, Wilson 95% intervals, and paired win and loss counts between
methods. A passage of the right family but the wrong version is a miss. Retrieval
evaluation passes the question's `as_of`, as the pipeline would after date selection.

**Answer metrics.** Kind accuracy with a 4x4 confusion matrix; citation hit (at least one
gold clause cited) and citation precision; pass rates for `must_include` and
`must_not_match`; the first-attempt validation pass rate (answers with `attempts == 1`);
the fallback rate; follow-up success for `clarify` cases; and stage latency at p50 and
p95. Three repeats at temperature 0 and seed 7 show run-to-run variation.

**Manual faithfulness rubric.** Faithfulness asks whether the cited text supports the
answer. It cannot be scored by string matching, so each test answer of the final run is
labelled by hand as supported, partly supported or unsupported, using a short written
rubric. Design section 10 says the owner does this labelling.

**Matching conventions.** How the scorer compares answers with `must_include` and
`must_not_match` (case folding, thousand separators, regular expressions) is written in
`eval/README.md`, next to the authoring rules, so a question author sees both.

**No metric threshold as an exit criterion.** No milestone depends on a score reaching a
target. The exit criteria are that the harness is reproducible and that the results are
recorded. Every results file states the commit, the corpus hash, the test-set hash, the
model tags and digests, the prompt version, the hardware and the repeat count. Numbers
that miss expectations are published with their cause. One failing example is kept with
its passages before and after the fix that addressed it.

## Consequences

- The test set cannot be adjusted to flatter a result without leaving a visible entry in
  the manifest.
- A correction to a wrong gold answer after the freeze is possible, but it costs a new
  manifest entry, and results from before and after it are not compared as if they were
  one measurement.
- The corpus tree hash ties each result to one exact corpus. Any edit to a document,
  including one that changes only line endings, needs a new entry.
  The hash covers every file on disk under `data/collections/`, untracked ones included, so
  `git status --porcelain --ignored data/collections` must print nothing before a freeze.
- A goal such as "Hit@3 above a given value" never decides whether work is finished. A
  weak result is reported and explained instead of being tuned away on the test set.
- The wide intervals at 96 questions limit what a difference between two methods can
  claim. Results files show the intervals next to every rate.
