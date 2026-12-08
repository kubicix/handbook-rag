# Answer evaluation

- date: 2026-12-05
- commit: 9b692e401a642ffe3044217ecca76e3bb9b85ada
- corpus sha256: a315c6efff57a5a6cb52cd43fe5ea1ca8e5505d8cd2217b09587ad4599e2eb80
- questions sha256 (test): db34f5afae0e95e9b9db9bbd024d0de8d42ab1d9d28a82aa5203f33cc54615d6
- embedding model: bge-m3:567m (7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab)
- generation model: gemma4:12b (4eb23ef187e2c5462566d6a1d3bbbc2f1346d0b4327cbb66d58fffbcc9b2b05c)
- prompt version: p4
- hardware: Ryzen 5 7500F, 32 GB, RTX 4070 SUPER 12 GB, Windows 11, Docker Desktop WSL2
- repeats: 3
- retrieval_method: hybrid
- k_context: 5
- candidate_depth: 20
- chunker: fixed
- version_trigger_rank: 2
- llm_reasoning_effort: none
- llm_timeout_s: 60.0
- questions in split: 96

Counts, rates and intervals use repeat 1 only: n = 96 questions (repeats at temperature 0 are near-duplicates, so pooling would narrow the intervals). Latency is pooled over all 288 rows.

## All questions

- Kind accuracy: 66/96 (68.8%) [58.9%, 77.1%]
- Citation hit: 55/75 (73.3%) [62.4%, 82.0%]
- Citation precision (mean): 0.879
- must_include pass: 76/87 (87.4%) [78.8%, 92.8%]
- must_not_match pass: 86/87 (98.9%) [93.8%, 99.8%]
- Clarify options pass: 5/8 (62.5%) [30.6%, 86.3%]
- Follow-up pass: 3/4 (75.0%) [30.1%, 95.4%]
- First-attempt validation pass: 77/90 (85.6%) [76.8%, 91.4%]
- Fallback rate: 13/96 (13.5%) [8.1%, 21.8%]
- Attempts (mean): 1.144
- Kind accuracy per repeat: r1 66/96, r2 68/96, r3 67/96

## Confusion matrix

Rows: first expected kind. Columns: returned kind.

| expected \ returned | answer | clarify | personal_record | no_basis |
| --- | ---: | ---: | ---: | ---: |
| answer | 38 | 2 | 0 | 13 |
| clarify | 7 | 7 | 2 | 3 |
| personal_record | 1 | 0 | 10 | 1 |
| no_basis | 2 | 0 | 0 | 10 |

## By collection

### clef

