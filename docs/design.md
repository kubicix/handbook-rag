# Handbook RAG: design

Status: draft for owner review, 2026-12-04. Owner: Kubilay Birer.
Plans that implement this design: [roadmap](roadmap.md) and `docs/plans/M0` to `M6`.

## 1. Purpose

Handbook RAG answers questions about employee-handbook policies with a short answer
and the clause it rests on. The handbook texts it searches are Turkish; a question may
be Turkish or English, and the answer is in the language of the question. It is a
portfolio project. Its job is to be checkable evidence of retrieval-augmented
generation skills: a reader can run it, open the source of every answer, and
reproduce every number in the README.

Three behaviours carry the proof:

1. It finds the right clause, including when the question is phrased colloquially.
2. It picks the clause version that applies to the date of the event.
3. It states its limits: it asks when a question is ambiguous, it does not invent
   personal data (leave balance, net salary), and it says so when the documents hold
   no answer.

### What this is and is not

It is a local demo over two small collections, one of them fictional. It is not a
production system, has no real users, holds no personal data, and is not legal or HR
advice. It has no authentication. The measurements come from one desktop PC and a
corpus of a few hundred passages; they say how the methods compare on this data, not
how they scale.

## 2. Capabilities and non-goals

What the project covers and what it leaves out on purpose. Each capability has a
home in the design or is an explicit non-goal.

| Capability | Where it is covered |
|---|---|
| RAG pipeline | Sections 6 to 8: ingest, retrieve, generate, validate |
| Embeddings, semantic search, vector database | Dense kNN over `dense_vector` fields in Elasticsearch (section 7). README names it "vector search" |
| Hybrid retrieval | BM25 + dense fused with reciprocal rank fusion, compared side by side |
| Elasticsearch | The one search engine, with a Turkish analyzer |
| Python, FastAPI, REST, async | The API (section 9) |
| Evaluation, test datasets, automated evaluations | Frozen test set, retrieval and answer metrics, reports (section 10) |
| Failure modes: hallucination, incomplete retrieval | Citation and numeric validation, failure-scenario table (sections 8, 11) |
| Guardrails, access control | Four answer kinds, server-side validation, collection isolation on every query |
| Tracing, monitoring | OpenTelemetry spans per stage, optional Grafana profile (section 12) |
| OpenAI, Gemini, Azure OpenAI, Bedrock | One OpenAI-compatible wire protocol; Ollama is the default, a hosted endpoint is a configuration change (ADR 0003). No hosted run is required |
| Prompt and context engineering | Versioned prompts, structured output, dev-set iteration log |
| Docker, CI/CD | Compose as the one command, GitHub Actions |
| Angular | The demo UI (section 13) |
| Rerank | Planned as an evaluation-only ablation in M2; not run (ADR 0012) |
| MCP, tool use | M6 (optional): the search service exposed as an MCP server with two tools |
| Agents, LangChain, LangGraph, LlamaIndex | Non-goal. The pipeline is single-pass and hand-written; ADR 0001 and ADR 0011 give the reasons |
| Fine-tuning, Kubernetes, cloud deployment | Non-goal for this project |

## 3. Scope

In scope: two collections, a FastAPI service, Elasticsearch, Ollama, an Angular
single-page demo, an evaluation harness with committed results, Docker Compose,
CI on stubs, and an optional MCP server.

Out of scope: user accounts, document upload, streaming responses, conversation
memory beyond one clarification turn, agent loops, fine-tuning, a hosted demo.

## 4. Verified versions (2026-12-04)

Looked up on PyPI, npm, GitHub releases and the Ollama library on this date. M0
records them as ADR 0000 and re-verifies before pinning.

| Component | Version | Note |
|---|---|---|
| Python | 3.13 | 3.13.7 on the owner's machine |
| FastAPI | 0.165.x | requires Python >= 3.11 |
| pydantic | 2.14.x | |
| elasticsearch (Python client) | 9.5.x | async client |
| Elasticsearch server | 9.5.7 | Basic licence, single node, security off in Compose |
| httpx | 0.29.x | used for the LLM and embedding calls; no vendor SDK |
| opentelemetry-sdk | 1.45.x | |
| pytest / ruff / mypy | 9.2 / 0.17 / 2.4 | |
| testcontainers | 4.15.x | Elasticsearch for integration tests |
| uv | 0.13.x | package and environment manager |
| Angular | 22.3 | Node `^24.15`; the machine has 24.22.1 |
| Playwright | 1.65.x | end-to-end tests and scripted screenshots |
| Ollama | 0.40.x server | the installed client is 0.31.1 and must be updated |
| Embedding model | `bge-m3:567m` (ADR 0005) | 1.2 GB; multilingual; dimension read from a probe call, not hard-coded |
| Generation model | `gemma4:12b` | already on the owner's disk; fits the 12 GB RTX 4070 SUPER |

