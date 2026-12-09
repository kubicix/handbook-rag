# Answer evaluation

- date: 2026-12-09
- commit: f3024b4aabab95f99a2040247f4f93ebba8f9812
- corpus sha256: a315c6efff57a5a6cb52cd43fe5ea1ca8e5505d8cd2217b09587ad4599e2eb80
- questions sha256 (dev): 3c3cefdefd66775f3ce06710f82452bc230dcaf2e74904de9ae57ebcf58a2ff2
- embedding model: bge-m3:567m (7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab)
- generation model: gemma4:12b (4eb23ef187e2c5462566d6a1d3bbbc2f1346d0b4327cbb66d58fffbcc9b2b05c)
- prompt version: p7
- question language: en
- hardware: Ryzen 5 7500F, 32 GB, RTX 4070 SUPER 12 GB, Windows 11, Docker Desktop WSL2
- repeats: 1
- retrieval_method: hybrid
- k_context: 5
- candidate_depth: 20
- chunker: fixed
- version_trigger_rank: 2
- llm_reasoning_effort: none
- llm_timeout_s: 60.0
- questions in split: 32

Counts, rates and intervals use repeat 1 only: n = 32 questions (repeats at temperature 0 are near-duplicates, so pooling would narrow the intervals). Latency is pooled over all 32 rows.

## All questions

