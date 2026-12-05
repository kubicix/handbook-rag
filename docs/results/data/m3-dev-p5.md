# Answer evaluation

- date: 2026-12-05
- commit: fda63af35dc5d726146895fa949b962e7c780ee0
- corpus sha256: a315c6efff57a5a6cb52cd43fe5ea1ca8e5505d8cd2217b09587ad4599e2eb80
- questions sha256 (dev): 837a51642a92ed650f4fc02d61b0ad60735b7a6ce871e023237e17f4ca4fb1fe
- embedding model: bge-m3:567m (7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab)
- generation model: gemma4:12b (4eb23ef187e2c5462566d6a1d3bbbc2f1346d0b4327cbb66d58fffbcc9b2b05c)
- prompt version: p5
- hardware: Ryzen 5 7500F, 32 GB, RTX 4070 SUPER 12 GB, Windows 11, Docker Desktop WSL2
- repeats: 1
- retrieval_method: hybrid
- k_context: 3
- candidate_depth: 20
- chunker: fixed
- questions in split: 32

Counts, rates and intervals use repeat 1 only: n = 32 questions (repeats at temperature 0 are near-duplicates, so pooling would narrow the intervals). Latency is pooled over all 32 rows.

## All questions

- Kind accuracy: 23/32 (71.9%) [54.6%, 84.4%]
- Citation hit: 16/23 (69.6%) [49.1%, 84.4%]
- Citation precision (mean): 0.882
- must_include pass: 20/27 (74.1%) [55.3%, 86.8%]
- must_not_match pass: 27/27 (100.0%) [87.5%, 100.0%]
- Clarify options pass: 2/3 (66.7%) [20.8%, 93.9%]
- Follow-up pass: 3/3 (100.0%) [43.8%, 100.0%]
- First-attempt validation pass: 30/31 (96.8%) [83.8%, 99.4%]
- Fallback rate: 1/32 (3.1%) [0.6%, 15.7%]
- Attempts (mean): 1.032
- Kind accuracy per repeat: r1 23/32

## Confusion matrix

Rows: first expected kind. Columns: returned kind.

| expected \ returned | answer | clarify | personal_record | no_basis |
| --- | ---: | ---: | ---: | ---: |
| answer | 12 | 2 | 0 | 5 |
| clarify | 1 | 3 | 0 | 1 |
| personal_record | 0 | 0 | 4 | 0 |
| no_basis | 0 | 0 | 0 | 4 |

## By collection

### clef

