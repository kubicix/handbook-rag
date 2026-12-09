# Answer evaluation

- date: 2026-12-09
- commit: 0078ebeec01e7fdac8a2cf269d6f7b7241f67a42
- corpus sha256: a315c6efff57a5a6cb52cd43fe5ea1ca8e5505d8cd2217b09587ad4599e2eb80
- questions sha256 (dev): 3c3cefdefd66775f3ce06710f82452bc230dcaf2e74904de9ae57ebcf58a2ff2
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
- questions in split: 32

Counts, rates and intervals use repeat 1 only: n = 32 questions (repeats at temperature 0 are near-duplicates, so pooling would narrow the intervals). Latency is pooled over all 96 rows.

## All questions

- Kind accuracy: 25/32 (78.1%) [61.2%, 89.0%]
- Citation hit: 22/25 (88.0%) [70.0%, 95.8%]
- Citation precision (mean): 0.864
- must_include pass: 27/29 (93.1%) [78.0%, 98.1%]
- must_not_match pass: 29/29 (100.0%) [88.3%, 100.0%]
- Clarify options pass: 1/2 (50.0%) [9.5%, 90.5%]
- Follow-up pass: 2/2 (100.0%) [34.2%, 100.0%]
- First-attempt validation pass: 26/30 (86.7%) [70.3%, 94.7%]
- Fallback rate: 4/32 (12.5%) [5.0%, 28.1%]
- Attempts (mean): 1.133
- Kind accuracy per repeat: r1 25/32, r2 25/32, r3 25/32

## Confusion matrix

Rows: first expected kind. Columns: returned kind.

| expected \ returned | answer | clarify | personal_record | no_basis |
| --- | ---: | ---: | ---: | ---: |
| answer | 16 | 0 | 0 | 3 |
| clarify | 3 | 2 | 0 | 0 |
| personal_record | 0 | 1 | 3 | 0 |
| no_basis | 0 | 0 | 0 | 4 |

## By collection

### clef

