# M0 results: walking skeleton

Date: 2026-12-04. Code commit: `9d68611` on branch `m0-walking-skeleton` (the
commit that holds this file follows it and changes documentation only).

M0 is done when one fixture question returns a cited answer through the API,
Elasticsearch and the model, in stub mode and live on the owner's machine. Both runs
below show that. Stub mode tests the wiring only; it is not a retrieval or answer
quality measurement.

## Hardware and software

| Item | Value |
|---|---|
| CPU, RAM | AMD Ryzen 5 7500F, 32 GB |
| GPU | NVIDIA GeForce RTX 4070 SUPER 12 GB, driver 621.01 |
| OS | Windows 11, Docker Desktop on WSL2 (Docker 29.9.2) |
| Elasticsearch | 9.5.7, image digest `sha256:8aa3b18f6a26880f4c2fa1ffb37a48213e201b0b6a1a47412c66b1f5d533de91` |
| Ollama | 0.40.19 on the host, reached from the `api` container at `host.docker.internal:11434` |
| Prompt version | `p0` |

Models, from `GET /api/tags` (see ADR 0000):

| Tag | Digest |
|---|---|
| `bge-m3:567m` | `7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab` |
| `gemma4:12b` | `4eb23ef187e2c5462566d6a1d3bbbc2f1346d0b4327cbb66d58fffbcc9b2b05c` |

## Live model probe (M0 Task 2)

`uv run pytest -m live tests/live -v` in `api/`: 3 passed.

| Probe | Result |
|---|---|
| `gemma4:12b` structured output over `/v1/chat/completions` | `{"city": "Ankara"}`, valid against the probe schema |
| `bge-m3:567m` embedding dimension | 1024 |
| Cosine ("yıllık izin", "senelik tatil hakkı") vs ("yıllık izin", "banka promosyonu") | 0.709 vs 0.407 |

The first chat request after a cold start can exceed the 60-second timeout while the
model loads; the live smoke run below was preceded by one warm-up request to each
model.

## Smoke runs (M0 Task 5)

Corpus: the two fixture documents copied to `data/collections/ornek-sirket/tr/`
(three clauses).

Stub mode, Git Bash:

```
LLM_PROVIDER=stub K_CONTEXT=400 docker compose --profile app up --build -d --wait
./scripts/smoke.sh
SMOKE OK: kind=answer cited=bordro/erisim model=stub
```

Live, Windows PowerShell 5.1, against the host Ollama:

```
LLM_BASE_URL=http://host.docker.internal:11434/v1 docker compose --profile app up -d --wait
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/smoke.ps1
SMOKE OK: kind=answer cited=bordro/erisim model=gemma4:12b
```

One more live request with the same question returned:

| Field | Value |
|---|---|
| `kind` | `answer` |
| `answer_text` | Çalışan bordrosunu Çalışan Portalı → Belgelerim → Bordrolar yolunu izleyerek açabilirsiniz. |
| `citations` | `bordro/erisim` (Bordro, "Bordroya erişim") |
| BM25 passages | 1. `bordro/erisim`, 2. `bordro/itiraz` |
| `fallback`, `attempts` | false, 1 |
| `timings_ms` | retrieve 11, generate 9924 |

## Re-run after the configuration fix

Commit `3e49acb` changed the `api` environment in `compose.yaml` and the ingest
command's error handling, so both smoke runs were repeated at that commit with a
rebuilt image, the live one after one warm-up request:

```
SMOKE OK: kind=answer cited=bordro/erisim model=stub
SMOKE OK: kind=answer cited=bordro/erisim model=gemma4:12b
```

## Tests

`uv run pytest` in `api/` (default markers, so live tests are excluded and the
Elasticsearch integration tests run in testcontainers): 40 passed, 1 expected failure
(at `3e49acb`).
The expected failure is the strict `xfail` for the Turkish stemmer (`izin` becomes
`iz`, while `izinlerim` becomes `izin`), recorded in `docs/progress.md` for ADR 0002.
`ruff check`, `ruff format --check` and `mypy src` are clean.

## Known limits of M0

- The readiness check requires Elasticsearch, and the model endpoint in
  `openai_compat` mode, but not the index. Design section 9 also names the index; that
  check is deferred to M3 because the smoke script waits for readiness before it
  ingests.
- The answer pipeline drops citations that are not clause IDs of the retrieved
  passages and does nothing else. The answer-kind rules, numeric grounding and the
  retry arrive in M3.
- The CI workflow has not run yet, because the repository has no remote. Its compose
  job runs the stub-mode smoke run shown above.
