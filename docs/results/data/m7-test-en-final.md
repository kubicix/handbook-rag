# Answer evaluation

- date: 2026-12-09
- commit: d87219124bf14b9285d64e413a461c2ab2e21060
- corpus sha256: a315c6efff57a5a6cb52cd43fe5ea1ca8e5505d8cd2217b09587ad4599e2eb80
- questions sha256 (test): 4e9f325aa8534e979c53d9bfac30b8e7d205350860b02a234b73f677a66ab6a5
- embedding model: bge-m3:567m (7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab)
- generation model: gemma4:12b (4eb23ef187e2c5462566d6a1d3bbbc2f1346d0b4327cbb66d58fffbcc9b2b05c)
- prompt version: p7
- question language: en
- hardware: Ryzen 5 7500F, 32 GB, RTX 4070 SUPER 12 GB, Windows 11, Docker Desktop WSL2
- repeats: 3
- retrieval_method: hybrid
- retrieval_method_en: dense
- k_context: 5
- candidate_depth: 20
- chunker: fixed
- version_trigger_rank: 2
- llm_reasoning_effort: none
- llm_timeout_s: 60.0
- questions in split: 96

Counts, rates and intervals use repeat 1 only: n = 96 questions (repeats at temperature 0 are near-duplicates, so pooling would narrow the intervals). Latency is pooled over all 288 rows.

## All questions

- Kind accuracy: 78/96 (81.2%) [72.3%, 87.8%]
- Citation hit: 60/72 (83.3%) [73.1%, 90.2%]
- Citation precision (mean): 0.874
- must_include pass: 74/84 (88.1%) [79.5%, 93.4%]
- must_not_match pass: 83/84 (98.8%) [93.6%, 99.8%]
- Clarify options pass: 9/11 (81.8%) [52.3%, 94.9%]
- Follow-up pass: 5/7 (71.4%) [35.9%, 91.8%]
- First-attempt validation pass: 74/89 (83.1%) [74.0%, 89.5%]
- Fallback rate: 13/96 (13.5%) [8.1%, 21.8%]
- Attempts (mean): 1.169
- Kind accuracy per repeat: r1 78/96, r2 78/96, r3 78/96

## Confusion matrix

Rows: first expected kind. Columns: returned kind.

| expected \ returned | answer | clarify | personal_record | no_basis |
| --- | ---: | ---: | ---: | ---: |
| answer | 45 | 2 | 0 | 6 |
| clarify | 6 | 10 | 0 | 3 |
| personal_record | 0 | 0 | 11 | 1 |
| no_basis | 1 | 0 | 0 | 11 |

## By collection

### clef

- Kind accuracy: 41/48 (85.4%) [72.8%, 92.8%]
- Citation hit: 32/38 (84.2%) [69.6%, 92.6%]
- Citation precision (mean): 0.799
- must_include pass: 44/46 (95.7%) [85.5%, 98.8%]
- must_not_match pass: 45/46 (97.8%) [88.7%, 99.6%]
- Clarify options pass: 1/2 (50.0%) [9.5%, 90.5%]
- Follow-up pass: 2/2 (100.0%) [34.2%, 100.0%]
- First-attempt validation pass: 38/48 (79.2%) [65.7%, 88.3%]
- Fallback rate: 8/48 (16.7%) [8.7%, 29.6%]
- Attempts (mean): 1.208

### ornek-sirket

- Kind accuracy: 37/48 (77.1%) [63.5%, 86.7%]
- Citation hit: 28/34 (82.4%) [66.5%, 91.7%]
- Citation precision (mean): 0.964
- must_include pass: 30/38 (78.9%) [63.7%, 88.9%]
- must_not_match pass: 38/38 (100.0%) [90.8%, 100.0%]
- Clarify options pass: 8/9 (88.9%) [56.5%, 98.0%]
- Follow-up pass: 3/5 (60.0%) [23.1%, 88.2%]
- First-attempt validation pass: 36/41 (87.8%) [74.5%, 94.7%]
- Fallback rate: 5/48 (10.4%) [4.5%, 22.2%]
- Attempts (mean): 1.122