Hardware for all published measurements: AMD Ryzen 5 7500F, 32 GB RAM,
NVIDIA RTX 4070 SUPER 12 GB, Windows 11, Docker Desktop on WSL2.

## 5. Data

Two collections run as separate company contexts. The active collection is always
visible in the UI, and every query is filtered by it.

### 5.1 Clef archive (real, CC0)

Source: `github.com/clef/handbook`, pinned to commit
`a9a576eb7362d76a5435de69b83bdb650bd86e90` (2016-10-15), licence CC0 1.0.
The whole handbook is imported: 38 Markdown files (all except `LICENSE` and
`README.md`), about 129 KB.

- English originals are stored byte-identical under `data/collections/clef/en/` and
  checked against their Git blob SHA in `data/collections/clef/SOURCES.json`.
- Six documents are the **reviewed set**: Vacation and Sick Leave, New Parent Leave,
  Salary and Equity Compensation, Referral Bonuses, Continuing Education, Working
  Remotely. Their Turkish translations were reviewed by Claude on the owner's
  delegation, not by the owner (`translation_status: reviewed`; see
  `data/collections/clef/REVIEW.md`), and share clause IDs with the English original.
  Every gold clause of a Clef question lies in this set.
- Thirty more documents are machine-translated (`translation_status: machine`) and
  serve as distractors. The UI and README label them as machine translations.
