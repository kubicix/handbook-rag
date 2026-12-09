# ADR 0007: Answer contract

Status: accepted. Date: 2026-12-05.

## Question

How do we make sure the text the API returns is supported by the retrieved passages, when
the model may cite clauses it was never shown or invent numbers?

## Decision

The model returns JSON that must parse as `LlmAnswer` (extra keys are forbidden). The
server then checks it before anything reaches the client. Unvalidated model text is never
returned.

### The four kinds and their server-side rules

| Kind | Rules |
|---|---|
| `answer` | Non-empty `answer_text`; at least one citation; every citation is a clause of a retrieved passage; numbers are grounded |
| `clarify` | A question; at least two options, each with clause IDs from the retrieved passages; no citations; never after the user already made a selection |
| `personal_record` | Non-empty `answer_text`; citations optional but known; numbers are grounded (so a personal figure such as "14 gün" is rejected) |
| `no_basis` | Non-empty `answer_text`; no citations; numbers limited to years in the question |

Citations of `answer`, `personal_record` and `no_basis` are checked for being known clauses. Violations are codes such as
`unknown_citation:<id>`, `answer_without_citation`, `ungrounded_number:<n>`.

### Numeric grounding

Numerals in `answer_text` are normalised (`6.000` becomes `6000`, `1,25` becomes `1.25`).
Every kind is checked: `answer_text`, and for `clarify` also the question and the option labels. Each numeral must be allowed. "Cited passage" means what the prompt shows for that passage, so
the allowed set is the numerals of the cited hits' `heading` and `text`, plus the numbers
that make up their `valid_from` and `valid_to` dates (year, month and day as integers),
plus four-digit numbers from 1900 to 2100 that occur in the question. For `clarify` the cited set is all retrieved passages; with no citations only question years are allowed. When every citation is unknown the number check is skipped and the bad citation is reported alone; with some known citations both codes are reported.

English answers (M7): for a question detected as English, the numerals of the answer are read
the English way, and the passages are still parsed as above. A numeral with a single
separator, exactly three digits after it and at most three digits before it (`6,000`, `6.000`)
has two readings, 6000 and 6.000. A numeral with another separator pattern is read as a
decimal (`1.5`, and `1,5` with a decimal comma), a numeral with grouped thousands
(`1,250,000`, `1.250.000`) as one whole number, and a number with both separators takes the
last one as the decimal mark (`1,250.50`, `1.250,50`). An English numeral is grounded when
any of its readings is in the allowed set, and the violation code names it as written
(`ungrounded_number:9,000`). The parser for passages, for Turkish answers
and for `must_include` items is unchanged, so the Turkish path is the one that was measured in
M3. The eval harness reads numeric `must_include` items of English answers by the same readings.

Known gaps: in Turkish answers and in passages, dot decimals such as "6.5" are read as "6"
and "5" (Turkish uses a decimal comma; "31.12.2025" stays three numbers on purpose). In English
answers, trailing fractional zeros are not normalised: "TRY 6,000.00" is read as 6000.00 and
"1.50" as 1.50, so neither is grounded by a passage's "6000" or "1,5". Numbers written as
words ("altı bin lira") are not checked. Unit and meaning are not checked either: a grounded
number in the wrong sentence passes.

Further gaps, found in the final M3 review and not fixed in M3:

- The prompt shows validity dates in ISO form (`2026-01-01`). An answer that quotes that
  date, or writes it as "01.01.2026", contains the numeral "01", but the allowed date numbers
  are integers ("1"), so it fails with `ungrounded_number:01`.
- A `k` suffix is not expanded: "$50k" in a passage yields "50", so an answer that writes
  "50.000" fails.
- Space-separated thousands ("6 000") are read as "6" and "000", which does not match 6000.
- Numbers the user wrote in the question are not allowed, only four-digit years. An answer
  that repeats "7.500 TL" or "16 şubat" from the question fails, and so does arithmetic on
  such numbers. Allowing every numeral of the question is not the fix: an instruction in the
  question could then plant a number (the integration test that asks for "90 gün" depends on
  "90" being rejected).

These are fixed together with the next logged evaluation run, so that the merged code is the
code that was measured.

### One retry, then the fallback

A malformed JSON reply (`malformed_output`), a schema violation (`schema_violation`) or
any rule violation counts as a failed attempt. After the first failure the same request
is sent again with one `<validator>CODE</validator>` element per violation appended to the
user message. After the second failure the response is `kind: no_basis`, `fallback: true`,
with a fixed Turkish message; the retrieved passages are listed by the caller. An
unreachable model (`LlmUnavailable`) is not retried here and propagates.

## Why not return the text anyway

A wrong number or a citation that points nowhere looks authoritative in an HR answer, and
the reader cannot tell. A visible "no verified answer" with the nearest clauses costs the
reader a click; an unverified figure can cost them money. Two attempts bound the latency.

## Consequences

Some correct answers are rejected (for example a computed sum, or a number the model
reformats). The violation codes of each request are recorded on its trace
(`rag.violations` on the `rag.ask` span); the evaluation summarises them only through the
first-attempt validation pass and fallback rates.
