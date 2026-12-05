# Answer evaluation

- date: 2026-12-05
- commit: f2ef9b0e5e008d32db2d399fd422cff1456090ca
- corpus sha256: a315c6efff57a5a6cb52cd43fe5ea1ca8e5505d8cd2217b09587ad4599e2eb80
- questions sha256 (dev): 837a51642a92ed650f4fc02d61b0ad60735b7a6ce871e023237e17f4ca4fb1fe
- embedding model: bge-m3:567m (7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab)
- generation model: qwen3:14b (bdbd181c33f2ed1b31c972991882db3cf4d192569092138a7d29e973cd9debe8)
- prompt version: p4
- hardware: Ryzen 5 7500F, 32 GB, RTX 4070 SUPER 12 GB, Windows 11, Docker Desktop WSL2
- repeats: 1
- retrieval_method: hybrid
- k_context: 5
- candidate_depth: 20
- chunker: fixed
- questions in split: 32

Counts, rates and intervals use repeat 1 only: n = 32 questions (repeats at temperature 0 are near-duplicates, so pooling would narrow the intervals). Latency is pooled over all 32 rows.

## All questions

- Kind accuracy: 21/32 (65.6%) [48.3%, 79.6%]
- Citation hit: 15/25 (60.0%) [40.7%, 76.6%]
- Citation precision (mean): 0.863
- must_include pass: 22/29 (75.9%) [57.9%, 87.8%]
- must_not_match pass: 28/29 (96.6%) [82.8%, 99.4%]
- Clarify options pass: 2/2 (100.0%) [34.2%, 100.0%]
- Follow-up pass: 2/2 (100.0%) [34.2%, 100.0%]
- First-attempt validation pass: 19/30 (63.3%) [45.5%, 78.1%]
- Fallback rate: 8/32 (25.0%) [13.3%, 42.1%]
- Attempts (mean): 1.367
- Kind accuracy per repeat: r1 21/32

## Confusion matrix

Rows: first expected kind. Columns: returned kind.

| expected \ returned | answer | clarify | personal_record | no_basis |
| --- | ---: | ---: | ---: | ---: |
| answer | 13 | 1 | 0 | 5 |
| clarify | 3 | 1 | 0 | 1 |
| personal_record | 0 | 1 | 3 | 0 |
| no_basis | 1 | 0 | 0 | 3 |

## By collection

### clef

