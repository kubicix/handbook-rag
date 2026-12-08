# Handbook RAG

Handbook RAG answers Turkish questions about employee-handbook policies with a short
answer and the clause it rests on. It is a retrieval-augmented generation demo built
on FastAPI, Elasticsearch and a local Ollama model, with an evaluation harness whose
numbers can be reproduced from the repository.

## What this is and is not

It is a local demo over two small collections, one of them fictional. It is not a
production system, has no real users, holds no personal data, and is not legal or HR
advice. It has no authentication. The measurements come from one desktop PC and a
corpus of a few hundred passages; they say how the methods compare on this data, not
how they scale.

## Status

| Milestone | Status |
|---|---|
| Design | done |
| M0 Walking skeleton | Implemented and locally verified ([results](docs/results/M0-skeleton.md)) |
| M1 Corpus and questions | Implemented and locally verified ([results](docs/results/M1-corpus.md)) |
| M2 Retrieval | Implemented and measured on dev and test ([results](docs/results/M2-retrieval.md)) |
| M3 Grounded answers | Implemented and measured on dev and test; faithfulness 84/96 supported, labelled by Claude on the owner's delegation ([results](docs/results/M3-answers.md)) |
| M4 Angular demo | Implemented and locally verified; 5 of 6 browser flows pass with the live model ([results](docs/results/M4-ui.md)) |
| M5 Showcase | planned |
| M6 MCP server | planned |

## Quick start

The stack needs Docker. Stub mode needs no model and no GPU:

```bash
LLM_PROVIDER=stub K_CONTEXT=400 docker compose --profile app up --build -d --wait
./scripts/smoke.sh
```

With a local Ollama on the host that has `gemma4:12b` and `bge-m3:567m` pulled:

```bash
LLM_BASE_URL=http://host.docker.internal:11434/v1 docker compose --profile app up -d --wait
./scripts/smoke.sh
```

On Windows PowerShell, set the variable with `$env:LLM_BASE_URL = "..."` and run
`./scripts/smoke.ps1`. To run Ollama in Compose instead, add `--profile ollama` (and
`-f compose.yaml -f compose.gpu.yaml` for an NVIDIA GPU) and leave `LLM_BASE_URL` unset.
The first answer after the model loads can take longer than a minute.
