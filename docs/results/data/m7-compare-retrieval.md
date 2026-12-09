# M7 retrieval: English questions against the Turkish M2 runs

Rendered on 2026-12-09 from `api/` with `uv run handbook-rag eval compare --a <Turkish M2 file> --b <English M7 file> --method <method> --pair-by-id`. Each block below is the command output, unchanged except that its heading is one level lower. The run headers (commit, corpus hash, question-file hash, models) are in the four input files named in each block.

### Comparison: dense, Hit@3

- a: m2-dev-bge-fixed.json (lang: tr, chunker: fixed, depth: 10, candidate_depth: 20, question language: tr, embedding: bge-m3:567m)
- b: m7-dev-en-retrieval.json (lang: tr, chunker: fixed, depth: 10, candidate_depth: 20, question language: en, embedding: bge-m3:567m)

paired by question ID across question files

Hit@3 a: 23/28, b: 25/28
paired (only a / only b / same): 0 / 2 / 26
net wins: b +2
separated: no

### Comparison: hybrid, Hit@3

- a: m2-dev-bge-fixed.json (lang: tr, chunker: fixed, depth: 10, candidate_depth: 20, question language: tr, embedding: bge-m3:567m)
- b: m7-dev-en-retrieval.json (lang: tr, chunker: fixed, depth: 10, candidate_depth: 20, question language: en, embedding: bge-m3:567m)

paired by question ID across question files

Hit@3 a: 23/28, b: 21/28
paired (only a / only b / same): 4 / 2 / 22
net wins: a +2
separated: no

### Comparison: dense, Hit@3

- a: m2-test-bge-fixed.json (lang: tr, chunker: fixed, depth: 10, candidate_depth: 20, question language: tr, embedding: bge-m3:567m)
- b: m7-test-en-retrieval.json (lang: tr, chunker: fixed, depth: 10, candidate_depth: 20, question language: en, embedding: bge-m3:567m)

paired by question ID across question files

Hit@3 a: 77/84, b: 78/84
paired (only a / only b / same): 2 / 3 / 79
net wins: b +1
separated: no

### Comparison: hybrid, Hit@3

- a: m2-test-bge-fixed.json (lang: tr, chunker: fixed, depth: 10, candidate_depth: 20, question language: tr, embedding: bge-m3:567m)
- b: m7-test-en-retrieval.json (lang: tr, chunker: fixed, depth: 10, candidate_depth: 20, question language: en, embedding: bge-m3:567m)

paired by question ID across question files

Hit@3 a: 70/84, b: 53/84
paired (only a / only b / same): 23 / 6 / 55
net wins: a +17
separated: yes
