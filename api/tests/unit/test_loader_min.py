from pathlib import Path

from handbook_rag.corpus.chunking import chunk
from handbook_rag.corpus.loader import load_collection

FIXTURES = Path(__file__).parents[1] / "fixtures"


def test_loads_clauses_from_heading_ids() -> None:
    clauses = load_collection(FIXTURES / "mini", "ornek-sirket", "tr")
    by_id = {c.clause_id: c for c in clauses}
    assert set(by_id) == {"bordro/erisim", "bordro/itiraz", "izin/bildirim"}
    c = by_id["bordro/erisim"]
    assert c.doc_id == "bordro" and c.heading == "Bordroya erişim" and "Belgelerim" in c.text
    assert c.family == "bordro/erisim" and c.version is None and c.translation_status == "original"
    assert "{#" not in c.heading and "kurgusal politika" not in c.text


def test_offsets_source_path_and_clause_chunker() -> None:
    root = FIXTURES / "mini"
    clauses = load_collection(root, "ornek-sirket", "tr")
    for c in clauses:
        file_text = (root / "ornek-sirket" / c.source_path).read_text(encoding="utf-8")
        assert file_text[c.start : c.end] == c.text
    c = next(c for c in clauses if c.clause_id == "bordro/itiraz")
    assert c.source_path == "tr/bordro.md" and c.license == "CC-BY-4.0"
    assert c.source_commit is None and c.collection_id == "ornek-sirket" and c.lang == "tr"

    passages = chunk(clauses, "clause")
    assert [p.passage_id for p in passages] == [c.clause_id for c in clauses]
    p = passages[1]
    assert p.clause_ids == (p.clause.clause_id,) and p.chunker == "clause"
    assert p.indexed_text.startswith(f"{p.clause.doc_title}\n{p.clause.heading}\n")
    assert p.indexed_text.endswith(p.clause.text)
    assert (p.start, p.end) == (p.clause.start, p.clause.end)
