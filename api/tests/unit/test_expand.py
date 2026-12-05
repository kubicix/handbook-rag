from datetime import date
from pathlib import Path

from handbook_rag.answer.expand import expand_to_clauses
from handbook_rag.corpus.store import CorpusStore
from handbook_rag.retrieval.service import Hit

DATA = Path(__file__).parents[3] / "data" / "collections"


def window(passage_id: str, clause_ids: list[str], rank: int) -> Hit:
    return Hit(
        rank=rank,
        passage_id=passage_id,
        clause_ids=clause_ids,
        score=1.0 / rank,
        doc_id=passage_id.split("#")[0],
        doc_title="placeholder",
        heading="placeholder",
        text="placeholder",
        version=None,
        valid_from=None,
        valid_to=None,
        validity_basis=None,
        basis_question=None,
    )


def test_expand_keeps_rank_order_and_drops_duplicates() -> None:
    store = CorpusStore(DATA)
    hits = [
        window("bordro#f0", ["bordro/erisim", "bordro/odeme-gunu"], rank=1),
        window("bordro#f1", ["bordro/odeme-gunu", "bordro/itiraz"], rank=2),
    ]
    out = expand_to_clauses(hits, store, "ornek-sirket")
    assert [h.passage_id for h in out] == [
        "bordro/erisim",
        "bordro/odeme-gunu",
        "bordro/itiraz",
    ]
    assert [h.rank for h in out] == [1, 2, 3] and out[0].clause_ids == ["bordro/erisim"]
    clause = store.clause("ornek-sirket", "bordro/erisim")
    assert clause is not None and out[0].text == clause.text
    assert out[0].score == 1.0 and out[2].score == 0.5


def test_expand_reads_validity_from_the_clause() -> None:
    hits = [window("egitim#f1", ["egitim/2026/limit"], rank=1)]
    out = expand_to_clauses(hits, CorpusStore(DATA), "ornek-sirket")
    assert out[0].version == "2026" and out[0].valid_from == date(2026, 1, 1)


def test_expand_only_keeps_the_chosen_clauses() -> None:
    hits = [window("bordro#f0", ["bordro/erisim", "bordro/odeme-gunu"], rank=1)]
    out = expand_to_clauses(hits, CorpusStore(DATA), "ornek-sirket", only=["bordro/odeme-gunu"])
    assert [h.passage_id for h in out] == ["bordro/odeme-gunu"]
