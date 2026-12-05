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
| `clarify` | A question; at least two options; each option's clause IDs come from the retrieved passages; never after the user already made a selection |
| `personal_record` | Non-empty `answer_text`; citations optional but known; numbers are grounded (so a personal figure such as "14 gün" is rejected) |
| `no_basis` | Non-empty `answer_text`; no citations |

Citations are checked for every kind. Violations are codes such as
`unknown_citation:<id>`, `answer_without_citation`, `ungrounded_number:<n>`.

### Numeric grounding

Numerals in `answer_text` are normalised (`6.000` becomes `6000`, `1,25` becomes `1.25`).
Each must be allowed. "Cited passage" means what the prompt shows for that passage, so
the allowed set is the numerals of the cited hits' `heading` and `text`, plus the numbers
that make up their `valid_from` and `valid_to` dates (year, month and day as integers),
plus four-digit numbers from 1900 to 2100 that occur in the question. Numeric grounding
runs only when the citations themselves are valid, so a bad citation is reported alone.

Known gap: numbers written as words ("altı bin lira") are not checked. Unit and meaning
are not checked either: a grounded number in the wrong sentence passes.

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
reformats). The violation codes are recorded per request so the rate can be measured.
