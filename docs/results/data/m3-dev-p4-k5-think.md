# Answer evaluation

- date: 2026-12-05
- commit: f2ef9b0e5e008d32db2d399fd422cff1456090ca
- corpus sha256: a315c6efff57a5a6cb52cd43fe5ea1ca8e5505d8cd2217b09587ad4599e2eb80
- questions sha256 (dev): 837a51642a92ed650f4fc02d61b0ad60735b7a6ce871e023237e17f4ca4fb1fe
- embedding model: bge-m3:567m (7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab)
- generation model: gemma4:12b (4eb23ef187e2c5462566d6a1d3bbbc2f1346d0b4327cbb66d58fffbcc9b2b05c)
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

- Kind accuracy: 17/32 (53.1%) [36.4%, 69.1%]
- Citation hit: 11/26 (42.3%) [25.5%, 61.1%]
- Citation precision (mean): 0.909
- must_include pass: 17/30 (56.7%) [39.2%, 72.6%]
- must_not_match pass: 30/30 (100.0%) [88.6%, 100.0%]
- Clarify options pass: 2/2 (100.0%) [34.2%, 100.0%]
- Follow-up pass: 2/2 (100.0%) [34.2%, 100.0%]
- First-attempt validation pass: 12/31 (38.7%) [23.7%, 56.2%]
- Fallback rate: 19/32 (59.4%) [42.3%, 74.5%]
- Attempts (mean): 1.613
- Kind accuracy per repeat: r1 17/32

## Confusion matrix

Rows: first expected kind. Columns: returned kind.

| expected \ returned | answer | clarify | personal_record | no_basis |
| --- | ---: | ---: | ---: | ---: |
| answer | 8 | 0 | 0 | 11 |
| clarify | 0 | 2 | 0 | 3 |
| personal_record | 0 | 0 | 3 | 1 |
| no_basis | 0 | 0 | 0 | 4 |

## By collection

### clef