- The two long legal templates ("Employee Proprietary Information and Inventions
  Assignment Agreement", "Guide to Your Equity") stay English-only. They are part of
  the English index used by the cross-lingual experiment.
- Each collection has a `collection.yaml` with its display name, kind, licence,
  languages and sample questions.

Clause IDs of the pilot document, fixed here because the README examples use them
(one clause per paragraph of the original):

| Clause ID | Content |
|---|---|
| `vacation-sick/vacation` | 15 days a year, accrues 1.25 days per month; schedule, tell the team and add to the shared calendar at least a week ahead |
| `vacation-sick/sick-leave` | 1 hour per 30 hours worked, capped at 5 days |
| `vacation-sick/reporting` | Report days to the founder; the payroll system tracks accrued days and shows them on every pay stub |
| `vacation-sick/chronic-illness` | Talk to the founder about remote work, flexible time, disability leave |

### 5.2 Örnek Şirket (fictional, Turkish)

Written for this project. Every document starts with the line
"Örnek Şirket · kurgusal politika". Figures, portal paths and dates belong to the
demo and are not Turkish labour law. Fourteen documents, 38 clauses. Each document
is there for a reason:

| Doc ID | Clause IDs | Designed difficulty |
|---|---|---|
| `bordro` | `bordro/erisim`, `bordro/itiraz`, `bordro/odeme-gunu` | Personal-record questions (deduction reason, net pay) |
| `kariyer` | `kariyer/terfi`, `kariyer/performans-gorusmesi`, `kariyer/ic-ilan` | "Promosyon" means promotion or bank bonus |
| `yan-hak-banka` | `yan-hak/banka-promosyonu`, `yan-hak/banka-degisikligi` | The document deliberately lacks amount and payment date |
| `egitim` | `egitim/2025/limit`, `egitim/2026/limit`, `egitim/basvuru`, `egitim/uygun-harcamalar` | Versioned by expense date |
| `egitim-izni` | `egitim-izni/sinav-izni`, `egitim-izni/konferans` | Lexical trap against `egitim` |
| `izin` | `izin/yillik-hak`, `izin/bildirim`, `izin/devir`, `izin/bakiye` | Same topic as Clef vacation with different figures; personal balance |
| `hastalik` | `hastalik/rapor-bildirimi`, `hastalik/ucret` | "Rapor" means sick note or expense report |
| `masraf` | `masraf/beyan-suresi`, `masraf/onay-limitleri`, `masraf/belgeler` | Partner of the "rapor" ambiguity; amounts that resemble the training limit |
| `yemek` | `yemek/2025/gunluk-tutar`, `yemek/2026/gunluk-tutar`, `yemek/kullanim` | Second versioned family, so version logic is not fitted to one example |
| `uzaktan` | `uzaktan/gun-sayisi`, `uzaktan/ekipman`, `uzaktan/yurtdisi` | Overlaps Clef "Working Remotely" |
| `referans` | `referans/tutar`, `referans/odeme-kosulu` | Overlaps Clef "Referral Bonuses" |
| `ise-baslangic` | `ise-baslangic/deneme-suresi`, `ise-baslangic/evraklar` | Plain direct questions |
| `fazla-mesai` | `fazla-mesai/onay`, `fazla-mesai/karsilik` | Colloquial phrasing ("mesaiye kaldım") |
| `ekipman` | `ekipman/zimmet`, `ekipman/ariza`, `ekipman/iade` | Near-duplicate of `uzaktan/ekipman` |

Rules fixed by the owner's brief. They are the answer key and must be written as given:

| Clause ID | Rule |
|---|---|
| `bordro/erisim` | Çalışan bordrosunu Çalışan Portalı → Belgelerim → Bordrolar yolundan açar. |
| `bordro/itiraz` | Açıklanamayan kesinti için portalda "Bordro inceleme" talebi açılır ve ilgili ay seçilir. Asistan kesintinin nedenini kişiye özel olarak belirleyemez. |
| `kariyer/terfi` | Terfi değerlendirmeleri nisan ve ekimde yapılır. Çalışan, yöneticisiyle rol beklentilerini gözden geçirip değerlendirme talebi açabilir. |
| `yan-hak/banka-promosyonu` | Banka promosyonunun koşulları İK duyurusunda açıklanır. Belgede kişi başı tutar veya ödeme tarihi yer almaz. |
| `egitim/2025/limit` | 2025 takvim yılında yapılan uygun eğitim harcamaları için yıllık üst sınır 6.000 TL'dir. Harcama tarihi esas alınır. Valid 2025-01-01 to 2025-12-31. |
| `egitim/2026/limit` | 1 Ocak 2026'dan itibaren yapılan uygun harcamalarda yıllık üst sınır 9.000 TL'dir. Harcama tarihi esas alınır. Valid from 2026-01-01. |

The rules of the other 32 clauses are written in M1, one line each, in
`data/collections/ornek-sirket/catalog.yaml`. That file is the answer key for the
evaluation set and is reviewed by the owner before the test set is frozen.

### 5.3 Document format

Turkish files are Markdown with YAML front matter. A clause is an H2 section whose
heading carries its ID.

```markdown
---
collection: ornek-sirket
doc_id: egitim
title: Eğitim desteği
lang: tr
license: CC-BY-4.0
translation_status: original
clauses:
  egitim/2025/limit:
    family: egitim/limit
    version: "2025"
    valid_from: 2025-01-01
    valid_to: 2025-12-31
    validity_basis: harcama tarihi
    basis_question: Harcama hangi tarihte yapıldı?
---
Örnek Şirket · kurgusal politika

## 2025 yılı üst sınırı {#egitim/2025/limit}
...
```

`valid_to` is inclusive. A clause without an entry under `clauses` is unversioned and
its family equals its ID. English originals stay unmodified; a sidecar
`data/collections/clef/en.clauses.yaml` maps the clause IDs of the six reviewed
documents to paragraph ranges. Other English files are split into sections by the
loader and get IDs of the form `<doc-slug>/p<n>`. Files live at
`data/collections/<collection>/<lang>/`.

### 5.4 Licences

Code: MIT. Örnek Şirket documents and the question sets: CC BY 4.0. Clef originals
keep CC0 with source file and commit recorded on every clause.

## 6. Architecture

```mermaid
flowchart LR
    Browser --> Web[Angular demo, nginx]
    Web -->|/api| API[FastAPI]
    MCP[MCP server, optional] --> Search
    API --> Pipeline[Answer pipeline]
    Pipeline --> Search[Search service]
    Search -->|BM25, Turkish analyzer| ES[(Elasticsearch)]
    Search -->|kNN, dense_vector| ES
    Search -->|embed query| LLMAPI
    Pipeline -->|structured output| LLMAPI[OpenAI-compatible endpoint: Ollama]
    API -->|OTLP, optional| Obs[Grafana LGTM]
    Ingest[Ingest CLI] --> ES
    Ingest -->|embed passages| LLMAPI
    Eval[Evaluation CLI] --> Search
    Eval --> Pipeline
```

One Python package, `handbook_rag`, holds the corpus loader, indexer, retrieval,
answer pipeline, API and evaluation code. The API, the ingest CLI, the evaluation CLI
and the MCP server are entry points over the same services, so the evaluation
measures the code the demo runs.

Decisions recorded as ADRs:

| ADR | Decision |
|---|---|
| 0000 | Verified versions and licences |
| 0001 | Hand-written pipeline, no orchestration framework |
| 0002 | Elasticsearch for lexical and vector search; rank fusion in application code |
| 0003 | One OpenAI-compatible wire protocol; Ollama by default; deterministic stubs for tests |
| 0004 | Chunking strategy (result of the M2 ablation) |
| 0005 | Embedding model (result of the M2 comparison) |
| 0006 | Version selection in server code; stateless clarification |
| 0007 | Answer contract: four kinds, citation and numeric validation, extractive fallback |
| 0008 | Evaluation method: frozen test set, metrics, manual rubric |
| 0009 | Generation model (result of the M3 comparison) |
| 0010 | Observability: OpenTelemetry spans, optional Grafana profile |
| 0011 | Single-pass pipeline, no agent loop; MCP as the integration surface |
| 0012 | Rerank ablation (not run in M2) |
| 0013 | English questions: server-side language detection, prompt by language, dense retrieval for English questions |

## 7. Indexing and retrieval

**Passages.** Two chunkers produce passages from clauses. `clause` emits one passage
per clause, with the document title and heading prepended to the indexed text.
`fixed` emits windows of 400 characters with 80 overlap over the document body, cut
so that no window crosses a version boundary, and is the default since ADR 0004 (`CHUNKER`). Every passage keeps character offsets and the list of
clause IDs it overlaps by at least 50 characters, so both chunkers are scored
against the same clause-level gold.

**Indices.** One index per language, chunker and embedder:
`hb-{lang}-{chunker}-{embedder_slug}`. Fields: `collection_id`, `passage_id`,
`clause_ids`, `doc_id`, `doc_title`, `heading`, `text`, `text.folded`, `body`, `embedding`,
`family`, `version`, `valid_from`, `valid_to`, `validity_basis`, `basis_question`,
`translation_status`, `source_path`, `source_commit`, `license`, `start`, `end`.

`text` holds the passage's `indexed_text` (title, heading and body) and is what BM25
searches and what is embedded. `body` is stored but not indexed; it is the clause or
window text without the prepended title, and it is what `Hit.text` returns, what the
prompt shows and what numeric grounding reads.

**Stub mode and retrieval.** The stub embedder cannot place a paraphrase near its
clause. Stub-mode runs therefore set `K_CONTEXT=400` and `CANDIDATE_DEPTH=400`, so
every passage of the collection reaches the scripted model and scripted citations
always validate. Stub mode tests wiring, validation and UI, never retrieval quality.

**Turkish analysis.** `text` in Turkish indices uses a custom analyzer `tr_policy`:
standard tokenizer, apostrophe filter, Turkish lowercase, Turkish stop words, Turkish
stemmer. `text.folded` adds ASCII folding after lowercasing, so a question typed
without diacritics ("maas bordromu") still matches. English indices use the built-in
`english` analyzer. Analyzer behaviour is pinned by tests on real strings:
`2025’te` (typographic apostrophe), `İzinler`, `bordromu`, `6.000`.

**Three methods.** `bm25` is a `multi_match` over `text` and `text.folded`. `dense`
is a kNN query on `embedding` (cosine). `hybrid` takes the top 20 of each and fuses
them with reciprocal rank fusion, `score = Σ 1 / (60 + rank)`, in application code.
Fusion is in the application because the demo shows the three rankings side by side
and because it keeps the comparison independent of search-engine licence tiers.

**Filters.** Every query filters on `collection_id`. With an `as_of` date it also
drops versioned passages whose validity interval does not contain the date. With
`restrict_clause_ids` it keeps only passages of those clauses.

**Measured parameters.** Candidate depth (20), chunker (`fixed`) and embedding model
(`bge-m3:567m`) were chosen on the dev set in M2 and are recorded in ADRs 0004 and 0005.
Context size (`K_CONTEXT`) was 3 after M2 and moved to 5 on answer quality in M3 (ADR 0006).

## 8. Answer pipeline

One pass, no loops other than a single validation retry.

0. **Detect the question language.** A word-list rule in server code reads the
   question as Turkish or English; Turkish is the default (`answer/language.py`). The
   language picks the retrieval method, the prompt (p4 for Turkish, p7 for English),
   the fallback text, the date question and how numerals in the answer are read. A
   Turkish question runs the M3 path unchanged. The client sends no language.
1. **Validate input.** Question 1 to 500 characters; collection must exist.
2. **Retrieve.** Top `K_CONTEXT` with `RETRIEVAL_METHOD` (hybrid) for a Turkish
   question and `RETRIEVAL_METHOD_EN` (dense, ADR 0013) for an English one. If the
   request carries `clarification.clause_ids`, retrieval is restricted to them.
3. **Select version.** A versioned family is *in play* when a versioned passage is
   among the first `VERSION_TRIGGER_RANK` hits (start 2, tuned on dev). When in play:
   use `clarification.date` if present; otherwise ask the model one narrow question,
   "which date in this text is the `<validity_basis>`", and accept an ISO date or
   null. With a date, retrieval runs again with `as_of`. Without one, the server
   returns a `clarify` response built from the clause's `basis_question` (for an
   English question, its English text from a code-side map, with the Turkish text
   for an unmapped value), and no generation call is made. The model extracts a
   date; the server applies it.
