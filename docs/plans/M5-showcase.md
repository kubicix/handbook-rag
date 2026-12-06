# M5 Showcase Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task by task.
> Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A reader who opens the repository understands in two minutes what was
built, sees the evidence, and can reproduce it from a clean clone; every statement
about the project is listed with the results file that backs it.

**Architecture:** No new runtime code. This milestone adds reproduction scripts,
guard tests that keep documentation true (links, test names, claimed numbers), the
final README, and the publishing checklist.

**Tech stack:** Bash and PowerShell scripts, pytest, GitHub Actions, CodeQL.

**Spec:** [docs/design.md](../design.md), sections 1, 10, 11 and 15.

## Global Constraints

The list in [docs/roadmap.md](../roadmap.md#global-constraints) is binding. For this
milestone in particular: every number in the README or in `docs/claims.md` is copied
from a results file and checked by a test; misses are published next to hits; the
word "production" appears only in the "What this is and is not" block.

## Review Focus

- A reader without a GPU: the Quick start must offer stub mode and say what it shows. Task 4.
- A reader on Windows without Bash: every script has a PowerShell twin, and the
  README names both. Tasks 1 and 4.
- A number in the README that no longer matches its results file after a rerun. Task 3.
- A test named in the failure-scenario table that was renamed. Task 2.
- A secret or a personal path in the Git history before the repository goes public. Task 5.

---

### Task 1: Clean-clone reproduction

**Files:**
- Create: `scripts/reproduce.sh`, `scripts/reproduce.ps1`
- Create: `docs/results/M5-reproduction.md`

**Interfaces:**
- Consumes: Compose stack, `handbook-rag ingest`, `eval retrieval`, `eval answers`, `eval report`.
- Produces: scripts with one optional argument, the mode: `live` (default) or
  `stub`. Steps: start the stack and wait for readiness; ingest `tr/clause`; run
  `eval retrieval --split dev` and `eval answers --split dev --repeats 1` into
  `eval/runs/`; render both reports to `eval/runs/*.md`; print the two summary
  tables and `REPRODUCE OK`. The scripts never use `--final`.

- [ ] **Step 1: Write both scripts.** They fail on the first error, print each
  command before running it, and in `live` mode check that the embedding and
  generation models are present at the model endpoint before starting.
- [ ] **Step 2: Reproduce from a clean clone.** Clone the repository into a new
  directory (`git clone <path> ../handbook-rag-clean`), run `./scripts/reproduce.ps1 stub`,
  then `./scripts/reproduce.ps1 live` on the owner's machine.
  Expected: `REPRODUCE OK` twice. Anything that had to be fixed by hand (a missing
  file, an undocumented variable) is a defect: fix it in the repository and start
  again from a new clone.
- [ ] **Step 3: Compare with the recorded dev results.** Retrieval counts on dev must
  equal the M2 dev run of the chosen configuration exactly. Answer kind accuracy may
  differ by run-to-run variation; record both counts.
- [ ] **Step 4: Write `docs/results/M5-reproduction.md`.** Date, commit, the clone
  path used, wall-clock duration of each step, the first-run downloads with sizes
  (Docker images, the two models), the comparison of Step 3, and every manual fix
  that was needed before the run went through.
- [ ] **Step 5: Commit.** `git commit -m "build: add clean-clone reproduction scripts and record"`

---

### Task 2: Failure-scenario table with a guard test

**Files:**
- Create: `docs/testing.md`
- Test: `api/tests/unit/test_docs_testing.py`

**Interfaces:**
- Produces: `docs/testing.md` with a table `| Scenario | Test | Level | File |`, one
  row per scenario of design section 11; `Level` is `unit`, `integration` or
  `browser`; `File` is a repository-relative link.

- [ ] **Step 1: Write the failing guard test**

```python
def rows():   # parses the first table of docs/testing.md into dicts
    ...

def test_every_design_scenario_has_a_row():
    assert len(rows()) >= 14

def test_every_named_test_exists_in_the_named_file():
    for r in rows():
        source = (REPO / r["file"]).read_text(encoding="utf-8")
        name = r["test"].strip("`")
        assert f"def {name}(" in source or f"test('{name}'" in source, r
```

- [ ] **Step 2: Write `docs/testing.md`.** Map each scenario to the test that pins it.
  The tests already exist in M2 to M4, for example: "Model returns an unknown clause
  ID" → `test_retry_carries_the_violation_and_succeeds` and
  `test_second_failure_gives_the_fallback` in `api/tests/unit/test_generate_validated.py`;
  "Same term in both collections" → `test_only_the_selected_collection_is_returned`;
  "Date on a version boundary" → `test_date_follow_up_selects_the_version`;
  "Model endpoint down" → `test_model_down_is_503_with_retry_after` and the browser
  test `a failed request keeps the question and retry succeeds`. Below the table,
  describe the three test levels, the `live` marker, and how to run each level.
  Where a scenario has no test yet, write the test in its owning module first.
- [ ] **Step 3: Run.** `uv run pytest tests/unit/test_docs_testing.py -v`. Expected: 2 passed.
- [ ] **Step 4: Commit.** `git commit -m "docs: map failure scenarios to tests with a guard"`

---

### Task 3: Claims sheet with a guard test

**Files:**
- Create: `docs/claims.md`
- Test: `api/tests/unit/test_docs_claims.py`

**Interfaces:**
- Produces: `docs/claims.md` with two parts. (1) A table
  `| Claim | Value | Source |` where `Value` is a literal string that occurs in the
  linked results file. (2) "Not claimed", copied from design section 15 and
  extended with anything the results did not support.

- [ ] **Step 1: Write the failing guard test**

```python
def test_every_claimed_value_occurs_in_its_source():
    for claim, value, source in claim_rows(REPO / "docs/claims.md"):
        text = (REPO / "docs" / source).read_text(encoding="utf-8")
        assert value in text, f"{claim}: {value!r} not found in {source}"

def test_claims_never_say_production():
    body = (REPO / "docs/claims.md").read_text(encoding="utf-8").split("## Not claimed")[0]
    assert "production" not in body.lower()
```

- [ ] **Step 2: Write the claims table from the results files.** Candidate rows, each
  only if its results file supports it: corpus size (documents, clauses, languages);
  question-set sizes and the freeze; Hit@3 and MRR of the three methods on test with
  counts; the chunker and embedder ablation outcome, including "not separated" where
  that was the outcome; the cross-lingual result; answer kind accuracy with count;
  citation hit rate; fallback rate; faithfulness label counts; p50 and p95 latency
  with the hardware; number of automated tests; number of failure scenarios with
  tests; number of ADRs. Do not round in a flattering direction and do not drop a
  row because the number is weak; move it to the "What missed" section of the README.
- [ ] **Step 3: Write the "Not claimed" part.** Start from design section 15. Add
  Angular unless M4 Task 7 Step 2 is done, MCP unless M6 is done, and reranking
  unless ADR 0012 adopted it.
- [ ] **Step 4: Run.** Expected: 2 passed.
- [ ] **Step 5: Commit.** `git commit -m "docs: add claims sheet checked against results files"`

---

### Task 4: Final README

**Files:**
- Modify: `README.md`
- Test: `api/tests/unit/test_readme.py`

**Interfaces:**
- Produces: `README.md` with these sections in this order.

  1. Title, CI and CodeQL badges, two sentences on what it does.
  2. **What this is and is not**: the block of design section 1.
  3. **Contents**: one line of anchor links.
  4. **Demo**: the two-minute video link (after O6) and three screenshots
     (`ask-answer.png`, `date-clarify.png`, `compare.png`; `clarify.png` was not
     captured in M4, see `docs/results/M4-ui.md`).
  5. **Status**: the milestone table, each row linking its results file.
  6. **Quick start**: requirements; stub mode without a GPU and what it shows
     (wiring and UI, scripted answers); live mode with Ollama on the host or in
     Compose, GPU override; first-run download sizes; the smoke script; a URL table
     (demo 8080, API 8000 with `/docs`, Grafana 3000 with profile `obs`).
  7. **Try these questions**: the eight sample questions with an English gloss, the
     expected behaviour and what each one tests.
  8. **Architecture**: the Mermaid flowchart of design section 6 and a short list of
     the components.
  9. **How an answer is produced**: a Mermaid sequence diagram of the five stages,
     the four kinds table, the validation rules in four sentences.
  10. **Decisions**: the ADR table with links.
  11. **Evaluation**: the method in one paragraph (question sets, freeze, test-run
      log); retrieval table on test; answer table on test; ablations (chunker,
      embedder; rerank was not run, ADR 0012); cross-lingual result; "What missed"; the before and after
      example; how to rerun (`scripts/reproduce`), and how a test-set run is logged.
  12. **Failure scenarios**: the table of `docs/testing.md`.
  13. **Measurements**: stage latency p50 and p95, hardware, the sentence "these are
      not capacity numbers".
  14. **Observability**: the span list and `docs/img/trace-ask.png`.
  15. **Data and licences**: both collections, the pinned commit, translation
      statuses with counts, licences.
  16. **MCP server**: only when M6 is done.
  17. **Limitations and next steps**: small corpus and wide intervals, single
      annotator, numbers as words not checked, no authentication, no streaming,
      what would change for real use.
  18. **Repository layout**.
  19. **Development notes**: built with Claude Code; question sets written with AI
      assistance and reviewed by the owner.

- [ ] **Step 1: Write the failing guard test**

```python
SECTIONS = ["What this is and is not", "Demo", "Status", "Quick start", "Try these questions",
            "Architecture", "How an answer is produced", "Decisions", "Evaluation", "Failure scenarios",
            "Measurements", "Observability", "Data and licences", "Limitations and next steps",
            "Repository layout", "Development notes"]

def test_readme_has_the_sections_in_order():
    text = README.read_text(encoding="utf-8")
    positions = [text.index(f"## {s}") for s in SECTIONS]
    assert positions == sorted(positions)

def test_relative_links_and_images_resolve():
    for target in relative_targets(README):            # [text](path) and ![alt](path), anchors stripped
        assert (REPO / target).exists(), target

def test_production_only_in_the_disclaimer():
    text = README.read_text(encoding="utf-8")
    block = text.split("## What this is and is not")[1].split("\n## ")[0]
    assert "production" not in text.replace(block, "").lower()

def test_readme_numbers_come_from_the_claims_sheet():
    claimed = {value for _, value, _ in claim_rows(REPO / "docs/claims.md")}
    for value in table_values(README, sections=["Evaluation", "Measurements"]):
        assert value in claimed, value
```

- [ ] **Step 2: Write the README** from the results files and `docs/claims.md`. Copy
  tables from the rendered reports. Keep paragraphs short; put detail behind links to
  `docs/results/`. Follow the tone of the Ledgerline README: plain statements, misses
  named with their cause.
- [ ] **Step 3: Run.** `uv run pytest tests/unit/test_readme.py -v`. Expected: 4 passed.
- [ ] **Step 4: Read the rendered README once on GitHub's preview or a Markdown
  viewer.** Check that Mermaid diagrams render, tables fit, and images show.
- [ ] **Step 5: Commit.** `git commit -m "docs: final README with evaluation, failure scenarios and measurements"`

---

### Task 5: CI completion and publishing checklist

**Files:**
- Modify: `.github/workflows/ci.yml`; Create: `.github/workflows/codeql.yml`
- Create: `docs/publishing.md`; Modify: `docs/progress.md`

**Interfaces:**
- Produces: CI jobs `lint`, `test`, `web`, `compose`, `e2e` on push and pull request;
  CodeQL for Python and JavaScript/TypeScript on push to `main` and weekly;
  `docs/publishing.md` as a checklist for the owner.

- [ ] **Step 1: Finish CI.** Add dependency caching for uv and npm, a concurrency
  group that cancels superseded runs, and the guard tests of Tasks 2 to 4 to the
  `test` job (they are ordinary unit tests). Add `codeql.yml`.
- [ ] **Step 2: Scan the history before it becomes public.**
  `git log -p | grep -inE "api[_-]?key|secret|token|password|C:\\\\Users"` and a run of
  `gitleaks detect` (via its Docker image). Expected: no findings other than the
  placeholder values of `.env.example`. History is not rewritten in this project
  (results files cite commit SHAs), so a finding stops the task: report the commit
  and the line to the owner, who decides how to handle it before the first push.
- [ ] **Step 3: Write `docs/publishing.md`.** Checklist: licences present (`LICENSE`,
  the CC BY note in `data/` and `eval/`, `LICENSE-CC0.txt` for Clef); repository
  description "Turkish RAG over employee handbooks: hybrid retrieval, cited answers,
  reproducible evaluation"; topics `rag`, `retrieval-augmented-generation`,
  `elasticsearch`, `hybrid-search`, `fastapi`, `angular`, `ollama`, `llm-evaluation`,
  `turkish-nlp`; pin the repository on the profile; add the demo video link to the
  README; confirm CI is green on `main`.
- [ ] **Step 4: Owner (O6).** Kubilay records the two-minute demo on the live stack:
  a sample question with its source, the "Promosyon" clarification, the dated
  training question, the personal balance question, the compare panel, one trace in
  Grafana. He adds the link to the README Demo section.
- [ ] **Step 5: Owner (O7).** Kubilay creates the GitHub repository, pushes, sets
  description and topics, and checks the badges. An agent does not push.
- [ ] **Step 6: Update the README Status row for M5 and commit.**
  `git commit -m "ci: complete pipeline, add CodeQL and publishing checklist"`
