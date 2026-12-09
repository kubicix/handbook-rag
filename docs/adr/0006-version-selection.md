# ADR 0006: Version selection by date

Status: accepted. Date: 2026-12-05.

## Question

Some clauses exist in several dated versions (for example a yearly expense limit). Which
version applies to a question, and who decides?

## Decision

The model extracts a date from the question; server code applies it as a filter. The model
never picks a version.

1. Retrieve without a date filter and expand windows into clauses.
2. A versioned family is "in play" when a hit with a `version` has clause rank 1 to
   `version_trigger_rank` (default 2 in `config.py`). The rank counts clause ranks after window
   expansion: a three-clause window at rank 1 occupies clause ranks 1 to 3.
3. If a family is in play and the client sent `clarification.date`, that date is used with no
   model call.
4. Otherwise the model is asked for the date named by the hit's `validity_basis` (for example
   "harcama tarihi"). The reply is accepted only if it parses as a date and its four-digit
   year occurs in the question text. Bad output, `null` or a year the question lacks all mean
   "no date".
5. With a date, the server retrieves again with `as_of` set. Without one, the response is a
   `clarify` asking the hit's `basis_question`, with `expects: "date"` and no options.
6. A versioned hit that carries no `validity_basis` or `basis_question` cannot be asked about;
   no date is applied and no question is asked, and the answer proceeds on the unfiltered hits.

The trigger rank was tuned on the dev set in M3 Task 7 (prompt p4, `gemma4:12b`, one
repeat). Ranks 1, 2 and 3 all gave 4/4 right kinds on the dev questions tagged `versioned`
and caused no date question on any other dev question; overall kind accuracy was 25/32 for
each (`docs/results/data/m3-dev-p4-tr1.json`, `m3-dev-p4.json`, `m3-dev-p4-tr3.json`). The
values are not separated, so the starting value **2** stays. These files predate the stamp
of `version_trigger_rank` in results files (commit `e44a959`), so their config does not show
the rank; the file name is the record (no suffix means 2).

The same task confirmed the context size the trigger rank sits in: `K_CONTEXT` counts
windows; 3 gave 25/32, 4 gave 25/32, 5 gave 27/32 and 6 gave 26/32 right kinds on dev, one
repeat each (`m3-dev-p4.json`, `m3-dev-p4-k4.json`, `m3-dev-p4-k5.json`, `m3-dev-p4-k6.json`).
Two questions is within run-to-run variation: `m3-dev-p4.json` and `m3-dev-p4-tr3.json` show
the model identical passages for every question, yet differ in checks or citations on three
Clef questions (`clef-dev-004`, `clef-dev-010`, `clef-dev-013`). So 5 was not worse than the
other values, and it was chosen; the default moved from 3 to **5**. The three-repeat dev
rehearsal of the final configuration gave 27/32 in every repeat (`m3-dev-final.json`).

On the test set, 3 of the 84 questions without the `versioned` tag got a date question, in
every repeat (`docs/results/data/m3-test-final.json`): `os-test-016` (a taxi receipt, with
`yemek/2025/gunluk-tutar` at clause rank 2 after window expansion), `os-test-026` and
`os-test-036` (general spending questions where `egitim/2026/limit` ranked first). The
trigger looks at rank only, not at whether the question is about the versioned family, and
window expansion can lift a neighbouring versioned clause into the trigger ranks. This is a
known weakness; the cost is one needless question to the user.

### Relative dates

"Geçen ay" or "dün" name no year, so the year check rejects them and the user is asked for a
date. This is by design: resolving them needs a clock and a time zone, and a wrong version
here gives a confident wrong figure.

### Stateless clarification

The server keeps no session. After a date question the client sends the original question
again with `clarification.date` set to the selection.

### English questions

English questions (M7, ADR 0013) use the same trigger and the same year check. The date the
model is asked for is named in English when the code-side map knows the `validity_basis`
("the expense date"), and the date question is the English map value of the clause's
`basis_question` (for example "On what date was the expense made?"), with the Turkish text
for an unmapped value. On the English test run, 2 of the 84 questions without the
`versioned` tag got a date question in every repeat, `os-test-002` and `os-test-036`
(`docs/results/M7-english.md`); on English dev, `os-dev-014` did, where the Turkish
question did not.

## Consequences

One extra model call only when a versioned family is near the top and no date was supplied.
A question that gives a date without a year ("Aralık'ta") costs the user one question.
When the question states only a year, the model's month and day are not verified, so a mid-year version boundary could pick the wrong version (no current clause has one).
