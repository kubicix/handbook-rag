# ADR 0000: Verified versions

Status: accepted. Lookup date: 2026-12-04.

## Context

Design section 4 lists the versions the project targets. This record looks each one up
again at its registry on the lookup date and states what is pinned. A version changes
here first, then in the code.

Python packages are pinned in `api/pyproject.toml` to a minor range (`>=X.Y,<X.(Y+1)`)
and `api/uv.lock` holds the exact resolved release. The "Pinned" column below is the
resolved release from `api/uv.lock`.

## Versions

| Component | Design section 4 | Pinned | Source |
|---|---|---|---|
| Python | 3.13 | 3.13.7 (`requires-python = ">=3.13,<3.14"`) | `python --version` |
| FastAPI | 0.165.x | 0.165.1 | pypi.org/pypi/fastapi |
| uvicorn | not listed | 0.55.0 | pypi.org/pypi/uvicorn |
| pydantic | 2.14.x | 2.14.4 | pypi.org/pypi/pydantic |
| pydantic-settings | not listed | 2.16.4 | pypi.org/pypi/pydantic-settings |
| httpx | 0.29.x | 0.29.0 | pypi.org/pypi/httpx |
| elasticsearch (Python client, `[async]` extra) | 9.5.x | 9.5.1 | pypi.org/pypi/elasticsearch |
| aiohttp (pulled in by the `[async]` extra) | not listed | 3.14.5 | `api/uv.lock` |
| PyYAML | not listed | 6.0.4 | pypi.org/pypi/pyyaml |
| Elasticsearch server | 9.5.7 | 9.5.7 (released 2026-11-23) | github.com/elastic/elasticsearch releases, tag v9.5.7; the 9.5.7 tag also exists on Docker Hub |
| pytest | 9.2 | 9.2.0 | pypi.org/pypi/pytest |
| pytest-asyncio | not listed | 1.5.0 | pypi.org/pypi/pytest-asyncio |
| testcontainers | 4.15.x | 4.15.0 | pypi.org/pypi/testcontainers |
| ruff | 0.17 | 0.17.6 | pypi.org/pypi/ruff |
| mypy | 2.4 | 2.4.1 | pypi.org/pypi/mypy |
| types-pyyaml | not listed | 6.0.12.20261122 | pypi.org/pypi/types-pyyaml |
| opentelemetry-sdk | 1.45.x | 1.45.3 | pypi.org/pypi/opentelemetry-sdk |
| opentelemetry-exporter-otlp-proto-http | not listed | 1.45.3 | pypi.org/pypi/opentelemetry-exporter-otlp-proto-http |
| mcp (MCP Python SDK; dependency group `mcp` only, not in the API image) | not listed | 2.3.0 (MIT, released 2026-10-02; looked up 2026-12-09) | pypi.org/pypi/mcp |
| grafana/otel-lgtm (Compose profile `obs`) | not listed | 0.42.0 (pushed 2026-12-04) | hub.docker.com/v2/repositories/grafana/otel-lgtm/tags; image not pulled yet |
| uv | 0.13.x | 0.11.7 installed (see deviations) | `uv --version` |
| Node | `^24.15` | 24.22.1 | `node --version` |
| Angular | 22.3 | 22.3.2 (`@angular/core`) | registry.npmjs.org/@angular/core/latest |
| Playwright | 1.65.x | 1.65.2 (`@playwright/test`) | registry.npmjs.org/@playwright/test/latest |
| Ollama server | 0.40.x | 0.40.19 | `ollama --version` |

## Models

| Role | Tag | Size | Licence | Source |
|---|---|---|---|---|
| Embeddings (default, ADR 0005) | `bge-m3:567m` (same image as `bge-m3:latest`, digest prefix 790764642607) | 1.2 GB, 8K context | MIT | ollama.com/library/bge-m3/tags and the licence blob of the model |
| Embeddings (M2 ablation, ADR 0005) | `embeddinggemma:300m` (digest prefix 85462619ee72) | 621 MB, BF16, 307.58M parameters, 2048-token context, dimension 768 | Gemma Terms of Use (last modified 2025-03-24) | `ollama show embeddinggemma:300m` (licence and template) after `ollama pull` on 2026-12-04 |
| Generation | `gemma4:12b` (registry digest prefix 312246b09fab) | 7.7 GB to 8.0 GB, 256K context | Apache 2.0 | ollama.com/library/gemma4/tags and the licence blob of the model |
| Generation (M3 comparison, ADR 0009) | `qwen3:14b` (digest prefix bdbd181c33f2) | 9.3 GB | Apache 2.0 | `ollama show qwen3:14b` (licence) after `ollama pull` on 2026-12-05 |

The `gemma4:12b` image on the owner's disk has digest prefix 4eb23ef187e2 and is older
than the current registry image (prefix 312246b09fab). Published results record the
digest that was actually used.

## Deviations from design section 4

- uv: design section 4 says 0.13.x. The installed version is 0.11.7 and it is not
  upgraded. The lock file format and the commands this project uses work with 0.11.7.
- Elasticsearch Python client: the registry has 9.5.1 as the newest 9.5.x release. That
  matches the 9.5.x range; the server is 9.5.7, so client and server share the minor.
- Ollama: design section 4 notes the client 0.31.1 must be updated. The installed
  version is now 0.40.19, which satisfies 0.40.x.
- The runtime dependency is `elasticsearch[async]` because the async client needs
  aiohttp.

## Live probe results

Recorded on 2026-12-04 against Ollama 0.40.19 on the owner's machine (RTX 4070 SUPER
12 GB), with `uv run pytest -m live tests/live -v` in `api/`: 3 passed.

- `bge-m3:567m` returns vectors of dimension **1024** through `POST /v1/embeddings`.
  The Turkish pair ("yıllık izin", "senelik tatil hakkı") scored cosine 0.709, the
  unrelated pair ("yıllık izin", "banka promosyonu") 0.407.
- `gemma4:12b` returned `{"city": "Ankara"}` for the probe schema through
  `POST /v1/chat/completions` with `response_format: json_schema`, `strict: true`.
- The first chat request after a cold start can exceed the 60-second timeout while
  the generation model loads next to the embedding model; warm requests took about
  five seconds. Live runs therefore send one warm-up request first.

Models used, from `GET /api/tags` (the data behind `ollama list`):

| Tag | Digest | Parameters | Quantisation |
|---|---|---|---|
| `bge-m3:567m` | `7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab` | 566.70M | F16 |
| `embeddinggemma:300m` | `85462619ee721b466c5927d109d4cb765861907d5417b9109caebc4e614679f1` | 307.58M | BF16 |
| `gemma4:12b` | `4eb23ef187e2c5462566d6a1d3bbbc2f1346d0b4327cbb66d58fffbcc9b2b05c` | 11.9B | Q4_K_M |
| `qwen3:14b` | `bdbd181c33f2ed1b31c972991882db3cf4d192569092138a7d29e973cd9debe8` | 14.8B | Q4_K_M |

The generation model used is the local image above, not the newer registry image; a
later pull changes this digest and must be recorded here.

## Consequences

Every later milestone assumes these versions. A change needs a new lookup, an edit of
this record and a refreshed `api/uv.lock`.