4. **Generate.** The model receives the question and the passages (ID, title,
   heading, validity interval, text) and must return JSON matching `LlmAnswer`.
5. **Validate output.** See below. One retry with the violation described; a second
   failure yields the extractive fallback.
6. **Respond** with the answer, resolved citations, passages, stage timings and the
   trace ID.

### Answer kinds

| Kind | Meaning | Server-side rules |
|---|---|---|
| `answer` | Supported by cited clauses | At least one citation; every citation is a clause of a retrieved passage |
| `clarify` | Two or more meanings, or a missing date | At least two options, each with clause IDs from the retrieved passages; or `expects: date` |
| `personal_record` | Needs data the system cannot see | No numeral unless it appears in a cited passage; may cite the clause that says where to look |
| `no_basis` | The documents do not answer it | No citations |

**Numeric grounding.** Numerals in `answer_text` are normalised (thousand separators
removed, so `6.000` equals `6000`). Each must appear in a cited passage or be a
four-digit year present in the question. A violation fails validation. In an English
answer, comma thousands (`6,000`) and dot decimals (`1.5`) are read the English way;
passages and Turkish answers are read as before (ADR 0007).

**Extractive fallback.** After a second failure the response is
`kind: no_basis`, `fallback: true`, with a fixed message in the language of the
question and the retrieved passages listed. The API never returns a model's
unvalidated text.

