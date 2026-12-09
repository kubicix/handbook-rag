# M7 English Questions Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task by task.
> Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A user asks in English; the API retrieves from the existing Turkish indexes and
answers in English, while clauses stay in their original language and every citation is
still a clause ID.

**Architecture:** The server detects the question's language with a small hand-written
rule (no model call, no new dependency) and picks the prompt by language: Turkish
questions keep prompt p4 byte for byte, English questions get a new prompt p7 that differs
only in the output language. The detected language also selects the server-built texts
(fallback message, date clarification) and how numerals in the answer are parsed. Retrieval
is unchanged: hybrid over the Turkish `fixed` index, measured on an English dev set before
anything is decided.

**Tech stack:** Python 3.13, FastAPI, pydantic, pytest; Ollama `gemma4:12b` and
`bge-m3:567m` for the live steps.

**Spec:** [docs/design.md](../design.md), sections 8, 9, 10 and 15; ADR 0006, 0007, 0008,
0009 and 0011. Depends on M3 (pipeline, eval harness) and M5 (claims sheet, README guards).

## Owner decisions needed

Each item has a recommendation. Task 0 records the answers in
`.superpowers/sdd/M7-english-questions/decisions.md` (untracked) before Task 1 starts.
Tasks marked "gated" run only with the answer shown.

| ID | Decision | Recommendation | Why |
|---|---|---|---|
| D1 | Does `AskRequest` get a `lang` field? | **No.** The server detects the language. | Design section 9 changes only with the owner; detection needs no client change, and the UI, the MCP server and the eval harness keep working unchanged. A field would also let a client ask for an English answer to a Turkish question, which is the rejected "full English mode". |
| D2 | Who decides the answer language: a server-side detector, or the model ("answer in the language of the question")? | **Server-side detector, default `tr`.** | Three outputs need the language with no model text to copy from: the fixed fallback message, the date clarification (no model call, ADR 0006) and numeral parsing in validation. A server rule is testable without a model, and it keeps the Turkish prompt identical to p4, so the M3 numbers stay reproducible on the current code. A one-prompt design would change the Turkish prompt and invalidate them. |
| D3 | Does `AskResponse` get a response-only field `answer_lang: Literal["tr", "en"]`? | **Yes**, response only. | The Angular view hard-codes `lang="tr"` on the answer text, the clarify question and the option labels (`web/src/app/ask/answer-view.ts`). An English answer marked `lang="tr"` is read with Turkish pronunciation by screen readers. Without the field the web client would have to guess from `prompt_version`. If **no**: skip Task 6 and list the wrong `lang` attribute under "What missed". |
| D4 | Is an English test set made and frozen? | **Yes**: translate all 96 test questions and freeze them before any English run, dev or test. | Without it every M7 number is a dev number (n = 32) measured on the set the prompt was tuned on. The project's rule is that published numbers come from a frozen test set; the order (freeze first) is what makes the test numbers honest. If **no**: skip Task 1 Step 5's test part and Task 8; every M7 claim is labelled dev. |
| D5 | Who reviews the English translations before the freeze? | **The owner** (new owner task O9), as with O3. | The translations decide what is measured. If delegated to Claude, the results file, the manifest `approved_by` and the claims sheet say so, as for the Clef translations. |
| D6 | Policy for ambiguous and lexical-trap questions whose ambiguity is weaker in English (for example "Promosyon ne zaman?", whose two readings are a career promotion and a bank payment). | **Keep `expected_kinds` and gold identical** to the Turkish question; choose English wording that keeps both readings where English allows it; where it does not, say so in `notes` with the prefix `translation:`. Misses on those questions are published with that cause. | Identical gold keeps the English and Turkish runs paired by question ID, which is the main comparison of M7. |
| D7 | Language of the date clarification for an English question (the text comes from the corpus field `basis_question`, which is Turkish). | **A code-side English map** for the two `basis_question` values and the two `validity_basis` values, with the Turkish text as fallback for an unmapped value. | A corpus change would alter the corpus hash and need a manifest entry; leaving it Turkish asks an English user a Turkish question. ADR 0006 forbids a model call here. |
| D8 | Scope of the numeric-grounding fix. ADR 0007 lists English "6,000" (read as a decimal) among known gaps "fixed together with the next logged evaluation run". | **English answers only**: in an English answer, comma thousands (`6,000`) and dot decimals (`1.5`) are read the English way, and Turkish-formatted numbers copied from a passage (`6.000`, `1,25`) still match. Passages and Turkish answers are parsed exactly as today. The other ADR 0007 gaps (`01` in ISO dates, `50k`, space thousands, numbers echoed from the question) stay open and are listed. | Changing the Turkish parser changes the measured Turkish path and needs a new Turkish test run. |
| D9 | Faithfulness labels on the English test run (only with D4 yes). | **Claude labels repeat 1 on the owner's delegation**, same rubric, stated as in M3. | Same practice and wording as M3, so the two numbers compare. |
| D10 | English sample-question chips in the demo. | **No chips in M7**; English questions go in the README only. | The chips come from `sample_questions` in `data/collections/*/collection.yaml`, so adding one changes the corpus hash and needs a manifest entry. |
| D11 | Wording changes to binding documents: the roadmap Global Constraint "Corpus, questions and answers are Turkish", design sections 1, 8, 9 (D3), 10, 11, 13 and 16, and a new M7 row in the roadmap table. | **Approve the wording in Task 9 Step 1**, before the commit. | The design is the owner's document. |
| D12 | Retrieval method for English questions, if the dev measurement separates them (Task 7). | **Decide only if the rule fires.** The rule, fixed now: the English path changes from hybrid to dense only if dense has at least 3 net paired wins over hybrid at Hit@3 on English dev (the M2 rule). Otherwise hybrid stays and nothing changes. | A per-language method needs a new setting in design section 9, which is the owner's call. |

## Global Constraints

