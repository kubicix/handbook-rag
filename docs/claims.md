# Claims

This page lists the statements this personal project can support, each with the value that
backs it and the dated results file that holds that value. `Source` is a path relative to
`docs/`, and `Value` is a string copied from that file, so the README quotes only numbers
that are recorded there. A `|` inside a Value is written `\|`. A guard test,
[api/tests/unit/test_docs_claims.py](../api/tests/unit/test_docs_claims.py), fails when a
value does not occur in its source file or when a source file does not exist.

Test-set numbers come from the final test runs logged in `eval/TEST_RUNS.md`; every other
number is labelled dev. Answer metrics use repeat 1 of three (n = 96). Weak numbers are kept
here; the README lists them under "What missed".

| Claim | Value | Source |
|---|---|---|
| The Turkish corpus has 199 clauses: 38 in the fictional Örnek Şirket handbook and 161 in the Clef handbook. | 199 Turkish clauses (Örnek Şirket 38, Clef 161 | results/M2-retrieval.md |
| Of the 161 Turkish Clef clauses, 123 come from machine translations. | 123 machine translations | results/M2-retrieval.md |
| The English Clef originals have 150 clauses, used for the cross-lingual run. | 150 English Clef clauses | results/M2-retrieval.md |
| The `fixed` chunker indexes the Turkish corpus as 346 passages. | `ingest` indexes 346 passages | results/M5-reproduction.md |
| Six Clef translations form the reviewed set; Claude drafted and reviewed them, with the final fidelity review on the owner's delegation. | 6 reviewed-set translations were drafted by Claude | results/M1-corpus.md |
| The owner did not read the six reviewed Clef translations himself. | The owner did not read these translations himself | results/M1-corpus.md |
| Thirty Clef documents are machine translations and are labelled as machine translations, never as reviewed. | 30 Clef documents are machine translations and are labelled as such. | results/M1-corpus.md |
| The dev question set has 32 questions. | `eval/questions/dev.jsonl` (32 questions) | results/M1-corpus.md |
| The test question set has 96 questions. | `eval/questions/test.jsonl` (96 questions) | results/M1-corpus.md |
| The question sets were written by Claude with Claude reviewers, then read and approved by the owner (O3). | The owner read them (O3). | results/M1-corpus.md |
| The test set is frozen by its SHA-256 hash in `eval/MANIFEST.json` (version 2); it was frozen in M1, before any retrieval results existed. | db34f5afae0e95e9b9db9bbd024d0de8d42ab1d9d28a82aa5203f33cc54615d6 | results/M1-corpus.md |
| Retrieval on test, BM25, Hit@3 over 84 scored questions (published configuration: `bge-m3:567m`, `fixed` chunker). | 63/84 (75.0%) [64.8%, 83.0%] | results/data/m2-test-bge-fixed.md |
| Retrieval on test, dense, Hit@3 over 84 scored questions (published configuration). | 77/84 (91.7%) [83.8%, 95.9%] | results/data/m2-test-bge-fixed.md |
| Retrieval on test, hybrid (RRF), Hit@3 over 84 scored questions (published configuration). | 70/84 (83.3%) [73.9%, 89.8%] | results/data/m2-test-bge-fixed.md |
| Retrieval on test, BM25, MRR@10 (published configuration). | 0.649 | results/data/m2-test-bge-fixed.md |
| Retrieval on test, dense, MRR@10 (published configuration). | 0.853 | results/data/m2-test-bge-fixed.md |
| Retrieval on test, hybrid, MRR@10 (published configuration). | 0.796 | results/data/m2-test-bge-fixed.md |
| Hybrid did not beat dense on test: paired at Hit@3, dense alone found 10 questions, hybrid alone 3, and 71 were the same. | dense vs hybrid: 10 / 3 / 71 | results/M2-retrieval.md |
| Chunker choice on dev (`bge-m3:567m`, hybrid Hit@3, paired): `clause` only 0, `fixed` only 3, same 25, so `fixed` was chosen. | 0 / 3 / 25 | results/M2-retrieval.md |
| Embedder choice on dev (`fixed`, hybrid Hit@3, paired): `bge-m3:567m` only 5, `embeddinggemma:300m` only 0, same 23, so `bge-m3:567m` was chosen. | 5 / 0 / 23 | results/M2-retrieval.md |
| Candidate depth 20 against 10 on dev was not separated (paired hybrid Hit@3: 0 / 0 / 28). | 0 / 0 / 28 | results/M2-retrieval.md |
| Candidate depth 20 against 50 on dev was not separated (paired hybrid Hit@3: 2 / 0 / 26). | 2 / 0 / 26 | results/M2-retrieval.md |
| Chunker ablation on test (`clause` instead of `fixed`, `bge-m3:567m`, hybrid Hit@3 paired against the published configuration), run at commit `e96695e`, not at the published-configuration commit. | fixed only 3, clause only 0, same 81; net wins fixed +3. | results/M2-retrieval.md |
| Embedder ablation on test (`embeddinggemma:300m` instead of `bge-m3:567m`, `fixed`, hybrid Hit@3 paired): not separated. | bge only 2, gemma only 2 | results/M2-retrieval.md |
| On test, dense retrieval alone favours `bge-m3:567m` over `embeddinggemma:300m` at Hit@3. | Dense alone favours `bge-m3:567m` (Hit@3 77/84 against 70/84) | results/M2-retrieval.md |
| Cross-lingual retrieval on test (40 Clef questions in Turkish against the English Clef index, `clause` chunker, so not like-for-like with the published configuration): dense Hit@3. | 33/40 (82.5%) [68.0%, 91.3%] | results/data/m2-test-xling.md |
| Cross-lingual retrieval on test: BM25 finds almost nothing across languages (Hit@3). | 0/40 (0.0%) [0.0%, 8.8%] | results/M2-retrieval.md |
| Cross-lingual retrieval on test: fusing dense with BM25 costs little at Hit@3. | hybrid Hit@3 32/40 against dense 33/40 | results/M2-retrieval.md |
| Cross-lingual retrieval on test (same run as the dense row above): hybrid Hit@3. | 32/40 (80.0%) [65.2%, 89.5%] | results/data/m2-test-xling.md |
| Answers on test (repeat 1, prompt p4, `gemma4:12b`): kind accuracy. | Kind accuracy: 66/96 (68.8%) [58.9%, 77.1%] | results/data/m3-test-final.md |
| Answers on test: kind accuracy in each of the three repeats at temperature 0. | Kind accuracy per repeat: r1 66/96, r2 68/96, r3 67/96 | results/data/m3-test-final.md |
| Answers on test (repeat 1): citation hit, at least one gold clause cited. | Citation hit: 55/75 (73.3%) [62.4%, 82.0%] | results/data/m3-test-final.md |
| Answers on test (repeat 1): mean citation precision. | Citation precision (mean): 0.879 | results/data/m3-test-final.md |
| Answers on test (repeat 1): `must_include` pass rate. | must_include pass: 76/87 (87.4%) [78.8%, 92.8%] | results/data/m3-test-final.md |
| Answers on test (repeat 1): `must_not_match` pass rate. | must_not_match pass: 86/87 (98.9%) [93.8%, 99.8%] | results/data/m3-test-final.md |
| Answers on test (repeat 1): clarify options cover the gold readings. | Clarify options pass: 5/8 (62.5%) [30.6%, 86.3%] | results/data/m3-test-final.md |
| Answers on test (repeat 1): the follow-up after a clarification is answered correctly. | Follow-up pass: 3/4 (75.0%) [30.1%, 95.4%] | results/data/m3-test-final.md |
| Answers on test (repeat 1): first-attempt validation pass rate. | First-attempt validation pass: 77/90 (85.6%) [76.8%, 91.4%] | results/data/m3-test-final.md |
| Answers on test (repeat 1): fixed extractive fallback after two failed validations. | Fallback rate: 13/96 (13.5%) [8.1%, 21.8%] | results/data/m3-test-final.md |
| Answers on test (repeat 1): 30 questions got a kind outside their expected kinds. | 30 of 96 questions got a kind outside their expected kinds | results/M3-answers.md |
| Answers on test (repeat 1): kind accuracy for the ambiguous family, the weakest family. | is the weakest family (12/24) | results/M3-answers.md |
| Answers on test (repeat 1): kind accuracy on questions tagged versioned, with 4 of 4 on dev. | questions are 6/12 (4/4 on dev) | results/M3-answers.md |
| Faithfulness on test (repeat 1): supported, partly supported and unsupported counts. The labels were set by Claude on the owner's delegation, with one labeller and no agreement figure. | 84 of 96 supported (87.5%, 79.4% to 92.7%), 9 partly, 3 unsupported | results/M3-answers.md |
| The faithfulness labels were set by Claude on the owner's delegation, not by the owner. | The labels were set by Claude (Opus 5.5) on the owner's delegation on 2026-12-09 | results/M3-answers.md |
| The faithfulness labels have one labeller and therefore no agreement figure. | One labeller, no second rater | results/M3-answers.md |
| Latency on test, total per request, p50 in milliseconds, pooled over all 288 rows of the three repeats. | 2130 | results/M3-answers.md |
| Latency on test, total per request, p95 in milliseconds, pooled over all 288 rows of the three repeats. | 5411 | results/M3-answers.md |
| Latency on test, retrieve stage, p50 and p95 in milliseconds (18 and 279), pooled over all 288 rows of the three repeats. | \| retrieve \| 18 \| 279 \| | results/M3-answers.md |
| Latency on test, version stage (date extraction), p50 and p95 in milliseconds (0 and 428), pooled over all 288 rows; the p50 is 0 because most rows run no date extraction. | \| version (date extraction; pooled over all 288 rows, most of which run none, hence p50 0) \| 0 \| 428 \| | results/M3-answers.md |
| Latency on test, generate stage (all attempts of a request), p50 and p95 in milliseconds (2148 and 5122), over the 270 rows of the three repeats that made a generation call. | \| generate \| 270 \| 2148 \| 5122 \| | results/data/m3-test-final.md |
| Latency on test, validate stage, p50 and p95 in milliseconds (0 and 0; the report rounds to whole milliseconds), over the 270 rows of the three repeats that made a generation call. | \| validate \| 270 \| 0 \| 0 \| | results/data/m3-test-final.md |
| Hardware of the M2 and M3 measurement runs, including the latency figures. | Ryzen 5 7500F, 32 GB, RTX 4070 SUPER 12 GB, Windows 11, Docker Desktop WSL2 | results/M3-answers.md |
| Prompt iteration on dev: kind accuracy rose from prompt p1 to p4. | (p1 21/32 to p4 25/32 kind accuracy) | results/M3-answers.md |
| Generation model choice on dev: `gemma4:12b` (prompt p4, `K_CONTEXT` 5). | Kind accuracy: 27/32 (84.4%) [68.2%, 93.1%] | results/data/m3-dev-p4-k5.md |
| Generation model choice on dev: `qwen3:14b` (prompt p4, `K_CONTEXT` 5), the rejected alternative. | Kind accuracy: 21/32 (65.6%) [48.3%, 79.6%] | results/data/m3-dev-p4-k5-qwen3.md |
| On dev, thinking off beat thinking on for `gemma4:12b`, in kind accuracy and in p95 latency. | thinking off beat thinking on (27/32 against 17/32, p95 3.7 s against 111.6 s) | results/M3-answers.md |
| A clean clone without a `.env` file reproduced the recorded dev retrieval counts exactly. | Every count is identical. | results/M5-reproduction.md |
| The same clean-clone run reproduced the recorded dev answer metrics; run-to-run variation was allowed and none showed. | variation was allowed here; none showed. | results/M5-reproduction.md |
| The clean-clone reproduction needed no manual fix. | The run went through from a fresh clone without a `.env` file | results/M5-reproduction.md |
| The live clean-clone reproduction on dev took 188 seconds on a warm machine that already held the images and models. | 188 s | results/M5-reproduction.md |
| The Angular client has 76 unit tests in 8 files, all passing at M4. | 8 files, 76 tests passed | results/M4-ui.md |
| The six Playwright browser flows pass in stub mode. | 6 passed (2.7s) | results/M4-ui.md |
| In live mode one browser flow failed: the clarify sample "Promosyon ne zaman?" was read as the bank promotion and did not get a clarification in any of four live requests. | it returned `no_basis` twice and `answer` twice | results/M4-ui.md |
| Every failure scenario of design section 11 is mapped to a named test, and a guard test fails when a named test does not exist. | maps every failure scenario of [design section 11](design.md) to the test | testing.md |
| An MCP server exposes three read-only tools (list collections, search a collection, read a clause) over the same search service. | exposes three read-only tools | results/M6-mcp.md |
| Tried from Claude Code, the client answered the 2025 training-limit question through the server: it called `search_handbook` and cited the expected clause. | `egitim/2025/limit`. Result: as expected. | results/M6-mcp.md |
| The English question sets (32 dev, 96 test) are translations of the frozen Turkish sets, written by Claude, with the same IDs, gold clauses and expected kinds. | written by Claude, with the same IDs, | results/M7-english.md |
| The owner read the English sets beside the Turkish ones and approved their freeze (O9, manifest version 3); the task review of the matching patterns and of the parity with the Turkish sets was delegated to Claude. | The owner read both sets side by side with the Turkish ones and approved the | results/M7-english.md |
| Language detection on English dev and Turkish dev: every question is detected in its own language. | all 32 Turkish questions are detected as Turkish and all 32 English | results/M7-english.md |
| Language detection on test, run once with the final detector before the English test runs: every question is detected in its own language. Checked once by hand at commit `0078ebe`; not stored in a results file. | 96 of 96 Turkish test questions were detected as Turkish and 96 of 96 | results/M7-english.md |
| On Turkish dev, the M7 code returns the same kinds and checks as the M3 rehearsal (repeat 1, paired by question). | the returned kind and 0 differ in any check | results/M7-english.md |
| English retrieval on English dev, dense, Hit@3 over 28 scored questions (Turkish index, `fixed` chunker). | 25/28 (89.3%) [72.8%, 96.3%] | results/data/m7-dev-en-retrieval.md |
| English retrieval on English dev, hybrid, Hit@3 over 28 scored questions. | 21/28 (75.0%) [56.6%, 87.3%] | results/data/m7-dev-en-retrieval.md |
| On English dev, dense beat hybrid by 4 net paired wins at Hit@3, so the retrieval rule fixed before the run (at least 3) fired, and the owner chose dense for English questions. | dense vs hybrid: 5 / 1 / 22 | results/data/m7-dev-en-retrieval.md |
| English retrieval on test, dense, Hit@3 over 84 scored questions (Turkish index, `fixed` chunker). | 78/84 (92.9%) [85.3%, 96.7%] | results/data/m7-test-en-retrieval.md |
| English retrieval on test, hybrid, Hit@3 over 84 scored questions. | 53/84 (63.1%) [52.4%, 72.6%] | results/data/m7-test-en-retrieval.md |
| English retrieval on test, BM25, Hit@3 over 84 scored questions. | 12/84 (14.3%) [8.4%, 23.3%] | results/data/m7-test-en-retrieval.md |
| On English test, dense beat hybrid at Hit@3, paired by question. | dense vs hybrid: 26 / 1 / 57 | results/data/m7-test-en-retrieval.md |
| Dense retrieval on test, Turkish questions (M2) against English questions (M7), paired by question ID: not separated. | Hit@3 a: 77/84, b: 78/84 | results/data/m7-compare-retrieval.md |
| Hybrid retrieval on test, Turkish questions (M2) against English questions (M7), paired by question ID: English is lower and separated. | Hit@3 a: 70/84, b: 53/84 | results/data/m7-compare-retrieval.md |
| English answers on test (repeat 1, prompt p7, dense retrieval, `gemma4:12b`): kind accuracy. | Kind accuracy: 78/96 (81.2%) [72.3%, 87.8%] | results/data/m7-test-en-final.md |
| English answers on test: kind accuracy in each of the three repeats at temperature 0. | Kind accuracy per repeat: r1 78/96, r2 78/96, r3 78/96 | results/data/m7-test-en-final.md |
| English answers on test: the same kind in every repeat. | 95/96 (99.0%) [94.3%, 99.8%] | results/data/m7-test-en-final.md |
| English answers on test (repeat 1): citation hit, at least one gold clause cited. | Citation hit: 60/72 (83.3%) [73.1%, 90.2%] | results/data/m7-test-en-final.md |
| English answers on test (repeat 1): mean citation precision. | Citation precision (mean): 0.874 | results/data/m7-test-en-final.md |
| English answers on test (repeat 1): `must_include` pass rate. | must_include pass: 74/84 (88.1%) [79.5%, 93.4%] | results/data/m7-test-en-final.md |
| English answers on test (repeat 1): `must_not_match` pass rate. | must_not_match pass: 83/84 (98.8%) [93.6%, 99.8%] | results/data/m7-test-en-final.md |
| English answers on test (repeat 1): clarify options cover the gold readings. | Clarify options pass: 9/11 (81.8%) [52.3%, 94.9%] | results/data/m7-test-en-final.md |
| English answers on test (repeat 1): the follow-up after a clarification is answered correctly. | Follow-up pass: 5/7 (71.4%) [35.9%, 91.8%] | results/data/m7-test-en-final.md |
| English answers on test (repeat 1): first-attempt validation pass rate. | First-attempt validation pass: 74/89 (83.1%) [74.0%, 89.5%] | results/data/m7-test-en-final.md |
| English answers on test (repeat 1): fixed extractive fallback after two failed validations. | Fallback rate: 13/96 (13.5%) [8.1%, 21.8%] | results/data/m7-test-en-final.md |
| English answers on test (repeat 1): 18 questions got a kind outside their expected kinds. | 18 of 96 questions got a kind outside their expected kinds | results/M7-english.md |
| English faithfulness on test (repeat 1): supported, partly supported and unsupported counts. The labels were set by Claude on the owner's delegation, with one labeller and no agreement figure. | 85 of 96 supported (88.5%, 80.6% to 93.5%), 9 partly, 2 unsupported | results/M7-english.md |
| The English faithfulness labels were set by Claude on the owner's delegation, not by the owner. | The labels were set by Claude (Opus 5.5) on the owner's delegation (decision D9) | results/M7-english.md |
| The English and Turkish test kind accuracies (78/96 and 66/96) do not compare the two languages: the runs differ in prompt, retrieval method and question wording at once. | This is not a comparison of languages. | results/M7-english.md |
| English answers on English dev, hybrid retrieval, prompt p7 (one repeat). | Kind accuracy: 24/32 (75.0%) [57.9%, 86.7%] | results/data/m7-dev-en-p7.md |
| English answers on English dev, dense retrieval, prompt p7 (one repeat). | Kind accuracy: 25/32 (78.1%) [61.2%, 89.0%] | results/data/m7-dev-en-p7-dense.md |
| English answers on English dev, final configuration, kind accuracy in each of the three repeats. | Kind accuracy per repeat: r1 25/32, r2 25/32, r3 25/32 | results/data/m7-dev-en-final.md |
| The English prompt p7 needed no further version on English dev. | No p8 was needed. | results/M7-english.md |
| On English test, two questions without the `versioned` tag got the server's date question in every repeat. | `os-test-002` and `os-test-036`, in all three repeats | results/M7-english.md |

## Not claimed

From design section 15:

- Use in a live service or by a real company.
- Real users.
- Enterprise data.
- LangChain or agent frameworks.
- Fine-tuning.
- A hosted or cloud deployment.
- Legal or HR accuracy.
- Capacity or scalability. No load test was run, and the latency figures above are
  single-request timings on one machine.
- Machine-translated documents are never called reviewed.

Added from the results:

- Reranking. The rerank ablation was not run and no reranker is in the serving path
  (ADR 0012).
- That the six reviewed Clef translations were reviewed by the owner. They were reviewed by
  Claude on the owner's delegation.
- Faithfulness labels from the owner or from more than one rater, or any agreement figure.
  The labels were set by Claude on the owner's delegation, with one labeller.
- That the live demo asks for clarification on "Promosyon ne zaman?". With `gemma4:12b` and
  prompt p4 it usually answers about the bank promotion or returns `no_basis` instead
  (`docs/results/M4-ui.md`).
- That hybrid retrieval beats dense retrieval. On test, dense had the higher Hit@3.
- That `bge-m3:567m` beats `embeddinggemma:300m` for hybrid retrieval on test. The embedder
  ablation gave no net wins; only dense retrieval alone favours `bge-m3:567m`.
- That differences inside the 95% Wilson intervals are significant. The sets are small and
  most intervals overlap.
- That the Turkish stemmer handles inflected forms. It does not unify `izinlerim` and `izin`
  (ADR 0002).
- A count of the API's automated tests, of the failure scenarios or of the ADRs. No results
  file states these counts.
- A hosted or paid-API model run. The optional reference run (owner task O5) was not
  requested.
- English answers over the English Clef originals. English questions retrieve from the
  Turkish index only; the M2 cross-lingual run is the only measurement across indexes.
- A translation of the corpus. Clauses are never translated, and every citation of an
  English answer is a Turkish clause ID.
- That language detection works beyond Turkish and English. A question in another language
  is read as Turkish unless it has enough words from the English list, and the detector has
  known limits for mixed and very short questions (`docs/results/M7-english.md`).
- That English questions are answered better than Turkish ones. The English test kind
  accuracy is higher, but the runs differ in prompt, retrieval method and question wording at
  once, and on dev the order is reversed.
