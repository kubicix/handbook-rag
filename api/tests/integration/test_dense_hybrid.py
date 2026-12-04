from datetime import date
from pathlib import Path

import pytest

from handbook_rag.corpus.loader import load_collection
from handbook_rag.retrieval.fusion import rrf_fuse

DATA = Path(__file__).parents[3] / "data" / "collections"

OS_IDS = {c.clause_id for c in load_collection(DATA, "ornek-sirket", "tr")}


@pytest.mark.integration
@pytest.mark.parametrize("method", ["dense", "hybrid"])
async def test_filters_hold_for_every_method(search, method):
    hits = await search.search(
        collection_id="ornek-sirket", query="yıllık izin", method=method, top_n=10
    )
    assert hits and {h.clause_ids[0] for h in hits} <= OS_IDS
    clef = await search.search(collection_id="clef", query="yıllık izin", method=method, top_n=10)
    assert clef and not {cid for h in clef for cid in h.clause_ids} & OS_IDS
    dated = await search.search(
        collection_id="ornek-sirket",
        query="eğitim desteği üst sınır",
        method=method,
        top_n=10,
        as_of=date(2025, 6, 1),
    )
    assert "egitim/2026/limit" not in {h.clause_ids[0] for h in dated}


@pytest.mark.integration
async def test_hybrid_is_the_fusion_of_the_two_rankings(search):
    q = {"collection_id": "ornek-sirket", "query": "Maaş bordromu nereden indirebilirim?"}
    bm25 = await search.search(method="bm25", top_n=20, **q)
    dense = await search.search(method="dense", top_n=20, **q)
    hybrid = await search.search(method="hybrid", top_n=5, **q)
    expected = rrf_fuse([[h.passage_id for h in bm25], [h.passage_id for h in dense]])[:5]
    assert [h.passage_id for h in hybrid] == [pid for pid, _ in expected]
    assert [h.rank for h in hybrid] == [1, 2, 3, 4, 5]
    assert [h.score for h in hybrid] == pytest.approx([s for _, s in expected])


@pytest.mark.integration
async def test_search_all_embeds_once(search, counting_embedder):
    out = await search.search_all(collection_id="clef", query="ücretli izin", top_n=3)
    assert set(out) == {"bm25", "dense", "hybrid"} and counting_embedder.calls == 1