The list in [docs/roadmap.md](../roadmap.md#global-constraints) is binding, with the change
D11 approves to "Corpus, questions and answers are Turkish". For this milestone in
particular:

- No LangChain or agent framework; the pipeline stays single-pass (ADR 0011). Detection is
  plain Python with no new dependency.
- A Turkish question runs exactly the M3 code path: prompt p4 text unchanged (pinned by hash
  in Task 3), the same fallback text, the same numeral parsing.
- Prompt versions p5 and p6 are taken in `docs/results/prompt-log.md`. The English prompt is
  **p7**; English iterations are p8, p9 and so on. A rejected iteration keeps its number.
- `eval/questions/test.jsonl` and `dev.jsonl` do not change. The English files are new and
  enter the manifest (version 3) before any English measurement.
- Tune on dev only. Every test run is logged in `eval/TEST_RUNS.md`. No metric threshold is
  an exit criterion. Misses are published with their cause.
- Every published number comes from a dated results file that states commit, corpus hash,
  question-file hash, model tags and digests, prompt version, question language, hardware
  and repeat count.
- The word the roadmap reserves for the README disclaimer appears nowhere else. Tracked files are plain
  English. Do not edit `docs/plans/HANDOFF.md`.
- Clauses are never translated. Every citation is a clause ID from the Turkish index.

## Review Focus

- An English question typed with a Turkish word in it ("How many days of yıllık izin do I
  get?"): one Turkish letter must not flip it to Turkish if the rest is English. Task 2.
- A Turkish question typed without diacritics ("maas bordromu nereden indirebilirim", and
  ASCII words that are also English, such as "on gun izin" or "is yerinde"): must stay
  Turkish, or the M3 path changes. Task 2.
- An English answer that writes "6,000", "6.000" or "TRY 6,000" for the passage's
  "6.000 TL", or "1.5 days" for "1,5 gün": grounded. "9,000" when the passage says 6.000:
  rejected. Task 4.
- An English versioned question with an English date ("I bought the course on 31 December
  2025"; "on 12/31/2025"): the 2025 clause; with no year: an English date clarification and
  no generation call. Task 3 (pipeline with fakes) and Task 7 (live).
- An English question whose answer fails validation twice: the fallback text is English,
  `fallback: true`, passages listed. Task 3.

---

### Task 0: Decisions and baseline (orchestrator)

**Files:** none tracked. Create `.superpowers/sdd/M7-english-questions/decisions.md`.

- [ ] **Step 1: Owner.** Ask the owner D1 to D12 (D11 and D12 can wait for their tasks).
  Record each answer with the date. Stop if D1 is "yes": this plan assumes no request field.
- [ ] **Step 2: Branch and baseline.** `git switch -c m7-english-questions` from `main`;
  `cd api && uv run pytest -q` and `uv run ruff check .`. Expected: all pass (412 passed and
  1 xfailed at M6), lint clean. Record the counts in the ledger.

### Task 1: English question sets and the freeze

**Files:**
- Create: `eval/questions/dev-en.jsonl` and, with D4, `eval/questions/test-en.jsonl`
- Modify: `api/src/handbook_rag/eval/dataset.py` (add `validate_translation`)
- Modify: `api/src/handbook_rag/eval/freeze.py` (optional English keys)
- Modify: `eval/README.md` (an "English sets" section, and the sentence "The questions are
  Turkish" becomes "The questions are Turkish; the English sets are translations of them"),
  `eval/MANIFEST.json` (version 3, by the CLI), `docs/adr/0008-evaluation-method.md` (the
  freeze-rule paragraph names the two optional English hashes)
- Test: `api/tests/unit/test_question_data.py`, `api/tests/unit/test_freeze.py`

**Interfaces:**
- Produces: `validate_translation(en: list[Question], tr: list[Question]) -> list[str]`;
  file names `eval/questions/{split}-en.jsonl`; manifest keys `dev_en_sha256` and
  `test_en_sha256`; constants `DEV_EN`, `TEST_EN` in `freeze.py`.

**Rules for the English files.** Same IDs, in the same order, as the Turkish file. Each line
equals its Turkish line in `id`, `collection`, `family`, `tags`, `as_of`, `expected_kinds`,
`gold_clause_ids`, `clarify_gold`, and in the follow-up's `clarification`,
`expected_kinds` and `gold_clause_ids`. Only `question`, `must_include`, `must_not_match`,
`notes` and the follow-up's `must_include` and `must_not_match` may differ. The `ascii` tag
stays on its question as a pairing label (the English text has no Turkish letters anyway).
`must_include` keeps numerals as the clause writes them (the scorer matches numerals by value,
Task 4) and keeps names of systems, menus, forms and documents in Turkish as the clause writes
them ("Belgelerim", "Bordrolar"), because p7 tells the model to keep those names. Other
`must_include` words are written in English. Every numeric `must_not_match` pattern accepts
both separators, for example `(?<![\d.,])9[.,]?000(?![\d])`, and currency patterns cover
`TL`, `TRY` and `lira`. Ambiguity follows D6.

- [ ] **Step 1: Write the failing tests** in `test_question_data.py`

```python
def test_english_dev_set_is_valid_and_parallel() -> None:
    en = load_questions(REPO / "eval/questions/dev-en.jsonl")
    tr = load_questions(REPO / "eval/questions/dev.jsonl")
    assert validate_questions(en, REPO / "data/collections", "dev") == []
    assert validate_translation(en, tr) == []

def test_english_test_set_is_valid_and_parallel() -> None:  # with D4
    en = load_questions(REPO / "eval/questions/test-en.jsonl")
    tr = load_questions(REPO / "eval/questions/test.jsonl")
    assert validate_questions(en, REPO / "data/collections", "test") == []
    assert validate_translation(en, tr) == []

def test_translation_differences_are_reported() -> None:
    tr = load_questions(REPO / "eval/questions/dev.jsonl")[:2]
    en = [tr[0].model_copy(update={"question": "Where can I download my payslip?",
                                    "gold_clause_ids": ["bordro/itiraz"]}),
          tr[1]]
    problems = validate_translation(en, tr)
    assert "os-dev-001: gold_clause_ids differs from the Turkish question" in problems
    assert "os-dev-002: question is the Turkish text" in problems
    assert "ids differ from the Turkish file: os-dev-002" in validate_translation(en[:1], tr)
```

  In `test_freeze.py`, using the existing `tmp_repo` fixture (it has Turkish files and no
  manifest):

```python
def test_english_files_enter_the_manifest(tmp_repo: Path) -> None:
    freeze(tmp_repo, reason="initial", approved_by="Owner")          # version 1, no English keys
    assert check_frozen(tmp_repo) == []
    (tmp_repo / DEV_EN).write_text('{"id": "d"}\n', encoding="utf-8")
    assert check_frozen(tmp_repo) == [f"{DEV_EN} is not in manifest version 1"]
    entry = freeze(tmp_repo, reason="add English dev", approved_by="Owner")
    assert entry["dev_en_sha256"] == file_sha256(tmp_repo / DEV_EN)
    assert "test_en_sha256" not in entry and check_frozen(tmp_repo) == []
    (tmp_repo / DEV_EN).write_text('{"id": "e"}\n', encoding="utf-8")
    assert check_frozen(tmp_repo) == [f"{DEV_EN} changed since manifest version 2"]
    (tmp_repo / DEV_EN).unlink()
    assert check_frozen(tmp_repo) == [f"{DEV_EN} is missing (manifest version 2 records it)"]
```

- [ ] **Step 2: Run them.** `cd api && uv run pytest tests/unit/test_question_data.py tests/unit/test_freeze.py -q`. Expected: the new tests fail (missing files and names).
- [ ] **Step 3: Implement `validate_translation`** in `dataset.py`. Messages are exactly
  `"ids differ from the Turkish file: <ids, comma-separated>"` (set-level, no prefix),
  `"<id>: <field> differs from the Turkish question"` per pinned field (follow-up fields as
  `follow_up.<field>`), and `"<id>: question is the Turkish text"` when `normalise` gives the
  same key. Language detection is not checked here (Task 2 adds that test).
- [ ] **Step 4: Extend `freeze.py`.** `_hashes` adds `dev_en_sha256` / `test_en_sha256` for
  each English file that exists. `check_frozen` compares the keys present in both the last
  entry and the current hashes; it reports an English file that exists but has no key in the
  last entry as `"<path> is not in manifest version <n>"`, and a key in the last entry whose
  file is gone as `"<path> is missing (manifest version <n> records it)"`. Old entries without
  English keys stay valid. Update the module docstring of `freeze.py` with the two keys.
- [ ] **Step 5: Draft the translations.** The implementer writes `dev-en.jsonl` (32 lines)
  and, with D4, `test-en.jsonl` (96 lines) by the rules above, with plain, employee-style
  English (no copying of clause sentences, colloquial questions stay colloquial). Then add the
  "English sets" section to `eval/README.md`: the files, the pairing rule, the
  `must_include`/`must_not_match` conventions above, and the D6 `translation:` note.
- [ ] **Step 6: Run the tests.** Expected: all of Step 1 pass except
  `test_repository_is_frozen`, which now fails with
  `eval/questions/dev-en.jsonl is not in manifest version 2`.
- [ ] **Step 7: Owner (O9, per D5).** The orchestrator sends both English files to the owner
  with a side-by-side view (Turkish question, English question, notes). The owner's edits go
  in; Step 6 runs again.
- [ ] **Step 8: Freeze (orchestrator, after the owner's approval in chat).**
  `uv run handbook-rag eval freeze --reason "v3: add the English dev and test question sets (M7); Turkish files unchanged" --approved-by "<as D5 says>"`.
  Expected: entry version 3 whose `test_sha256`, `dev_sha256` and `corpus_tree_sha256` equal
  version 2's. Full `uv run pytest -q`: all pass.
- [ ] **Step 9: Commit.**
  `git commit -m "feat(eval): add English dev and test question sets and freeze them as manifest v3"`

### Task 2: Question language detector

**Files:**
- Create: `api/src/handbook_rag/answer/language.py`
- Test: `api/tests/unit/test_language.py`

**Interfaces:**
- Produces: `QuestionLang = Literal["tr", "en"]` and
  `detect_question_language(question: str) -> QuestionLang`.

**The rule** (the tests below do not fully determine it, so it is fixed here):

1. Replace `İ` with `i`, then `str.lower()` (not `tr_fold`: mapping `I` to `ı` would turn
   the English "I" into a Turkish letter), then split into words on anything that is not a
   letter or an apostrophe.
2. Count `en` = words in `EN_WORDS`, `tr` = words in `TR_WORDS` plus words that contain one of
   `çğışöü`.
3. Return `"en"` when `en >= 2` and `en > tr`, or when `en == 1`, `tr == 0` and the question
   has at most four words. Otherwise `"tr"`.

`EN_WORDS` holds English function words and question words that are not Turkish words in
ASCII: `the, a, an, what, how, when, where, which, who, why, do, does, did, am, are, was,
were, my, me, you, your, i, i'm, i've, have, has, get, many, much, for, of, to, with, about,
should, will, would, could, there, this, that, it, if, after, before, from, be, policy, leave,
days, salary, allowance`. It must not contain words that are also Turkish in ASCII: `on`
(ten), `is` ("iş" without its letter), `can`, `bin`, `son`, `pay` (share), `limit`, `plan`,
`program`. `TR_WORDS` holds common Turkish words in ASCII:
`ne, nedir, nasil, kac, mi, mu, mudur, var, yok, icin, ben, benim, bu, su, ve, ile, gun, izin,
izni, maas, nereden, nerede, zaman, hangi, neden, kadar, olur, sonra, once, yillik, bir, de,
da, ki, gibi, on, is`. The lists may grow to make the dev tests pass; they may not be tuned on
`test.jsonl` or `test-en.jsonl`.

- [ ] **Step 1: Write the failing tests**

```python
@pytest.mark.parametrize("question", [q.question for q in load_questions(DEV)])
def test_every_turkish_dev_question_is_turkish(question):
    assert detect_question_language(question) == "tr"

@pytest.mark.parametrize("question", [q.question for q in load_questions(DEV_EN)])
def test_every_english_dev_question_is_english(question):
    assert detect_question_language(question) == "en"

@pytest.mark.parametrize("question, lang", [
    ("maas bordromu nereden indirebilirim", "tr"),
    ("on gun izin hakkim var mi", "tr"),
    ("is yerinde yemek karti ne kadar", "tr"),
    ("How many days of yıllık izin do I get?", "en"),
    ("Where is my payslip?", "en"),       # "is" counts as Turkish, "where" and "my" as English
    ("Vacation policy?", "en"),           # one English word, short, no Turkish word
    ("izin policy?", "tr"),               # a tie goes to the default
    ("6.000 TL?", "tr"),                  # no words of either list: default
    ("Hangi limit geçerli?", "tr"),
    ("yemek karti limit", "tr"),          # "limit" is Turkish too, so not in EN_WORDS
    ("Limit?", "tr"),
])
def test_edge_cases(question, lang):
    assert detect_question_language(question) == lang
```
- [ ] **Step 2: Run them.** `uv run pytest tests/unit/test_language.py -q`. Expected: fail (no module).
- [ ] **Step 3: Implement** `language.py` with the rule above. Module docstring: the rule,
  the default, and that the lists were fitted on dev only.
- [ ] **Step 4: Run them.** Expected: all pass.
- [ ] **Step 5: Commit.** `git commit -m "feat(answer): detect whether a question is Turkish or English"`

### Task 3: Prompt p7 and the language-aware pipeline

**Files:**
- Modify: `api/src/handbook_rag/answer/prompts.py`, `answer/pipeline.py`,
  `answer/versioning.py`, `answer/validation.py` (fallback text only), `answer/schema.py`
  (with D3), `api/src/handbook_rag/eval/runinfo.py` (import only; Task 5 finishes it)
- Modify: `api/tests/fixtures/stub_script_samples.json` (one English entry)
- Test: `api/tests/unit/test_prompts.py`, `api/tests/unit/test_pipeline_errors.py` or a new
  `api/tests/unit/test_pipeline_language.py`, `api/tests/integration/test_ask.py`

**Interfaces:**
- Consumes: `detect_question_language` (Task 2).
- Produces:
  - `PROMPTS: dict[QuestionLang, tuple[str, str]] = {"tr": ("p4", SYSTEM), "en": ("p7", SYSTEM_EN)}`;
    `SYSTEM` keeps its name and text; `PROMPT_VERSION = "p4"` stays as an alias of
    `PROMPTS["tr"][0]` so old imports keep working.
  - `build_answer_prompt(question, hits, *, chosen=None, lang: QuestionLang = "tr") -> tuple[str, str]`
    (user message unchanged; only the system message depends on `lang`).
  - `build_date_prompt(question, validity_basis, lang: QuestionLang = "tr")`: for `en` the
    `Date wanted:` value is `BASIS_EN.get(validity_basis, validity_basis)`.
  - `BASIS_EN = {"harcama tarihi": "the expense date", "çalışılan gün": "the day worked"}` and
    `BASIS_QUESTION_EN = {"Harcama hangi tarihte yapıldı?": "On what date was the expense made?",
    "Hangi tarihte çalıştığınız gün için soruyorsunuz?": "On what date did you work that day?"}`
    (with D7; the owner may reword).
  - `FALLBACK_TEXT` unchanged; `FALLBACK_TEXT_EN = "I could not produce a verified answer to this question. The closest clauses are listed below."`;
    `generate_validated(..., lang: QuestionLang = "tr")` picks the text.
  - `select_version(chat, hits, req, trigger_rank, lang: QuestionLang = "tr")`: the date
    clarification asks `BASIS_QUESTION_EN.get(q, q)` for `en`.
  - `AskResponse.prompt_version` is the version actually used; with D3,
    `AskResponse.answer_lang: Literal["tr", "en"] = "tr"`.
  - Span attribute `rag.question_lang` on `rag.ask`.

**p7 text.** `SYSTEM_EN` is `SYSTEM` with exactly three changes: rule 2 becomes "Write
answer_text in English, in at most three sentences. Keep the names of systems, menus, forms
and documents as the passages write them."; in rule 5 "a short Turkish label" becomes "a short
English label" and "Put the question to the employee in clarify_question" becomes "Put the
question to the employee, in English, in clarify_question"; rule 10 adds "The passages are in
Turkish." after its first sentence. Nothing else changes, so a p4/p7 diff shows only the
language.

- [ ] **Step 1: Write the failing tests** in `test_prompts.py`

```python
P4_SHA256 = "16fa74be20277cb0bf914526b450a1317ac360612204ae6b2e3c4d1c070b5e8f"
DATE_SHA256 = "8f8ada5158bdb191be1a7db88c84420f8d780bfb43a8b1a5d0d5e03a412786c3"

def test_p4_and_the_date_prompt_are_unchanged():
    assert hashlib.sha256(SYSTEM.encode()).hexdigest() == P4_SHA256
    assert hashlib.sha256(DATE_SYSTEM.encode()).hexdigest() == DATE_SHA256
    assert PROMPTS["tr"] == ("p4", SYSTEM) and PROMPT_VERSION == "p4"

def test_p7_is_p4_with_only_the_language_changed():
    expected = (
        SYSTEM.replace(
            "2. Write answer_text in Turkish, in at most three sentences.",
            "2. Write answer_text in English, in at most three sentences. Keep the names of "
            "systems, menus, forms and documents as the passages write them.",
        )
        .replace("Put the question to the employee in clarify_question",
                 "Put the question to the employee, in English, in clarify_question")
        .replace("a short Turkish label", "a short English label")
        .replace("applies only to dates inside that range.",
                 "applies only to dates inside that range. The passages are in Turkish.")
    )
    assert PROMPTS["en"] == ("p7", expected) and expected != SYSTEM

def test_english_prompt_keeps_the_turkish_passages():
    system, user = build_answer_prompt("Which limit applies?", [limit_2025_hit], lang="en")
    assert system == PROMPTS["en"][1]
    assert "Geçerlilik: 2025-01-01 – 2025-12-31 (harcama tarihi)" in user

def test_english_date_prompt_names_the_basis_in_english():
    _, user = build_date_prompt("I paid on 31 December 2025", "harcama tarihi", lang="en")
    assert user.startswith("Date wanted: the expense date")
```

  Pipeline tests with `FakeChat` and the existing fakes (no model):

```python
async def test_english_question_uses_p7_and_reports_it(pipeline_with):
    pipe, chat = pipeline_with([{"kind": "answer", "answer_text": "Download it from Belgelerim.",
                                 "citations": ["bordro/erisim"]}])
    resp = await pipe.ask(AskRequest(collection_id="ornek-sirket",
                                     question="Where can I download my payslip?"))
    assert chat.calls[0]["system"] == PROMPTS["en"][1]
    assert resp.prompt_version == "p7" and resp.answer_lang == "en"   # answer_lang with D3
    assert [c.clause_id for c in resp.citations] == ["bordro/erisim"]

async def test_turkish_question_is_unchanged(pipeline_with):
    pipe, chat = pipeline_with([{"kind": "answer", "answer_text": "Belgelerim > Bordrolar.",
                                 "citations": ["bordro/erisim"]}])
    resp = await pipe.ask(AskRequest(collection_id="ornek-sirket",
                                     question="Maaş bordromu nereden indirebilirim?"))
    assert chat.calls[0]["system"] == SYSTEM and resp.prompt_version == "p4"

async def test_english_fallback_text(pipeline_with):
    bad = {"kind": "answer", "answer_text": "It is 99,000.", "citations": ["bordro/erisim"]}
    pipe, _ = pipeline_with([bad, bad])
    resp = await pipe.ask(AskRequest(collection_id="ornek-sirket", question="What is my limit?"))
    assert resp.fallback and resp.answer_text == FALLBACK_TEXT_EN

async def test_english_versioned_question_without_year_gets_an_english_date_question(pipeline_with):
    pipe, chat = pipeline_with([{"date": None}], hits=[versioned_limit_hit])
    resp = await pipe.ask(AskRequest(collection_id="ornek-sirket",
                                     question="What is the training budget limit?"))
    assert resp.kind == "clarify" and resp.attempts == 0
    assert resp.clarification.question == "On what date was the expense made?"
    assert len(chat.calls) == 1   # the date extraction only, no generation

async def test_english_dated_question_selects_the_version(pipeline_with):
    answer = {"kind": "answer", "answer_text": "The 2025 limit is 6,000 TL.",
              "citations": ["egitim/2025/limit"]}
    pipe, chat = pipeline_with([{"date": "2025-12-31"}, answer], hits=[versioned_limit_hit])
    resp = await pipe.ask(AskRequest(collection_id="ornek-sirket",
                                     question="I paid for a course on 31 December 2025. What is the limit?"))
    assert pipe_search(pipe).calls[-1]["as_of"] == date(2025, 12, 31)
    assert resp.kind == "answer" and chat.calls[0]["user"].startswith("Date wanted: the expense date")
```

  `pipeline_with(outputs, hits=[hit("bordro/erisim")])` is a local fixture returning
  `(AnswerPipeline(FakeSearch(hits), FakeChat(outputs), CorpusStore(DATA), settings), chat)`,
  with `FakeSearch`, `FakeChat` and `hit` from `tests/unit/fakes.py`, `DATA` the repository's
  `data/collections`, and `Settings(llm_provider="stub", k_context=5)`; `pipe_search(pipe)`
  returns that `FakeSearch` (keep a reference in the fixture instead if simpler). If
  `expand_to_clauses` rejects clause-level hits, build the pipeline as `_pipeline` in
  `tests/unit/test_telemetry.py` does (fake Elasticsearch returning one window) and record the
  `as_of` there. `versioned_limit_hit` is `hit("egitim/2025/limit", version="2025",
  valid_from=date(2025, 1, 1), valid_to=date(2025, 12, 31), validity_basis="harcama tarihi",
  basis_question="Harcama hangi tarihte yapıldı?", text="Üst sınır 6.000 TL.")`.

  A test that every `basis_question` and `validity_basis` in `data/collections` has an entry
  in `BASIS_QUESTION_EN` and `BASIS_EN` (load both collections with `load_collection`).

  In `tests/integration/test_ask.py`, next to `test_input_limits` (its `client` is built from
  `samples_settings` with `SCRIPT = tests/fixtures/stub_script_samples.json`), using a new
  script entry for "How many vacation days do I get?" that answers in English and cites
  `vacation-sick/vacation`:

```python
async def test_english_question_gets_an_english_answer_with_clause_citations(client):
    body = (await post(client, "clef", "How many vacation days do I get?")).json()
    assert body["prompt_version"] == "p7" and body["kind"] == "answer"
    assert all("/" in c["clause_id"] for c in body["citations"])
```

- [ ] **Step 2: Run them.** Expected: the new tests fail; the hash test passes already (it
  pins the current text).
- [ ] **Step 3: Implement.** `AnswerPipeline._ask` detects the language once and passes it
  to `select_version`, `build_answer_prompt`, `generate_validated` and the response;
  `_date_clarify` and `_respond` take the version from `PROMPTS[lang][0]`. With D3 add
  `answer_lang` to `AskResponse` with the default `"tr"`.
- [ ] **Step 4: Run** `uv run pytest -q` and `uv run ruff check .`. Expected: all pass.
- [ ] **Step 5: Commit.** `git commit -m "feat(answer): answer English questions in English with prompt p7"`

### Task 4: Numerals in English answers

**Files:**
- Modify: `api/src/handbook_rag/answer/validation.py`, `api/src/handbook_rag/eval/answer_eval.py`
- Test: `api/tests/unit/test_validation.py`, `api/tests/unit/test_answer_checks.py`

**Interfaces:**
- Consumes: `QuestionLang` (Task 2); `generate_validated(..., lang)` (Task 3).
- Produces: `numerals(text) -> set[str]` stays exactly as it is (Turkish parsing, used for
  passages, Turkish answers and `must_include` items). New:
  `numeral_readings(text: str) -> list[frozenset[str]]`, one entry per numeral of an English
  text, holding its possible normalised values: `6,000` gives `{"6000", "6.000"}`, `6.000`
  gives `{"6000", "6.000"}`, `1.5` gives `{"1.5"}`, `1,5` gives `{"1.5"}` (a comma followed by
  one or two digits is a decimal comma), `15` gives `{"15"}`. In an English answer a numeral is
  grounded when **any** of its readings is in the allowed set; the violation code names the
  numeral as written (`ungrounded_number:9,000`).
  `validate_answer(answer, hits, question, *, selection_made=False, lang="tr")`: for `"tr"`
  today's code path; for `"en"` the answer texts go through `numeral_readings`, the allowed set
  is built from the passages with `numerals` as today.
  `check_answer(..., lang: QuestionLang = "tr")`: for `"en"` a numeric `must_include` item
  (parsed with `numerals`) matches when its value is among the readings of some numeral of the
  answer.

- [ ] **Step 1: Write the failing tests**

```python
def test_turkish_parsing_is_unchanged():
    assert numerals("Üst sınır 6.000 TL, ayda 1,25 gün, 2025’te %10") == {"6000", "1.25", "2025", "10"}

@pytest.mark.parametrize("text, allowed", [
    ("The limit is 6,000 TL.", True), ("The limit is TRY 6,000.", True),
    ("The limit is 6.000 TL.", True), ("The limit is 6000 TL.", True),
    ("The limit is 9,000 TL.", False), ("It is 1.5 days per month.", True),
    ("It is 1,5 days per month.", True), ("It is 15 days.", False),
])
def test_english_answer_numbers_against_a_turkish_passage(text, allowed):
    hits = [hit("egitim/2025/limit", text="Üst sınır 6.000 TL; ayda 1,5 gün.")]
    answer = LlmAnswer(kind="answer", answer_text=text, citations=["egitim/2025/limit"])
    codes = validate_answer(answer, hits, "What is the limit?", lang="en")
    assert (not any(c.startswith("ungrounded_number") for c in codes)) is allowed

def test_english_answer_may_repeat_a_year_from_the_question():
    hits = [hit("egitim/2025/limit", text="Üst sınır 6.000 TL.")]
    answer = LlmAnswer(kind="answer", answer_text="In 2025 the limit is 6,000 TL.",
                       citations=["egitim/2025/limit"])
    assert validate_answer(answer, hits, "What was the limit in 2025?", lang="en") == []
```

  In `test_answer_checks.py`:

```python
def test_english_must_include_matches_numbers_by_value() -> None:
    c = check_answer(["answer"], ["egitim/2025/limit"], ["6.000"], [r"(?<![\d.,])9[.,]?000"],
                     None, resp("answer", "The cap is 6,000 TL.", ["egitim/2025/limit"]),
                     lang="en")
    assert c.must_include_ok and c.must_not_match_ok
```

- [ ] **Step 2: Run them.** Expected: the English cases fail; the Turkish case passes.
- [ ] **Step 3: Implement** `numeral_readings` and thread `lang` through `validate_answer`,
  `_check_numbers`, `_attempt` and `check_answer`. `numerals` and `_allowed_numerals` do not
  change.
- [ ] **Step 4: Run** `uv run pytest -q`. Expected: all pass.
- [ ] **Step 5: Update ADR 0007.** Under "Numeric grounding" add a paragraph "English answers
  (M7)" stating the reading rule and that the Turkish path is unchanged; move "English
  '6,000'" out of the open gaps; leave the other gaps listed as open.
- [ ] **Step 6: Commit.** `git commit -m "fix(answer): read English number formats in English answers"`

### Task 5: Evaluation plumbing for English questions

**Files:**
- Modify: `api/src/handbook_rag/cli.py`, `api/src/handbook_rag/eval/runinfo.py`,
  `api/src/handbook_rag/eval/answer_eval.py`, `api/src/handbook_rag/eval/compare.py`,
  `api/src/handbook_rag/eval/report.py`
- Test: `api/tests/unit/test_cli.py`, `api/tests/unit/test_compare.py`,
  `api/tests/unit/test_report.py`, `api/tests/integration/test_answer_eval.py`

**Interfaces:**
- Consumes: `PROMPTS` (Task 3), `detect_question_language` (Task 2),
  `check_answer(..., lang)` (Task 4).
- Produces:
  - `--question-lang {tr,en}` (default `tr`) on `eval retrieval` and `eval answers`; the file
    read is `eval/questions/{split}.jsonl` for `tr` and `{split}-en.jsonl` for `en`.
    `--question-lang en` with `--index-lang en` exits 2 with
    `"English questions run on the Turkish index only"`.
  - `collect_run_info(settings, split, repeats=1, *, repo, question_lang="tr")`; `RunInfo`
    gains `question_lang: str = "tr"` (default, so older results files still load), hashes the
    file actually read, and stamps `prompt_version=PROMPTS[question_lang][0]`. The report
    header prints `- question language: <lang>`.
  - `run_answer_eval` scores each row with `lang=detect_question_language(q.question)`.
  - `compare_runs(a, b, *, method="hybrid", k=3, pair_by_id: bool = False)`: with
    `pair_by_id` the question-file hashes may differ; the question IDs must still match.
    CLI flag `eval compare --pair-by-id`; the printed result says "paired by question ID
    across question files".

- [ ] **Step 1: Write the failing tests**

```python
def test_question_lang_selects_the_english_file(tmp_repo):
    stub_settings = Settings(llm_provider="stub", data_dir=tmp_repo / "data/collections")
    info = asyncio.run(collect_run_info(stub_settings, "dev", repo=tmp_repo, question_lang="en"))
    assert info.question_lang == "en" and info.prompt_version == "p7"
    assert info.questions_sha256 == file_sha256(tmp_repo / "eval/questions/dev-en.jsonl")

def test_old_results_files_load_as_turkish():
    report = AnswerReport.model_validate_json(Path(M3_DEV_FINAL).read_text(encoding="utf-8"))
    assert report.info.question_lang == "tr"

def test_english_questions_on_the_english_index_are_refused(capsys):
    assert main(["eval", "retrieval", "--split", "dev", "--question-lang", "en",
                 "--index-lang", "en", "--out", "x.json"]) == 2
    assert "English questions run on the Turkish index only" in capsys.readouterr().err

def test_compare_across_languages_needs_pair_by_id():
    tr, en = retrieval_report("tr-hash"), retrieval_report("en-hash")
    with pytest.raises(ValueError, match="different question files"):
        compare_runs(tr, en)
    assert compare_runs(tr, en, pair_by_id=True).n == 2
```

  `tmp_repo` is a temporary repository with `eval/questions/dev.jsonl`, `dev-en.jsonl` and
  `data/collections/` (copy the `tmp_repo` fixture of `test_freeze.py`). `M3_DEV_FINAL` is
  `docs/results/data/m3-dev-final.json` (use `eval report`'s loader if `AnswerReport` is not
  the right type for that file). `retrieval_report(hash)` is a local helper building a
  `RetrievalReport` with two question IDs, hybrid rows for each, and the given
  `questions_sha256`; reuse the helper of `test_compare.py` if it has one. The refusal is
  checked in `_split_refusal`, before settings are read, so the test needs no stack.
- [ ] **Step 2: Run them.** Expected: fail.
- [ ] **Step 3: Implement.** The `--final` refusal and the `TEST_RUNS.md` line are unchanged;
  the logged kind is `retrieval` or `answers` followed by ` (en)` for English runs.
- [ ] **Step 4: Run** `uv run pytest -q` and `uv run ruff check .`. Expected: all pass.
- [ ] **Step 5: Commit.** `git commit -m "feat(eval): run and compare evaluations on English questions"`

### Task 6: Answer language in the web view (gated: D3 yes)

**Files:**
- Modify: `web/src/app/api/models.ts`, `web/src/app/api/testing.ts`, `web/src/app/ask/answer-view.ts`
- Test: `web/src/app/ask/answer-view.spec.ts`

**Interfaces:**
- Consumes: `AskResponse.answer_lang` (Task 3).
- Produces: `answer_lang: 'tr' | 'en'` on the `AskResponse` model; the answer text, the
  clarify question and the option labels carry `[attr.lang]="r.answer_lang"`; citations and
  passages keep `lang="tr"` (they are clause text).

- [ ] **Step 1: Write the failing spec**

```ts
it('marks an English answer with lang="en" and keeps citations Turkish', async () => {
  await respond(askResponse({ answer_lang: 'en', answer_text: 'The cap is 6,000 TL.',
    citations: [{ clause_id: 'egitim/2025/limit', doc_title: 'Eğitim', heading: 'Limit', version: null }] }));
  expect(q('answer-text')?.getAttribute('lang')).toBe('en');
  expect(q('citation')?.getAttribute('lang')).toBe('tr');
});
```

  The existing test 'marks the Turkish content with lang="tr"' keeps passing because
  `testing.ts` defaults `answer_lang` to `'tr'`.
- [ ] **Step 2: Run** `cd web && npx ng test --watch=false`. Expected: the new spec fails.
- [ ] **Step 3: Implement**, then run the unit tests and `npx ng build`. Expected: pass.
- [ ] **Step 4: Commit.** `git commit -m "feat(web): mark English answers with lang=en"`

### Task 7: Live measurement on English dev (orchestrator, live: Ollama and Elasticsearch)

Runs on the owner's machine with the stack up (`fixed` index `hb-tr-fixed-bge-m3-567m`
ingested), `HANDBOOK_HARDWARE` set as in M3. All files go to `docs/results/data/`. No test
file is read in this task. Commit the code first: results must stamp a clean commit.

- [ ] **Step 1: Turkish regression.** `uv run handbook-rag eval answers --split dev --repeats 1 --out docs/results/data/m7-dev-tr-p4.json`
  and the report. Compare per question with repeat 1 of `m3-dev-final.json` (kind and checks).
  Expected: same kinds; any difference is listed with its question in the results file (it
  can only come from model variation, since the Turkish path is unchanged).
- [ ] **Step 2: Retrieval, English dev on the Turkish index.**
  `uv run handbook-rag eval retrieval --split dev --question-lang en --lang tr --chunker fixed --depth 10 --out docs/results/data/m7-dev-en-retrieval.json`.
  Then `eval compare --a ... --b ... --method dense` and `--method hybrid` against
  `m2-dev-bge-fixed.json` with `--pair-by-id`, and dense against hybrid within the English
  run. Apply the D12 rule as written; if it fires, stop and ask the owner.
- [ ] **Step 3: Answers, English dev, p7.**
  `uv run handbook-rag eval answers --split dev --question-lang en --repeats 1 --out docs/results/data/m7-dev-en-p7.json` and the report.
- [ ] **Step 4: Needless date questions.** The trigger counts clause ranks after window
  expansion, which retrieval rows do not show, so count from the answer runs as ADR 0006 did:
  rows without the `versioned` tag with `kind == "clarify"` and `attempts == 0`, in
  `m7-dev-en-p7.json` and in `m7-dev-tr-p4.json`. Record both counts with the question IDs.
- [ ] **Step 5: Prompt iteration on English dev (optional, by the prompt-log rule).** Only if
  p7 shows a failure that is about the English instructions (answer partly Turkish, labels in
  Turkish, translated menu names). Each change is a new version (p8, ...), run on English dev
  only, judged by kind accuracy, then `must_not_match`, then `must_include`, kept only when it
  helps, and iteration stops after two consecutive changes that do not help. Each change edits
  `SYSTEM_EN` only, and its unit tests are updated in the same commit.
- [ ] **Step 6: Three-repeat rehearsal** of the final English prompt on English dev:
  `--repeats 3 --out docs/results/data/m7-dev-en-final.json`.
- [ ] **Step 7: Detector check on the frozen Turkish test questions.** Run
  `detect_question_language` once over the 96 questions of `test.jsonl` and, with D4, the 96
  of `test-en.jsonl`. Record the counts (expected 96 `tr` and 96 `en`). A misdetected question
  is published as a miss; the detector is not changed to fit the test set.
- [ ] **Step 8: Commit** the results data and the prompt-log rows (Task 9 writes the prose).
  `git commit -m "docs(results): English dev measurements for M7"`

### Task 8: English test run (orchestrator, live; gated: D4 yes)

- [ ] **Step 1: Check.** `uv run handbook-rag eval check-frozen` prints nothing; the tree is
  clean; the English prompt is final and committed.
- [ ] **Step 2: Retrieval.** `uv run handbook-rag eval retrieval --split test --final --question-lang en --lang tr --chunker fixed --depth 10 --out docs/results/data/m7-test-en-retrieval.json`.
- [ ] **Step 3: Answers.** `uv run handbook-rag eval answers --split test --final --question-lang en --repeats 3 --out docs/results/data/m7-test-en-final.json` and the report.
  Both runs append a line to `eval/TEST_RUNS.md`. No reruns to improve a number; a run that
  crashes is logged and rerun with the reason in the results file.
- [ ] **Step 4: Pairing with the Turkish test runs.** `eval compare --pair-by-id` for hybrid
  and dense against `m2-test-bge-fixed.json`; per-question kind comparison against repeat 1 of
  `m3-test-final.json`.
- [ ] **Step 5: Faithfulness (per D9).** `uv run handbook-rag eval labels export --in docs/results/data/m7-test-en-final.json --out docs/results/labels-m7-test-en.csv`,
  label repeat 1 with `eval/rubric.md`, render with `eval report --labels`.
- [ ] **Step 6: Commit.** `git commit -m "docs(results): English test run for M7"`

### Task 9: Results, ADR and documentation

**Files:**
- Create: `docs/results/M7-english.md`, `docs/adr/0013-english-questions.md`
- Modify: `docs/results/prompt-log.md`, `docs/claims.md`, `README.md`, `docs/progress.md`,
  `docs/roadmap.md`, `docs/design.md`, `docs/adr/0006-version-selection.md`,
  `docs/adr/0011-single-pass-no-agent.md` (one sentence), `docs/testing.md` (one row)
- Test: the guards `test_readme.py`, `test_docs_claims.py`, `test_docs_testing.py`, `test_freeze.py`

- [ ] **Step 1: Owner (D11).** Show the owner the proposed wording for the roadmap Global
  Constraint (suggested: "Code, documentation and UI text are English. The corpus is Turkish;
  questions may be Turkish or English, and answers are in the language of the question.") and
  for design sections 1, 8 (step 0 "Detect the question language"), 9 (D3 field), 10 (English
  sets), 11, 13 and 16. Apply only approved wording.
- [ ] **Step 2: Write `docs/results/M7-english.md`.** Run header per run (commit, corpus hash,
  question-file hash, question language, models and digests, prompt version, hardware,
  repeats), then: the detector rule and its dev and test counts (Task 7 Step 7); the Turkish
  regression (Task 7 Step 1); English retrieval on dev (and test with D4) with the paired
  comparison against Turkish and the D12 outcome; English answer metrics in the M3 table form;
  the confusion matrix; the date-trigger count; faithfulness (D9) with who labelled; "What
  missed" with every miss and its cause (retrieval miss, kind, translated menu name, weakened
  ambiguity per D6, detector); one failing English example with its passages. No number is a
  pass or fail criterion. Copy numbers from the reports, never retype them.
- [ ] **Step 3: Prompt log.** Add an "English prompt" section: p7 and any p8+ rows with the
  same columns, the rule, and the note that the Turkish prompt stays p4.
- [ ] **Step 4: ADR 0013 "English questions".** Question, decision (server-side detection
  with default `tr`, prompt by language, p4 unchanged, code-side English texts for the
  fallback and the date question, English numeral readings, no request field, hybrid
  retrieval kept or changed per D12), the alternatives rejected (one bilingual prompt, model
  detection, a `lang` request field, translating the corpus, UI-only i18n), consequences. Add
  ADR 0013 to the table in design section 6. In ADR 0006 add a paragraph: English questions
  use the same trigger and the year check; the date question is the English map value.
- [ ] **Step 5: Claims.** Add rows only for values that occur verbatim in
  `docs/results/M7-english.md` or a `docs/results/data/m7-*.md` file; label dev values
  "on English dev". Add to "Not claimed": English answers over the English Clef originals;
  translation of the corpus; that detection works beyond the two languages.
- [ ] **Step 6: README.** Add the Status row "M7 English questions" with a link to the
  results file; add English rows to "Try these questions" (for example "How many vacation days
  do I get? (Clef)" and "Where can I download my payslip? (Örnek Şirket)", each with its
  expected behaviour); in "Evaluation" or "Measurements" add English numbers only as cells
  that occur in claims Values; update the sentence at the top that says the project answers
  Turkish questions (D11 wording). The reserved word stays in the disclaimer only.
- [ ] **Step 7: testing.md.** Add a row "English question gets an English answer with clause
  citations" pointing at `test_english_question_gets_an_english_answer_with_clause_citations`
  in `api/tests/integration/test_ask.py`, level integration.
- [ ] **Step 8: progress.md and roadmap.** An M7 line in progress; an M7 row in the roadmap
  milestone table ("English questions get answers in English with clause citations; English
  dev (and test) results recorded") and O9 in the owner-task table.
- [ ] **Step 9: Guards.** `uv run pytest tests/unit/test_readme.py tests/unit/test_docs_claims.py tests/unit/test_docs_testing.py tests/unit/test_freeze.py -q`, then the full suite and
  `grep -rn -i "produc""tion" docs/claims.md docs/results/M7-english.md docs/adr/0013-english-questions.md docs/plans/M7-english-questions.md`.
  Expected: all pass; the grep prints nothing.
- [ ] **Step 10: Commit.** `git commit -m "docs: record M7 English questions results, ADR 0013 and README rows"`

## Out of scope

- Retrieval from the English Clef index for English questions (`hb-en-*`): the owner chose
  retrieval from the Turkish corpus. The M2 cross-lingual run (Turkish questions, English
  index) stays the only cross-index measurement.
- A `lang` field in `AskRequest`, a full English mode, translated clauses, UI i18n.
- English sample chips (D10). MCP server changes: `search_handbook` already accepts any query.
- The ADR 0007 numeric gaps other than English formats (D8).
