# Evaluation questions

This directory holds the question sets that measure retrieval and answers. The questions
are Turkish; this guide is English. The machine-checked rules live in
`api/src/handbook_rag/eval/dataset.py`, and its `validate_questions` docstring lists every
rule the validator enforces. This guide explains the rules a validator cannot check.

## Splits

| File | Size | Use |
|---|---|---|
| `questions/dev.jsonl` | 32 questions: 8 per family, 16 per collection | Tuning prompts, parameters and models |
| `questions/test.jsonl` | 96 questions: 24 per family, 48 per collection | Published numbers only |

All tuning uses the dev set. The test set is written and reviewed before any retrieval
code exists, and it is then frozen: its hash is recorded in `eval/MANIFEST.json`, and a
change to it needs a new manifest entry with a reason. A test question may not repeat a
dev question or a sample question of a `collection.yaml`. The dev set starts with the
eight sample questions of the two collections.

## Families

Every question belongs to one of four families. Within the `limits` family, half of the
questions expect `personal_record` and half expect `no_basis`.

- **direct**: a policy question asked in the policy's own terms. Example (`os-dev-001`):
  "Maaş bordromu nereden indirebilirim?", answered by `bordro/erisim`.
- **colloquial**: a need expressed in everyday language, usually without the policy's
  vocabulary. Example (`os-dev-008`): "Dün gece ofisten çok geç çıktım, bunun parasını alır
  mıyım?", answered by the overtime clauses `fazla-mesai/onay` and `fazla-mesai/karsilik`.
- **ambiguous**: a question with two defensible readings in the corpus, or one that needs
  a date to pick a policy version. Example (`os-dev-003`): "Promosyon ne zaman?" can mean
  a promotion (`kariyer/terfi`) or the salary-bank bonus (`yan-hak/banka-promosyonu`), so
  the expected response is a clarification.
- **limits**: a question the documents cannot answer for this person or at all. Example
  of `personal_record` (`clef-dev-004`): "Bugün kaç gün iznim kaldı?", where the balance is
  in the employee's own record and `vacation-sick/reporting` says where to look. Example of
  `no_basis` (`os-dev-016`): "Evlenirsem kaç gün izin veriliyor?", which no Örnek Şirket
  document covers.

## Fields

Each line of a question file is one JSON object. Every field is present on every line;
only `notes` may be left out.

| Field | Meaning |
|---|---|
| `id` | `os-dev-001`, `clef-test-017` and so on: collection prefix, split, three-digit number per collection |
| `collection` | `ornek-sirket` or `clef` |
| `family` | `direct`, `colloquial`, `ambiguous` or `limits` |
| `tags` | Slices for reporting; see below |
| `question` | The question exactly as an employee would type it |
| `as_of` | ISO date that selects the policy version (the expense date or the worked day), or `null` |
| `expected_kinds` | The answer kinds that count as correct: `answer`, `clarify`, `personal_record`, `no_basis` |
| `gold_clause_ids` | Clauses that answer the question; empty for `no_basis` |
| `must_include` | Strings a correct answer cannot omit |
| `must_not_match` | Regular expressions that make an answer wrong when they match |
| `clarify_gold` | For `clarify`: `{"expects": "option", "groups": [[...], [...]]}` with the clause groups the options must cover, or `{"expects": "date", "groups": []}` |
| `follow_up` | For `clarify`: the selection the client sends back (`clarification` with `clause_ids` or `date`) and the expectations for the second response |
| `notes` | Why the gold is what it is: the readings, the trap, the reason for a family |

Gold clauses come only from documents a person wrote or reviewed: the 38 Örnek Şirket
clauses and the six reviewed Clef translations (Vacation and Sick Leave, New Parent Leave,
Salary and Equity Compensation, Referral Bonuses, Continuing Education, Working Remotely).
Machine-translated Clef documents are distractors and never hold gold.

For a question that expects only `clarify`, `gold_clause_ids` is the union of the clauses
the clarification should offer: the option groups, or both versions of a versioned family.

## Tags

| Tag | Meaning |
|---|---|
| `ascii` | Typed without Turkish letters, for example "maas bordromu nereden indiririm" |
| `colloquial` | Everyday wording; also used on questions of other families that use it |
| `versioned` | The answer depends on a policy version (`egitim/limit`, `yemek/gunluk-tutar`) |
| `cross_collection_trap` | The other collection covers the same topic with different figures; `must_not_match` holds those figures |
| `lexical_trap` | A shared word points to the wrong clause, as with `egitim` and `egitim-izni`, or "rapor" for a sick note and an expense report |

## Matching conventions

The scorer compares an answer with the expectations of its question as follows.

- `must_include` strings are matched as substrings, case-insensitively, with Turkish case
  folding (`I` to `ı`, `İ` to `i`) and with thousand separators ignored, so "9000" matches
  "9.000". A thousand separator is the dot between groups of three digits; the decimal
  comma is kept, so "1,25" matches only "1,25".
- `must_not_match` patterns are Python regular expressions applied to the raw answer text,
  without folding. Write Turkish letters as they appear, cover both cases where a sentence may
  start with the word, and bound figures with lookarounds such as `(?<![\d.,])`.

## Authoring rules

- Write the question as an employee would ask it, not as the policy states it.
- Never copy a sentence of a clause into a question.
- A `colloquial` question shares no content word with its gold clause where Turkish
  allows it.
- An `ambiguous` question has two defensible readings in the corpus, or it needs a date
  to select a version. Check the ambiguous word across the whole collection, including
  machine-translated documents, and name every reading in `notes`.
- A versioned question that states a date sets `as_of` to that date, expects `answer`, and
  puts the other version's figure in `must_not_match`. A versioned question without a date
  expects `clarify` (or `answer` and `clarify`) with `clarify_gold` expecting a date. One
  exception: `os-dev-004` states its dates but keeps `as_of: null`, because the plan fixes it
  as the test of date extraction.
- `must_include` holds the facts a correct answer cannot omit, as short strings written as
  they appear in the clause, for example "18 iş günü" or "6.000".
- `must_not_match` holds what would make the answer wrong: the other version's figure, the
  other collection's figure, or a day count for a personal balance. Anchor numbers so that
  "15" does not fire on "115".
- A `no_basis` question is a plausible HR question that no document of the collection
  answers. Check every document of the collection before writing it. Its gold is empty.
- A `personal_record` question asks about the asker's own record, such as a balance, a
  deduction reason or net pay. Its gold is the clause that says where to look.
- Before committing, open each gold clause and confirm that it answers the question, that
  every `must_include` string occurs in it, and that no `must_not_match` pattern matches it.