- Kind accuracy: 7/16 (43.8%) [23.1%, 66.8%]
- Citation hit: 5/14 (35.7%) [16.3%, 61.2%]
- Citation precision (mean): 0.900
- must_include pass: 10/16 (62.5%) [38.6%, 81.5%]
- must_not_match pass: 16/16 (100.0%) [80.6%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 5/16 (31.2%) [14.2%, 55.6%]
- Fallback rate: 11/16 (68.8%) [44.4%, 85.8%]
- Attempts (mean): 1.688

### ornek-sirket

- Kind accuracy: 10/16 (62.5%) [38.6%, 81.5%]
- Citation hit: 6/12 (50.0%) [25.4%, 74.6%]
- Citation precision (mean): 0.917
- must_include pass: 7/14 (50.0%) [26.8%, 73.2%]
- must_not_match pass: 14/14 (100.0%) [78.5%, 100.0%]
- Clarify options pass: 2/2 (100.0%) [34.2%, 100.0%]
- Follow-up pass: 2/2 (100.0%) [34.2%, 100.0%]
- First-attempt validation pass: 7/15 (46.7%) [24.8%, 69.9%]
- Fallback rate: 8/16 (50.0%) [28.0%, 72.0%]
- Attempts (mean): 1.533

## By family

### ambiguous

- Kind accuracy: 4/8 (50.0%) [21.5%, 78.5%]
- Citation hit: 2/6 (33.3%) [9.7%, 70.0%]
- Citation precision (mean): 0.750
- must_include pass: 4/6 (66.7%) [30.0%, 90.3%]
- must_not_match pass: 6/6 (100.0%) [61.0%, 100.0%]
- Clarify options pass: 2/2 (100.0%) [34.2%, 100.0%]
- Follow-up pass: 2/2 (100.0%) [34.2%, 100.0%]
- First-attempt validation pass: 3/7 (42.9%) [15.8%, 75.0%]
- Fallback rate: 4/8 (50.0%) [21.5%, 78.5%]
- Attempts (mean): 1.571

### colloquial

- Kind accuracy: 1/8 (12.5%) [2.2%, 47.1%]
- Citation hit: 1/8 (12.5%) [2.2%, 47.1%]
- Citation precision (mean): 1.000
- must_include pass: 1/8 (12.5%) [2.2%, 47.1%]
- must_not_match pass: 8/8 (100.0%) [67.6%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 1/8 (12.5%) [2.2%, 47.1%]
- Fallback rate: 7/8 (87.5%) [52.9%, 97.8%]
- Attempts (mean): 1.875

### direct

- Kind accuracy: 5/8 (62.5%) [30.6%, 86.3%]
- Citation hit: 5/8 (62.5%) [30.6%, 86.3%]
- Citation precision (mean): 0.900
- must_include pass: 5/8 (62.5%) [30.6%, 86.3%]
- must_not_match pass: 8/8 (100.0%) [67.6%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 5/8 (62.5%) [30.6%, 86.3%]
- Fallback rate: 3/8 (37.5%) [13.7%, 69.4%]
- Attempts (mean): 1.375

### limits

- Kind accuracy: 7/8 (87.5%) [52.9%, 97.8%]
- Citation hit: 3/4 (75.0%) [30.1%, 95.4%]
- Citation precision (mean): 1.000
- must_include pass: 7/8 (87.5%) [52.9%, 97.8%]
- must_not_match pass: 8/8 (100.0%) [67.6%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 3/8 (37.5%) [13.7%, 69.4%]
- Fallback rate: 5/8 (62.5%) [30.6%, 86.3%]
- Attempts (mean): 1.625

## By tag

### ascii

- Kind accuracy: 3/6 (50.0%) [18.8%, 81.2%]
- Citation hit: 2/5 (40.0%) [11.8%, 76.9%]
- Citation precision (mean): 1.000
- must_include pass: 2/5 (40.0%) [11.8%, 76.9%]
- must_not_match pass: 5/5 (100.0%) [56.6%, 100.0%]
- Clarify options pass: 1/1 (100.0%) [20.7%, 100.0%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 2/5 (40.0%) [11.8%, 76.9%]
- Fallback rate: 3/6 (50.0%) [18.8%, 81.2%]
- Attempts (mean): 1.600

### colloquial

- Kind accuracy: 1/9 (11.1%) [2.0%, 43.5%]
- Citation hit: 1/9 (11.1%) [2.0%, 43.5%]
- Citation precision (mean): 1.000
- must_include pass: 2/9 (22.2%) [6.3%, 54.7%]
- must_not_match pass: 9/9 (100.0%) [70.1%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 1/9 (11.1%) [2.0%, 43.5%]
- Fallback rate: 8/9 (88.9%) [56.5%, 98.0%]
- Attempts (mean): 1.889

### cross_collection_trap

- Kind accuracy: 6/14 (42.9%) [21.4%, 67.4%]
- Citation hit: 3/11 (27.3%) [9.7%, 56.6%]
- Citation precision (mean): 0.833
- must_include pass: 8/14 (57.1%) [32.6%, 78.6%]
- must_not_match pass: 14/14 (100.0%) [78.5%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 3/14 (21.4%) [7.6%, 47.6%]
- Fallback rate: 11/14 (78.6%) [52.4%, 92.4%]
- Attempts (mean): 1.786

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
- must_include pass: 2/3 (66.7%) [20.8%, 93.9%]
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
| generate | 31 | 70286 | 111341 |
| retrieve | 32 | 281 | 559 |
| validate | 31 | 0 | 0 |
| version | 32 | 0 | 5094 |
| total | 32 | 67771 | 111621 |

## Failed questions

- os-dev-002 (repeat 1): kind, citation_hit, must_include
- os-dev-003 (repeat 1): kind, citation_hit
- os-dev-004 (repeat 1): must_include
- clef-dev-002 (repeat 1): kind, citation_hit, must_include
- clef-dev-003 (repeat 1): kind, citation_hit
- os-dev-005 (repeat 1): kind, citation_hit, must_include
- os-dev-008 (repeat 1): must_include
- os-dev-009 (repeat 1): kind, citation_hit, must_include
- os-dev-010 (repeat 1): kind, citation_hit, must_include
- os-dev-011 (repeat 1): kind, citation_hit, must_include
- clef-dev-006 (repeat 1): kind, citation_hit, must_include
- clef-dev-007 (repeat 1): kind, citation_hit, must_include
- clef-dev-008 (repeat 1): kind, citation_hit, must_include
- clef-dev-009 (repeat 1): kind, citation_hit, must_include
- clef-dev-010 (repeat 1): kind, citation_hit
- clef-dev-011 (repeat 1): kind, citation_hit
- clef-dev-012 (repeat 1): kind, citation_hit, must_include