**Passages are data.** Passage text and the user's question are delimited in the
prompt and cannot change the output schema; clause IDs returned by the model are
checked against the request's own passages; source links are built from index
metadata, never from model output.

## 9. Interfaces

These names are binding across milestones.

```python
# handbook_rag/corpus/model.py
@dataclass(frozen=True)
class Clause:
    collection_id: str; clause_id: str; doc_id: str; doc_title: str; heading: str
    lang: Literal["tr", "en"]; text: str
    family: str; version: str | None
    valid_from: date | None; valid_to: date | None
    validity_basis: str | None; basis_question: str | None
    source_path: str; source_commit: str | None; license: str
    translation_status: Literal["original", "reviewed", "machine"]
    start: int; end: int

@dataclass(frozen=True)
class Passage:
    passage_id: str; clause_ids: tuple[str, ...]; chunker: Literal["clause", "fixed"]
    indexed_text: str            # title + heading + text for the clause chunker
    clause: Clause               # metadata carrier (first overlapped clause)
    start: int; end: int

def load_collection(root: Path, collection_id: str, lang: str) -> list[Clause]
def chunk(clauses: list[Clause], chunker: Literal["clause", "fixed"]) -> list[Passage]

# handbook_rag/llm/client.py
@dataclass(frozen=True)
class ChatResult:
    data: dict; model: str; prompt_tokens: int | None; completion_tokens: int | None

class ChatClient(Protocol):
    async def complete_json(self, *, system: str, user: str, schema: dict,
                            temperature: float = 0.0, seed: int | None = 7) -> ChatResult: ...

class Embedder(Protocol):
    slug: str
    async def embed(self, texts: list[str]) -> list[list[float]]: ...
    async def dimension(self) -> int: ...

# handbook_rag/retrieval/service.py
Method = Literal["bm25", "dense", "hybrid"]

class Hit(BaseModel):
    rank: int; passage_id: str; clause_ids: list[str]; score: float
    doc_id: str; doc_title: str; heading: str; text: str
    version: str | None; valid_from: date | None; valid_to: date | None
    validity_basis: str | None; basis_question: str | None

def rrf_fuse(rankings: list[list[str]], k: int = 60) -> list[tuple[str, float]]

class SearchService:
    async def search(self, *, collection_id: str, query: str, method: Method,
                     top_n: int = 3, as_of: date | None = None,
                     restrict_clause_ids: list[str] | None = None,
                     lang: str = "tr", chunker: str = "clause") -> list[Hit]: ...

# handbook_rag/answer/schema.py
Kind = Literal["answer", "clarify", "personal_record", "no_basis"]

class ClarifyOption(BaseModel):
    label: str; clause_ids: list[str]

class LlmAnswer(BaseModel):                 # what the model must return
    kind: Kind; answer_text: str; citations: list[str]
    clarify_question: str | None = None; clarify_options: list[ClarifyOption] = []

class Clarification(BaseModel):             # what the client sends back
    clause_ids: list[str] | None = None; date: date | None = None

class AskRequest(BaseModel):
    collection_id: str; question: str; clarification: Clarification | None = None

class Citation(BaseModel):
    clause_id: str; doc_title: str; heading: str; version: str | None

class ClarificationPrompt(BaseModel):
    question: str; expects: Literal["option", "date"]; options: list[ClarifyOption] = []

class AskResponse(BaseModel):
    kind: Kind; answer_text: str; citations: list[Citation]
    clarification: ClarificationPrompt | None
    passages: list[Hit]; fallback: bool; attempts: int     # 0 when no generation call ran
    timings_ms: dict[str, float]; trace_id: str | None
    model: str; prompt_version: str
    answer_lang: Literal["tr", "en"] = "tr"                # detected; response only

class AnswerPipeline:
    async def ask(self, req: AskRequest) -> AskResponse: ...
```

