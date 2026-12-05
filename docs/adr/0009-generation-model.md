# ADR 0009: Generation model

Status: accepted. Date: 2026-12-05.

## Question

Which local model generates the answers, and with which settings? The candidates fixed in
the M3 plan are `gemma4:12b` and `qwen3:14b`, both served by Ollama on the owner's machine
(RTX 4070 SUPER, 12 GB).

## Rule, fixed before the runs

Compare both models on the dev set with the final prompt. Take the one that is better by
kind accuracy, then the `must_not_match` pass rate, then the `must_include` pass rate. When
they differ by two questions or fewer, take the one with the lower p95 latency.

## Runs

Dev set, 32 questions, one repeat, prompt p4, hybrid retrieval with `bge-m3:567m`, fixed
chunker, `K_CONTEXT` 5, temperature 0, seed 7. Results files are in `docs/results/data/`.

| Model | Thinking | Kind accuracy | must_not_match | must_include | First-attempt valid | Fallback | Total p50 / p95 (ms) | File |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `gemma4:12b` | off | **27/32** | 29/29 | 23/29 | 30/31 | 1/32 | 2674 / 3693 | `m3-dev-p4-k5.json` |
| `qwen3:14b` | off | 21/32 | 28/29 | 22/29 | 19/30 | 8/32 | 3584 / 7145 | `m3-dev-p4-k5-qwen3.json` |
| `gemma4:12b` | on (provider default) | 17/32 | 30/30 | 17/30 | 12/31 | 19/32 | 67771 / 111621 | `m3-dev-p4-k5-think.json` |

The thinking run used `LLM_TIMEOUT_S=240`; with the 60-second default the first baseline
run aborted on a timeout.

## Decision

1. **`gemma4:12b`.** It answers six more dev questions with the right kind than
   `qwen3:14b`, more than the two-question margin, and is also faster. `qwen3:14b` failed
   validation on the first attempt eleven times, mostly on citations and numbers, and fell
   back eight times.
2. **Thinking off** (`LLM_REASONING_EFFORT=none`, the new default). Ollama makes
   `gemma4:12b` reason before answering unless the OpenAI-compatible request carries
   `reasoning_effort: "none"`; `think: false` is ignored on that endpoint. With thinking on,
   kind accuracy fell to 17/32, 19 answers fell back, and p95 latency rose above 110
   seconds. Set the variable to an empty value for a provider that rejects `"none"`.

## Context length

Ollama served both models with its default context of 4096 tokens. The longest prompt in
the dev runs was 2789 tokens (server log), so no prompt was truncated at `K_CONTEXT` 5. The
thinking run hit the limit 30 times because generation ran until the context was full.

## Hosted reference

No hosted-model row was run (owner task O5 is optional and was not requested).

## Consequences

The serving default stays the model the project started with. The comparison covers one
repeat on 32 questions. The Wilson intervals of the two kind accuracies overlap
([68.2%, 93.1%] against [48.3%, 79.6%]), so the gap is reported as measured, not as a
general ranking of the two models.