- Kind accuracy: 24/32 (75.0%) [57.9%, 86.7%]
- Citation hit: 21/26 (80.8%) [62.1%, 91.5%]
- Citation precision (mean): 0.804
- must_include pass: 27/30 (90.0%) [74.4%, 96.5%]
- must_not_match pass: 30/30 (100.0%) [88.6%, 100.0%]
- Clarify options pass: 1/1 (100.0%) [20.7%, 100.0%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 23/30 (76.7%) [59.1%, 88.2%]
- Fallback rate: 5/32 (15.6%) [6.9%, 31.8%]
- Attempts (mean): 1.233
- Kind accuracy per repeat: r1 24/32

## Confusion matrix

Rows: first expected kind. Columns: returned kind.

| expected \ returned | answer | clarify | personal_record | no_basis |
| --- | ---: | ---: | ---: | ---: |
| answer | 16 | 0 | 0 | 3 |
| clarify | 4 | 1 | 0 | 0 |
| personal_record | 0 | 1 | 3 | 0 |
| no_basis | 0 | 0 | 0 | 4 |

## By collection

### clef

- Kind accuracy: 14/16 (87.5%) [64.0%, 96.5%]
- Citation hit: 12/14 (85.7%) [60.1%, 96.0%]
- Citation precision (mean): 0.714
- must_include pass: 15/16 (93.8%) [71.7%, 98.9%]
- must_not_match pass: 16/16 (100.0%) [80.6%, 100.0%]
- Clarify options pass: 0/0 (n/a)
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 13/16 (81.2%) [57.0%, 93.4%]
- Fallback rate: 2/16 (12.5%) [3.5%, 36.0%]
- Attempts (mean): 1.188

### ornek-sirket

- Kind accuracy: 10/16 (62.5%) [38.6%, 81.5%]
- Citation hit: 9/12 (75.0%) [46.8%, 91.1%]
- Citation precision (mean): 0.944
- must_include pass: 12/14 (85.7%) [60.1%, 96.0%]
- must_not_match pass: 14/14 (100.0%) [78.5%, 100.0%]
- Clarify options pass: 1/1 (100.0%) [20.7%, 100.0%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 10/14 (71.4%) [45.4%, 88.3%]
- Fallback rate: 3/16 (18.8%) [6.6%, 43.0%]
- Attempts (mean): 1.286

## By family

### ambiguous

- Kind accuracy: 4/8 (50.0%) [21.5%, 78.5%]
- Citation hit: 7/7 (100.0%) [64.6%, 100.0%]
- Citation precision (mean): 0.857
- must_include pass: 7/7 (100.0%) [64.6%, 100.0%]
- must_not_match pass: 7/7 (100.0%) [64.6%, 100.0%]
- Clarify options pass: 1/1 (100.0%) [20.7%, 100.0%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 7/7 (100.0%) [64.6%, 100.0%]
- Fallback rate: 0/8 (0.0%) [0.0%, 32.4%]
- Attempts (mean): 1.000

### colloquial

- Kind accuracy: 5/8 (62.5%) [30.6%, 86.3%]
- Citation hit: 4/8 (50.0%) [21.5%, 78.5%]
- Citation precision (mean): 0.800
- must_include pass: 6/8 (75.0%) [40.9%, 92.9%]
- must_not_match pass: 8/8 (100.0%) [67.6%, 100.0%]
- Clarify options pass: 0/0 (n/a)
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 5/8 (62.5%) [30.6%, 86.3%]
- Fallback rate: 2/8 (25.0%) [7.1%, 59.1%]
- Attempts (mean): 1.375

### direct

- Kind accuracy: 8/8 (100.0%) [67.6%, 100.0%]
- Citation hit: 8/8 (100.0%) [67.6%, 100.0%]
- Citation precision (mean): 0.812
- must_include pass: 8/8 (100.0%) [67.6%, 100.0%]
- must_not_match pass: 8/8 (100.0%) [67.6%, 100.0%]
- Clarify options pass: 0/0 (n/a)
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 8/8 (100.0%) [67.6%, 100.0%]
- Fallback rate: 0/8 (0.0%) [0.0%, 32.4%]
- Attempts (mean): 1.000

### limits

- Kind accuracy: 7/8 (87.5%) [52.9%, 97.8%]
- Citation hit: 2/3 (66.7%) [20.8%, 93.9%]
- Citation precision (mean): 0.667
- must_include pass: 6/7 (85.7%) [48.7%, 97.4%]
- must_not_match pass: 7/7 (100.0%) [64.6%, 100.0%]
- Clarify options pass: 0/0 (n/a)
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 3/7 (42.9%) [15.8%, 75.0%]
- Fallback rate: 3/8 (37.5%) [13.7%, 69.4%]
- Attempts (mean): 1.571

## By tag

### ascii

- Kind accuracy: 5/6 (83.3%) [43.6%, 97.0%]
- Citation hit: 4/4 (100.0%) [51.0%, 100.0%]
- Citation precision (mean): 0.875
- must_include pass: 4/4 (100.0%) [51.0%, 100.0%]
- must_not_match pass: 4/4 (100.0%) [51.0%, 100.0%]
- Clarify options pass: 1/1 (100.0%) [20.7%, 100.0%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 3/4 (75.0%) [30.1%, 95.4%]
- Fallback rate: 0/6 (0.0%) [0.0%, 39.0%]
- Attempts (mean): 1.250

### colloquial

- Kind accuracy: 5/9 (55.6%) [26.7%, 81.1%]
- Citation hit: 5/9 (55.6%) [26.7%, 81.1%]
- Citation precision (mean): 0.833
- must_include pass: 7/9 (77.8%) [45.3%, 93.7%]
- must_not_match pass: 9/9 (100.0%) [70.1%, 100.0%]
- Clarify options pass: 0/0 (n/a)
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 6/9 (66.7%) [35.4%, 87.9%]
- Fallback rate: 2/9 (22.2%) [6.3%, 54.7%]
- Attempts (mean): 1.333

### cross_collection_trap

- Kind accuracy: 12/14 (85.7%) [60.1%, 96.0%]
- Citation hit: 10/11 (90.9%) [62.3%, 98.4%]
- Citation precision (mean): 0.850
- must_include pass: 13/14 (92.9%) [68.5%, 98.7%]
- must_not_match pass: 14/14 (100.0%) [78.5%, 100.0%]
- Clarify options pass: 0/0 (n/a)
- Follow-up pass: 0/0 (n/a)
- First-attempt validation pass: 10/14 (71.4%) [45.4%, 88.3%]
- Fallback rate: 4/14 (28.6%) [11.7%, 54.6%]
- Attempts (mean): 1.286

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
| generate | 30 | 2456 | 5810 |
| retrieve | 32 | 36 | 289 |
| validate | 30 | 0 | 0 |
| version | 32 | 0 | 489 |
| total | 32 | 2665 | 6117 |

## Failed questions

- os-dev-003 (repeat 1): kind
- clef-dev-004 (repeat 1): citation_hit, must_include
- os-dev-008 (repeat 1): kind, citation_hit, must_include
- os-dev-010 (repeat 1): kind, citation_hit, must_include
- os-dev-011 (repeat 1): kind, citation_hit
- os-dev-012 (repeat 1): kind
- os-dev-014 (repeat 1): kind
- clef-dev-007 (repeat 1): citation_hit
- clef-dev-010 (repeat 1): kind
- clef-dev-011 (repeat 1): kind

