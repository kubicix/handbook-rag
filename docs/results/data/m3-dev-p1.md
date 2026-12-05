# Answer evaluation

- date: 2026-12-05
- commit: 58045817f1ee230423fbb5c800eb2cf536daf9d9
- corpus sha256: a315c6efff57a5a6cb52cd43fe5ea1ca8e5505d8cd2217b09587ad4599e2eb80
- questions sha256 (dev): 837a51642a92ed650f4fc02d61b0ad60735b7a6ce871e023237e17f4ca4fb1fe
- embedding model: bge-m3:567m (7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab)
- generation model: gemma4:12b (4eb23ef187e2c5462566d6a1d3bbbc2f1346d0b4327cbb66d58fffbcc9b2b05c)
- prompt version: p1
- hardware: unknown
- repeats: 1
- retrieval_method: hybrid
- k_context: 3
- candidate_depth: 20
- chunker: fixed
- questions in split: 32

Counts, rates and intervals use repeat 1 only: n = 32 questions (repeats at temperature 0 are near-duplicates, so pooling would narrow the intervals). Latency is pooled over all 32 rows.

## All questions

- Kind accuracy: 21/32 (65.6%) [48.3%, 79.6%]
- Citation hit: 16/27 (59.3%) [40.7%, 75.5%]
- Citation precision (mean): 0.906
- must_include pass: 23/31 (74.2%) [56.8%, 86.3%]
- must_not_match pass: 31/31 (100.0%) [89.0%, 100.0%]
- Clarify options pass: 1/1 (100.0%) [20.7%, 100.0%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 25/31 (80.6%) [63.7%, 90.8%]
- Fallback rate: 5/32 (15.6%) [6.9%, 31.8%]
- Attempts (mean): 1.194
- Kind accuracy per repeat: r1 21/32

## Confusion matrix

Rows: first expected kind. Columns: returned kind.

| expected \ returned | answer | clarify | personal_record | no_basis |
| --- | ---: | ---: | ---: | ---: |
| answer | 14 | 0 | 0 | 5 |
| clarify | 0 | 1 | 0 | 4 |
| personal_record | 1 | 0 | 2 | 1 |
| no_basis | 0 | 0 | 0 | 4 |

## By collection

### clef

- Kind accuracy: 11/16 (68.8%) [44.4%, 85.8%]
- Citation hit: 8/14 (57.1%) [32.6%, 78.6%]
- Citation precision (mean): 0.875
- must_include pass: 12/16 (75.0%) [50.5%, 89.8%]
- must_not_match pass: 16/16 (100.0%) [80.6%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 13/16 (81.2%) [57.0%, 93.4%]
- Fallback rate: 3/16 (18.8%) [6.6%, 43.0%]
- Attempts (mean): 1.188

### ornek-sirket

- Kind accuracy: 10/16 (62.5%) [38.6%, 81.5%]
- Citation hit: 8/13 (61.5%) [35.5%, 82.3%]
- Citation precision (mean): 0.938
- must_include pass: 11/15 (73.3%) [48.0%, 89.1%]
- must_not_match pass: 15/15 (100.0%) [79.6%, 100.0%]
- Clarify options pass: 1/1 (100.0%) [20.7%, 100.0%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 12/15 (80.0%) [54.8%, 93.0%]
- Fallback rate: 2/16 (12.5%) [3.5%, 36.0%]
- Attempts (mean): 1.200

## By family

### ambiguous

- Kind accuracy: 4/8 (50.0%) [21.5%, 78.5%]
- Citation hit: 3/7 (42.9%) [15.8%, 75.0%]
- Citation precision (mean): 0.667
- must_include pass: 7/7 (100.0%) [64.6%, 100.0%]
- must_not_match pass: 7/7 (100.0%) [64.6%, 100.0%]
- Clarify options pass: 1/1 (100.0%) [20.7%, 100.0%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 3/7 (42.9%) [15.8%, 75.0%]
- Fallback rate: 4/8 (50.0%) [21.5%, 78.5%]
- Attempts (mean): 1.571

### colloquial

- Kind accuracy: 4/8 (50.0%) [21.5%, 78.5%]
- Citation hit: 4/8 (50.0%) [21.5%, 78.5%]
- Citation precision (mean): 0.875
- must_include pass: 3/8 (37.5%) [13.7%, 69.4%]
- must_not_match pass: 8/8 (100.0%) [67.6%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 8/8 (100.0%) [67.6%, 100.0%]
- Fallback rate: 0/8 (0.0%) [0.0%, 32.4%]
- Attempts (mean): 1.000

### direct

- Kind accuracy: 7/8 (87.5%) [52.9%, 97.8%]
- Citation hit: 7/8 (87.5%) [52.9%, 97.8%]
- Citation precision (mean): 1.000
- must_include pass: 7/8 (87.5%) [52.9%, 97.8%]
- must_not_match pass: 8/8 (100.0%) [67.6%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 7/8 (87.5%) [52.9%, 97.8%]
- Fallback rate: 1/8 (12.5%) [2.2%, 47.1%]
- Attempts (mean): 1.125

### limits

- Kind accuracy: 6/8 (75.0%) [40.9%, 92.9%]
- Citation hit: 2/4 (50.0%) [15.0%, 85.0%]
- Citation precision (mean): 1.000
- must_include pass: 6/8 (75.0%) [40.9%, 92.9%]
- must_not_match pass: 8/8 (100.0%) [67.6%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 7/8 (87.5%) [52.9%, 97.8%]
- Fallback rate: 0/8 (0.0%) [0.0%, 32.4%]
- Attempts (mean): 1.125

## By tag

### ascii

- Kind accuracy: 2/6 (33.3%) [9.7%, 70.0%]
- Citation hit: 1/5 (20.0%) [3.6%, 62.4%]
- Citation precision (mean): 1.000
- must_include pass: 1/5 (20.0%) [3.6%, 62.4%]
- must_not_match pass: 5/5 (100.0%) [56.6%, 100.0%]
- Clarify options pass: 1/1 (100.0%) [20.7%, 100.0%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 4/5 (80.0%) [37.6%, 96.4%]
- Fallback rate: 1/6 (16.7%) [3.0%, 56.4%]
- Attempts (mean): 1.200

### colloquial

- Kind accuracy: 4/9 (44.4%) [18.9%, 73.3%]
- Citation hit: 4/9 (44.4%) [18.9%, 73.3%]
- Citation precision (mean): 0.875
- must_include pass: 4/9 (44.4%) [18.9%, 73.3%]
- must_not_match pass: 9/9 (100.0%) [70.1%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 8/9 (88.9%) [56.5%, 98.0%]
- Fallback rate: 1/9 (11.1%) [2.0%, 43.5%]
- Attempts (mean): 1.111

### cross_collection_trap

- Kind accuracy: 12/14 (85.7%) [60.1%, 96.0%]
- Citation hit: 9/11 (81.8%) [52.3%, 94.9%]
- Citation precision (mean): 0.889
- must_include pass: 13/14 (92.9%) [68.5%, 98.7%]
- must_not_match pass: 14/14 (100.0%) [78.5%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 13/14 (92.9%) [68.5%, 98.7%]
- Fallback rate: 1/14 (7.1%) [1.3%, 31.5%]
- Attempts (mean): 1.071

### lexical_trap

- Kind accuracy: 0/1 (0.0%) [0.0%, 79.3%]
- Citation hit: 0/1 (0.0%) [0.0%, 79.3%]
- Citation precision (mean): n/a
- must_include pass: 1/1 (100.0%) [20.7%, 100.0%]
- must_not_match pass: 1/1 (100.0%) [20.7%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 0/1 (0.0%) [0.0%, 79.3%]
- Fallback rate: 1/1 (100.0%) [20.7%, 100.0%]
- Attempts (mean): 2.000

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
| generate | 31 | 2395 | 8484 |
| retrieve | 32 | 34 | 369 |
| validate | 31 | 0 | 0 |
| version | 32 | 0 | 533 |
| total | 32 | 2437 | 8784 |

## Failed questions

- os-dev-002 (repeat 1): kind
- os-dev-003 (repeat 1): kind, citation_hit
- clef-dev-004 (repeat 1): citation_hit, must_include
- os-dev-008 (repeat 1): must_include
- os-dev-009 (repeat 1): kind, citation_hit, must_include
- os-dev-011 (repeat 1): kind, citation_hit, must_include
- os-dev-012 (repeat 1): kind, citation_hit
- os-dev-014 (repeat 1): kind, citation_hit, must_include
- clef-dev-006 (repeat 1): kind, citation_hit, must_include
- clef-dev-007 (repeat 1): kind, citation_hit, must_include
- clef-dev-009 (repeat 1): kind, citation_hit, must_include
- clef-dev-010 (repeat 1): kind, citation_hit
- clef-dev-011 (repeat 1): kind, citation_hit

