# ADR 0013: English questions

Status: accepted. Date: 2026-12-09.

## Question

A user may ask in English. The corpus and the index are Turkish, and the M3 numbers were
measured with a Turkish prompt. How does an English question get an English answer with
clause citations, without changing the measured Turkish path?

## Decision

- **The server detects the language.** A word-list rule in plain Python
  (`answer/language.py`, no new dependency) reads each question as Turkish or English, and
  Turkish is the default. The rule and its limits are in `docs/results/M7-english.md`.
- **The prompt is chosen by language.** A Turkish question gets prompt p4, unchanged and
  pinned by a hash test. An English question gets p7: p4 with only the output language
  changed, and with Turkish system, menu and document names kept as the passages write them.
- **Code-side English texts.** The fixed fallback message has an English twin
  (`FALLBACK_TEXT_EN`). The date question of ADR 0006 comes from a code-side map of the
  corpus values of `basis_question` and `validity_basis` (for example "On what date was the
  expense made?"), with the Turkish text for an unmapped value, so the corpus and its hash do
  not change and no model call is made.
- **English numeral readings.** In an English answer, comma thousands (`6,000`) and dot
  decimals (`1.5`) are read the English way, and Turkish-formatted copies from a passage
  still match. Passages and Turkish answers are parsed as before (ADR 0007).
- **No request field.** `AskRequest` does not change. `AskResponse` gains the response-only
  field `answer_lang` (`"tr"` or `"en"`), so the demo page can mark the language of the
  answer for screen readers.
- **Dense retrieval for English questions.** Retrieval stays on the Turkish index. The rule
  fixed before the run: English questions move from hybrid to dense only if dense has at
  least 3 net paired wins over hybrid at Hit@3 on English dev. Dense vs hybrid on English
  dev was 5 / 1 / 22 (net dense +4), so the rule fired, and the owner chose dense for English
  questions and hybrid for Turkish ones. The setting `RETRIEVAL_METHOD_EN` (default `dense`)
  sits beside `RETRIEVAL_METHOD` (default `hybrid`). On English test, dense vs hybrid was
  26 / 1 / 57, and English hybrid fell from 70/84 for Turkish questions to 53/84
  (`docs/results/M7-english.md`).

Two choices were made by the owner during M7 and depart from the plan:

- **Retrieval.** The plan kept hybrid unless the rule fired; it fired, and the per-language
  setting above is the owner's choice.
- **Detection.** The plan counted "is" and "on" as Turkish, because they are also the ASCII
  spellings of Turkish "iş" and "on" (ten). The whole-branch review found that this sent
  short English questions such as "What is overtime?" to Turkish. The owner decided to fix
  the rule: "is" and "on" count for neither language, and common English contractions, NFC
  normalisation and the English words "paid", "holidays" and "weekends" were added. The rule
  was tuned on dev questions and hand-written unit-test cases only, never on test questions.

## Alternatives rejected

- **One bilingual prompt** for both languages. It would change the Turkish prompt and so
  invalidate the published M3 numbers.
- **Letting the model detect the language.** The fallback text, the date question (no model
  call, ADR 0006) and numeral parsing need the language with no model text to copy from, and
  a server rule can be tested without a model.
- **A `lang` field in the request.** Detection needs no client change, so the demo page, the
  MCP server and the evaluation harness keep working unchanged. A field would also let a
  client ask for an English answer to a Turkish question, which is a full English mode.
- **Translating the corpus,** that is, a full English mode with the 38 Örnek Şirket clauses
  translated. It changes the corpus and its hash and adds translated clauses to review; the
  project keeps clauses in their original language, and every citation stays a Turkish
  clause ID.
- **UI-only internationalisation.** Translating the interface labels does not answer an
  English question in English.

## Consequences

- A Turkish question runs the M3 path: the M7 rerun of the Turkish dev set matched repeat 1
  of the M3 dev rehearsal in every kind and every check.
- English answers are measured on frozen English dev and test sets that pair with the
  Turkish sets by question ID (manifest version 3). The English test numbers differ from the
  Turkish ones in prompt, retrieval method and question wording at once, so they do not
  compare the two languages.
- The detector has known limits: ASCII-typed Turkish with English HR nouns, or with "paid",
  "holidays" or "weekends", can be read as English; an English question such as "Is remote
  work allowed?" can be read as Turkish; very short ASCII Turkish fragments with "a", "an"
  or "it" can be read as English. A misread question gets an answer in the other language,
  with that language's prompt and retrieval method; its citations are still Turkish clause
  IDs. The rule knows Turkish and English only: a question in another language is read as
  Turkish unless it has enough words from the English list.
- Two retrieval methods serve the answer path, one per language. The compare panel of the
  demo still shows all three rankings.
- English answers over the English Clef originals are not measured; English questions
  retrieve from the Turkish index only.