## By family

### ambiguous

- Kind accuracy: 15/24 (62.5%) [42.7%, 78.8%]
- Citation hit: 10/14 (71.4%) [45.4%, 88.3%]
- Citation precision (mean): 0.621
- must_include pass: 13/14 (92.9%) [68.5%, 98.7%]
- must_not_match pass: 14/14 (100.0%) [78.5%, 100.0%]
- Clarify options pass: 8/10 (80.0%) [49.0%, 94.3%]
- Follow-up pass: 5/7 (71.4%) [35.9%, 91.8%]
- First-attempt validation pass: 17/19 (89.5%) [68.6%, 97.1%]
- Fallback rate: 2/24 (8.3%) [2.3%, 25.8%]
- Attempts (mean): 1.105

### colloquial

- Kind accuracy: 20/24 (83.3%) [64.1%, 93.3%]
- Citation hit: 20/24 (83.3%) [64.1%, 93.3%]
- Citation precision (mean): 0.950
- must_include pass: 19/24 (79.2%) [59.5%, 90.8%]
- must_not_match pass: 24/24 (100.0%) [86.2%, 100.0%]
- Clarify options pass: 0/0 (n/a)
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 19/24 (79.2%) [59.5%, 90.8%]
- Fallback rate: 4/24 (16.7%) [6.7%, 35.9%]
- Attempts (mean): 1.208

### direct

- Kind accuracy: 21/24 (87.5%) [69.0%, 95.7%]
- Citation hit: 20/22 (90.9%) [72.2%, 97.5%]
- Citation precision (mean): 0.942
- must_include pass: 19/22 (86.4%) [66.7%, 95.3%]
- must_not_match pass: 22/22 (100.0%) [85.1%, 100.0%]
- Clarify options pass: 1/1 (100.0%) [20.7%, 100.0%]
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 20/22 (90.9%) [72.2%, 97.5%]
- Fallback rate: 2/24 (8.3%) [2.3%, 25.8%]
- Attempts (mean): 1.091

### limits

- Kind accuracy: 22/24 (91.7%) [74.2%, 97.7%]
- Citation hit: 10/12 (83.3%) [55.2%, 95.3%]
- Citation precision (mean): 0.864
- must_include pass: 23/24 (95.8%) [79.8%, 99.3%]
- must_not_match pass: 23/24 (95.8%) [79.8%, 99.3%]
- Clarify options pass: 0/0 (n/a)
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 18/24 (75.0%) [55.1%, 88.0%]
- Fallback rate: 5/24 (20.8%) [9.2%, 40.5%]
- Attempts (mean): 1.250

## By tag

### ascii

