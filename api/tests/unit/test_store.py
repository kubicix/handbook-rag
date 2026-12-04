from pathlib import Path

from handbook_rag.corpus.store import CorpusStore

DATA = Path(__file__).parents[3] / "data" / "collections"


def test_store_links_reviewed_translation_to_original() -> None:
    store = CorpusStore(DATA)
    tr = store.clause("clef", "vacation-sick/vacation")
    en = store.clause("clef", "vacation-sick/vacation", lang="en")
    assert tr is not None and en is not None
    assert tr.translation_status == "reviewed" and "15 days" in en.text
    assert store.clause("ornek-sirket", "vacation-sick/vacation") is None
    assert [c.clause_id for c in store.document("ornek-sirket", "bordro")][0] == "bordro/erisim"
