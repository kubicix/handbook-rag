# M1 results: corpus and questions

Date: 2026-12-04. Branch `m1-corpus-and-questions`. Code and data commit:
`8068862a`; the commit that holds this file follows it and adds the manifest, the freeze
guard test and documentation only. No model was run in M1, so hardware is not relevant.

M1 is done when the corpus and both question sets exist, pass their validators, and the
test set is frozen by hash. There are no retrieval or answer numbers yet.

## Corpus statistics

Output of `uv run handbook-rag corpus stats --format md --data-dir ../data/collections`
in `api/`:

| collection | lang | translation_status | documents | clauses | characters |
| --- | --- | --- | ---: | ---: | ---: |
| clef | tr | reviewed | 6 | 38 | 17220 |
| clef | tr | machine | 30 | 123 | 78447 |
| clef | en | original | 38 | 150 | 124981 |
| ornek-sirket | tr | original | 14 | 38 | 9791 |

## Question sets

Counts come from `eval/questions/dev.jsonl` (32 questions) and
`eval/questions/test.jsonl` (96 questions).

By split and collection:

| Split | ornek-sirket | clef | Total |
|---|---:|---:|---:|
| dev | 16 | 16 | 32 |
| test | 48 | 48 | 96 |

By split and family:

| Split | direct | colloquial | ambiguous | limits |
|---|---:|---:|---:|---:|
| dev | 8 | 8 | 8 | 8 |
| test | 24 | 24 | 24 | 24 |

By split and tag (a question can carry several tags):

| Split | ascii | colloquial | cross_collection_trap | versioned | lexical_trap |
|---|---:|---:|---:|---:|---:|
| dev | 6 | 9 | 14 | 4 | 1 |
| test | 13 | 24 | 21 | 12 | 17 |

Limits family, by expected answer kind:

| Split | Collection | personal_record | no_basis |
|---|---|---:|---:|
| dev | ornek-sirket | 2 | 2 |
| dev | clef | 2 | 2 |
| test | ornek-sirket | 8 | 4 |
| test | clef | 4 | 8 |

The Clef `personal_record` slice of the test set has only 4 questions because only one
reviewed Clef clause says where a personal record is kept, so there is little for such
questions to point at without relying on machine-translated text.

## Freeze

`eval/MANIFEST.json`, entry version 1, verbatim:

```json
{
  "version": 1,
  "date": "2026-12-04",
  "test_sha256": "83dfde531cb9d78a1637a9fc8faeed47d32cb400ba5e35b1875a40b7b2051558",
  "dev_sha256": "21df50be3e9e9446c9c486118f17ae667b47208ff30dc06ebf35a0eff21ba19d",
  "corpus_tree_sha256": "75577e1ec696e9ded2992b1a5d4918f61d32f835ffd83d651b6e2042b1b9c2b4",
  "reason": "initial freeze after owner review (O3) and an independent pre-freeze audit",
  "approved_by": "Kubilay Birer (read both sets; pre-freeze audit delegated to Claude)"
}
```

`eval/MANIFEST.json`, entry version 2, verbatim:

```json
{
  "version": 2,
  "date": "2026-12-04",
  "test_sha256": "db34f5afae0e95e9b9db9bbd024d0de8d42ab1d9d28a82aa5203f33cc54615d6",
  "dev_sha256": "837a51642a92ed650f4fc02d61b0ad60735b7a6ce871e023237e17f4ca4fb1fe",
  "corpus_tree_sha256": "a315c6efff57a5a6cb52cd43fe5ea1ca8e5505d8cd2217b09587ad4599e2eb80",
  "reason": "v2: neutral wording in three notes fields and the REVIEW.md header; owner approved the final question text",
  "approved_by": "Kubilay Birer (approved v2 in chat)"
}
```

Version 2 exists because the owner approved neutral wording in three `notes` fields and the `REVIEW.md` header after the first freeze; no question, gold clause or expected answer changed, and version 1 is superseded.

The two question files are hashed as stored, and the corpus hash covers the sorted
relative paths and bytes of every file under `data/collections/`, so any change to a
question, a clause or a file name changes a hash. To verify, run
`uv run handbook-rag eval check-frozen` in `api/`; it prints `OK` or lists what changed.
The test `test_repository_is_frozen` runs the same check in CI.

## Review log summary

- Clef translations: 6 reviewed-set translations were drafted by Claude and reviewed by
  two independent Claude reviewers. A final fidelity review by Claude Opus 5.5 followed on
  the owner's delegation (2026-12-04). The owner did not read these translations himself;
  see `data/collections/clef/REVIEW.md`.
- Örnek Şirket documents and catalogue: written by Claude, reviewed by Claude reviewers,
  and read and accepted by the owner (O2).
- Question sets: written by Claude and reviewed by Claude reviewers over several rounds.
  The owner read them (O3). An independent pre-freeze audit by Claude followed on the
  owner's request. The sets were frozen with the approval recorded in the manifest.
- 30 Clef documents are machine translations and are labelled as such.

## Known limits

- No retrieval or answer numbers exist yet; they arrive with M2 and M3.
- Open M3 items. For questions with `expected_kinds` of `answer` and `clarify`,
  `must_include` applies only to `answer` responses. Numeric grounding must accept numbers
  that the answer echoes from the question. The matching conventions in
  `eval/README.md` are a specification that the M3 scorer must implement.