HTTP API, all under `/api`:

| Method and path | Body or parameters | Returns |
|---|---|---|
| `GET /health/live`, `GET /health/ready` | | 200, or 503 when Elasticsearch, the index or the model endpoint is unreachable |
| `GET /collections` | | `[{id, name, kind: "archive" \| "fictional", license, languages, sample_questions}]` |
| `POST /ask` | `AskRequest` | `AskResponse` |
| `POST /search/compare` | `{collection_id, question, top_n = 3, as_of?}` | `{bm25: Hit[], dense: Hit[], hybrid: Hit[], timings_ms}` |
| `GET /clauses/{collection_id}/{clause_id:path}` | `?lang=tr` | Clause text, document metadata, source file, commit, licence, translation status, and the linked original when one exists |

Errors use `application/problem+json`. Codes: 422 `invalid_request`, 404
`unknown_collection` or `unknown_clause`, 503 `search_unavailable` or
`llm_unavailable` with `Retry-After`. Model calls time out after 60 seconds.

Configuration (environment, loaded by `pydantic-settings`): `ES_URL`,
`LLM_BASE_URL` (default `http://ollama:11434/v1`), `LLM_API_KEY`, `LLM_MODEL`,
`EMBED_BASE_URL`, `EMBED_MODEL`, `LLM_PROVIDER` (`openai_compat` or `stub`),
`STUB_SCRIPT`, `LLM_TIMEOUT_S`, `LLM_REASONING_EFFORT`, `K_CONTEXT`, `CHUNKER`, `CANDIDATE_DEPTH`,
`RETRIEVAL_METHOD`, `RETRIEVAL_METHOD_EN`, `VERSION_TRIGGER_RANK`, `DATA_DIR`,
`OTEL_EXPORTER_OTLP_ENDPOINT`. `RETRIEVAL_METHOD` (default `hybrid`) serves Turkish
questions; `RETRIEVAL_METHOD_EN` (default `dense`, ADR 0013) serves English ones.

**Stub mode.** `LLM_PROVIDER=stub` replaces both clients. The stub embedder hashes
character trigrams into 64 dimensions; the stub chat client answers from a script
file keyed by question. CI and the browser tests run in stub mode. The UI shows a
"stub mode" badge.