- Kind accuracy: 11/13 (84.6%) [57.8%, 95.7%]
- Citation hit: 7/8 (87.5%) [52.9%, 97.8%]
- Citation precision (mean): 1.000
- must_include pass: 10/11 (90.9%) [62.3%, 98.4%]
- must_not_match pass: 10/11 (90.9%) [62.3%, 98.4%]
- Clarify options pass: 2/2 (100.0%) [34.2%, 100.0%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 10/12 (83.3%) [55.2%, 95.3%]
- Fallback rate: 2/13 (15.4%) [4.3%, 42.2%]
- Attempts (mean): 1.167

### colloquial

- Kind accuracy: 20/24 (83.3%) [64.1%, 93.3%]
- Citation hit: 20/24 (83.3%) [64.1%, 93.3%]
- Citation precision (mean): 0.950
- must_include pass: 19/24 (79.2%) [59.5%, 90.8%]
- must_not_match pass: 24/24 (100.0%) [86.2%, 100.0%]
- Clarify options pass: 0/0 (n/a)
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 19/24 (79.2%) [59.5%, 90.8%]
- Fallback rate: 4/24 (16.7%) [6.7%, 35.9%]
- Attempts (mean): 1.208

### cross_collection_trap

- Kind accuracy: 21/21 (100.0%) [84.5%, 100.0%]
- Citation hit: 15/15 (100.0%) [79.6%, 100.0%]
- Citation precision (mean): 0.911
- must_include pass: 18/20 (90.0%) [69.9%, 97.2%]
- must_not_match pass: 20/20 (100.0%) [83.9%, 100.0%]
- Clarify options pass: 0/1 (0.0%) [0.0%, 79.3%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 18/21 (85.7%) [65.4%, 95.0%]
- Fallback rate: 3/21 (14.3%) [5.0%, 34.6%]
- Attempts (mean): 1.143

### lexical_trap

- Kind accuracy: 13/17 (76.5%) [52.7%, 90.4%]
- Citation hit: 8/8 (100.0%) [67.6%, 100.0%]
- Citation precision (mean): 0.875
- must_include pass: 13/13 (100.0%) [77.2%, 100.0%]
- must_not_match pass: 12/13 (92.3%) [66.7%, 98.6%]
- Clarify options pass: 2/4 (50.0%) [15.0%, 85.0%]
- Follow-up pass: 3/3 (100.0%) [43.8%, 100.0%]
- First-attempt validation pass: 15/16 (93.8%) [71.7%, 98.9%]
- Fallback rate: 1/17 (5.9%) [1.0%, 27.0%]
- Attempts (mean): 1.062

### versioned

- Kind accuracy: 8/12 (66.7%) [39.1%, 86.2%]
- Citation hit: 3/7 (42.9%) [15.8%, 75.0%]
- Citation precision (mean): 1.000
- must_include pass: 2/7 (28.6%) [8.2%, 64.1%]
- must_not_match pass: 7/7 (100.0%) [64.6%, 100.0%]
- Clarify options pass: 5/5 (100.0%) [56.6%, 100.0%]
- Follow-up pass: 0/2 (0.0%) [0.0%, 65.8%]
- First-attempt validation pass: 3/7 (42.9%) [15.8%, 75.0%]
- Fallback rate: 4/12 (33.3%) [13.8%, 60.9%]
- Attempts (mean): 1.571

## Same kind in every repeat

95/96 (99.0%) [94.3%, 99.8%]

## Latency (ms)

| stage | n | p50 | p95 |
| --- | ---: | ---: | ---: |
| generate | 267 | 1968 | 4672 |
| retrieve | 288 | 22 | 235 |
| validate | 267 | 0 | 0 |
| version | 288 | 0 | 482 |
| total | 288 | 1967 | 4882 |

## Faithfulness (manual labels)

Labelled answers: 96

- supported: 85
- partly: 9
- unsupported: 2
- supported share: 85/96 (88.5%) [80.6%, 93.5%]

## Failed questions

- os-test-002 (repeat 1): kind
- os-test-009 (repeat 1): kind, citation_hit, must_include
- os-test-010 (repeat 1): must_include
- os-test-011 (repeat 1): kind, citation_hit, must_include
- os-test-013 (repeat 1): kind, citation_hit, must_include
- os-test-017 (repeat 1): must_include
- os-test-022 (repeat 1): kind, citation_hit, must_include
- os-test-024 (repeat 1): kind, citation_hit, must_include
- os-test-026 (repeat 1): kind
- os-test-028 (repeat 1): kind
- os-test-029 (repeat 1): kind
- os-test-031 (repeat 1): kind
- os-test-033 (repeat 1): follow_up kind, follow_up citation_hit, follow_up must_include
- os-test-034 (repeat 1): follow_up kind, follow_up citation_hit, follow_up must_include
- os-test-036 (repeat 1): clarify
- os-test-038 (repeat 1): must_include
- os-test-044 (repeat 1): kind, citation_hit
- clef-test-016 (repeat 1): kind, citation_hit, must_include
- clef-test-026 (repeat 1): kind, citation_hit
- clef-test-027 (repeat 1): kind
- clef-test-028 (repeat 1): citation_hit, must_include
- clef-test-029 (repeat 1): kind
- clef-test-030 (repeat 1): clarify
- clef-test-033 (repeat 1): kind, citation_hit
- clef-test-036 (repeat 1): kind, citation_hit
- clef-test-040 (repeat 1): citation_hit
- clef-test-042 (repeat 1): kind, must_not_match

