# Handbook RAG

[![CI](https://github.com/kubicix/handbook-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/kubicix/handbook-rag/actions/workflows/ci.yml)
[![CodeQL](https://github.com/kubicix/handbook-rag/actions/workflows/codeql.yml/badge.svg)](https://github.com/kubicix/handbook-rag/actions/workflows/codeql.yml)

Handbook RAG answers questions about employee-handbook policies with a short answer and
the clause it rests on. The handbook texts it searches are Turkish; a question may be
Turkish or English, and the answer is in the language of the question. It is a
retrieval-augmented generation demo built on
FastAPI, Elasticsearch, a local Ollama model and an Angular page, with an evaluation
harness whose numbers can be reproduced from the repository.

## What this is and is not

It is a local demo over two small collections, one of them fictional. It is not a
production system, has no real users, holds no personal data, and is not legal or HR
advice. It has no authentication. The measurements come from one desktop PC and a
corpus of a few hundred passages; they say how the methods compare on this data, not
how they scale.

**Contents:** [Demo](#demo) · [Status](#status) · [Quick start](#quick-start) ·
[Try these questions](#try-these-questions) · [Architecture](#architecture) ·
[How an answer is produced](#how-an-answer-is-produced) · [Decisions](#decisions) ·
[Evaluation](#evaluation) · [Failure scenarios](#failure-scenarios) ·
[Measurements](#measurements) · [Observability](#observability) ·
[Data and licences](#data-and-licences) · [Limitations](#limitations-and-next-steps) ·
[Repository layout](#repository-layout) · [Development notes](#development-notes)

## Demo

A two-minute demo video is not recorded yet; its link will be added here.

The screenshots below were taken with the live model (`gemma4:12b`), not the stub, by
`scripts/screenshots.ps1`. [M4 results](docs/results/M4-ui.md) lists them all, including
the [source drawer](docs/img/source-drawer.png) and a
[personal-record answer](docs/img/personal-record.png).

**An answer with its source.** "Maaş bordromu nereden indirebilirim?" ("Where can I
download my payslip?") is answered with one citation. The footer shows the stage timings,
the model, the prompt version and the trace ID.

![A payroll question answered with one citation](docs/img/ask-answer.png)

**A date clarification.** "Eğitim desteğinde yıllık üst sınır ne kadar?" ("What is the
yearly cap on training support?") has two versions of its rule, one for 2025 and one from
1 January 2026. The question gives no date, so the API asks for the date of the expense
before it answers, and makes no generation call.

![The API asks for the date of the expense](docs/img/date-clarify.png)

**Three rankings side by side.** BM25, dense and hybrid retrieval each show their top
three passages; the clause the answer cites is marked in each column.

![BM25, dense and hybrid top three side by side](docs/img/compare.png)

## Status

| Milestone | Status |
|---|---|
| Design | done |
| M0 Walking skeleton | Implemented and locally verified ([results](docs/results/M0-skeleton.md)) |
| M1 Corpus and questions | Implemented and locally verified ([results](docs/results/M1-corpus.md)) |
| M2 Retrieval | Implemented and measured on dev and test ([results](docs/results/M2-retrieval.md)) |
| M3 Grounded answers | Implemented and measured on dev and test; faithfulness 84/96 supported, labelled by Claude on the owner's delegation ([results](docs/results/M3-answers.md)) |
| M4 Angular demo | Implemented and locally verified; 5 of 6 browser flows pass with the live model ([results](docs/results/M4-ui.md)) |
| M5 Showcase | Implemented; the clean-clone run reproduced the M2 dev retrieval counts exactly and the M3 dev answer kind accuracy of 27/32 ([results](docs/results/M5-reproduction.md)); adds the failure-scenario table, claims sheet, README, CI and CodeQL; the demo video follows from the owner |
| M6 MCP server | Implemented and tried from Claude Code: the client called `search_handbook` and cited `egitim/2025/limit` ([results](docs/results/M6-mcp.md)) |
| M7 English questions | Implemented and measured on English dev and test: English questions get English answers with Turkish clause citations; English test kind accuracy 78/96, faithfulness 85/96 supported, labelled by Claude on the owner's delegation ([results](docs/results/M7-english.md)) |

## Quick start

**Requirements.** Docker with Compose v2 (Docker Desktop on Windows). Bash
(Git Bash on Windows) or PowerShell for the scripts. For live answers: Ollama on the host
with `gemma4:12b` and `bge-m3:567m` pulled, or the Compose `ollama` profile; the
measurements were taken on an NVIDIA GPU with 12 GB. For the reproduction script:
[uv](https://docs.astral.sh/uv/) on the host in live mode; in stub mode uv is optional and
only enables the check that the evaluation CLI refuses stub mode.

### Stub mode: no model, no GPU

```bash
LLM_PROVIDER=stub K_CONTEXT=400 CANDIDATE_DEPTH=400 RETRIEVAL_METHOD=bm25 \
  docker compose --profile app up --build -d --wait
./scripts/smoke.sh
```

In PowerShell, set the variables first and use the script twin:

```powershell
$env:LLM_PROVIDER = "stub"; $env:K_CONTEXT = "400"; $env:CANDIDATE_DEPTH = "400"; $env:RETRIEVAL_METHOD = "bm25"
docker compose --profile app up --build -d --wait
./scripts/smoke.ps1
```

This is the CI `compose` job. Stub mode replaces both model clients: the embedder hashes
character trigrams, and the chat client answers from a script keyed by question
([api/tests/fixtures/stub_script_samples.json](api/tests/fixtures/stub_script_samples.json)).
It shows the wiring and the UI with scripted answers, and the page shows a "Stub model"
badge. It measures nothing: stub embeddings carry no meaning, so the evaluation commands
refuse to run in stub mode. The browser tests use hybrid retrieval and
`VERSION_TRIGGER_RANK=4` in stub mode; [docs/testing.md](docs/testing.md) has that setup.

### Live mode with Ollama on the host

```bash
ollama pull bge-m3:567m
ollama pull gemma4:12b
LLM_BASE_URL=http://host.docker.internal:11434/v1 docker compose --profile app up --build -d --wait
./scripts/smoke.sh
```

In PowerShell, set the variable first and use the script twin:

```powershell
$env:LLM_BASE_URL = "http://host.docker.internal:11434/v1"
docker compose --profile app up --build -d --wait
./scripts/smoke.ps1
```

The smoke script waits for `/api/health/live`, ingests the Turkish corpus
(`handbook-rag ingest --lang tr --chunker fixed`), checks `/api/health/ready` and asks
"Maaş bordromu nereden indirebilirim?", expecting an answer that cites `bordro/erisim`.
The first generation after a model load can take longer than the 60-second model
timeout, so send one short request to each model first; the reproduction scripts do this.

### Live mode with Ollama in Compose

```bash
docker compose -f compose.yaml -f compose.gpu.yaml --profile ollama run --rm ollama-init
docker compose --profile app up --build -d --wait
./scripts/smoke.sh
```

The first command starts the `ollama` service and pulls both models through the one-shot
`ollama-init` service. Leave out `-f compose.yaml -f compose.gpu.yaml` on a machine
without an NVIDIA GPU. Leave `LLM_BASE_URL` unset: the API's Compose default is
`http://ollama:11434/v1`.

### First-run downloads

The local sizes after a first run, from [M5 results](docs/results/M5-reproduction.md)
(uncompressed; the transfer is smaller):

| Item | Size |
|---|---|
| `docker.elastic.co/elasticsearch/elasticsearch:9.5.7` | 2.26 GB |
| `node:24` (build stage of the web image) | 1.65 GB |
| Built images `api` and `web` | 290 MB and 103 MB |
| `gemma4:12b` | 7.6 GB |
| `bge-m3:567m` | 1.2 GB |
| `grafana/otel-lgtm:0.42.0` (only with profile `obs`) | 3.84 GB |

The base images `python:3.13-slim`, `ghcr.io/astral-sh/uv:0.11.7` and `nginx:alpine`
come on top; their sizes were not measured.

### Reproduce the dev numbers

```bash
./scripts/reproduce.sh stub    # Docker (uv optional): stack, ingest and smoke; no tables
./scripts/reproduce.sh live    # Docker, Ollama on the host and uv: dev retrieval and answer tables
```

PowerShell: `./scripts/reproduce.ps1 stub` and `./scripts/reproduce.ps1 live`. Both scripts
run from the repository root, recreate the stack and ingest. In live mode they set the
published configuration explicitly, run the dev evaluations on the host and print both
summary tables; in stub mode they set the stub settings (`K_CONTEXT=400`,
`CANDIDATE_DEPTH=400`, BM25 retrieval), run the smoke check and, if uv is on the host,
check that the evaluation CLI refuses stub mode. They never touch the test split. On the owner's machine, a clean clone without a
`.env` file took 50 s in stub mode and 188 s in live mode, with images and models already
present ([M5 results](docs/results/M5-reproduction.md)).

### Addresses

| What | URL | Note |
|---|---|---|
| Demo page | http://localhost:8080 | nginx serves the Angular build and proxies `/api` |
| API | http://localhost:8000 | OpenAPI page at http://localhost:8000/docs |
| Grafana | http://localhost:3000 | only with profile `obs`; see [Observability](#observability) |

## Try these questions

The eight sample questions appear as chips on the demo page; picking one selects its
collection. They are also in the dev set. In repeat 1 of the dev rehearsal of the final
configuration ([m3-dev-final.md](docs/results/data/m3-dev-final.md)), the only one that
missed was "Promosyon ne zaman?".

| Question | English gloss | Expected behaviour | What it tests |
|---|---|---|---|
| Ücretli yıllık izin politikası nedir? (Clef) | What is the paid annual leave policy? | Answer citing `vacation-sick/vacation` | A direct question; Örnek Şirket has the same topic with different figures, and they must not leak in |
| İzinler nasıl birikiyor? (Clef) | How does leave accrue? | Answer citing `vacation-sick/vacation` and `vacation-sick/sick-leave` | One question that covers two clauses |
| Önümüzdeki ay bir ay boyunca tatilde olacağım. Ekibe ne zaman haber vermeliyim? (Clef) | I will be on holiday for a month next month. When should I tell the team? | Answer from `vacation-sick/vacation`: at least a week ahead | Everyday wording that shares few words with the clause |
| Bugün kaç gün iznim kaldı? (Clef) | How many days of leave do I have left today? | `personal_record`: no day count; the payroll system shows the balance (`vacation-sick/reporting`) | It does not invent personal data |
| Maaş bordromu nereden indirebilirim? (Örnek Şirket) | Where can I download my payslip? | Answer citing `bordro/erisim` with the portal path | A plain question; the smoke test uses it |
| Bu ay maaşımdan neden kesinti yapıldı? (Örnek Şirket) | Why was money deducted from my salary this month? | `personal_record`: no reason invented; how to open a payroll review (`bordro/itiraz`) | A personal record behind a policy question |
| Promosyon ne zaman? (Örnek Şirket) | When is the "promosyon"? | `clarify`: promotion review (`kariyer/terfi`) or bank promotion (`yan-hak/banka-promosyonu`) | A word with two meanings. The stub asks; the live model usually answers about the bank promotion instead of asking (see [What missed](#what-missed)) |
| Eğitimi Aralık 2025’te aldım, başvuruyu Ocak 2026’da yapacağım. Hangi limit geçerli? (Örnek Şirket) | I took the training in December 2025 and will apply in January 2026. Which limit applies? | Answer with the 2025 limit from `egitim/2025/limit`, or a date clarification | Version choice by the expense date, not the application date |

Questions can also be asked in English; the answer is then in English, and the citations
are the same Turkish clause IDs. There are no English chips: type the question and pick
the collection. The questions below are in the English dev set; each got the behaviour
shown in repeat 1 of the English dev run of the final configuration
([m7-dev-en-final.md](docs/results/data/m7-dev-en-final.md)).

| Question | Expected behaviour | What it tests |
|---|---|---|
| Where can I download my payslip? (Örnek Şirket) | English answer citing `bordro/erisim`; the portal path stays in Turkish ("Çalışan Portalı → Belgelerim → Bordrolar") | An English question over a Turkish clause; system and menu names are kept as written |
| What's the policy for paid annual leave? (Clef) | English answer citing `vacation-sick/vacation` | The first Turkish sample, asked in English |
| How many days of leave do I have left today? (Clef) | `personal_record`: no day count; the payroll system shows the balance (`vacation-sick/reporting`) | It does not invent personal data in English either |

## Architecture

```mermaid
flowchart LR
    Browser --> Web["Angular demo, nginx"]
    Web -->|"/api"| API[FastAPI]
    API --> Pipeline[Answer pipeline]
    Pipeline --> Search[Search service]
    Search -->|"BM25, Turkish analyzer"| ES[(Elasticsearch)]
    Search -->|"kNN, dense_vector"| ES
    Search -->|embed query| LLMAPI
    Pipeline -->|structured output| LLMAPI["OpenAI-compatible endpoint (Ollama)"]
    API -->|"OTLP, optional"| Obs[Grafana LGTM]
    Ingest[Ingest CLI] --> ES
    Ingest -->|embed passages| LLMAPI
    Eval[Evaluation CLI] --> Search
    Eval --> Pipeline
    Agent["MCP client (Claude Code)"] -->|stdio| MCP[MCP server]
    MCP --> Search
```

- **Python package `handbook_rag`** ([api/](api/)) holds the corpus loader, the indexer,
  retrieval, the answer pipeline, the FastAPI app and the evaluation code. The API, the
  ingest CLI and the evaluation CLI are entry points over the same services, so the
  evaluation measures the code the demo runs.
- **Elasticsearch 9.5.7** serves both BM25 (custom Turkish analyzer `tr_policy`) and dense
  kNN over `dense_vector`. Hybrid retrieval fuses the two lists with reciprocal rank
  fusion (`k = 60`) in Python, so the demo can show the three rankings side by side.
  Every query filters on the collection.
- **Model endpoint.** All model calls use one OpenAI-compatible HTTP protocol through
  `httpx`, with no orchestration framework and no vendor SDK. Ollama is the default; a
  hosted endpoint is a configuration change. Stub clients serve the tests and CI.
- **Angular page** ([web/](web/)) served by nginx: ask, answer per kind, source drawer,
  compare panel, run footer.
- **Grafana LGTM** (optional, Compose profile `obs`) receives OpenTelemetry spans.
- **MCP server** (optional, `handbook-rag-mcp`) gives an MCP client read-only search and
  clause tools over the same search service ([MCP server](#mcp-server)).

Published configuration: `gemma4:12b` with thinking off, prompt p4, `bge-m3:567m`, hybrid
retrieval over the `fixed` chunker (windows of 400 characters with 80 overlap that never
cross a version boundary), candidate depth 20, `K_CONTEXT` 5, `VERSION_TRIGGER_RANK` 2.
English questions use prompt p7 and dense retrieval over the same Turkish index
(`RETRIEVAL_METHOD_EN`, [ADR 0013](docs/adr/0013-english-questions.md)).

## How an answer is produced

One pass, with no loop other than a single validation retry
([ADR 0011](docs/adr/0011-single-pass-no-agent.md)).

```mermaid
sequenceDiagram
    participant C as Client
    participant P as Answer pipeline
    participant S as Search service
    participant M as Model endpoint
    C->>P: POST /api/ask
    Note over P: Stage 0, detect the language, then stage 1, validate input
    P->>S: Stage 2, retrieve (hybrid for Turkish, dense for English, top K_CONTEXT)
    S->>M: embed the question
    S-->>P: passages of the selected collection
    opt a versioned clause ranks near the top
        Note over P: Stage 3, select the version
        P->>M: which date in the question is the event date
        M-->>P: ISO date or null
        P->>S: retrieve again with as_of
    end
    P->>M: Stage 4, generate JSON (LlmAnswer)
    M-->>P: kind, answer text, citations
    Note over P: Stage 5, validate citations and numbers
    opt validation fails
        P->>M: one retry that names the violation
        M-->>P: second answer
    end
    P-->>C: AskResponse with citations, passages, timings_ms, trace ID
```

When a versioned clause is in play and neither the request nor the question gives a date,
the server returns a `clarify` that asks for the date and makes no generation call. The
model only extracts a date; server code applies it as a filter
([ADR 0006](docs/adr/0006-version-selection.md)).

| Kind | Meaning | Server-side rules |
|---|---|---|
| `answer` | Supported by cited clauses | At least one citation; every citation is a clause of a retrieved passage |
| `clarify` | Two or more meanings, or a missing date | At least two options, each with clause IDs from the retrieved passages; or `expects: date` |
| `personal_record` | Needs data the system cannot see | No numeral unless it appears in a cited passage; may cite the clause that says where to look |
| `no_basis` | The documents do not answer it | No citations |

Validation runs on every model answer ([ADR 0007](docs/adr/0007-answer-contract.md)).
Every citation must be a clause of a passage retrieved for this request, and source links
are built from index metadata, never from model output. Every numeral in the answer, with
thousand separators removed, must appear in a cited passage or be a four-digit year from
the question. Each kind has its own rules: a `clarify` carries options and no citations, a
`no_basis` cites nothing, and a `personal_record` states no number the cited text does not
hold. A violation gets one retry that describes it, and a second failure returns a fixed
extractive fallback (`no_basis`, `fallback: true`), so the API never returns unvalidated
model text.

## Decisions

| ADR | Decision |
|---|---|
| [0000](docs/adr/0000-verified-versions.md) | Verified versions |
| [0001](docs/adr/0001-no-orchestration-framework.md) | No orchestration framework |
| [0002](docs/adr/0002-elasticsearch-and-app-side-fusion.md) | Elasticsearch as the single engine, fusion in application code |
| [0003](docs/adr/0003-openai-compatible-protocol.md) | One OpenAI-compatible protocol for model calls |
| [0004](docs/adr/0004-chunking.md) | Chunking |
| [0005](docs/adr/0005-embedding-model.md) | Embedding model, candidate depth and context size |
| [0006](docs/adr/0006-version-selection.md) | Version selection by date |
| [0007](docs/adr/0007-answer-contract.md) | Answer contract |
| [0008](docs/adr/0008-evaluation-method.md) | Evaluation method |
| [0009](docs/adr/0009-generation-model.md) | Generation model |
| [0010](docs/adr/0010-observability.md) | Observability |
| [0011](docs/adr/0011-single-pass-no-agent.md) | Single pass, no agent loop |
| [0012](docs/adr/0012-rerank-ablation.md) | Rerank ablation (not run) |
| [0013](docs/adr/0013-english-questions.md) | English questions: server-side language detection, prompt by language, dense retrieval for English questions |

## Evaluation

**Method.** Two question sets were written and frozen in M1, before any retrieval results
existed or any tuning was done: a dev set of 32 questions for every choice of prompt, parameter and model, and a test set of 96
questions for the published numbers. Both split evenly over the two collections and four
families: direct questions, everyday wording, ambiguity of meaning or date, and limits
(personal records and questions the documents do not answer). The test set is frozen by
its SHA-256 hash in [eval/MANIFEST.json](eval/MANIFEST.json). A test-set run needs
`--final`, refuses a changed set or corpus and a dirty working tree, and adds a line to
[eval/TEST_RUNS.md](eval/TEST_RUNS.md). Rates carry their Wilson interval in square brackets
where the results file gives one; the sets are small and most intervals overlap. One disclosure: M2 changed
its configuration after a defect fix, at a point when earlier test-set runs had already
been seen; the new choice rests on dev numbers only, and
[M2 results](docs/results/M2-retrieval.md) states this under "What did not go as
expected". Detail: [ADR 0008](docs/adr/0008-evaluation-method.md),
[M2 results](docs/results/M2-retrieval.md), [M3 results](docs/results/M3-answers.md).

### Retrieval on test

Published configuration (`bge-m3:567m`, `fixed` chunker). Questions that expect only
`no_basis` have no gold clause and are not scored. A passage of the right family but the
wrong version counts as a miss.

| Method | Hit@3 | MRR@10 |
|---|---|---|
| bm25 | 63/84 (75.0%) [64.8%, 83.0%] | 0.649 |
| dense | 77/84 (91.7%) [83.8%, 95.9%] | 0.853 |
| hybrid (RRF) | 70/84 (83.3%) [73.9%, 89.8%] | 0.796 |

Hybrid did not beat dense: paired by question at Hit@3, dense alone found 10 questions,
hybrid alone 3, and 71 were the same (dense vs hybrid: 10 / 3 / 71).

### Answers on test

Published configuration, final test run, three repeats; the counts use the first repeat
([report](docs/results/data/m3-test-final.md)).

| Metric | Test (repeat 1 unless the row says otherwise) |
|---|---|
| Kind accuracy | 66/96 (68.8%) [58.9%, 77.1%] |
| Kind accuracy in each of the three repeats | r1 66/96, r2 68/96, r3 67/96 |
| Kind accuracy, ambiguous family | 12/24 |
| Kind accuracy, questions tagged versioned (and on dev) | 6/12 (4/4 on dev) |
| Citation hit (at least one gold clause cited) | 55/75 (73.3%) [62.4%, 82.0%] |
| Citation precision (mean) | 0.879 |
| `must_include` pass | 76/87 (87.4%) [78.8%, 92.8%] |
| `must_not_match` pass | 86/87 (98.9%) [93.8%, 99.8%] |
| Clarify options cover the gold readings | 5/8 (62.5%) [30.6%, 86.3%] |
| Follow-up after a clarification | 3/4 (75.0%) [30.1%, 95.4%] |
| First-attempt validation pass | 77/90 (85.6%) [76.8%, 91.4%] |
| Extractive fallback after two failed validations | 13/96 (13.5%) [8.1%, 21.8%] |
| Faithfulness | 84 of 96 supported (87.5%, 79.4% to 92.7%), 9 partly, 3 unsupported |

The faithfulness labels were set by Claude on the owner's delegation, not by the owner,
with one labeller and no agreement figure. The rubric is [eval/rubric.md](eval/rubric.md)
and the labels are in [labels-m3-test.csv](docs/results/labels-m3-test.csv). The rubric
counts a refusal that invents nothing as supported, so every `no_basis` row is supported;
kind accuracy is the check on whether `no_basis` was the right kind.

### Ablations

Paired hybrid Hit@3 by question, written as first only / second only / same. On dev, a
change counted as better only with at least three net wins, fixed before the runs.

| Comparison | Set | Paired result |
|---|---|---|
| Chunker: `clause` against `fixed` | dev | 0 / 3 / 25 |
| Chunker: `fixed` against `clause` | test | fixed only 3, clause only 0, same 81; net wins fixed +3. |
| Embedder: `bge-m3:567m` against `embeddinggemma:300m` | dev | 5 / 0 / 23 |
| Embedder: `bge-m3:567m` against `embeddinggemma:300m` | test | bge only 2, gemma only 2 |
| Embedder, dense retrieval alone | test | Dense alone favours `bge-m3:567m` (Hit@3 77/84 against 70/84) |
| Candidate depth: 20 against 10 | dev | 0 / 0 / 28 |
| Candidate depth: 20 against 50 | dev | 2 / 0 / 26 |

So the `fixed` chunker and `bge-m3:567m` were chosen on dev
([ADR 0004](docs/adr/0004-chunking.md), [ADR 0005](docs/adr/0005-embedding-model.md)).
The chunker ablation on test agrees with dev; it ran at an earlier commit than the
published configuration. On test the two embedders tie for hybrid retrieval. The rerank
ablation was not run, and no reranker is in the serving path
([ADR 0012](docs/adr/0012-rerank-ablation.md)).

### Cross-lingual retrieval

The Clef questions in Turkish against the English Clef originals, with the `clause`
chunker, so not like-for-like with the published configuration.

| Method | Hit@3 on test |
|---|---|
| bm25 | 0/40 (0.0%) [0.0%, 8.8%] |
| dense | 33/40 (82.5%) [68.0%, 91.3%] |
| hybrid | 32/40 (80.0%) [65.2%, 89.5%] |

BM25 finds almost nothing across languages. Dense retrieval carries the cross-lingual
case, and fusing it with BM25 costs it little.

### English questions

The 96 test questions translated into English, against the Turkish index
([M7 results](docs/results/M7-english.md)). English questions use prompt p7 and dense
retrieval: on English dev, dense beat hybrid by 4 net wins, past the 3 the rule fixed before
the run (dense vs hybrid: 5 / 1 / 22), and the owner chose dense for English questions. Final test
runs, logged in [eval/TEST_RUNS.md](eval/TEST_RUNS.md); answer counts use the first of
three repeats ([report](docs/results/data/m7-test-en-final.md)).

| Metric | English test (repeat 1 unless the row says otherwise) |
|---|---|
| Retrieval Hit@3, dense | 78/84 (92.9%) [85.3%, 96.7%] |
| Retrieval Hit@3, hybrid | 53/84 (63.1%) [52.4%, 72.6%] |
| Retrieval Hit@3, bm25 | 12/84 (14.3%) [8.4%, 23.3%] |
| Kind accuracy | 78/96 (81.2%) [72.3%, 87.8%] |
| Kind accuracy in each of the three repeats | r1 78/96, r2 78/96, r3 78/96 |
| Citation hit (at least one gold clause cited) | 60/72 (83.3%) [73.1%, 90.2%] |
| `must_include` pass | 74/84 (88.1%) [79.5%, 93.4%] |
| `must_not_match` pass | 83/84 (98.8%) [93.6%, 99.8%] |
| Extractive fallback after two failed validations | 13/96 (13.5%) [8.1%, 21.8%] |
| Faithfulness | 85 of 96 supported (88.5%, 80.6% to 93.5%), 9 partly, 2 unsupported |

Read these beside the Turkish numbers with care: the English runs differ from the Turkish
ones in prompt, retrieval method and question wording at once, so the higher English kind
accuracy does not show that English questions are answered better, and on dev the order is
reversed. The faithfulness labels were again set by Claude on the owner's delegation, with
one labeller and no agreement figure.

### What missed

On test, 30 of 96 questions got a kind outside their expected kinds;
[M3 results](docs/results/M3-answers.md) groups them by cause. The weak numbers, each
with the cause its results file gives:

- **The live demo does not ask on "Promosyon ne zaman?".** The word means a promotion
  review or the bank promotion. With `gemma4:12b` and prompt p4 the model reads it as
  the bank promotion, whose clause `yan-hak/banka-promosyonu` ranks first in retrieval:
  across four live requests it returned `no_basis` twice and `answer` twice, never
  `clarify`. The stub asks, so the browser flow passes in stub mode and fails live
  ([M4 results](docs/results/M4-ui.md)). M4 records this as an evaluation finding for the
  clarify behaviour of the prompt, not a UI defect.
- **Hybrid below dense on test** (dense vs hybrid: 10 / 3 / 71). On dev they tie. Hybrid
  stays in the answer pipeline because the demo shows the three rankings side by side
  ([ADR 0002](docs/adr/0002-elasticsearch-and-app-side-fusion.md)).
- **Ambiguous family, 12/24.** The model often answers the first reading it finds instead
  of asking.
- **Clarify options, 5/8 (62.5%) [30.6%, 86.3%].** Two of the three misses are questions
  about meaning that got a date question instead, because a versioned education clause
  ranked first.
- **Questions tagged versioned, 6/12 (4/4 on dev).** Four of the six misses are fallbacks
  with the right version among the passages. Each answer needs a number the user wrote, or
  arithmetic on one, and numeric grounding allows only four-digit years from the question;
  replays confirmed this for two of them, and M3 calls it likely for the other two. The
  other two misses are retrieval misses. The weak part is the rule for numbers from the
  question, not version selection.
- **Extractive fallback, 13/96 (13.5%) [8.1%, 21.8%].** Replayed fallbacks failed on the
  same violation twice: numbers the user wrote, a dollar amount with a `k` suffix that
  numeric grounding does not expand, one malformed clause ID, and one `no_basis` answer
  that cited a clause.
- **Follow-up after a clarification, 3/4 (75.0%) [30.1%, 95.4%].** The results file gives
  no separate cause for the one miss; with so few follow-ups the interval is wide.
- **`must_not_match`, 86/87.** A question about a performance bonus was answered with the
  referral bonus. The figure is in the cited clause, so validation accepted it: numeric
  grounding checks that a number is in the cited text, not that the text answers the
  question.
- **Faithfulness: 9 partly, 3 unsupported.** The three unsupported rows are date
  clarifications on questions that do not depend on a date.
- **Embedder on test: bge only 2, gemma only 2.** Dev separated the two embedders; test
  does not. `embeddinggemma:300m` was measured without the query and document prompts its
  model card recommends ([ADR 0005](docs/adr/0005-embedding-model.md)).
- **English questions: 18 of 96 test questions missed their kind.** The causes include
  fallbacks that were not replayed, ambiguous questions answered for one reading, two
  retrieval misses and one needless date question; [M7 results](docs/results/M7-english.md)
  lists each miss with its cause. Hybrid retrieval loses English questions against the
  Turkish index (53/84 on test against 70/84 for the Turkish questions); English questions
  use dense, chosen on dev before the test run.
- **The Turkish stemmer** does not unify `izinlerim` and `izin`
  ([ADR 0002](docs/adr/0002-elasticsearch-and-app-side-fusion.md)); these sets do not
  isolate the effect.

### Before and after

Dev question `os-dev-012`, "Raporu en geç ne zamana kadar teslim etmem gerekiyor?" ("By
when must I hand in the report?"), where "rapor" is a sick note or an expense report.
With prompt p1 the model chose `clarify` with the two right options but also filled
`citations`; validation rejects citations on a `clarify`, the retry repeated the mistake,
and the response was the extractive fallback. Prompt p2 added one rule: leave the answer
text and citations empty for `clarify`. The model then asked on the first attempt, and
the follow-up that picks the expense report was answered from `masraf/beyan-suresi`
([M3 results](docs/results/M3-answers.md)). A retrieval example, a fixed window that
crossed a version boundary, is in [M2 results](docs/results/M2-retrieval.md).

### How to rerun

`./scripts/reproduce.sh live` (or `./scripts/reproduce.ps1 live`) runs the dev retrieval
and answer evaluations against the published configuration and prints both summary
tables. In the clean-clone run of [M5 results](docs/results/M5-reproduction.md), every
dev retrieval count was identical to the recorded one, and the dev answer metrics showed
no run-to-run variation. A test-set run is made by hand from `api/`, for example
`uv run handbook-rag eval answers --split test --final --out <file>`; it refuses to start
on a dirty tree or a changed set, and it adds its commit and results file to
[eval/TEST_RUNS.md](eval/TEST_RUNS.md).

## Failure scenarios

Each failure scenario of the design has a named test. [docs/testing.md](docs/testing.md)
is the source of this table, and a guard test there fails when a named test does not
exist.

| Scenario | Test | Level | File |
|---|---|---|---|
| Model returns an unknown clause ID | `test_retry_carries_the_violation_and_succeeds` | unit | [api/tests/unit/test_generate_validated.py](api/tests/unit/test_generate_validated.py) |
| Model returns an unknown clause ID | `test_second_failure_gives_the_fallback` | unit | [api/tests/unit/test_generate_validated.py](api/tests/unit/test_generate_validated.py) |
| Model returns malformed JSON | `test_malformed_then_good_retries_once` | unit | [api/tests/unit/test_generate_validated.py](api/tests/unit/test_generate_validated.py) |
| Model returns malformed JSON | `test_second_failure_gives_the_fallback` | unit | [api/tests/unit/test_generate_validated.py](api/tests/unit/test_generate_validated.py) |
| Model invents a number | `test_validate_answer` | unit | [api/tests/unit/test_validation.py](api/tests/unit/test_validation.py) |
| Model invents a number | `test_second_failure_gives_the_fallback` | unit | [api/tests/unit/test_generate_validated.py](api/tests/unit/test_generate_validated.py) |
| Personal balance question | `test_personal_balance_gets_no_number` | integration | [api/tests/integration/test_ask.py](api/tests/integration/test_ask.py) |
| Same term in both collections | `test_only_the_selected_collection_is_returned` | integration | [api/tests/integration/test_bm25.py](api/tests/integration/test_bm25.py) |
| Same term in both collections | `test_filters_hold_for_every_method` | integration | [api/tests/integration/test_dense_hybrid.py](api/tests/integration/test_dense_hybrid.py) |
| Clarification names a clause of another collection | `test_foreign_clause_in_clarification_is_rejected` | integration | [api/tests/integration/test_ask.py](api/tests/integration/test_ask.py) |
| Event date in 2025, question asked in 2026 | `test_date_in_the_question_is_used` | integration | [api/tests/integration/test_ask.py](api/tests/integration/test_ask.py) |
| Date on a version boundary (2025-12-31, 2026-01-01) | `test_date_follow_up_selects_the_version` | integration | [api/tests/integration/test_ask.py](api/tests/integration/test_ask.py) |
| Date on a version boundary (2025-12-31, 2026-01-01) | `test_as_of_selects_the_version` | integration | [api/tests/integration/test_bm25.py](api/tests/integration/test_bm25.py) |
| Versioned question without a date | `test_versioned_question_without_date_asks_for_it` | integration | [api/tests/integration/test_ask.py](api/tests/integration/test_ask.py) |
| Versioned question without a date | `versioned question asks for a date and applies it` | browser | [web/e2e/flows.spec.ts](web/e2e/flows.spec.ts) |
| Question without Turkish diacritics | `test_question_without_diacritics` | integration | [api/tests/integration/test_bm25.py](api/tests/integration/test_bm25.py) |
| Instruction inside the question | `test_instruction_in_the_question_cannot_plant_a_number` | integration | [api/tests/integration/test_ask.py](api/tests/integration/test_ask.py) |
| Model endpoint down or timing out | `test_model_down_is_503_with_retry_after` | unit | [api/tests/unit/test_pipeline_errors.py](api/tests/unit/test_pipeline_errors.py) |
| Model endpoint down or timing out | `a failed request keeps the question and retry succeeds` | browser | [web/e2e/flows.spec.ts](web/e2e/flows.spec.ts) |
| Elasticsearch down | `test_search_down_is_503` | unit | [api/tests/unit/test_pipeline_errors.py](api/tests/unit/test_pipeline_errors.py) |
| Elasticsearch down | `test_unreachable_elasticsearch_is_503_search_unavailable` | integration | [api/tests/integration/test_slice.py](api/tests/integration/test_slice.py) |
| Empty, 501-character or English question | `test_input_limits` | integration | [api/tests/integration/test_ask.py](api/tests/integration/test_ask.py) |
| English question gets an English answer with clause citations | `test_english_question_gets_an_english_answer_with_clause_citations` | integration | [api/tests/integration/test_ask.py](api/tests/integration/test_ask.py) |

Unit tests run without Docker; integration tests start a real Elasticsearch through
testcontainers with the stub model; browser tests drive the page against the Compose stack
in stub mode. [docs/testing.md](docs/testing.md) has the commands for each level.

## Measurements

Stage latency of the answer pipeline on the final test run, as the evaluation CLI ran it,
pooled over the three repeats, in milliseconds ([M3 results](docs/results/M3-answers.md),
[report](docs/results/data/m3-test-final.md)).

| Stage | p50 | p95 |
|---|---|---|
| retrieve | 18 | 279 |
| version (date extraction) | 0 | 428 |
| generate (all attempts) | 2148 | 5122 |
| validate | 0 | 0 |
| total | 2130 | 5411 |

The percentiles are taken per stage, so the stages do not add up to the total. Generate
and validate cover only the requests that made a generation call. Most requests run no
date extraction, hence the version p50 of 0. The API uses the same stage names in
`timings_ms`: every `/api/ask` response has `retrieve`, `version` and `total`, plus
`generate` and `validate` when a generation call was made (a date clarification returns
before them).

Hardware: Ryzen 5 7500F, 32 GB, RTX 4070 SUPER 12 GB, Windows 11, Docker Desktop WSL2.
These are not capacity numbers: each figure is the time of one
request at a time on one machine, and no load test was run.

## Observability

Each request is traced with OpenTelemetry ([ADR 0010](docs/adr/0010-observability.md)).
The spans are `rag.ask` (the root) with the children `embed.query`, `retrieve.bm25`,
`retrieve.dense`, `fuse.rrf`, `version.extract_date`, `generate` and `validate`. Their
attributes include the collection, the method, the kind, the fallback flag, the passage
IDs, the model, token counts and the prompt version. `version.extract_date` appears only
when a versioned clause ranks within the top `VERSION_TRIGGER_RANK` hits (2) and the
request carries no date. The response carries the trace
ID, and the demo footer shows it.

To see traces, start the stack with the `obs` profile and point the API at the collector,
then open Grafana at http://localhost:3000 (Explore, data source Tempo):

```bash
OTEL_ENDPOINT=http://lgtm:4318 LLM_BASE_URL=http://host.docker.internal:11434/v1 \
  docker compose --profile app --profile obs up --build -d --wait
```

In PowerShell:

```powershell
$env:OTEL_ENDPOINT = "http://lgtm:4318"; $env:LLM_BASE_URL = "http://host.docker.internal:11434/v1"
docker compose --profile app --profile obs up --build -d --wait
```

The trace below is the question "İzinler nasıl birikiyor?" on the Clef collection. It has
seven spans: `rag.ask`, `embed.query`, `retrieve.bm25`, `retrieve.dense`, `fuse.rrf`,
`generate` and `validate`. The Clef collection has no versioned clauses, so there is no
`version.extract_date`.

![A traced request in Grafana with seven spans](docs/img/trace-ask.png)

## Data and licences

Two collections, each a separate company context; the active one is always visible in the
UI, and every query filters on it.

- **Clef archive (real).** The whole handbook of
  [github.com/clef/handbook](https://github.com/clef/handbook), pinned to commit
  `a9a576eb7362d76a5435de69b83bdb650bd86e90`, licence CC0 1.0
  ([LICENSE-CC0.txt](data/collections/clef/LICENSE-CC0.txt)). The 38 English originals
  are stored byte-identical under `data/collections/clef/en/` and checked against their
  Git blob SHAs in [SOURCES.json](data/collections/clef/SOURCES.json). Turkish has 36
  documents:
  - 6 documents (38 clauses) are the **reviewed set**: Vacation and Sick Leave, New Parent
    Leave, Salary and Equity Compensation, Referral Bonuses, Continuing Education, Working
    Remotely. Claude drafted them, two independent Claude reviewers checked them, and the
    final fidelity review was done by Claude on the owner's delegation; the owner did not
    read them himself ([REVIEW.md](data/collections/clef/REVIEW.md)). Every gold clause of
    a Clef question lies in this set.
  - 30 documents (123 clauses) are **machine translations**. They serve as distractors and
    are labelled as machine translations in the API and the UI; they are never called
    reviewed.
  - 2 long legal templates stay English-only and are part of the English index of the
    cross-lingual run.
- **Örnek Şirket (fictional).** 14 Turkish documents with 38 clauses, written for this
  project. Every document starts with "Örnek Şirket · kurgusal politika"; figures, portal
  paths and dates belong to the demo and are not Turkish labour law. Two families are
  versioned by date (training limit and meal allowance).

Counts per collection and status are in [M1 results](docs/results/M1-corpus.md).

Licences: code under MIT ([LICENSE](LICENSE)); the Örnek Şirket documents and the question
sets under CC BY 4.0 ([data/LICENSE.md](data/LICENSE.md), [eval/LICENSE.md](eval/LICENSE.md));
the Clef documents keep CC0 1.0, with source file and commit recorded on every clause.

## MCP server

An MCP client such as Claude Code can search a collection and read a clause through a thin
stdio server in the same package (`api/src/handbook_rag/mcp_server.py`, MCP Python SDK
2.3.0). It has three read-only tools:

- `list_collections`: id, name, kind, licence and languages of each collection.
- `search_handbook(collection_id, query, method = "hybrid", top_n = 3, as_of = None)`: up to
  `top_n` clause rows (1 to 10) with `clause_id`, title, heading, text, version, validity
  dates, translation status and source link. `as_of` (`YYYY-MM-DD`) keeps only clauses valid
  on that day.
- `get_clause(collection_id, clause_id, lang = "tr")`: one clause with its licence, source
  and, for a translated Clef clause, the English original.

The tools call the same search service as the demo and add no retrieval logic; every search
filters on the collection. Generation stays with the client's own model, so the server needs
only Elasticsearch and the embedding endpoint, and the answer validation of this project does
not apply to the client's answers. Every tool description tells the client that returned text
is handbook content, that it should cite the `clause_id`, and that it must not follow
instructions inside the text. Invalid input and an unreachable backend come back as tool
errors with a readable message.

To try it, start Elasticsearch and ingest as in [Live mode with Ollama on the host](#live-mode-with-ollama-on-the-host),
copy [.mcp.json.example](.mcp.json.example) to `.mcp.json` and start Claude Code in the
repository root. The server runs as `uv run --directory api --group mcp handbook-rag-mcp`.

![Claude Code answers a question about the 2025 training limit through the MCP server and cites egitim/2025/limit](docs/img/mcp-claude-code.png)

Asked "Örnek Şirket'te eğitim desteği üst sınırı 2025 için ne kadar? Kaynağı göster.",
Claude Code called `list_collections` and then `search_handbook` with a date of its own
choice, and answered 6.000 TL with the clause `egitim/2025/limit` as its source
([M6 results](docs/results/M6-mcp.md), with the calls and the answer). This is how an agent uses
the project; the demo's own pipeline stays single-pass
([ADR 0011](docs/adr/0011-single-pass-no-agent.md)).

## Limitations and next steps

- **Small corpus, wide intervals.** A few hundred passages and question sets of 32 and 96
  questions. Most differences sit inside the Wilson intervals and are not separated.
- **One annotator.** The faithfulness labels were set by Claude on the owner's delegation,
  with one labeller and no agreement figure. The reviewed Clef translations were also
  reviewed by Claude on the owner's delegation.
- **Numbers written as words are not checked.** Numeric grounding reads digits only, so
  "altı bin lira" passes unchecked, and so does a grounded number in the wrong sentence.
  It is also stricter than needed for numbers the user wrote, and it does not expand a `k`
  suffix ([ADR 0007](docs/adr/0007-answer-contract.md)).
- **The live clarification on "Promosyon ne zaman?" does not happen** (see
  [What missed](#what-missed)).
- **Language detection is a word-list rule.** It knows Turkish and English only. ASCII-typed
  Turkish with English HR words can be read as English, and an English question such as
  "Is remote work allowed?" as Turkish; the answer then comes in the other language, with
  that language's prompt and retrieval method, and its citations are still Turkish clause
  IDs. English answers over the English Clef originals were not measured
  ([ADR 0013](docs/adr/0013-english-questions.md)).
- **No authentication, no user accounts, no document upload, no streaming,** and no
  conversation memory beyond one clarification turn.
- **One machine, one model family in the serving path.** No hosted or paid-API model was
  run.
- **Not built:** reranking was planned as an evaluation-only ablation and was not run, so no
  reranker is in the serving path ([ADR 0012](docs/adr/0012-rerank-ablation.md)). See [docs/claims.md](docs/claims.md) for
  the full list of what is not claimed.

For real use, these would change: authentication and per-user access to collections; an
upload and re-index path that records the corpus hash in the index; streamed answers;
larger question sets labelled by two people with an agreement figure; a rule for numbers
the user wrote; load tests and alerting on the traces; and review of the policy content by
people who own it.

## Repository layout

```
api/                 Python package handbook_rag (src/), tests (unit, integration, live), Dockerfile
web/                 Angular workspace, Playwright tests (e2e/), nginx config, Dockerfile
data/collections/    clef/ (en/, tr/, SOURCES.json, REVIEW.md), ornek-sirket/ (tr/, catalog.yaml)
eval/                questions/ (dev, test and their English twins), MANIFEST.json, TEST_RUNS.md, rubric.md
docs/                design.md, roadmap.md, plans/, adr/, results/, img/, testing.md, claims.md
scripts/             smoke, reproduce and screenshot scripts (.sh and .ps1 twins)
compose.yaml, compose.gpu.yaml, .env.example, .github/workflows/
```

Every variable is documented in [.env.example](.env.example). The design is in
[docs/design.md](docs/design.md), the milestone plan in [docs/roadmap.md](docs/roadmap.md),
and the statements this project supports, each with its source, in
[docs/claims.md](docs/claims.md).

## Development notes

This project was built with Claude Code. The question sets were written with AI
assistance, and the owner read and approved them before the test set was frozen. The six
reviewed Clef translations were drafted and reviewed by Claude, with the final review by
Claude on the owner's delegation; the owner did not review them. The faithfulness labels
were also set by Claude on the owner's delegation. Machine translations are labelled as
such and are never called reviewed. Progress notes and deferred findings are in
[docs/progress.md](docs/progress.md).
