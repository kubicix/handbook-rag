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
| opentelemetry-sdk | 1.45.x | 1.45.3 available; not installed yet (added with the tracing task) | pypi.org/pypi/opentelemetry-sdk |
| uv | 0.13.x | 0.11.7 installed (see deviations) | `uv --version` |
| Node | `^24.15` | 24.22.1 | `node --version` |
| Angular | 22.3 | 22.3.2 (`@angular/core`) | registry.npmjs.org/@angular/core/latest |
| Playwright | 1.65.x | 1.65.2 (`@playwright/test`) | registry.npmjs.org/@playwright/test/latest |
| Ollama server | 0.40.x | 0.40.19 | `ollama --version` |

## Models

| Role | Tag | Size | Licence | Source |
|---|---|---|---|---|
| Embeddings | `bge-m3:567m` (same image as `bge-m3:latest`, digest prefix 790764642607) | 1.2 GB, 8K context | MIT | ollama.com/library/bge-m3/tags and the licence blob of the model |
| Generation | `gemma4:12b` (registry digest prefix 312246b09fab) | 7.7 GB to 8.0 GB, 256K context | Apache 2.0 | ollama.com/library/gemma4/tags and the licence blob of the model |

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

Task 2 fills this section with the embedding dimension read from a probe call and the
`ollama list` digests of the models actually used.

## Consequences

Every later milestone assumes these versions. A change needs a new lookup, an edit of
this record and a refreshed `api/uv.lock`.