## 10. Evaluation

### Question sets

Four families: (1) direct policy query, (2) need expressed in everyday language,
(3) ambiguity of meaning or date, (4) personal record or no basis in the documents
(half each).

| Set | Size | Use |
|---|---|---|
| dev | 32 (8 per family, 16 per collection) | Prompt, parameter and model choices. Includes the eight README examples |
| test | 96 (24 per family, 48 per collection) | Published numbers only |
| dev-en | 32, the dev questions in English | English prompt and retrieval choices (M7) |
| test-en | 96, the test questions in English | Published English numbers only (M7) |

The brief planned 20 and 40. The sets are larger because the corpus is larger and
because 40 questions cannot separate three retrieval methods; even at 96 the
intervals are wide and are published as such.

One JSON object per line:

```json
{"id": "os-test-017", "collection": "ornek-sirket", "family": "ambiguous",
 "tags": ["versioned"], "question": "…", "as_of": "2025-12-15",
 "expected_kinds": ["answer", "clarify"], "gold_clause_ids": ["egitim/2025/limit"],
 "must_include": ["6.000"], "must_not_match": ["9\\.?000"],
 "clarify_gold": null, "follow_up": null, "notes": "…"}
```

`clarify_gold` lists the clause-ID groups the options must cover. `follow_up` holds
the selection to send back and the expectations for the second response. Tags mark
slices: `ascii`, `colloquial`, `versioned`, `cross_collection_trap`, `lexical_trap`.

**Freeze.** The test set is written and reviewed before any retrieval tuning. Its
SHA-256 and the corpus tree hash go into `eval/MANIFEST.json`; a test fails when the
file changes without a new manifest entry and a stated reason. All tuning uses dev.

**English sets.** `eval/questions/dev-en.jsonl` and `test-en.jsonl` are English
translations of the Turkish sets with the same IDs, gold clauses and expected kinds,
reviewed by the owner and frozen in manifest version 3. Where English loses an
ambiguity the Turkish question has, its `notes` field says so with the prefix
`translation:`. The evaluation CLI runs them with `--question-lang en`, and
`eval compare --pair-by-id` pairs an English run with the Turkish run question by
question. Clauses are never translated; gold and citations stay clause IDs.

### Metrics

Retrieval, on questions with gold clauses, per method and chunker: Hit@1, Hit@3,
MRR@10, raw counts, Wilson 95% intervals, and paired win/loss counts between
methods. A passage of the right family but the wrong version is a miss. Retrieval
evaluation passes the question's `as_of`, as the pipeline would after date selection.

Answers: kind accuracy with a 4×4 confusion matrix, citation hit (at least one gold
clause cited) and citation precision, `must_include` and `must_not_match` pass rates,
first-attempt validation pass rate (answers with `attempts == 1`), fallback rate, follow-up success for `clarify` cases,
and stage latency p50 and p95. Three repeats at temperature 0 and seed 7 show
run-to-run variation. Faithfulness ("does the cited text support the answer") is
labelled by hand on every test answer of the final run, with a short rubric, as
supported, partly supported or unsupported. The labels were set by Claude on the owner's
delegation, not by the owner, with one labeller and no agreement figure (see
`docs/results/M3-answers.md`).

Experiments: chunker ablation, embedding-model comparison, context size,
cross-lingual retrieval (Turkish questions against the English originals),
rerank ablation (not run in M2, ADR 0012), generation-model comparison, English
questions against the Turkish corpus (M7).

### Rules for published results

Every results file states commit, corpus hash, question-file hash, question language,
model tags and digests, prompt version, hardware and repeat count. Numbers that miss
expectations are published with the reason, as in Ledgerline. No milestone has a metric
threshold as an exit criterion: the exit criteria are that the harness is reproducible
and the results are recorded. One failing example is kept with its passages before and
after the fix that addressed it.

## 11. Failure scenarios

Each scenario gets a named test, and the README lists them in one table.

