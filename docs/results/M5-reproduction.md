# M5 results: clean-clone reproduction

- date: 2026-12-09
- commit of the scripts and the run: `49f0ab5777f26dd048e9b3e2da416adadef93aba` (branch `m5-showcase`)
- clone: `git clone` of the local repository into `../handbook-rag-clean`, branch `m5-showcase`,
  no `.env` file, a new Compose project (`handbook-rag-clean`) with its own Elasticsearch volume
- corpus sha256: `a315c6efff57a5a6cb52cd43fe5ea1ca8e5505d8cd2217b09587ad4599e2eb80`
- questions sha256 (dev): `837a51642a92ed650f4fc02d61b0ad60735b7a6ce871e023237e17f4ca4fb1fe`
- embedding model: `bge-m3:567m` (`7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab`)
- generation model: `gemma4:12b` (`4eb23ef187e2c5462566d6a1d3bbbc2f1346d0b4327cbb66d58fffbcc9b2b05c`)
- prompt version: p4; chunker `fixed`; retrieval depth 10; candidate depth 20; `K_CONTEXT` 5
- hardware: Ryzen 5 7500F, 32 GB, RTX 4070 SUPER 12 GB, Windows 11, Docker Desktop WSL2
  (Docker 29.9.2), Ollama 0.40.19 on the host
- repeats: 1; split: dev only (the scripts never pass `--final`)

The run was started with `./scripts/reproduce.ps1 stub`, then `./scripts/reproduce.ps1 live`.
`HANDBOOK_HARDWARE` was not set, so the two run files under `eval/runs/` say
`hardware: unknown`; the hardware above is the machine they ran on.

## Outcome

| Run | Commit | Result | Wall clock |
|---|---|---|---|
| stub, first clone | `3ad02c1` | `REPRODUCE OK` | 104 s (images built) |
| stub, second clone | `49f0ab5` | `REPRODUCE OK` | 50 s |
| live, second clone | `49f0ab5` | `REPRODUCE OK` | 188 s |

The second clone was made after a review fix to the scripts (the model warm-ups moved to just
before their first use, and `EMBED_BASE_URL` is now set explicitly for the host-side
evaluation). Its Elasticsearch volume was removed first, so the index was built from scratch.

After the final review, commit `5f0845d` changed the stub path of both scripts, their header
comments, and the Git file mode of `reproduce.sh` (now executable): the evaluation refusal
check now runs only when `uv` is present and requires both exit code 2 and the text "stub mode
cannot measure". No line of the live path changed. A third clone at `5f0845d` (new Elasticsearch volume, no
`.env`) gave `REPRODUCE OK` in stub mode with both twins: `reproduce.ps1 stub` in 35 s and
`reproduce.sh stub` in 31 s. In the same clone, `reproduce.sh stub` with `uv` removed from
`PATH` printed "skipped: uv not found" and `REPRODUCE OK` in 27 s, and `reproduce.sh live`
gave `REPRODUCE OK` in 154 s with the same counts as the PowerShell live run above
(retrieval identical to M2 dev; kind accuracy 27/32, citation hit 19/25, fallback 1/32).

Stub mode proves the wiring only: the stack starts, `ingest` indexes 346 passages, the ready
check passes, and the smoke question gets a scripted `answer` citing `bordro/erisim`. The
evaluation commands refuse to run in stub mode (exit code 2, "stub mode cannot measure
retrieval"), so stub mode prints no evaluation tables. Stub embeddings are trigram hashes,
not meaning, and stub mode never stands in for a measurement.

Steps of the live run, with durations read from container start times and the modification
times of the run files (approximate, to a few seconds):

| Step | Duration |
|---|---|
| Model check, `docker compose --profile app up -d --build --force-recreate`, wait for `/api/health/live` | about 38 s |
| Embedding warm-up, ingest (346 passages), ready check, retrieval evaluation on dev | about 19 s |
| Generation warm-up, answer evaluation on dev (32 questions, one repeat) | about 122 s |
| Rendering both reports | about 8 s |

## Comparison with the recorded dev results

Retrieval, dev, `bge-m3:567m`, `fixed`, compared with the M2 run
[`m2-dev-bge-fixed.md`](data/m2-dev-bge-fixed.md) (commit `d1056d9`, same corpus and
question hashes). Every count is identical.

| method | Hit@1 M2 / M5 | Hit@3 M2 / M5 | MRR@10 M2 / M5 | Hit@10 M2 / M5 |
|---|---|---|---|---|
| bm25 | 12/28 / 12/28 | 17/28 / 17/28 | 0.535 / 0.535 | 21/28 / 21/28 |
| dense | 21/28 / 21/28 | 23/28 / 23/28 | 0.804 / 0.804 | 27/28 / 27/28 |
| hybrid | 15/28 / 15/28 | 23/28 / 23/28 | 0.669 / 0.669 | 27/28 / 27/28 |

Answers, dev, compared with the M3 rehearsal of the final configuration
[`m3-dev-final.md`](data/m3-dev-final.md) (commit `e44a959`, three repeats). Run-to-run
variation was allowed here; none showed.

| Metric | M3 dev final | M5 reproduction |
|---|---|---|
| Kind accuracy | 27/32 in each of three repeats | 27/32 |
| Citation hit | 19/25 | 19/25 |
| Citation precision (mean) | 0.794 | 0.794 |
| `must_include` pass | 23/29 | 23/29 |
| `must_not_match` pass | 29/29 | 29/29 |
| Clarify options pass | 2/3 | 2/3 |
| Follow-up pass | 3/3 | 3/3 |
| First-attempt validation pass | 30/31 | 30/31 |
| Fallback rate | 1/32 | 1/32 |

## First-run downloads

The owner's machine already held the images and models from earlier milestones, so this run
downloaded nothing, and the durations above are for a warm machine. A first run on a new
machine downloads the following (local sizes, uncompressed, as `docker image ls` and
`ollama list` report them; the transfer is smaller):

| Item | Size |
|---|---|
| `docker.elastic.co/elasticsearch/elasticsearch:9.5.7` | 2.26 GB |
| `node:24` (build stage of the web image) | 1.65 GB |
| `python:3.13-slim`, `ghcr.io/astral-sh/uv:0.11.7`, `nginx:alpine` (base images) | not measured: not present by tag on this machine |
| Built images `api` and `web` | 290 MB and 103 MB |
| `gemma4:12b` | 7.6 GB |
| `bge-m3:567m` | 1.2 GB |
| `grafana/otel-lgtm:0.42.0` (only with profile `obs`) | 3.84 GB |

The host-side evaluation also creates `api/.venv` in the clone with `uv` (67 packages, taken
from the local uv cache on this run).

## Manual fixes needed

None. The run went through from a fresh clone without a `.env` file and without editing any
file. `.env.example` was checked for `VERSION_TRIGGER_RANK`, which it documents (commented
default 2). `HANDBOOK_HARDWARE`, which only stamps results files, is documented in the
headers of the reproduction scripts and not in `.env.example`.
