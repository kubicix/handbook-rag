# M0 Walking Skeleton Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task by task.
> Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One fixture question travels through API, Elasticsearch and the model and
comes back as a cited answer, in stub mode in CI and live on the owner's machine.

**Architecture:** The skeleton creates the final module layout and the final
interfaces of design section 9 with the thinnest behaviour behind them: BM25 only,
no validation beyond a citation check. M2 and M3 fill the same classes in.

**Tech stack:** Python 3.13, uv, FastAPI, pydantic-settings, httpx, `elasticsearch`
async client, testcontainers, pytest, ruff, mypy, Docker Compose, GitHub Actions.

**Spec:** [docs/design.md](../design.md), sections 4, 7, 9 and 14.

## Global Constraints

The list in [docs/roadmap.md](../roadmap.md#global-constraints) is binding. For this
milestone in particular: no vendor SDK, model calls through httpx; tests needing a
real model are marked `live`; tests needing Elasticsearch are marked `integration`.

## Review Focus

- Typographic apostrophe and thousand separators in Turkish text: pinned in Task 3.
- The model endpoint answers with text that is not JSON: pinned in Task 2.
- A request for a collection that does not exist: pinned in Task 4.

---

### Task 1: Scaffold, settings, ADR 0000

**Files:**
- Create: `api/pyproject.toml`, `api/src/handbook_rag/__init__.py`, `api/src/handbook_rag/config.py`
- Create: `api/tests/unit/test_config.py`
- Create: `.gitignore`, `.env.example`, `LICENSE` (MIT, "Kubilay Birer"), `README.md`, `docs/adr/0000-verified-versions.md`, `docs/progress.md`

**Interfaces:**
- Produces: `Settings` (pydantic-settings `BaseSettings`, no env prefix) with
  `es_url: str = "http://localhost:9200"`, `llm_base_url: str = "http://localhost:11434/v1"`,
  `llm_api_key: str = "ollama"`, `llm_model: str = "gemma4:12b"`,
  `embed_base_url: str | None = None` (falls back to `llm_base_url`),
  `embed_model: str = "bge-m3:567m"`, `llm_provider: Literal["openai_compat", "stub"] = "openai_compat"`,
  `stub_script: Path | None = None`, `k_context: int = 5`, `version_trigger_rank: int = 2`,
  `data_dir: Path = Path("data/collections")`, `otel_exporter_otlp_endpoint: str | None = None`,
  `llm_timeout_s: float = 60.0`; and `get_settings() -> Settings` (cached).

- [ ] **Step 1: Create the uv project.** `api/pyproject.toml` with package
  `handbook-rag`, `requires-python = ">=3.13,<3.14"`, runtime dependencies `fastapi`,
  `uvicorn[standard]`, `pydantic`, `pydantic-settings`, `httpx`, `elasticsearch`,
  `pyyaml`; dev group `pytest`, `pytest-asyncio`, `testcontainers[elasticsearch]`,
  `ruff`, `mypy`, `types-pyyaml`. Pin each to the minor version of design section 4.
  Pytest config: `asyncio_mode = "auto"`, markers `integration` and `live`,
  `addopts = "-m 'not live'"`. Console script `handbook-rag = "handbook_rag.cli:main"`.

- [ ] **Step 2: Write the failing test**

```python
def test_defaults(monkeypatch):
    for name in ("ES_URL", "LLM_PROVIDER", "K_CONTEXT", "EMBED_BASE_URL"):
        monkeypatch.delenv(name, raising=False)
    s = Settings(_env_file=None)
    assert s.llm_model == "gemma4:12b" and s.embed_model == "bge-m3:567m"
    assert s.k_context == 5 and s.version_trigger_rank == 2
    assert s.effective_embed_base_url == s.llm_base_url

def test_env_override(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "stub")
    monkeypatch.setenv("K_CONTEXT", "8")
    s = Settings(_env_file=None)
    assert s.llm_provider == "stub" and s.k_context == 8
```

- [ ] **Step 3: Run it.** `cd api && uv run pytest tests/unit/test_config.py -v`. Expected: FAIL, `Settings` not defined.
- [ ] **Step 4: Implement `Settings` and `get_settings()` in `config.py`.** `effective_embed_base_url` is a property.
- [ ] **Step 5: Run the test again.** Expected: 2 passed. Then `uv run ruff check . && uv run mypy src` must be clean.
- [ ] **Step 6: Write ADR 0000.** Copy the table of design section 4. For each row,
  look the version up again at its registry (PyPI, npm, GitHub releases,
  `ollama.com/library/<model>/tags`) and write the exact pinned version and the
  lookup date. Add the licence of each model from its library page.
- [ ] **Step 7: Write the README stub.** Title, one-paragraph description, the
  "What this is and is not" block of design section 1, and a Status table with rows
  Design (done), M0 to M6 (planned). `docs/progress.md` starts with one line per
  finished task.
- [ ] **Step 8: Commit.** `git commit -m "chore: scaffold api package, settings and ADR 0000"`

---

### Task 2: Chat and embedding clients

**Files:**
- Create: `api/src/handbook_rag/llm/client.py`, `openai_compat.py`, `stub.py`, `factory.py`
- Test: `api/tests/unit/test_openai_compat.py`, `api/tests/unit/test_stub.py`, `api/tests/live/test_ollama_live.py`
- Create: `docs/adr/0003-openai-compatible-protocol.md`

**Interfaces:**
- Consumes: `Settings` from Task 1.
- Produces: `ChatResult`, `ChatClient`, `Embedder` exactly as in design section 9;
  exceptions `LlmUnavailable` and `LlmOutputError` in `client.py`;
  `OpenAICompatChat(base_url, api_key, model, timeout_s, http: httpx.AsyncClient | None = None)`;
  `OpenAICompatEmbedder(base_url, api_key, model, http=None)` with `slug` equal to the
  model name with every character outside `[a-z0-9]` replaced by `-`;
  `StubChat(script: Path | None)`; `StubEmbedder()` with `slug = "stub64"`;
  `make_clients(settings) -> tuple[ChatClient, Embedder]`.

- [ ] **Step 1: Write the failing tests for the HTTP client** (use `httpx.MockTransport`)

```python
async def test_chat_sends_json_schema_and_parses_content():
    seen = {}
    def handler(request):
        seen.update(json.loads(request.content))
        return httpx.Response(200, json={"model": "m", "choices": [{"message": {"content": '{"a": 1}'}}],
                                         "usage": {"prompt_tokens": 10, "completion_tokens": 3}})
    chat = OpenAICompatChat("http://x/v1", "k", "m", 60, http=client_with(handler))
    result = await chat.complete_json(system="s", user="u", schema={"title": "T", "type": "object"})
    assert result == ChatResult(data={"a": 1}, model="m", prompt_tokens=10, completion_tokens=3)
    assert seen["temperature"] == 0.0 and seen["seed"] == 7
    assert seen["response_format"] == {"type": "json_schema",
        "json_schema": {"name": "T", "schema": {"title": "T", "type": "object"}, "strict": True}}
    assert [m["role"] for m in seen["messages"]] == ["system", "user"]

async def test_chat_non_json_content_raises_output_error(): ...   # content "sorry" -> LlmOutputError
async def test_chat_timeout_and_connect_error_raise_unavailable(): ...  # httpx.ConnectError, ReadTimeout, HTTP 5xx
async def test_embed_keeps_input_order_and_probes_dimension_once(): ...
    # POST /embeddings {"model": "e", "input": ["a", "b"]}; response data sorted by "index";
    # dimension() == len(vector) and makes exactly one request across two calls
```

- [ ] **Step 2: Run.** `uv run pytest tests/unit/test_openai_compat.py -v`. Expected: FAIL on import.
- [ ] **Step 3: Implement `client.py` and `openai_compat.py`.** POST to
  `{base_url}/chat/completions` and `{base_url}/embeddings` with header
  `Authorization: Bearer <api_key>`. `dimension()` embeds the string `"probe"`.
- [ ] **Step 4: Run.** Expected: 4 passed.
- [ ] **Step 5: Write the failing stub tests**

```python
async def test_stub_embedder_is_deterministic_unit_length_and_lexical():
    e = StubEmbedder()
    a, b, c = await e.embed(["yıllık izin hakkı", "yıllık izin hakları", "banka promosyonu"])
    assert len(a) == 64 == await e.dimension()
    assert abs(sum(x * x for x in a) - 1.0) < 1e-6
    assert a == (await e.embed(["yıllık izin hakkı"]))[0]
    assert dot(a, b) > dot(a, c)

async def test_stub_chat_matches_script_by_schema_title_and_substring(tmp_path):
    script = tmp_path / "s.json"
    script.write_text(json.dumps([{"schema": "LlmAnswer", "match": "bordromu",
        "data": {"kind": "answer", "answer_text": "x", "citations": ["bordro/erisim"]}}]), encoding="utf-8")
    chat = StubChat(script)
    hit = await chat.complete_json(system="", user="Soru: Maaş bordromu nereden…", schema={"title": "LlmAnswer"})
    miss = await chat.complete_json(system="", user="Soru: başka", schema={"title": "LlmAnswer"})
    date = await chat.complete_json(system="", user="anything", schema={"title": "BasisDate"})
    assert hit.data["citations"] == ["bordro/erisim"] and hit.model == "stub"
    assert miss.data == {"kind": "no_basis", "answer_text": "", "citations": []}
    assert date.data == {"date": None}
```

- [ ] **Step 6: Run, implement `stub.py` and `factory.py`, run again.** The stub
  embedder hashes lower-cased character trigrams with `hashlib.blake2b` into 64
  buckets and L2-normalises. `make_clients` returns the stubs when
  `settings.llm_provider == "stub"`. Expected: 2 passed.
- [ ] **Step 7: Write the live probe** in `tests/live/test_ollama_live.py`, marked
  `live`: `gemma4:12b` returns an object valid against
  `{"title": "Probe", "type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}`
  for the user message "Türkiye'nin başkenti neresidir?"; `bge-m3:567m` returns a
  dimension greater than 0; the Turkish pair ("yıllık izin", "senelik tatil hakkı")
  has higher cosine similarity than ("yıllık izin", "banka promosyonu").
- [ ] **Step 8: Run the live probe on the owner's machine.**
  `ollama pull bge-m3:567m` first. Run `uv run pytest -m live tests/live -v`.
  Expected: 3 passed. Write the embedding dimension and the output of
  `ollama list` (tags and digests) into ADR 0000.
- [ ] **Step 9: Write ADR 0003** (context: a reader may want to run it against a hosted provider; decision:
  one OpenAI-compatible protocol over httpx, Ollama default, stubs for tests;
  consequence: provider features outside that protocol are not used). If Step 8
  showed that structured output over `/v1` is unreliable for the model, stop and
  report: the ADR must then choose Ollama's native `/api/chat` and Task 2 changes.
- [ ] **Step 10: Commit.** `git commit -m "feat: add OpenAI-compatible and stub model clients"`

---

### Task 3: Elasticsearch index and Turkish analyzer

**Files:**
- Create: `api/src/handbook_rag/index/mappings.py`, `api/src/handbook_rag/index/es.py`
- Test: `api/tests/integration/conftest.py`, `api/tests/integration/test_analyzer.py`, `api/tests/unit/test_mappings.py`

**Interfaces:**
- Produces: `index_name(lang: str, chunker: str, embedder_slug: str) -> str` returning
  `hb-{lang}-{chunker}-{embedder_slug}`; `build_mapping(lang: Literal["tr", "en"], dims: int) -> dict`
  (settings and mappings body); `make_es(settings) -> AsyncElasticsearch`;
  `async ensure_index(es, name: str, body: dict, recreate: bool = False) -> None`;
  pytest fixture `es` (session-scoped testcontainers Elasticsearch 9.5.7, security off).

- [ ] **Step 1: Write the failing analyzer tests** (helper `tokens(es, index, field, text) -> list[str]` calls `_analyze`)

```python
@pytest.mark.integration
async def test_tr_policy_analyzer(es, tr_index):
    t = lambda s: tokens(es, tr_index, "text", s)
    f = lambda s: tokens(es, tr_index, "text.folded", s)
    assert "2025" in await t("2025’te") and "2025" in await t("2025'te")
    assert await t("Şirket’in") == await t("şirket")
    assert await t("İzinler") == await t("izinler") and len(await t("İzinler")) == 1
    assert await t("6.000 TL") == await t("6000 TL")
    assert await t("ılık") != await t("ilik")            # dotless i stays distinct in `text`
    assert await f("maaş") == await f("maas")
    assert await f("İZİN") == await f("izin")

@pytest.mark.integration
async def test_stemmer_unifies_inflections(es, tr_index):
    t = lambda s: tokens(es, tr_index, "text", s)
    assert await t("bordromu") == await t("bordro")
    assert await t("izinlerim") == await t("izin")
```

- [ ] **Step 2: Run.** `uv run pytest -m integration tests/integration/test_analyzer.py -v`. Expected: FAIL on import.
- [ ] **Step 3: Implement `mappings.py` and `es.py`.** Turkish settings define char
  filter `thousands` (`pattern_replace`, pattern `(?<=\d)\.(?=\d{3}(\D|$))`, replacement
  empty), analyzer `tr_policy` (char filter `thousands`; standard tokenizer; filters
  `apostrophe`, Turkish `lowercase`, Turkish `stop`, Turkish `stemmer`) and analyzer
  `tr_folded` (the same chain with `asciifolding` appended after the stemmer, so
  accented text is stemmed with Turkish rules before it is folded). Mapping fields
  as listed in design section 7: `text` (`tr_policy`) with sub-field `folded`
  (`tr_folded`); `embedding` as `dense_vector` with `dims`, `index: true`,
  `similarity: "cosine"`; keyword fields for IDs; `date` for `valid_from` and
  `valid_to`; `integer` for offsets. English uses analyzer `english` for both.
- [ ] **Step 4: Run.** Expected: `test_tr_policy_analyzer` passes. If an assertion in
  `test_stemmer_unifies_inflections` fails because the built-in stemmer leaves a
  form apart, do not change the analyzer: mark that single assertion's test case
  `xfail(strict=True)` with the observed tokens in the reason, and note it in
  `docs/progress.md` for ADR 0002. Dense retrieval and `text.folded` are the
  safety net; M2 measures whether it matters.
- [ ] **Step 5: Write and pass the unit test** `test_mappings.py`:
  `index_name("tr", "clause", "bge-m3-567m") == "hb-tr-clause-bge-m3-567m"`;
  `build_mapping("tr", 64)["mappings"]["properties"]["embedding"]["dims"] == 64`;
  `build_mapping("en", 8)` uses the `english` analyzer for `text`.
- [ ] **Step 6: Commit.** `git commit -m "feat: add Elasticsearch mappings with a Turkish policy analyzer"`

---

### Task 4: Vertical slice from fixture corpus to `/api/ask`

**Files:**
- Create: `api/src/handbook_rag/corpus/model.py`, `corpus/loader.py`
- Create: `api/src/handbook_rag/index/indexer.py`
- Create: `api/src/handbook_rag/retrieval/service.py`
- Create: `api/src/handbook_rag/answer/schema.py`, `answer/prompts.py`, `answer/pipeline.py`
- Create: `api/src/handbook_rag/api/app.py`, `api/errors.py`, `api/src/handbook_rag/cli.py`
- Create: `api/tests/fixtures/mini/ornek-sirket/tr/bordro.md` (clauses `bordro/erisim`, `bordro/itiraz` with the rule texts of design section 5.2), `api/tests/fixtures/mini/ornek-sirket/tr/izin.md` (one clause `izin/bildirim`), `api/tests/fixtures/mini/stub_script.json`
- Test: `api/tests/unit/test_loader_min.py`, `api/tests/integration/test_slice.py`

**Interfaces:**
- Consumes: `Settings`, `make_clients`, `build_mapping`, `index_name`, `ensure_index`, `make_es`.
- Produces (all signatures as in design section 9): `Clause`, `Passage`,
  `load_collection`, `chunk` (in `loader.py` for now, only `"clause"`; `"fixed"` raises
  `NotImplementedError`; M1 moves it), `async build_index(es, embedder, passages: list[Passage], name: str) -> int`
  (returns the document count, recreates the index), `Hit`, `SearchService(es, embedder, settings)`
  with `search` (only `"bm25"` in M0), `LlmAnswer`, `AskRequest`, `AskResponse`,
  `Citation`, `AnswerPipeline(search, chat, settings)` (M3 adds the corpus store), `PROMPT_VERSION = "p0"`,
  `create_app(settings: Settings | None = None) -> FastAPI`, problem responses via
  `problem(status: int, code: str, detail: str, retry_after: int | None = None) -> JSONResponse`,
  `async ingest(settings, *, lang: str = "tr", chunker: str = "clause") -> int` in `cli.py`
  (loads every collection under `settings.data_dir`, builds one index named by
  `index_name(lang, chunker, embedder.slug)`, returns the passage count) and the CLI
  `handbook-rag ingest --lang tr --chunker clause [--data-dir <path>]`.
- One index holds all collections of a language, so the `collection_id` filter is
  what keeps them apart.
- Layout the loader reads: `<data_dir>/<collection_id>/<lang>/**/*.md`.

- [ ] **Step 1: Write the failing loader test**

```python
def test_loads_clauses_from_heading_ids():
    clauses = load_collection(FIXTURES / "mini", "ornek-sirket", "tr")
    by_id = {c.clause_id: c for c in clauses}
    assert set(by_id) == {"bordro/erisim", "bordro/itiraz", "izin/bildirim"}
    c = by_id["bordro/erisim"]
    assert c.doc_id == "bordro" and c.heading == "Bordroya erişim" and "Belgelerim" in c.text
    assert c.family == "bordro/erisim" and c.version is None and c.translation_status == "original"
    assert "{#" not in c.heading and "kurgusal politika" not in c.text
```

- [ ] **Step 2: Run, implement `model.py` and `loader.py`, run again.** Front matter
  is parsed with `yaml.safe_load`; a clause is an H2 line matching
  `^## (?P<heading>.+?) \{#(?P<id>[a-z0-9/_-]+)\}\s*$` and runs to the next H2 or the
  end of the file. Text before the first H2 belongs to no clause. Expected: 1 passed.
- [ ] **Step 3: Write the failing slice test**

```python
@pytest.fixture
async def client(es_url):                                 # app in stub mode over the fixture corpus
    settings = Settings(_env_file=None, es_url=es_url, llm_provider="stub",
                        data_dir=FIXTURES / "mini", stub_script=FIXTURES / "mini" / "stub_script.json")
    await ingest(settings, lang="tr", chunker="clause")
    async with AsyncClient(transport=ASGITransport(create_app(settings)), base_url="http://t") as c:
        yield c

@pytest.mark.integration
async def test_ask_returns_cited_answer(client):
    r = await client.post("/api/ask", json={"collection_id": "ornek-sirket",
                                            "question": "Maaş bordromu nereden indirebilirim?"})
    body = r.json()
    assert r.status_code == 200 and body["kind"] == "answer"
    assert [c["clause_id"] for c in body["citations"]] == ["bordro/erisim"]
    assert body["passages"][0]["clause_ids"] == ["bordro/erisim"]
    assert body["model"] == "stub" and body["prompt_version"] == "p0" and "retrieve" in body["timings_ms"]

@pytest.mark.integration
async def test_unknown_collection_is_404_problem(client):
    r = await client.post("/api/ask", json={"collection_id": "nope", "question": "x"})
    assert r.status_code == 404 and r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["code"] == "unknown_collection"

@pytest.mark.integration
async def test_health_ready(client):
    assert (await client.get("/api/health/live")).status_code == 200
    assert (await client.get("/api/health/ready")).status_code == 200
```

- [ ] **Step 4: Run.** `uv run pytest -m integration tests/integration/test_slice.py -v`. Expected: FAIL on import.
- [ ] **Step 5: Implement the slice.**
  - `indexer.build_index`: embed `indexed_text` in batches of 32, bulk-index with
    `passage_id` as document ID, refresh. Field `text` gets `indexed_text`; field
    `body` (stored, `index: false`) gets the clause text, and `Hit.text` is read
    from `body`.
  - `SearchService.search(method="bm25")`: `bool` query with `filter: term collection_id`
    and `must: multi_match` over `text` and `text.folded`.
  - `prompts.build_answer_prompt(question: str, hits: list[Hit]) -> tuple[str, str]`
    returns system and user messages. The user message starts with `Soru: <question>`
    and lists each passage as `[<clause_id>] <doc_title> — <heading>\n<text>`.
  - `AnswerPipeline.ask`: retrieve `k_context` hits, call `chat.complete_json` with
    `LlmAnswer.model_json_schema()`, drop citations that are not clause IDs of the
    hits, resolve the rest to `Citation`. Time the stages `retrieve` and `generate`.
    Set `attempts = 1` and `fallback = False`.
  - `create_app`: routes `/api/health/live`, `/api/health/ready`, `/api/ask`; a known
    collection is a directory under `settings.data_dir`.
  - `stub_script.json`: one entry, schema `LlmAnswer`, match `bordromu`, data
    `{"kind": "answer", "answer_text": "Çalışan Portalı → Belgelerim → Bordrolar.", "citations": ["bordro/erisim"]}`.
- [ ] **Step 6: Run.** Expected: 3 passed. `uv run ruff check . && uv run mypy src` clean.
- [ ] **Step 7: Commit.** `git commit -m "feat: walking skeleton from fixture corpus to /api/ask"`

---

### Task 5: Compose, smoke script, CI, M0 evidence

**Files:**
- Create: `api/Dockerfile`, `compose.yaml`, `compose.gpu.yaml`
- Create: `scripts/smoke.sh`, `scripts/smoke.ps1`
- Create: `.github/workflows/ci.yml`
- Create: `docs/results/M0-skeleton.md`; Modify: `README.md` (Status row M0, Quick start)

**Interfaces:**
- Consumes: `create_app`, the `handbook-rag ingest` CLI.
- Produces: Compose services `elasticsearch` (`docker.elastic.co/elasticsearch/elasticsearch:9.5.7`,
  `discovery.type=single-node`, `xpack.security.enabled=false`, heap 1 GB, healthcheck on
  `/_cluster/health`), `api` (port 8000, healthcheck `/api/health/ready`), both in
  profile `app`; `ollama` (`ollama/ollama` at the ADR 0000 version, volume
  `ollama-models`) and one-shot `ollama-init` that pulls `EMBED_MODEL` and `LLM_MODEL`,
  both in profile `ollama`. `compose.gpu.yaml` adds the NVIDIA device reservation to
  `ollama`. The `api` service reads `LLM_BASE_URL` with default `http://ollama:11434/v1`.
  Smoke scripts take the API base URL as an optional first argument
  (default `http://localhost:8000`).

- [ ] **Step 1: Write `api/Dockerfile`.** Multi-stage with uv, non-root user, command
  `uvicorn handbook_rag.api.app:create_app --factory --host 0.0.0.0 --port 8000`.
- [ ] **Step 2: Write `compose.yaml` and `compose.gpu.yaml`** as specified above.
  Mount `./data/collections` read-only at `/data`; set `DATA_DIR=/data`.
- [ ] **Step 3: Write the smoke scripts.** Each one: waits for `/api/health/ready`,
  runs `docker compose exec api handbook-rag ingest --lang tr --chunker clause`,
  posts the question "Maaş bordromu nereden indirebilirim?", fails unless
  `kind == "answer"` and the first citation is `bordro/erisim`, and prints
  `SMOKE OK: kind=answer cited=bordro/erisim model=<model>`.
  Until M1 delivers real documents, copy the two fixture files to
  `data/collections/ornek-sirket/tr/` so the smoke run has data.
- [ ] **Step 4: Run the stack in stub mode.** The `api` service mounts
  `${STUB_SCRIPT_FILE:-./api/tests/fixtures/mini/stub_script.json}` read-only at
  `/stub/script.json` and sets `STUB_SCRIPT=/stub/script.json`. Run
  `LLM_PROVIDER=stub docker compose --profile app up --build -d --wait`, then `./scripts/smoke.sh`.
  Expected: `SMOKE OK: kind=answer cited=bordro/erisim model=stub`.
- [ ] **Step 5: Run the stack live on the owner's machine** against the host Ollama:
  `LLM_BASE_URL=http://host.docker.internal:11434/v1 docker compose --profile app up -d --wait`,
  then `./scripts/smoke.ps1`. Expected: `SMOKE OK … model=gemma4:12b`.
- [ ] **Step 6: Write `.github/workflows/ci.yml`.** Triggers: push and pull request.
  Jobs: `lint` (`ruff check`, `ruff format --check`, `mypy src`), `test`
  (`uv run pytest -m "not live"`, which includes the testcontainers tests),
  `compose` (`docker compose --profile app build`, then the stub-mode smoke run of Step 4).
- [ ] **Step 7: Write `docs/results/M0-skeleton.md`.** Date, commit, hardware, the two
  smoke outputs, the three live-probe results of Task 2, the embedding dimension, and
  the model tags with digests. Update the README Status row for M0 to
  "Implemented and locally verified" with a link to this file, and add a Quick start
  section with the commands of Steps 4 and 5.
- [ ] **Step 8: Commit.** `git commit -m "build: add compose stack, smoke scripts and CI"`
