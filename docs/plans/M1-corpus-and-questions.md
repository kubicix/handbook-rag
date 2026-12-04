# M1 Corpus and Question Sets Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task by task.
> Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Both collections exist as validated Markdown, and the dev and test question
sets are written, reviewed and frozen before any retrieval work starts.

**Architecture:** Documents are data files under `data/collections/`. The loader of M0
grows validation, versioned clauses and the English sidecar. A second chunker and the
question-set model are added. Content tasks produce files; code tasks produce the
checks that keep those files honest.

**Tech stack:** Python 3.13, pydantic, PyYAML, httpx, pytest.

**Spec:** [docs/design.md](../design.md), sections 5, 7 (passages) and 10.

## Global Constraints

The list in [docs/roadmap.md](../roadmap.md#global-constraints) is binding. For this
milestone in particular: corpus and questions are Turkish; Clef originals stay
byte-identical; the test set is frozen at the end and never used for tuning; tasks
marked **Owner** stop and wait for Kubilay.

## Review Focus

- A front-matter entry for a clause ID that has no heading, or two files that define
  the same clause ID: validation fails with the file and ID named. Task 1.
- Two versions of one family whose validity intervals overlap or leave the basis
  question empty. Task 1.
- Windows checkouts changing line endings and therefore hashes. Task 1 (`.gitattributes`)
  and Task 7 (hash test).
- A gold clause ID in a question that does not exist, or lies in a machine-translated
  document. Task 6.
- A test question that repeats a dev question or a README sample. Task 6.

---

### Task 1: Loader validation, versioned clauses, collection info

**Files:**
- Modify: `api/src/handbook_rag/corpus/model.py`, `api/src/handbook_rag/corpus/loader.py`
  (M0 left two checks open: `translation_status` must be one of the three literals, and the
  front-matter `lang` must match the language directory; `validate_collection` covers both)
- Create: `api/src/handbook_rag/corpus/validate.py`
- Modify: `api/src/handbook_rag/cli.py` (commands `corpus validate`, `corpus stats`)
- Create: `.gitattributes`
- Test: `api/tests/unit/test_loader_versions.py`, `api/tests/unit/test_validate.py`; fixtures under `api/tests/fixtures/bad/`

**Interfaces:**
- Consumes: `Clause`, `load_collection` from M0.
- Produces: `CollectionInfo(id: str, name: str, kind: Literal["archive", "fictional"], license: str, languages: list[str], sample_questions: list[str])`;
  `load_collection_info(root: Path, collection_id: str) -> CollectionInfo` (reads `collection.yaml`);
  `list_collections(root: Path) -> list[CollectionInfo]`;
  `validate_collection(root: Path, collection_id: str) -> list[str]` (empty list means valid; every message starts with `<relative file>: `);
  `corpus_stats(root: Path) -> list[dict]` with keys `collection`, `lang`, `translation_status`, `documents`, `clauses`, `characters`;
  CLI `handbook-rag corpus validate` (exit 1 and one line per error) and `handbook-rag corpus stats --format md`.

- [ ] **Step 1: Write `.gitattributes`.** `data/** text eol=lf`, `eval/** text eol=lf`,
  `*.sh text eol=lf`, `*.ps1 text eol=lf`, `data/collections/clef/en/** -text`. Hashes
  in Task 7 depend on it; the script lines keep `scripts/smoke.sh` runnable in bash on a
  Windows clone with `core.autocrlf=true` (found in M0).
- [ ] **Step 2: Write the failing loader tests** on a fixture `egitim.md` that follows
  the example of design section 5.3 with both limit clauses and one unversioned clause

```python
def test_versioned_clause_metadata():
    c = by_id(load_collection(FIX / "versions", "ornek-sirket", "tr"))
    old, new, plain = c["egitim/2025/limit"], c["egitim/2026/limit"], c["egitim/basvuru"]
    assert (old.family, old.version) == ("egitim/limit", "2025")
    assert (old.valid_from, old.valid_to) == (date(2025, 1, 1), date(2025, 12, 31))
    assert (new.valid_from, new.valid_to) == (date(2026, 1, 1), None)
    assert old.validity_basis == "harcama tarihi" and old.basis_question.endswith("?")
    assert (plain.family, plain.version, plain.valid_from) == ("egitim/basvuru", None, None)

def test_offsets_point_at_clause_text():
    for c in load_collection(FIX / "versions", "ornek-sirket", "tr"):
        source = (FIX / "versions" / c.source_path).read_text(encoding="utf-8")
        assert source[c.start:c.end].strip() == c.text
```

- [ ] **Step 3: Run, extend the loader, run again.** Expected: 2 passed.
- [ ] **Step 4: Write the failing validation tests**, one bad fixture per rule

```python
@pytest.mark.parametrize("fixture, fragment", [
    ("duplicate_id", "duplicate clause id bordro/erisim"),
    ("orphan_front_matter", "front matter names egitim/2027/limit but no heading has it"),
    ("overlapping_versions", "egitim/limit: validity intervals overlap"),
    ("single_version", "egitim/limit: a versioned family needs at least two versions"),
    ("missing_basis", "egitim/2025/limit: validity_basis and basis_question are required"),
    ("missing_banner", "first body line must be 'Örnek Şirket · kurgusal politika'"),
    ("empty_clause", "bordro/erisim: clause text is empty"),
    ("long_clause", "bordro/erisim: clause text exceeds 1500 characters"),
    ("lang_mismatch", "front matter lang 'en' does not match directory 'tr'"),
    ("catalog_mismatch", "catalog.yaml and documents differ"),
])
def test_validation_reports(fixture, fragment):
    errors = validate_collection(FIX / "bad" / fixture, "ornek-sirket")
    assert any(fragment in e for e in errors), errors

def test_valid_fixture_has_no_errors():
    assert validate_collection(FIX / "versions", "ornek-sirket") == []
```

- [ ] **Step 5: Run, implement `validate.py`, run again.** The banner rule applies to
  collections of kind `fictional`. The catalogue rule applies when `catalog.yaml`
  exists: its keys must equal the Turkish clause IDs. Expected: 11 passed.
- [ ] **Step 6: Add the two CLI commands** and check them by hand on the fixtures:
  `uv run handbook-rag corpus validate --data-dir tests/fixtures/versions` prints
  `OK: 1 collection, 3 clauses`.
- [ ] **Step 7: Commit.** `git commit -m "feat: validate collections and load versioned clauses"`

---

### Task 2: Import the Clef handbook

**Files:**
- Create: `api/src/handbook_rag/corpus/clef_import.py`; Modify: `cli.py` (command `corpus import-clef`)
- Create (by running the command): `data/collections/clef/en/**`, `data/collections/clef/SOURCES.json`, `data/collections/clef/LICENSE-CC0.txt`
- Create: `data/collections/clef/collection.yaml`, `data/collections/clef/en.clauses.yaml`
- Test: `api/tests/unit/test_clef_import.py`, `api/tests/unit/test_clef_sources.py`

**Interfaces:**
- Produces: `git_blob_sha(content: bytes) -> str`;
  `async import_clef(root: Path, commit: str) -> int` (downloads
  `https://codeload.github.com/clef/handbook/tar.gz/<commit>`, writes every `.md` except
  `README.md` under `clef/en/` with its original relative path, writes `SOURCES.json`
  as a list of `{path, blob_sha, bytes}` plus top-level `commit` and `license`, returns the file count);
  `verify_sources(root: Path) -> list[str]`;
  English loading: `load_collection(root, "clef", "en")` reads files without front
  matter, takes the title from the first H1, and for files listed in
  `en.clauses.yaml` builds clauses from paragraph ranges
  (`{file, clauses: {<clause_id>: {paragraphs: [first, last]}}}`, paragraphs counted
  from 0 after the H1); other files are split at H2 headings, or into paragraph
  groups of at most 800 characters when a file has no H2, with IDs `<doc-slug>/p<n>`.

- [ ] **Step 1: Write the failing tests**

```python
def test_git_blob_sha_matches_git():
    assert git_blob_sha(b"hello\n") == "ce013625030ba8dba906f756967f9e9ca394464a"

def test_sources_are_intact_and_complete():                 # runs against the committed data
    assert verify_sources(DATA) == []
    manifest = json.loads((DATA / "clef" / "SOURCES.json").read_text(encoding="utf-8"))
    assert manifest["commit"] == "a9a576eb7362d76a5435de69b83bdb650bd86e90"
    assert manifest["license"] == "CC0-1.0" and len(manifest["files"]) == 38

def test_pilot_sidecar_clauses():
    c = by_id(load_collection(DATA, "clef", "en"))
    assert "15 days" in c["vacation-sick/vacation"].text and "at least a week" in c["vacation-sick/vacation"].text
    assert "30 hours" in c["vacation-sick/sick-leave"].text
    assert "payroll system" in c["vacation-sick/reporting"].text
    assert c["vacation-sick/vacation"].license == "CC0-1.0"
    assert c["vacation-sick/vacation"].source_commit.startswith("a9a576eb")
    assert c["vacation-sick/vacation"].translation_status == "original"
```

- [ ] **Step 2: Run, implement, then run the import once:**
  `uv run handbook-rag corpus import-clef --commit a9a576eb7362d76a5435de69b83bdb650bd86e90 --data-dir ../data/collections`.
  Expected output: `imported 38 files`.
- [ ] **Step 3: Write `collection.yaml`** (`id: clef`, `name: Clef archive`,
  `kind: archive`, `license: CC0-1.0`, `languages: [tr, en]`, the four Clef sample
  questions of the brief, listed in M1 Task 3) and the sidecar entry for
  "Benefits and Perks/Vacation and Sick Leave.md" with the four clause IDs of design
  section 5.1 (paragraphs 0, 1, 2, 3).
- [ ] **Step 4: Run the tests.** Expected: 3 passed.
- [ ] **Step 5: Add the sidecar entries for the other five reviewed documents.** Read
  each original; give every paragraph or H2 section that states a rule one clause ID
  of the form `<doc-slug>/<topic>` (slugs: `new-parent-leave`, `salary-equity`,
  `referral-bonuses`, `continuing-education`, `working-remotely`). Add an assertion
  per document to `test_pilot_sidecar_clauses` that one named clause contains a
  phrase quoted from the original.
- [ ] **Step 6: Commit.** `git commit -m "feat: import Clef handbook at pinned commit with source manifest"`

---

### Task 3: Pilot documents and sample questions

**Files:**
- Create: `data/collections/clef/tr/vacation-and-sick-leave.md`
- Create: `data/collections/ornek-sirket/collection.yaml`, `data/collections/ornek-sirket/catalog.yaml`, `data/collections/ornek-sirket/tr/bordro.md`
- Create: `data/collections/clef/REVIEW.md`
- Test: `api/tests/unit/test_corpus_data.py`

**Interfaces:**
- Consumes: loader and validator of Task 1, sidecar of Task 2.
- Produces: the first real documents. Sample questions per collection, exactly:
  - clef: "Ücretli yıllık izin politikası nedir?", "İzinler nasıl birikiyor?",
    "Önümüzdeki ay bir ay boyunca tatilde olacağım. Ekibe ne zaman haber vermeliyim?",
    "Bugün kaç gün iznim kaldı?"
  - ornek-sirket: "Maaş bordromu nereden indirebilirim?", "Bu ay maaşımdan neden kesinti yapıldı?",
    "Promosyon ne zaman?", "Eğitimi Aralık 2025’te aldım, başvuruyu Ocak 2026’da yapacağım. Hangi limit geçerli?"

- [ ] **Step 1: Write the failing data test**

```python
def test_real_collections_validate():
    for cid in ("clef", "ornek-sirket"):
        assert validate_collection(DATA, cid) == []

def test_pilot_clauses_exist_in_turkish():
    clef = by_id(load_collection(DATA, "clef", "tr"))
    assert {"vacation-sick/vacation", "vacation-sick/sick-leave",
            "vacation-sick/reporting", "vacation-sick/chronic-illness"} <= set(clef)
    assert "1,25" in clef["vacation-sick/vacation"].text and "15" in clef["vacation-sick/vacation"].text
    os_ = by_id(load_collection(DATA, "ornek-sirket", "tr"))
    assert "Belgelerim" in os_["bordro/erisim"].text and "Bordro inceleme" in os_["bordro/itiraz"].text

def test_reviewed_translations_share_ids_with_originals():
    tr = {c.clause_id for c in load_collection(DATA, "clef", "tr") if c.translation_status == "reviewed"}
    en = {c.clause_id for c in load_collection(DATA, "clef", "en")}
    assert tr <= en
```

- [ ] **Step 2: Translate the Clef pilot document.** One H2 per original paragraph
  with the clause IDs of design section 5.1; front matter `collection: clef`,
  `doc_id: vacation-and-sick-leave`, `lang: tr`, `license: CC0-1.0`,
  `translation_status: machine`, `translation_of: "Benefits and Perks/Vacation and Sick Leave.md"`.
  Translate faithfully; keep every figure; do not add rules.
- [ ] **Step 3: Write `bordro.md`** with `bordro/erisim` and `bordro/itiraz` exactly as
  the rules of design section 5.2 state, plus `bordro/odeme-gunu` (a fictional pay
  day rule). Add all three to `catalog.yaml` as `<clause_id>: <one-line rule>`.
  Write `collection.yaml` (`id: ornek-sirket`, `name: Örnek Şirket`, `kind: fictional`,
  `license: CC-BY-4.0`, `languages: [tr]`, the four sample questions).
  Add `data/LICENSE.md` and `eval/LICENSE.md` stating CC BY 4.0 for the Örnek Şirket
  documents and the question sets, and CC0 1.0 for everything under `clef/`.
  Remove the fixture copies M0 placed in `data/collections/ornek-sirket/tr/`.
- [ ] **Step 4: Run.** `uv run pytest tests/unit/test_corpus_data.py -v`. Expected:
  `test_reviewed_translations_share_ids_with_originals` passes trivially (nothing is
  reviewed yet); the other two pass.
- [ ] **Step 5: Owner (O1, pilot).** Kubilay reads the Turkish pilot against the
  original, corrects it, and sets `translation_status: reviewed`. Record date,
  reviewer and the changes in `data/collections/clef/REVIEW.md`.
- [ ] **Step 6: Commit.** `git commit -m "docs(data): add pilot documents for both collections"`

---

### Task 4: The rest of the corpus

**Files:**
- Create: `data/collections/clef/tr/*.md` (35 more files: 5 reviewed-set translations, 30 machine translations)
- Create: `data/collections/ornek-sirket/tr/*.md` (13 more documents); Modify: `catalog.yaml`
- Modify: `api/tests/unit/test_corpus_data.py`

**Interfaces:**
- Produces: the full corpus. Örnek Şirket has exactly the 14 documents and 38 clause
  IDs of the table in design section 5.2.

- [ ] **Step 1: Extend the data test first**

```python
EXPECTED_OS = {...}   # the 38 clause IDs of design section 5.2, typed out as a set literal

def test_ornek_sirket_has_the_designed_clauses():
    clauses = load_collection(DATA, "ornek-sirket", "tr")
    assert {c.clause_id for c in clauses} == EXPECTED_OS
    assert len({c.doc_id for c in clauses}) == 14

def test_brief_rules_are_present():
    c = by_id(load_collection(DATA, "ornek-sirket", "tr"))
    assert "nisan" in c["kariyer/terfi"].text and "ekim" in c["kariyer/terfi"].text
    assert "6.000 TL" in c["egitim/2025/limit"].text and c["egitim/2025/limit"].valid_to == date(2025, 12, 31)
    assert "9.000 TL" in c["egitim/2026/limit"].text and c["egitim/2026/limit"].valid_from == date(2026, 1, 1)
    assert not re.search(r"\d", c["yan-hak/banka-promosyonu"].text)        # no amount, no date
    assert {c["yemek/2025/gunluk-tutar"].family, c["yemek/2026/gunluk-tutar"].family} == {"yemek/gunluk-tutar"}

def test_clef_turkish_coverage():
    tr = load_collection(DATA, "clef", "tr")
    docs = {c.doc_id: c.translation_status for c in tr}
    assert len(docs) == 36
    assert sum(1 for s in docs.values() if s == "machine") >= 30
```

- [ ] **Step 2: Write the 13 Örnek Şirket documents.** Two to four short clauses each,
  two to five sentences per clause, plain HR Turkish. Follow the "designed
  difficulty" column: `izin`, `uzaktan` and `referans` must use figures that differ
  from the Clef documents on the same topic; `ekipman/zimmet` and `uzaktan/ekipman`
  must share vocabulary and differ in the rule; `hastalik/rapor-bildirimi` and
  `masraf/beyan-suresi` must both use the word "rapor"; `yemek` gets two dated
  versions with `validity_basis: çalışılan gün` and its own `basis_question`. Use the
  six brief rules verbatim. Every figure is invented for the demo; do not copy
  statutory values. Add one line per clause to `catalog.yaml`.
- [ ] **Step 3: Translate the remaining Clef documents.** The five reviewed-set
  documents get the clause IDs of the sidecar (Task 2, Step 5). The 30 others get one
  H2 per original section with IDs `<doc-slug>/p<n>` and
  `translation_status: machine`. Skip the two English-only legal templates. Keep
  figures, names and links; do not summarise.
- [ ] **Step 4: Run.** `uv run pytest tests/unit/test_corpus_data.py -v` and
  `uv run handbook-rag corpus validate`. Expected: all pass, `OK: 2 collections`.
- [ ] **Step 5: Owner (O1, O2).** Kubilay reviews the five translations (sets
  `reviewed`, logs in `REVIEW.md`) and reads the 14 fictional documents and
  `catalog.yaml` for wording and for rules he would not want shown under his name.
- [ ] **Step 6: Commit.** `git commit -m "docs(data): complete both collections"`

---

### Task 5: Fixed-window chunker

**Files:**
- Create: `api/src/handbook_rag/corpus/chunking.py` (move `chunk` here; re-export from `corpus/__init__.py`)
- Test: `api/tests/unit/test_chunking.py`

**Interfaces:**
- Produces: `chunk(clauses, "clause")` as in M0 with `indexed_text = f"{doc_title}\n{heading}\n{text}"`
  and `passage_id == clause_id`; `chunk(clauses, "fixed", size: int = 400, overlap: int = 80)`
  that works per document on the clause texts joined by a blank line, emits windows
  of `size` characters stepping by `size - overlap`, sets `passage_id = f"{doc_id}#f{n}"`,
  `indexed_text = f"{doc_title}\n{window}"`, offsets in the joined text, and
  `clause_ids` = every clause that overlaps the window by at least 50 characters or
  lies completely inside it. A window that overlaps no clause that way is dropped.

- [ ] **Step 1: Write the failing tests**

```python
def test_clause_chunker_is_one_to_one():
    clauses = load_collection(DATA, "ornek-sirket", "tr")
    passages = chunk(clauses, "clause")
    assert [p.passage_id for p in passages] == [c.clause_id for c in clauses]
    assert all(p.clause_ids == (p.passage_id,) for p in passages)
    assert passages[0].indexed_text.startswith(clauses[0].doc_title + "\n" + clauses[0].heading)

def test_fixed_chunker_windows_and_overlap():
    passages = [p for p in chunk(make_doc(texts=["a" * 300, "b" * 300, "c" * 300]), "fixed")]
    assert all(len(p.indexed_text.split("\n", 1)[1]) <= 400 for p in passages)
    assert passages[1].start == passages[0].start + 320
    assert passages[0].clause_ids == ("d/1", "d/2")          # 300 chars of clause 1, 98 of clause 2
    assert {cid for p in passages for cid in p.clause_ids} == {"d/1", "d/2", "d/3"}

def test_fixed_chunker_keeps_short_clause_inside_a_window():
    passages = chunk(make_doc(texts=["x" * 500, "kısa", "y" * 500]), "fixed")
    assert any("d/2" in p.clause_ids for p in passages)

def test_every_real_clause_is_reachable_with_both_chunkers():
    for cid in ("clef", "ornek-sirket"):
        clauses = load_collection(DATA, cid, "tr")
        for name in ("clause", "fixed"):
            covered = {c for p in chunk(clauses, name) for c in p.clause_ids}
            assert covered == {c.clause_id for c in clauses}
```

- [ ] **Step 2: Run, implement, run again.** Expected: 4 passed.
- [ ] **Step 3: Commit.** `git commit -m "feat: add fixed-window chunker with clause overlap bookkeeping"`

---

### Task 6: Question-set model and the dev set

**Files:**
- Create: `api/src/handbook_rag/eval/dataset.py`
- Create: `eval/questions/dev.jsonl`, `eval/README.md`
- Test: `api/tests/unit/test_dataset.py`, `api/tests/unit/test_question_data.py`

**Interfaces:**
- Produces: `Family = Literal["direct", "colloquial", "ambiguous", "limits"]`;
  `FollowUp(clarification: Clarification, expected_kinds: list[Kind], gold_clause_ids: list[str], must_include: list[str] = [], must_not_match: list[str] = [])`;
  `ClarifyGold(expects: Literal["option", "date"], groups: list[list[str]] = [])`;
  `Question(id, collection, family: Family, tags: list[str], question: str, as_of: date | None, expected_kinds: list[Kind], gold_clause_ids: list[str], must_include: list[str], must_not_match: list[str], clarify_gold: ClarifyGold | None, follow_up: FollowUp | None, notes: str = "")`;
  `load_questions(path: Path) -> list[Question]`;
  `validate_questions(questions, data_root: Path, split: Literal["dev", "test"], other: list[Question] = []) -> list[str]`.
  Allowed tags: `ascii`, `colloquial`, `versioned`, `cross_collection_trap`, `lexical_trap`.
  ID pattern: `^(clef|os)-(dev|test)-\d{3}$`.

- [ ] **Step 1: Write the failing model tests**

```python
def good(**over): ...   # returns a valid Question dict for ornek-sirket, family direct, gold ["bordro/erisim"]

@pytest.mark.parametrize("change, fragment", [
    ({"gold_clause_ids": ["bordro/yok"]}, "unknown gold clause bordro/yok"),
    ({"collection": "clef", "id": "clef-dev-001", "gold_clause_ids": ["complaint-policy/p1"]},
     "gold clause complaint-policy/p1 is in a machine-translated document"),
    ({"expected_kinds": []}, "expected_kinds is empty"),
    ({"expected_kinds": ["no_basis"]}, "no_basis must not have gold clauses"),
    ({"must_not_match": ["("]}, "must_not_match is not a valid regular expression"),
    ({"expected_kinds": ["clarify"]}, "clarify needs clarify_gold"),
    ({"tags": ["weird"]}, "unknown tag weird"),
    ({"id": "os-test-001"}, "id does not belong to split dev"),
])
def test_question_rules(change, fragment):
    errors = validate_questions([Question(**good(**change))], DATA, "dev")
    assert any(fragment in e for e in errors), errors

def test_split_composition_rule():
    errors = validate_questions([Question(**good())], DATA, "dev")
    assert any("dev needs 8 questions per family" in e for e in errors)
    assert any("dev needs 16 questions per collection" in e for e in errors)

def test_no_overlap_between_splits():
    a = Question(**good(question="Maaş bordromu nereden indirebilirim?"))
    b = Question(**good(id="os-test-001", question="maaş bordromu nereden indirebilirim"))
    assert any("repeats os-dev-001" in e for e in validate_questions([b], DATA, "test", other=[a]))
```

- [ ] **Step 2: Run, implement `dataset.py`, run again.** Composition: dev 8 per
  family and 16 per collection; test 24 and 48. In family `limits`, half of the
  questions expect `personal_record` and half `no_basis`. Text comparison between
  splits lower-cases, strips punctuation and folds whitespace. Expected: 10 passed.
- [ ] **Step 3: Write `eval/README.md`.** The four families with one example each, the
  JSON fields, the tags, and the authoring rules: write the question as an employee
  would; never copy a clause sentence; a `colloquial` question shares no content
  word with its gold clause where Turkish allows it; an `ambiguous` question has two
  defensible readings in the corpus, or needs a date; `must_include` holds the facts
  a correct answer cannot omit; `must_not_match` holds what would make it wrong (a
  day count for a personal balance, the other version's figure).
- [ ] **Step 4: Write `eval/questions/dev.jsonl`,** 32 questions. The first eight are
  the sample questions of Task 3 with the expected answers of the brief as
  `must_include`: for example `os-dev-003` "Promosyon ne zaman?" has
  `expected_kinds: ["clarify"]`, `clarify_gold: {"expects": "option", "groups": [["kariyer/terfi"], ["yan-hak/banka-promosyonu"]]}`
  and a `follow_up` that selects `["kariyer/terfi"]` and expects `answer` with
  `must_include: ["nisan", "ekim"]`; `clef-dev-004` "Bugün kaç gün iznim kaldı?" has
  `expected_kinds: ["personal_record"]`, `gold_clause_ids: ["vacation-sick/reporting"]`,
  `must_not_match: ["\\d+\\s*gün"]`; `os-dev-004` (training limit) has
  `as_of: null`, `expected_kinds: ["answer", "clarify"]`, `gold_clause_ids: ["egitim/2025/limit"]`,
  `must_not_match: ["9\\.?000"]`. At least four dev questions carry the tag `ascii`,
  four `cross_collection_trap`, four `versioned`.
- [ ] **Step 5: Add and pass the data test** `test_question_data.py`:
  `validate_questions(load_questions(DEV), DATA, "dev") == []`.
- [ ] **Step 6: Commit.** `git commit -m "feat: add question-set model and the dev set"`

---

### Task 7: Test set, freeze, M1 evidence

**Files:**
- Create: `eval/questions/test.jsonl`, `eval/MANIFEST.json`
- Create: `api/src/handbook_rag/eval/freeze.py`; Modify: `cli.py` (command `eval freeze`)
- Test: `api/tests/unit/test_freeze.py`; Modify: `api/tests/unit/test_question_data.py`
- Create: `docs/results/M1-corpus.md`, `docs/adr/0008-evaluation-method.md`; Modify: `README.md`

**Interfaces:**
- Produces: `file_sha256(path: Path) -> str`; `corpus_tree_sha256(root: Path) -> str`
  (SHA-256 over the sorted relative POSIX paths and bytes of every file under
  `data/collections/`); `freeze(repo: Path, reason: str, approved_by: str) -> dict`
  that appends `{version, date, test_sha256, dev_sha256, corpus_tree_sha256, reason, approved_by}`
  to `eval/MANIFEST.json`; `check_frozen(repo: Path) -> list[str]`;
  CLI `handbook-rag eval freeze --reason "<text>" --approved-by "<name>"`.

- [ ] **Step 1: Write `eval/questions/test.jsonl`,** 96 questions, by the rules of
  `eval/README.md`. Write them before reading any retrieval output: M2 does not exist
  yet, and it must stay that way. Spread tags: at least 12 `ascii`, 12
  `cross_collection_trap`, 12 `versioned` (both families, including dates on
  2025-12-31 and 2026-01-01), 12 `lexical_trap`. Twelve `ambiguous` questions carry a
  `follow_up`.
- [ ] **Step 2: Extend and pass the data test:**
  `validate_questions(load_questions(TEST), DATA, "test", other=load_questions(DEV)) == []`.
- [ ] **Step 3: Owner (O3).** Kubilay reads both sets against `catalog.yaml` and the
  reviewed Clef documents: is each question something a person would ask, and is
  the gold right? Corrections go into the files now. After the freeze, a correction
  needs a new manifest entry.
- [ ] **Step 4: Write the failing freeze tests**

```python
def test_freeze_appends_and_check_passes(tmp_repo):
    entry = freeze(tmp_repo, reason="initial freeze", approved_by="Kubilay Birer")
    assert entry["version"] == 1 and len(entry["test_sha256"]) == 64
    assert check_frozen(tmp_repo) == []

def test_check_reports_changed_test_set(tmp_repo):
    freeze(tmp_repo, reason="initial freeze", approved_by="K")
    (tmp_repo / "eval/questions/test.jsonl").write_text("{}\n", encoding="utf-8")
    assert check_frozen(tmp_repo) == ["eval/questions/test.jsonl changed since manifest version 1"]

def test_check_reports_changed_corpus(tmp_repo): ...        # edit a data file -> "data/collections changed since manifest version 1"
def test_freeze_requires_a_reason(tmp_repo): ...            # reason="" -> ValueError

def test_repository_is_frozen():                            # the guard that runs in CI
    assert check_frozen(REPO) == []
```

- [ ] **Step 5: Run, implement `freeze.py`, then freeze:**
  `uv run handbook-rag eval freeze --reason "initial freeze after owner review" --approved-by "Kubilay Birer"`.
  Run `uv run pytest tests/unit -v`. Expected: all pass, including `test_repository_is_frozen`.
- [ ] **Step 6: Write ADR 0008** from design section 10: families, sizes, freeze rule,
  metrics, manual rubric, and why no threshold is an exit criterion.
- [ ] **Step 7: Write `docs/results/M1-corpus.md`.** The output of
  `handbook-rag corpus stats --format md`; a table of question counts by split,
  collection, family and tag; the manifest entry; the review log summary
  (who reviewed what, when). Update the README Status row for M1.
- [ ] **Step 8: Commit.** `git commit -m "feat: freeze the test set and record corpus statistics"`