- Kind accuracy: 14/16 (87.5%) [64.0%, 96.5%]
- Citation hit: 12/13 (92.3%) [66.7%, 98.6%]
- Citation precision (mean): 0.875
- must_include pass: 15/15 (100.0%) [79.6%, 100.0%]
- must_not_match pass: 15/15 (100.0%) [79.6%, 100.0%]
- Clarify options pass: 0/1 (0.0%) [0.0%, 79.3%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 13/16 (81.2%) [57.0%, 93.4%]
- Fallback rate: 3/16 (18.8%) [6.6%, 43.0%]
- Attempts (mean): 1.188

### ornek-sirket

- Kind accuracy: 11/16 (68.8%) [44.4%, 85.8%]
- Citation hit: 10/12 (83.3%) [55.2%, 95.3%]
- Citation precision (mean): 0.850
- must_include pass: 12/14 (85.7%) [60.1%, 96.0%]
- must_not_match pass: 14/14 (100.0%) [78.5%, 100.0%]
- Clarify options pass: 1/1 (100.0%) [20.7%, 100.0%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 13/14 (92.9%) [68.5%, 98.7%]
- Fallback rate: 1/16 (6.2%) [1.1%, 28.3%]
- Attempts (mean): 1.071

## By family

### ambiguous

- Kind accuracy: 5/8 (62.5%) [30.6%, 86.3%]
- Citation hit: 6/6 (100.0%) [61.0%, 100.0%]
- Citation precision (mean): 0.750
- must_include pass: 6/6 (100.0%) [61.0%, 100.0%]
- must_not_match pass: 6/6 (100.0%) [61.0%, 100.0%]
- Clarify options pass: 1/2 (50.0%) [9.5%, 90.5%]
- Follow-up pass: 2/2 (100.0%) [34.2%, 100.0%]
- First-attempt validation pass: 7/7 (100.0%) [64.6%, 100.0%]
- Fallback rate: 0/8 (0.0%) [0.0%, 32.4%]
- Attempts (mean): 1.000

### colloquial

- Kind accuracy: 5/8 (62.5%) [30.6%, 86.3%]
- Citation hit: 5/8 (62.5%) [30.6%, 86.3%]
- Citation precision (mean): 0.900
- must_include pass: 7/8 (87.5%) [52.9%, 97.8%]
- must_not_match pass: 8/8 (100.0%) [67.6%, 100.0%]
- Clarify options pass: 0/0 (n/a)
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 6/8 (75.0%) [40.9%, 92.9%]
- Fallback rate: 2/8 (25.0%) [7.1%, 59.1%]
- Attempts (mean): 1.250

### direct

- Kind accuracy: 8/8 (100.0%) [67.6%, 100.0%]
- Citation hit: 8/8 (100.0%) [67.6%, 100.0%]
- Citation precision (mean): 0.938
- must_include pass: 8/8 (100.0%) [67.6%, 100.0%]
- must_not_match pass: 8/8 (100.0%) [67.6%, 100.0%]
- Clarify options pass: 0/0 (n/a)
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 8/8 (100.0%) [67.6%, 100.0%]
- Fallback rate: 0/8 (0.0%) [0.0%, 32.4%]
- Attempts (mean): 1.000

### limits

- Kind accuracy: 7/8 (87.5%) [52.9%, 97.8%]
- Citation hit: 3/3 (100.0%) [43.8%, 100.0%]
- Citation precision (mean): 0.833
- must_include pass: 6/7 (85.7%) [48.7%, 97.4%]
- must_not_match pass: 7/7 (100.0%) [64.6%, 100.0%]
- Clarify options pass: 0/0 (n/a)
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 5/7 (71.4%) [35.9%, 91.8%]
- Fallback rate: 2/8 (25.0%) [7.1%, 59.1%]
- Attempts (mean): 1.286

## By tag

### ascii

- Kind accuracy: 5/6 (83.3%) [43.6%, 97.0%]
- Citation hit: 4/4 (100.0%) [51.0%, 100.0%]
- Citation precision (mean): 1.000
- must_include pass: 4/4 (100.0%) [51.0%, 100.0%]
- must_not_match pass: 4/4 (100.0%) [51.0%, 100.0%]
- Clarify options pass: 1/1 (100.0%) [20.7%, 100.0%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 4/4 (100.0%) [51.0%, 100.0%]
- Fallback rate: 0/6 (0.0%) [0.0%, 39.0%]
- Attempts (mean): 1.000

### colloquial

- Kind accuracy: 5/9 (55.6%) [26.7%, 81.1%]
- Citation hit: 6/9 (66.7%) [35.4%, 87.9%]
- Citation precision (mean): 0.917
- must_include pass: 8/9 (88.9%) [56.5%, 98.0%]
- must_not_match pass: 9/9 (100.0%) [70.1%, 100.0%]
- Clarify options pass: 0/0 (n/a)
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 7/9 (77.8%) [45.3%, 93.7%]
- Fallback rate: 2/9 (22.2%) [6.3%, 54.7%]
- Attempts (mean): 1.222

### cross_collection_trap

- Kind accuracy: 12/14 (85.7%) [60.1%, 96.0%]
- Citation hit: 10/11 (90.9%) [62.3%, 98.4%]
- Citation precision (mean): 0.800
- must_include pass: 14/14 (100.0%) [78.5%, 100.0%]
- must_not_match pass: 14/14 (100.0%) [78.5%, 100.0%]
- Clarify options pass: 0/0 (n/a)
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 11/14 (78.6%) [52.4%, 92.4%]
- Fallback rate: 3/14 (21.4%) [7.6%, 47.6%]
- Attempts (mean): 1.214

### lexical_trap

- Kind accuracy: 0/1 (0.0%) [0.0%, 79.3%]
- Citation hit: 1/1 (100.0%) [20.7%, 100.0%]
- Citation precision (mean): 1.000
- must_include pass: 1/1 (100.0%) [20.7%, 100.0%]
- must_not_match pass: 1/1 (100.0%) [20.7%, 100.0%]
- Clarify options pass: 0/0 (n/a)
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 1/1 (100.0%) [20.7%, 100.0%]
- Fallback rate: 0/1 (0.0%) [0.0%, 79.3%]
- Attempts (mean): 1.000

### versioned

- Kind accuracy: 4/4 (100.0%) [51.0%, 100.0%]
- Citation hit: 3/3 (100.0%) [43.8%, 100.0%]
- Citation precision (mean): 0.833
- must_include pass: 3/3 (100.0%) [43.8%, 100.0%]
- must_not_match pass: 3/3 (100.0%) [43.8%, 100.0%]
- Clarify options pass: 1/1 (100.0%) [20.7%, 100.0%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 3/3 (100.0%) [43.8%, 100.0%]
- Fallback rate: 0/4 (0.0%) [0.0%, 49.0%]
- Attempts (mean): 1.000

## Same kind in every repeat

32/32 (100.0%) [89.3%, 100.0%]

## Latency (ms)

| stage | n | p50 | p95 |
| --- | ---: | ---: | ---: |
| generate | 90 | 1980 | 3517 |
| retrieve | 96 | 24 | 124 |
| validate | 90 | 0 | 0 |
| version | 96 | 0 | 466 |
| total | 96 | 2053 | 3675 |

## Failed questions

- os-dev-002 (repeat 1): must_include
- os-dev-003 (repeat 1): kind
- clef-dev-003 (repeat 1): kind, citation_hit
- os-dev-008 (repeat 1): kind, citation_hit, must_include
- os-dev-011 (repeat 1): kind, citation_hit
- os-dev-012 (repeat 1): kind
- os-dev-014 (repeat 1): kind
- clef-dev-010 (repeat 1): kind
- clef-dev-011 (repeat 1): clarify

