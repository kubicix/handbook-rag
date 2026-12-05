# Answer evaluation

- date: 2026-12-05
- commit: e44a959a4dc7d6c8ae2e20ee6bcc107b53d6b2eb
- corpus sha256: a315c6efff57a5a6cb52cd43fe5ea1ca8e5505d8cd2217b09587ad4599e2eb80
- questions sha256 (dev): 837a51642a92ed650f4fc02d61b0ad60735b7a6ce871e023237e17f4ca4fb1fe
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
- questions in split: 32

Counts, rates and intervals use repeat 1 only: n = 32 questions (repeats at temperature 0 are near-duplicates, so pooling would narrow the intervals). Latency is pooled over all 96 rows.

## All questions

- Kind accuracy: 27/32 (84.4%) [68.2%, 93.1%]
- Citation hit: 19/25 (76.0%) [56.6%, 88.5%]
- Citation precision (mean): 0.794
- must_include pass: 23/29 (79.3%) [61.6%, 90.2%]
- must_not_match pass: 29/29 (100.0%) [88.3%, 100.0%]
- Clarify options pass: 2/3 (66.7%) [20.8%, 93.9%]
- Follow-up pass: 3/3 (100.0%) [43.8%, 100.0%]
- First-attempt validation pass: 30/31 (96.8%) [83.8%, 99.4%]
- Fallback rate: 1/32 (3.1%) [0.6%, 15.7%]
- Attempts (mean): 1.032
- Kind accuracy per repeat: r1 27/32, r2 27/32, r3 27/32

## Confusion matrix

Rows: first expected kind. Columns: returned kind.

| expected \ returned | answer | clarify | personal_record | no_basis |
| --- | ---: | ---: | ---: | ---: |
| answer | 16 | 0 | 0 | 3 |
| clarify | 1 | 3 | 0 | 1 |
| personal_record | 0 | 0 | 4 | 0 |
| no_basis | 0 | 0 | 0 | 4 |

## By collection

### clef

