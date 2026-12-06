# M4 results: Angular demo

Date: 2026-12-06. Branch `m4-angular-demo`, commit `5068a63`. Angular 22.3, unit tests on
Vitest, browser tests on Playwright 1.65 (Chromium). The web container serves the build with
nginx on port 8080 and proxies `/api` to the API.

Live configuration: `gemma4:12b` (digest `4eb23ef187e2`) with thinking off, prompt p4,
`bge-m3:567m` (digest `790764642607`), hybrid retrieval on the `fixed` chunker, `K_CONTEXT` 5,
candidate depth 20, `VERSION_TRIGGER_RANK` 2: the published M3 configuration. Ollama ran on
the host and was warmed up before the run. Hardware as in [M3](M3-answers.md).

## Screenshots

Captured by `scripts/screenshots.ps1` against the live stack at 1280×800.

| File | What it shows |
|---|---|
| [`ask-answer.png`](../img/ask-answer.png) | A payroll question answered with one citation, and the run footer with timings, model, prompt and trace ID. |
| [`date-clarify.png`](../img/date-clarify.png) | A question about a versioned rule: the API asks for the date of the expense before answering. |
| [`source-drawer.png`](../img/source-drawer.png) | The cited clause highlighted in its document, with licence and source path. |
| [`compare.png`](../img/compare.png) | BM25, dense and hybrid top three side by side; the cited clause is marked in each column. |
| [`personal-record.png`](../img/personal-record.png) | A personal leave-balance question on the Clef archive: no day count, a pointer to the payroll system and its source. |
| `clarify.png` | Not captured. With the live model, "Promosyon ne zaman?" did not produce a clarification (see below). |

## Browser tests, stub mode

Stack: `LLM_PROVIDER=stub`, `RETRIEVAL_METHOD=hybrid`, `VERSION_TRIGGER_RANK=4`,
`K_CONTEXT=400`, `CANDIDATE_DEPTH=400`, `STUB_SCRIPT_FILE=./api/tests/fixtures/stub_script_samples.json`,
then `handbook-rag ingest --lang tr --chunker fixed`. CI runs the same stack in the `e2e` job.

```
Running 6 tests using 1 worker

  ok 1 [chromium] › e2e\flows.spec.ts:4:1 › ambiguous question, choose promotion review, source opens (389ms)
  ok 2 [chromium] › e2e\flows.spec.ts:16:1 › personal leave balance: no day count, payroll source, English original (599ms)
  ok 3 [chromium] › e2e\flows.spec.ts:27:1 › versioned question asks for a date and applies it (372ms)
  ok 4 [chromium] › e2e\flows.spec.ts:35:1 › compare shows three methods with three rows each (330ms)
  ok 5 [chromium] › e2e\flows.spec.ts:43:1 › a failed request keeps the question and retry succeeds (312ms)
  ok 6 [chromium] › e2e\flows.spec.ts:53:1 › no horizontal scroll at 375 px (219ms)

  6 passed (2.7s)
```

Unit tests: `npm test -- --watch=false`, 8 files, 76 tests passed. `ng build`: initial
bundle 244.65 kB, no budget warnings.

## Browser tests, live mode

Same live stack as the screenshots, `E2E_LIVE=1` (240 s per test), one run: 5 passed,
1 failed, 3.6 minutes.

| Flow | Live |
|---|---|
| Ambiguous question, choose promotion review, source opens | failed |
| Personal leave balance: no day count, payroll source, English original | passed |
| Versioned question asks for a date and applies it | passed |
| Compare shows three methods with three rows each, one cited | passed |
| A failed request keeps the question and retry succeeds | passed |
| No horizontal scroll at 375 px | passed |

```
Error: expect(locator).toHaveText(expected) failed
Expected: "Needs clarification"
Received: "Answer with source"
```

**Finding.** "Promosyon ne zaman?" can mean the bank promotion or a promotion review. The
stub is scripted to ask which one; `gemma4:12b` with prompt p4 never asked. Across four live
requests on 2026-12-06 it returned `no_basis` twice and `answer` twice, each time reading the
word as the bank promotion, whose clause ranks first in retrieval. The kind differed between
identical requests. This is an evaluation finding for the clarify behaviour of the prompt, not a UI defect, and
is the reason `clarify.png` is missing.

## Notes

- The 375 px test checks page width only; it would also pass if the page showed an error
  panel. The screenshots above and a manual check at 375 px in the browser showed the
  answer, the citation and the compare columns stacked without horizontal scroll.
- A failure in live mode is an evaluation finding about the model, not a defect in the UI
  test; the tests were not changed for it.
