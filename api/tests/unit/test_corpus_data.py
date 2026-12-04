from pathlib import Path

from handbook_rag.corpus.loader import load_collection
from handbook_rag.corpus.model import Clause
from handbook_rag.corpus.validate import validate_collection

DATA = Path(__file__).parents[3] / "data" / "collections"


def by_id(clauses: list[Clause]) -> dict[str, Clause]:
    return {c.clause_id: c for c in clauses}


def test_real_collections_validate() -> None:
    for cid in ("clef", "ornek-sirket"):
        assert validate_collection(DATA, cid) == []


def test_pilot_clauses_exist_in_turkish() -> None:
    clef = by_id(load_collection(DATA, "clef", "tr"))
    assert {
        "vacation-sick/vacation",
        "vacation-sick/sick-leave",
        "vacation-sick/reporting",
        "vacation-sick/chronic-illness",
    } <= set(clef)
    assert "1,25" in clef["vacation-sick/vacation"].text
    assert "15" in clef["vacation-sick/vacation"].text
    os_ = by_id(load_collection(DATA, "ornek-sirket", "tr"))
    assert "Belgelerim" in os_["bordro/erisim"].text
    assert "Bordro inceleme" in os_["bordro/itiraz"].text


def test_reviewed_translations_share_ids_with_originals() -> None:
    tr = {
        c.clause_id
        for c in load_collection(DATA, "clef", "tr")
        if c.translation_status == "reviewed"
    }
    en = {c.clause_id for c in load_collection(DATA, "clef", "en")}
    assert tr <= en