- Kind accuracy: 14/16 (87.5%) [64.0%, 96.5%]
- Citation hit: 10/13 (76.9%) [49.7%, 91.8%]
- Citation precision (mean): 0.681
- must_include pass: 12/15 (80.0%) [54.8%, 93.0%]
- must_not_match pass: 15/15 (100.0%) [79.6%, 100.0%]
- Clarify options pass: 0/1 (0.0%) [0.0%, 79.3%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 15/16 (93.8%) [71.7%, 98.9%]
- Fallback rate: 1/16 (6.2%) [1.1%, 28.3%]
- Attempts (mean): 1.062

### ornek-sirket

- Kind accuracy: 13/16 (81.2%) [57.0%, 93.4%]
- Citation hit: 9/12 (75.0%) [46.8%, 91.1%]
- Citation precision (mean): 0.944
- must_include pass: 11/14 (78.6%) [52.4%, 92.4%]
- must_not_match pass: 14/14 (100.0%) [78.5%, 100.0%]
- Clarify options pass: 2/2 (100.0%) [34.2%, 100.0%]
- Follow-up pass: 2/2 (100.0%) [34.2%, 100.0%]
- First-attempt validation pass: 15/15 (100.0%) [79.6%, 100.0%]
- Fallback rate: 0/16 (0.0%) [0.0%, 19.4%]
- Attempts (mean): 1.000

## By family

### ambiguous

- Kind accuracy: 6/8 (75.0%) [40.9%, 92.9%]
- Citation hit: 4/5 (80.0%) [37.6%, 96.4%]
- Citation precision (mean): 0.625
- must_include pass: 5/5 (100.0%) [56.6%, 100.0%]
- must_not_match pass: 5/5 (100.0%) [56.6%, 100.0%]
- Clarify options pass: 2/3 (66.7%) [20.8%, 93.9%]
- Follow-up pass: 3/3 (100.0%) [43.8%, 100.0%]
- First-attempt validation pass: 7/7 (100.0%) [64.6%, 100.0%]
- Fallback rate: 0/8 (0.0%) [0.0%, 32.4%]
- Attempts (mean): 1.000

### colloquial

- Kind accuracy: 6/8 (75.0%) [40.9%, 92.9%]
- Citation hit: 4/8 (50.0%) [21.5%, 78.5%]
- Citation precision (mean): 0.667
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
- Citation precision (mean): 0.881
- must_include pass: 7/8 (87.5%) [52.9%, 97.8%]
- must_not_match pass: 8/8 (100.0%) [67.6%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 7/8 (87.5%) [52.9%, 97.8%]
- Fallback rate: 1/8 (12.5%) [2.2%, 47.1%]
- Attempts (mean): 1.125

### limits

- Kind accuracy: 8/8 (100.0%) [67.6%, 100.0%]
- Citation hit: 4/4 (100.0%) [51.0%, 100.0%]
- Citation precision (mean): 1.000
- must_include pass: 8/8 (100.0%) [67.6%, 100.0%]
- must_not_match pass: 8/8 (100.0%) [67.6%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 8/8 (100.0%) [67.6%, 100.0%]
- Fallback rate: 0/8 (0.0%) [0.0%, 32.4%]
- Attempts (mean): 1.000

## By tag

### ascii

- Kind accuracy: 4/6 (66.7%) [30.0%, 90.3%]
- Citation hit: 2/5 (40.0%) [11.8%, 76.9%]
- Citation precision (mean): 0.667
- must_include pass: 2/5 (40.0%) [11.8%, 76.9%]
- must_not_match pass: 5/5 (100.0%) [56.6%, 100.0%]
- Clarify options pass: 1/1 (100.0%) [20.7%, 100.0%]
- Follow-up pass: 1/1 (100.0%) [20.7%, 100.0%]
- First-attempt validation pass: 4/5 (80.0%) [37.6%, 96.4%]
- Fallback rate: 1/6 (16.7%) [3.0%, 56.4%]
- Attempts (mean): 1.200

### colloquial

- Kind accuracy: 6/9 (66.7%) [35.4%, 87.9%]
- Citation hit: 4/9 (44.4%) [18.9%, 73.3%]
- Citation precision (mean): 0.667
- must_include pass: 4/9 (44.4%) [18.9%, 73.3%]
- must_not_match pass: 9/9 (100.0%) [70.1%, 100.0%]
- Clarify options pass: 0/0 (0.0%) [0.0%, 0.0%]
- Follow-up pass: 0/0 (0.0%) [0.0%, 0.0%]
- First-attempt validation pass: 9/9 (100.0%) [70.1%, 100.0%]
- Fallback rate: 0/9 (0.0%) [0.0%, 29.9%]
- Attempts (mean): 1.000

### cross_collection_trap

- Kind accuracy: 13/14 (92.9%) [68.5%, 98.7%]
- Citation hit: 10/11 (90.9%) [62.3%, 98.4%]
- Citation precision (mean): 0.742
- must_include pass: 13/14 (92.9%) [68.5%, 98.7%]
- must_not_match pass: 14/14 (100.0%) [78.5%, 100.0%]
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
| generate | 93 | 2513 | 4412 |
| retrieve | 96 | 23 | 52 |
| validate | 93 | 0 | 0 |
| version | 96 | 0 | 468 |
| total | 96 | 2473 | 4432 |

## Failed questions

- os-dev-003 (repeat 1): kind, citation_hit
- os-dev-008 (repeat 1): must_include
- os-dev-009 (repeat 1): kind, citation_hit, must_include
- os-dev-011 (repeat 1): kind, citation_hit, must_include
- clef-dev-006 (repeat 1): kind, citation_hit, must_include
- clef-dev-007 (repeat 1): citation_hit, must_include
- clef-dev-009 (repeat 1): citation_hit, must_include
- clef-dev-010 (repeat 1): kind
- clef-dev-011 (repeat 1): clarify

