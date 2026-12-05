from pathlib import Path

from handbook_rag.corpus.chunking import chunk
from handbook_rag.corpus.loader import load_collection
from handbook_rag.index.indexer import _document

DATA = Path(__file__).parents[3] / "data" / "collections"


def test_fixed_window_body_is_the_window_text() -> None:
    p = next(
        p
        for p in chunk(load_collection(DATA, "ornek-sirket", "tr"), "fixed")
        if len(p.clause_ids) > 1
    )
    body = _document(p, [0.0])["body"]
    assert body == p.indexed_text.split("\n", 1)[1]
    assert not body.startswith(p.clause.doc_title + "\n")


def test_clause_body_is_unchanged() -> None:
    p = chunk(load_collection(DATA, "ornek-sirket", "tr"), "clause")[0]
    assert _document(p, [0.0])["body"] == p.clause.text