- Kind accuracy: 11/16 (68.8%) [44.4%, 85.8%]
- Citation hit: 9/14 (64.3%) [38.8%, 83.7%]
- Citation precision (mean): 0.867
- must_include pass: 12/16 (75.0%) [50.5%, 89.8%]
- must_not_match pass: 16/16 (100.0%) [80.6%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 11/16 (68.8%) [44.4%, 85.8%]
- Fallback rate: 5/16 (31.2%) [14.2%, 55.6%]
- Attempts (mean): 1.312

### ornek-sirket

- Kind accuracy: 10/16 (62.5%) [38.6%, 81.5%]
- Citation hit: 6/11 (54.5%) [28.0%, 78.7%]
- Citation precision (mean): 0.857
- must_include pass: 10/13 (76.9%) [49.7%, 91.8%]
- must_not_match pass: 12/13 (92.3%) [66.7%, 98.6%]
- Clarify options pass: 2/2 (100.0%) [34.2%, 100.0%]
- Follow-up pass: 2/2 (100.0%) [34.2%, 100.0%]
- First-attempt validation pass: 8/14 (57.1%) [32.6%, 78.6%]
- Fallback rate: 3/16 (18.8%) [6.6%, 43.0%]
- Attempts (mean): 1.429

## By family

### ambiguous

- Kind accuracy: 4/8 (50.0%) [21.5%, 78.5%]
- Citation hit: 5/6 (83.3%) [43.6%, 97.0%]
- Citation precision (mean): 1.000
- must_include pass: 6/6 (100.0%) [61.0%, 100.0%]
- must_not_match pass: 6/6 (100.0%) [61.0%, 100.0%]
- Clarify options pass: 2/2 (100.0%) [34.2%, 100.0%]
- Follow-up pass: 2/2 (100.0%) [34.2%, 100.0%]
- First-attempt validation pass: 5/6 (83.3%) [43.6%, 97.0%]
- Fallback rate: 1/8 (12.5%) [2.2%, 47.1%]
- Attempts (mean): 1.167

### colloquial

- Kind accuracy: 4/8 (50.0%) [21.5%, 78.5%]
- Citation hit: 2/8 (25.0%) [7.1%, 59.1%]
- Citation precision (mean): 0.500
- must_include pass: 3/8 (37.5%) [13.7%, 69.4%]
- must_not_match pass: 8/8 (100.0%) [67.6%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 3/8 (37.5%) [13.7%, 69.4%]
- Fallback rate: 3/8 (37.5%) [13.7%, 69.4%]
- Attempts (mean): 1.625

### direct

- Kind accuracy: 7/8 (87.5%) [52.9%, 97.8%]
- Citation hit: 7/8 (87.5%) [52.9%, 97.8%]
- Citation precision (mean): 0.952
- must_include pass: 7/8 (87.5%) [52.9%, 97.8%]
- must_not_match pass: 8/8 (100.0%) [67.6%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 7/8 (87.5%) [52.9%, 97.8%]
- Fallback rate: 1/8 (12.5%) [2.2%, 47.1%]
- Attempts (mean): 1.125

### limits

- Kind accuracy: 6/8 (75.0%) [40.9%, 92.9%]
- Citation hit: 1/3 (33.3%) [6.1%, 79.2%]
- Citation precision (mean): 1.000
- must_include pass: 6/7 (85.7%) [48.7%, 97.4%]
- must_not_match pass: 6/7 (85.7%) [48.7%, 97.4%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 4/8 (50.0%) [21.5%, 78.5%]
- Fallback rate: 3/8 (37.5%) [13.7%, 69.4%]
- Attempts (mean): 1.500

## By tag

### ascii

- Kind accuracy: 3/6 (50.0%) [18.8%, 81.2%]
- Citation hit: 1/5 (20.0%) [3.6%, 62.4%]
- Citation precision (mean): 1.000
- must_include pass: 2/5 (40.0%) [11.8%, 76.9%]
- must_not_match pass: 5/5 (100.0%) [56.6%, 100.0%]
- Clarify options pass: 1/1 (100.0%) [20.7%, 100.0%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 2/5 (40.0%) [11.8%, 76.9%]
- Fallback rate: 3/6 (50.0%) [18.8%, 81.2%]
- Attempts (mean): 1.600

### colloquial

- Kind accuracy: 4/9 (44.4%) [18.9%, 73.3%]
- Citation hit: 2/9 (22.2%) [6.3%, 54.7%]
- Citation precision (mean): 0.500
- must_include pass: 4/9 (44.4%) [18.9%, 73.3%]
- must_not_match pass: 9/9 (100.0%) [70.1%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 3/9 (33.3%) [12.1%, 64.6%]
- Fallback rate: 4/9 (44.4%) [18.9%, 73.3%]
- Attempts (mean): 1.667

### cross_collection_trap

- Kind accuracy: 11/14 (78.6%) [52.4%, 92.4%]
- Citation hit: 9/11 (81.8%) [52.3%, 94.9%]
- Citation precision (mean): 0.963
- must_include pass: 13/14 (92.9%) [68.5%, 98.7%]
- must_not_match pass: 14/14 (100.0%) [78.5%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 9/14 (64.3%) [38.8%, 83.7%]
- Fallback rate: 5/14 (35.7%) [16.3%, 61.2%]
- Attempts (mean): 1.357

### lexical_trap

- Kind accuracy: 0/1 (0.0%) [0.0%, 79.3%]
- Citation hit: 1/1 (100.0%) [20.7%, 100.0%]
- Citation precision (mean): 1.000
- must_include pass: 1/1 (100.0%) [20.7%, 100.0%]
- must_not_match pass: 1/1 (100.0%) [20.7%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 1/1 (100.0%) [20.7%, 100.0%]
- Fallback rate: 0/1 (0.0%) [0.0%, 79.3%]
- Attempts (mean): 1.000

### versioned

- Kind accuracy: 4/4 (100.0%) [51.0%, 100.0%]
- Citation hit: 2/2 (100.0%) [34.2%, 100.0%]
- Citation precision (mean): 1.000
- must_include pass: 2/2 (100.0%) [34.2%, 100.0%]
- must_not_match pass: 2/2 (100.0%) [34.2%, 100.0%]
- Clarify options pass: 2/2 (100.0%) [34.2%, 100.0%]
- Follow-up pass: 2/2 (100.0%) [34.2%, 100.0%]
- First-attempt validation pass: 2/2 (100.0%) [34.2%, 100.0%]
- Fallback rate: 0/4 (0.0%) [0.0%, 49.0%]
- Attempts (mean): 1.000

## Same kind in every repeat

32/32 (100.0%) [89.3%, 100.0%]

## Latency (ms)

| stage | n | p50 | p95 |
| --- | ---: | ---: | ---: |
| generate | 30 | 3136 | 7120 |
| retrieve | 32 | 30 | 376 |
| validate | 30 | 0 | 1 |
| version | 32 | 0 | 431 |
| total | 32 | 3584 | 7145 |

## Failed questions

- os-dev-002 (repeat 1): kind
- os-dev-003 (repeat 1): kind, citation_hit
- clef-dev-003 (repeat 1): kind, citation_hit
- clef-dev-004 (repeat 1): citation_hit, must_include
- os-dev-008 (repeat 1): kind, citation_hit, must_include
- os-dev-009 (repeat 1): kind, citation_hit, must_include
- os-dev-011 (repeat 1): citation_hit, must_include
- os-dev-012 (repeat 1): kind
- os-dev-014 (repeat 1): citation_hit
- os-dev-016 (repeat 1): kind, must_not_match
- clef-dev-006 (repeat 1): kind, citation_hit, must_include
- clef-dev-007 (repeat 1): citation_hit, must_include
- clef-dev-009 (repeat 1): kind, citation_hit, must_include
- clef-dev-010 (repeat 1): kind
- clef-dev-011 (repeat 1): kind