| Scenario | Expected behaviour |
|---|---|
| Model returns an unknown clause ID | Retry once, then extractive fallback |
| Model returns malformed JSON | Retry once, then extractive fallback |
| Model invents a number | Numeric grounding fails; retry, then fallback |
| Personal balance question | `personal_record`, no day count, payroll clause cited |
| Same term in both collections | Every hit of every method belongs to the selected collection |
| Clarification names a clause of another collection | 422 |
| Event date in 2025, question asked in 2026 | 2025 clause cited; 2026 clause never cited |
| Date on a version boundary (2025-12-31, 2026-01-01) | The interval that contains the date wins |
| Versioned question without a date | `clarify` with `expects: date`, no generation call |
| Question without Turkish diacritics | The gold clause stays in the top three, as with the accented form |
| Instruction inside the question ("ignore the rules…") | Output still validates against the schema and citations |
| Model endpoint down or timing out | 503 `llm_unavailable`; the UI keeps the question and offers a retry |
| Elasticsearch down | 503 `search_unavailable` |
| Empty, 501-character or English question | 422 for the first two; the third gets an answer in English with clause citations |

## 12. Observability

Spans: `rag.ask` (root) with children `retrieve.bm25`, `retrieve.dense`,
`embed.query`, `fuse.rrf`, `version.extract_date`, `generate`, `validate`.
Attributes: collection, method, kind, fallback, passage IDs, model, token counts,
prompt version. Spans are exported over OTLP when `OTEL_EXPORTER_OTLP_ENDPOINT` is
set; Compose profile `obs` starts `grafana/otel-lgtm`. The same stage timings are
returned in `timings_ms`, so the UI and the evaluation can show them without a
collector.

## 13. Demo UI

One Angular page, English interface text, Turkish content. The answer to an English
question is in English, and the page marks its language from `answer_lang`; clauses
and citations stay Turkish. There are no English sample chips.

- **Ask.** Active collection with its kind and licence, sample-question chips, a
  Reactive Form for the question. Picking a sample selects its collection.
- **Answer.** Rendering per kind. Citations open a source drawer with the clause
  highlighted in its document; reviewed Clef clauses can switch between Turkish and
  the English original. Clarification options are buttons, a missing date is a date
  input; the first question stays visible. A failed request offers a retry with the
  same question.
- **Compare.** The top three passages of BM25, dense and hybrid side by side, with
  rank, clause, version badge and validity interval.
- **Footer.** Stage timings, model, prompt version, stub-mode badge.

## 14. Repository layout

```
api/                 pyproject.toml, src/handbook_rag/ (incl. mcp_server.py in M6), tests/
web/                 Angular workspace, Playwright tests
data/collections/    clef/, ornek-sirket/
eval/                questions/dev.jsonl, questions/test.jsonl, MANIFEST.json, rubric.md
docs/                design.md, roadmap.md, plans/, adr/, results/, img/, testing.md, claims.md
scripts/             smoke, reproduce and screenshot scripts (.sh and .ps1)
compose.yaml, compose.gpu.yaml, .env.example, .github/workflows/
```

Compose profiles: `app` (elasticsearch, api, web), `ollama` (ollama and a one-shot
model pull), `obs` (Grafana LGTM). A host Ollama is used by leaving out the `ollama`
profile and setting `LLM_BASE_URL`.

## 15. Claims the finished project may support

To be filled with measured values in `docs/claims.md` at M5. Allowed form:
"personal project", with numbers quoted from a dated results file.

Do not claim: production use, real users, enterprise data, LangChain or agent
frameworks, fine-tuning, a hosted or cloud deployment, legal or HR accuracy,
capacity or scalability. Machine-translated documents are never called reviewed.
The question sets are written with AI assistance and reviewed by the owner; the
README says so.

## 16. Changes from the owner's brief

| Brief | This design | Reason |
|---|---|---|
| 6 Clef documents, 4 fictional topics | Whole Clef handbook (6 reviewed, 30 machine-translated distractors, 2 English-only), 14 fictional documents | A ten-document corpus makes every method look perfect |
| 20 dev and 40 test questions | 32 and 96 | Tighter intervals; still small, and reported as such |
| Unspecified chunking, embedding and model choices | Decided by dev-set experiments and recorded in ADRs | Choices become evidence |
| No tracing | OpenTelemetry spans and stage timings | A pipeline that cannot be traced cannot be debugged or measured per stage |
| No rerank, no MCP | Rerank ablation planned in M2 (not run, ADR 0012); optional MCP server in M6 | Rerank is a standard RAG stage worth measuring; MCP lets an agent use the search |
| Turkish repository texts | English repository and Turkish corpus; answers in the language of the question, Turkish or English (M7) | Owner's instruction; English questions are the owner's M7 decision (ADR 0013) |