- Kind accuracy: 33/48 (68.8%) [54.7%, 80.1%]
- Citation hit: 28/39 (71.8%) [56.2%, 83.5%]
- Citation precision (mean): 0.790
- must_include pass: 43/47 (91.5%) [80.1%, 96.6%]
- must_not_match pass: 46/47 (97.9%) [88.9%, 99.6%]
- Clarify options pass: 0/1 (0.0%) [0.0%, 79.3%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 41/48 (85.4%) [72.8%, 92.8%]
- Fallback rate: 7/48 (14.6%) [7.2%, 27.2%]
- Attempts (mean): 1.146

### ornek-sirket

- Kind accuracy: 33/48 (68.8%) [54.7%, 80.1%]
- Citation hit: 27/36 (75.0%) [58.9%, 86.2%]
- Citation precision (mean): 0.981
- must_include pass: 33/40 (82.5%) [68.0%, 91.3%]
- must_not_match pass: 40/40 (100.0%) [91.2%, 100.0%]
- Clarify options pass: 5/7 (71.4%) [35.9%, 91.8%]
- Follow-up pass: 2/3 (66.7%) [20.8%, 93.9%]
- First-attempt validation pass: 36/42 (85.7%) [72.2%, 93.3%]
- Fallback rate: 6/48 (12.5%) [5.9%, 24.7%]
- Attempts (mean): 1.143

## By family

### ambiguous

- Kind accuracy: 12/24 (50.0%) [31.4%, 68.6%]
- Citation hit: 13/17 (76.5%) [52.7%, 90.4%]
- Citation precision (mean): 0.786
- must_include pass: 17/17 (100.0%) [81.6%, 100.0%]
- must_not_match pass: 17/17 (100.0%) [81.6%, 100.0%]
- Clarify options pass: 4/7 (57.1%) [25.0%, 84.2%]
- Follow-up pass: 3/4 (75.0%) [30.1%, 95.4%]
- First-attempt validation pass: 20/20 (100.0%) [83.9%, 100.0%]
- Fallback rate: 0/24 (0.0%) [0.0%, 13.8%]
- Attempts (mean): 1.000

### colloquial

- Kind accuracy: 13/24 (54.2%) [35.1%, 72.1%]
- Citation hit: 12/23 (52.2%) [33.0%, 70.8%]
- Citation precision (mean): 0.885
- must_include pass: 15/23 (65.2%) [44.9%, 81.2%]
- must_not_match pass: 23/23 (100.0%) [85.7%, 100.0%]
- Clarify options pass: 0/0 (n/a)
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 16/23 (69.6%) [49.1%, 84.4%]
- Fallback rate: 7/24 (29.2%) [14.9%, 49.2%]
- Attempts (mean): 1.304

### direct

- Kind accuracy: 21/24 (87.5%) [69.0%, 95.7%]
- Citation hit: 19/23 (82.6%) [62.9%, 93.0%]
- Citation precision (mean): 0.900
- must_include pass: 21/23 (91.3%) [73.2%, 97.6%]
- must_not_match pass: 23/23 (100.0%) [85.7%, 100.0%]
- Clarify options pass: 1/1 (100.0%) [20.7%, 100.0%]
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 20/23 (87.0%) [67.9%, 95.5%]
- Fallback rate: 3/24 (12.5%) [4.3%, 31.0%]
- Attempts (mean): 1.130

### limits

- Kind accuracy: 20/24 (83.3%) [64.1%, 93.3%]
- Citation hit: 11/12 (91.7%) [64.6%, 98.5%]
- Citation precision (mean): 0.955
- must_include pass: 23/24 (95.8%) [79.8%, 99.3%]
- must_not_match pass: 23/24 (95.8%) [79.8%, 99.3%]
- Clarify options pass: 0/0 (n/a)
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 21/24 (87.5%) [69.0%, 95.7%]
- Fallback rate: 3/24 (12.5%) [4.3%, 31.0%]
- Attempts (mean): 1.125

## By tag

### ascii

- Kind accuracy: 9/13 (69.2%) [42.4%, 87.3%]
- Citation hit: 7/9 (77.8%) [45.3%, 93.7%]
- Citation precision (mean): 1.000
- must_include pass: 10/12 (83.3%) [55.2%, 95.3%]
- must_not_match pass: 11/12 (91.7%) [64.6%, 98.5%]
- Clarify options pass: 1/1 (100.0%) [20.7%, 100.0%]
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 9/12 (75.0%) [46.8%, 91.1%]
- Fallback rate: 3/13 (23.1%) [8.2%, 50.3%]
- Attempts (mean): 1.250

### colloquial

- Kind accuracy: 13/24 (54.2%) [35.1%, 72.1%]
- Citation hit: 12/23 (52.2%) [33.0%, 70.8%]
- Citation precision (mean): 0.885
- must_include pass: 15/23 (65.2%) [44.9%, 81.2%]
- must_not_match pass: 23/23 (100.0%) [85.7%, 100.0%]
- Clarify options pass: 0/0 (n/a)
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 16/23 (69.6%) [49.1%, 84.4%]
- Fallback rate: 7/24 (29.2%) [14.9%, 49.2%]
- Attempts (mean): 1.304

### cross_collection_trap

- Kind accuracy: 18/21 (85.7%) [65.4%, 95.0%]
- Citation hit: 13/15 (86.7%) [62.1%, 96.3%]
- Citation precision (mean): 0.885
- must_include pass: 18/20 (90.0%) [69.9%, 97.2%]
- must_not_match pass: 20/20 (100.0%) [83.9%, 100.0%]
- Clarify options pass: 0/1 (0.0%) [0.0%, 79.3%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 18/21 (85.7%) [65.4%, 95.0%]
- Fallback rate: 3/21 (14.3%) [5.0%, 34.6%]
- Attempts (mean): 1.143

### lexical_trap

- Kind accuracy: 11/17 (64.7%) [41.3%, 82.7%]
- Citation hit: 6/8 (75.0%) [40.9%, 92.9%]
- Citation precision (mean): 1.000
- must_include pass: 12/13 (92.3%) [66.7%, 98.6%]
- must_not_match pass: 12/13 (92.3%) [66.7%, 98.6%]
- Clarify options pass: 1/4 (25.0%) [4.6%, 69.9%]
- Follow-up pass: 2/2 (100.0%) [34.2%, 100.0%]
- First-attempt validation pass: 12/15 (80.0%) [54.8%, 93.0%]
- Fallback rate: 3/17 (17.6%) [6.2%, 41.0%]
- Attempts (mean): 1.200

### versioned

- Kind accuracy: 6/12 (50.0%) [25.4%, 74.6%]
- Citation hit: 3/9 (33.3%) [12.1%, 64.6%]
- Citation precision (mean): 1.000
- must_include pass: 5/9 (55.6%) [26.7%, 81.1%]
- must_not_match pass: 9/9 (100.0%) [70.1%, 100.0%]
- Clarify options pass: 3/3 (100.0%) [43.8%, 100.0%]
- Follow-up pass: 0/1 (0.0%) [0.0%, 79.3%]
- First-attempt validation pass: 5/9 (55.6%) [26.7%, 81.1%]
- Fallback rate: 4/12 (33.3%) [13.8%, 60.9%]
- Attempts (mean): 1.444

## Same kind in every repeat

94/96 (97.9%) [92.7%, 99.4%]

## Latency (ms)

| stage | n | p50 | p95 |
| --- | ---: | ---: | ---: |
| generate | 270 | 2148 | 5122 |
| retrieve | 288 | 18 | 279 |
| validate | 270 | 0 | 0 |
| version | 288 | 0 | 428 |
| total | 288 | 2130 | 5411 |

## Faithfulness (manual labels)

Labelled answers: 96

- supported: 84
- partly: 9
- unsupported: 3
- supported share: 84/96 (87.5%) [79.4%, 92.7%]

## Failed questions

- os-test-011 (repeat 1): kind, citation_hit, must_include
- os-test-013 (repeat 1): kind, citation_hit, must_include
- os-test-016 (repeat 1): kind
- os-test-021 (repeat 1): kind, citation_hit, must_include
- os-test-022 (repeat 1): kind, citation_hit, must_include
- os-test-023 (repeat 1): kind, citation_hit, must_include
- os-test-024 (repeat 1): kind, citation_hit, must_include
- os-test-026 (repeat 1): clarify
- os-test-027 (repeat 1): kind
- os-test-028 (repeat 1): kind
- os-test-029 (repeat 1): kind
- os-test-031 (repeat 1): kind
- os-test-032 (repeat 1): kind, citation_hit
- os-test-033 (repeat 1): follow_up kind, follow_up citation_hit, follow_up must_include
- os-test-034 (repeat 1): kind, citation_hit
- os-test-036 (repeat 1): clarify
- os-test-038 (repeat 1): must_include
- os-test-041 (repeat 1): kind, citation_hit
- os-test-044 (repeat 1): kind
- clef-test-002 (repeat 1): kind, citation_hit
- clef-test-006 (repeat 1): citation_hit, must_include
- clef-test-011 (repeat 1): kind, citation_hit
- clef-test-013 (repeat 1): kind, citation_hit, must_include
- clef-test-016 (repeat 1): kind, citation_hit, must_include
- clef-test-017 (repeat 1): kind, citation_hit, must_include
- clef-test-020 (repeat 1): kind, citation_hit
- clef-test-021 (repeat 1): citation_hit
- clef-test-022 (repeat 1): kind, citation_hit
- clef-test-025 (repeat 1): kind
- clef-test-026 (repeat 1): kind
- clef-test-027 (repeat 1): kind
- clef-test-029 (repeat 1): kind, citation_hit
- clef-test-030 (repeat 1): clarify
- clef-test-033 (repeat 1): kind, citation_hit
- clef-test-036 (repeat 1): kind
- clef-test-042 (repeat 1): kind, must_not_match
- clef-test-044 (repeat 1): kind

