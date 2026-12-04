from datetime import date
from pathlib import Path

import pytest

from handbook_rag.corpus.loader import load_collection

DATA = Path(__file__).parents[3] / "data" / "collections"

OS_IDS = {c.clause_id for c in load_collection(DATA, "ornek-sirket", "tr")}


async def top(search, q, **kw):
    hits = await search.search(
        collection_id=kw.pop("c", "ornek-sirket"),
        query=q,
        method="bm25",
        top_n=kw.pop("n", 3),
        **kw,
    )
    return [h.clause_ids[0] for h in hits]


@pytest.mark.integration
async def test_sample_question_finds_its_clause(search):
    assert "bordro/erisim" in await top(search, "Maaş bordromu nereden indirebilirim?")


@pytest.mark.integration
async def test_question_without_diacritics(search):
    assert "bordro/erisim" in await top(search, "maas bordromu nereden indirebilirim")


@pytest.mark.integration
@pytest.mark.parametrize("query", ["yıllık izin", "referans primi", "uzaktan çalışma ekipman"])
async def test_only_the_selected_collection_is_returned(search, query):
    own = set(await top(search, query, n=10))
    clef = set(await top(search, query, n=10, c="clef"))
    assert own and clef
    assert own <= OS_IDS
    assert not clef & OS_IDS


@pytest.mark.integration
@pytest.mark.parametrize(
    "as_of, present, absent",
    [
        (date(2025, 12, 31), "egitim/2025/limit", "egitim/2026/limit"),
        (date(2026, 1, 1), "egitim/2026/limit", "egitim/2025/limit"),
        (date(2025, 1, 1), "egitim/2025/limit", "egitim/2026/limit"),
    ],
)
async def test_as_of_selects_the_version(search, as_of, present, absent):
    ids = await top(search, "eğitim desteği yıllık üst sınır", n=10, as_of=as_of)
    assert present in ids and absent not in ids and "egitim/basvuru" in ids


@pytest.mark.integration
async def test_without_as_of_both_versions_can_appear(search):
    ids = await top(search, "eğitim desteği yıllık üst sınır", n=10)
    assert {"egitim/2025/limit", "egitim/2026/limit"} <= set(ids)


@pytest.mark.integration
async def test_restrict_and_empty_result(search):
    restricted = await top(search, "Promosyon ne zaman?", restrict_clause_ids=["kariyer/terfi"])
    assert set(restricted) == {"kariyer/terfi"}
    assert await top(search, "qqqxyz zzzqqq") == []
