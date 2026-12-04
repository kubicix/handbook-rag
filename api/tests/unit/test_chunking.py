from pathlib import Path

import pytest

from handbook_rag.corpus.chunking import chunk
from handbook_rag.corpus.loader import load_collection
from handbook_rag.corpus.model import Clause

DATA = Path(__file__).parents[3] / "data" / "collections"


def make_doc(texts: list[str]) -> list[Clause]:
    """Clauses d/1, d/2, ... of one document "d"."""
    return [
        Clause(
            collection_id="c",
            clause_id=f"d/{i}",
            doc_id="d",
            doc_title="Başlık",
            heading=f"Madde {i}",
            lang="tr",
            text=text,
            family=f"d/{i}",
            version=None,
            valid_from=None,
            valid_to=None,
            validity_basis=None,
            basis_question=None,
            source_path="tr/d.md",
            source_commit=None,
            license="CC-BY-4.0",
            translation_status="original",
            start=0,
            end=len(text),
        )
        for i, text in enumerate(texts, start=1)
    ]


def test_clause_chunker_is_one_to_one():
    clauses = load_collection(DATA, "ornek-sirket", "tr")
    passages = chunk(clauses, "clause")
    assert [p.passage_id for p in passages] == [c.clause_id for c in clauses]
    assert all(p.clause_ids == (p.passage_id,) for p in passages)
    assert passages[0].indexed_text.startswith(clauses[0].doc_title + "\n" + clauses[0].heading)


def test_fixed_chunker_windows_and_overlap():
    passages = [p for p in chunk(make_doc(texts=["a" * 300, "b" * 300, "c" * 300]), "fixed")]
    assert all(len(p.indexed_text.split("\n", 1)[1]) <= 400 for p in passages)
    assert passages[1].start == passages[0].start + 320
    assert passages[0].clause_ids == ("d/1", "d/2")  # 300 chars of clause 1, 98 of clause 2
    assert {cid for p in passages for cid in p.clause_ids} == {"d/1", "d/2", "d/3"}


def test_fixed_chunker_keeps_short_clause_inside_a_window():
    passages = chunk(make_doc(texts=["x" * 500, "kısa", "y" * 500]), "fixed")
    assert any("d/2" in p.clause_ids for p in passages)


def test_every_real_clause_is_reachable_with_both_chunkers():
    for cid in ("clef", "ornek-sirket"):
        clauses = load_collection(DATA, cid, "tr")
        for name in ("clause", "fixed"):
            covered = {c for p in chunk(clauses, name) for c in p.clause_ids}
            assert covered == {c.clause_id for c in clauses}


def test_fixed_chunker_rejects_invalid_overlap():
    clauses = make_doc(texts=["a" * 100])
    for size, overlap in ((400, 400), (400, -1), (100, 150)):
        with pytest.raises(ValueError):
            chunk(clauses, "fixed", size=size, overlap=overlap)


def test_window_clause_ids_follow_the_fifty_character_rule():
    # joined: clause 1 spans 0-60, clause 2 spans 62-262, clause 3 spans 264-324.
    passages = chunk(make_doc(texts=["a" * 60, "b" * 200, "c" * 60]), "fixed", size=100, overlap=0)
    by_start = {p.start: p for p in passages}
    # Window 0-100: 60 chars of clause 1 and 38 of clause 2 (under 50), so only d/1.
    assert by_start[0].clause_ids == ("d/1",)
    # Window 100-200 lies inside clause 2; window 300-324 holds 24 of clause 3, so it is dropped.
    assert by_start[100].clause_ids == ("d/2",)
    assert 300 not in by_start
    # Window 200-300: 62 chars of clause 2 and 36 of clause 3, so only d/2.
    assert by_start[200].clause_ids == ("d/2",)
    # Clause 3 (60 chars) is cut by windows 200-300 (36) and 300-324 (24): reachable by none.
    assert all("d/3" not in p.clause_ids for p in passages)
    assert [p.passage_id for p in passages] == ["d#f0", "d#f1", "d#f2"]