- Kind accuracy: 11/16 (68.8%) [44.4%, 85.8%]
- Citation hit: 8/12 (66.7%) [39.1%, 86.2%]
- Citation precision (mean): 0.833
- must_include pass: 10/14 (71.4%) [45.4%, 88.3%]
- must_not_match pass: 14/14 (100.0%) [78.5%, 100.0%]
- Clarify options pass: 0/1 (0.0%) [0.0%, 79.3%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 15/16 (93.8%) [71.7%, 98.9%]
- Fallback rate: 1/16 (6.2%) [1.1%, 28.3%]
- Attempts (mean): 1.062

### ornek-sirket

- Kind accuracy: 12/16 (75.0%) [50.5%, 89.8%]
- Citation hit: 8/11 (72.7%) [43.4%, 90.3%]
- Citation precision (mean): 0.938
- must_include pass: 10/13 (76.9%) [49.7%, 91.8%]
- must_not_match pass: 13/13 (100.0%) [77.2%, 100.0%]
- Clarify options pass: 2/2 (100.0%) [34.2%, 100.0%]
- Follow-up pass: 2/2 (100.0%) [34.2%, 100.0%]
- First-attempt validation pass: 15/15 (100.0%) [79.6%, 100.0%]
- Fallback rate: 0/16 (0.0%) [0.0%, 19.4%]
- Attempts (mean): 1.000

## By family

### ambiguous

- Kind accuracy: 6/8 (75.0%) [40.9%, 92.9%]
- Citation hit: 4/5 (80.0%) [37.6%, 96.4%]
- Citation precision (mean): 0.750
- must_include pass: 5/5 (100.0%) [56.6%, 100.0%]
- must_not_match pass: 5/5 (100.0%) [56.6%, 100.0%]
- Clarify options pass: 2/3 (66.7%) [20.8%, 93.9%]
- Follow-up pass: 3/3 (100.0%) [43.8%, 100.0%]
- First-attempt validation pass: 7/7 (100.0%) [64.6%, 100.0%]
- Fallback rate: 0/8 (0.0%) [0.0%, 32.4%]
- Attempts (mean): 1.000

### colloquial

- Kind accuracy: 3/8 (37.5%) [13.7%, 69.4%]
- Citation hit: 3/7 (42.9%) [15.8%, 75.0%]
- Citation precision (mean): 1.000
- must_include pass: 2/7 (28.6%) [8.2%, 64.1%]
- must_not_match pass: 7/7 (100.0%) [64.6%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 8/8 (100.0%) [67.6%, 100.0%]
- Fallback rate: 0/8 (0.0%) [0.0%, 32.4%]
- Attempts (mean): 1.000

### direct

- Kind accuracy: 6/8 (75.0%) [40.9%, 92.9%]
- Citation hit: 6/7 (85.7%) [48.7%, 97.4%]
- Citation precision (mean): 1.000
- must_include pass: 6/7 (85.7%) [48.7%, 97.4%]
- must_not_match pass: 7/7 (100.0%) [64.6%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 7/8 (87.5%) [52.9%, 97.8%]
- Fallback rate: 1/8 (12.5%) [2.2%, 47.1%]
- Attempts (mean): 1.125

### limits

- Kind accuracy: 8/8 (100.0%) [67.6%, 100.0%]
- Citation hit: 3/4 (75.0%) [30.1%, 95.4%]
- Citation precision (mean): 0.750
- must_include pass: 7/8 (87.5%) [52.9%, 97.8%]
- must_not_match pass: 8/8 (100.0%) [67.6%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 8/8 (100.0%) [67.6%, 100.0%]
- Fallback rate: 0/8 (0.0%) [0.0%, 32.4%]
- Attempts (mean): 1.000

## By tag

### ascii

- Kind accuracy: 3/6 (50.0%) [18.8%, 81.2%]
- Citation hit: 2/5 (40.0%) [11.8%, 76.9%]
- Citation precision (mean): 1.000
- must_include pass: 2/5 (40.0%) [11.8%, 76.9%]
- must_not_match pass: 5/5 (100.0%) [56.6%, 100.0%]
- Clarify options pass: 1/1 (100.0%) [20.7%, 100.0%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 4/5 (80.0%) [37.6%, 96.4%]
- Fallback rate: 1/6 (16.7%) [3.0%, 56.4%]
- Attempts (mean): 1.200

### colloquial

- Kind accuracy: 3/9 (33.3%) [12.1%, 64.6%]
- Citation hit: 3/8 (37.5%) [13.7%, 69.4%]
- Citation precision (mean): 1.000
- must_include pass: 3/8 (37.5%) [13.7%, 69.4%]
- must_not_match pass: 8/8 (100.0%) [67.6%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 9/9 (100.0%) [70.1%, 100.0%]
- Fallback rate: 0/9 (0.0%) [0.0%, 29.9%]
- Attempts (mean): 1.000

### cross_collection_trap

- Kind accuracy: 10/14 (71.4%) [45.4%, 88.3%]
- Citation hit: 8/9 (88.9%) [56.5%, 98.0%]
- Citation precision (mean): 0.938
- must_include pass: 11/12 (91.7%) [64.6%, 98.5%]
- must_not_match pass: 12/12 (100.0%) [75.7%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 14/14 (100.0%) [78.5%, 100.0%]
- Fallback rate: 0/14 (0.0%) [0.0%, 21.5%]
- Attempts (mean): 1.000

### lexical_trap

- Kind accuracy: 1/1 (100.0%) [20.7%, 100.0%]
- Citation hit: 0/0 (0.0%) [0.0%, 0.0%]
- Citation precision (mean): n/a
- must_include pass: 0/0 (0.0%) [0.0%, 0.0%]
- must_not_match pass: 0/0 (0.0%) [0.0%, 0.0%]
- Clarify options pass: 1/1 (100.0%) [20.7%, 100.0%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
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
| generate | 31 | 2212 | 3581 |
| retrieve | 32 | 23 | 52 |
| validate | 31 | 0 | 0 |
| version | 32 | 0 | 501 |
| total | 32 | 2239 | 3611 |

## Failed questions

- os-dev-003 (repeat 1): kind, citation_hit
- clef-dev-002 (repeat 1): kind
- clef-dev-004 (repeat 1): citation_hit, must_include
- os-dev-008 (repeat 1): must_include
- os-dev-009 (repeat 1): kind, citation_hit, must_include
- os-dev-010 (repeat 1): kind
- os-dev-011 (repeat 1): kind, citation_hit, must_include
- clef-dev-006 (repeat 1): kind, citation_hit, must_include
- clef-dev-007 (repeat 1): kind, citation_hit, must_include
- clef-dev-009 (repeat 1): kind, citation_hit, must_include
- clef-dev-010 (repeat 1): kind
- clef-dev-011 (repeat 1): clarify

