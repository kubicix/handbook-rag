# Publishing checklist

The repository is public at github.com/kubicix/handbook-rag. This list is for the owner and
covers what is left to confirm or add by hand. Tick each item when it is done.

- [ ] Licences are present: `LICENSE` (MIT, code), `data/LICENSE.md` (CC BY 4.0, Örnek Şirket
  documents), `eval/LICENSE.md` (CC BY 4.0, question sets) and
  `data/collections/clef/LICENSE-CC0.txt` (CC0, Clef originals).
- [ ] The repository description reads exactly: "Turkish RAG over employee handbooks: hybrid
  retrieval, cited answers, reproducible evaluation".
- [ ] The topics are set: `rag`, `retrieval-augmented-generation`, `elasticsearch`,
  `hybrid-search`, `fastapi`, `angular`, `ollama`, `llm-evaluation`, `turkish-nlp`.
- [ ] The CI and CodeQL badges at the top of the README render and show a passing run. Both
  point at the workflow files `ci.yml` and `codeql.yml`.
- [ ] The repository is pinned on the GitHub profile.
- [ ] The two-minute demo video is recorded on the live stack and its link is added to the
  README Demo section. It shows a sample question with its source, the date clarification of
  the dated training question, the personal balance question, the compare panel and one trace
  in Grafana. It does not show the "Promosyon" clarification, because the live model does not
  produce it ([M4 results](results/M4-ui.md)).
- [ ] CI is green on `main` after the merge of the `m5-showcase` branch.
- [ ] The history scan is done: gitleaks and a text search over the full history found
  nothing on 2026-12-09. No action is needed unless new commits add secrets.
