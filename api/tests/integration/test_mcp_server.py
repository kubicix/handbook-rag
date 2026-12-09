import json
from collections.abc import Iterator

import pytest
from elasticsearch import AsyncElasticsearch
from mcp import Client

from handbook_rag.config import Settings
from handbook_rag.corpus.store import CorpusStore
from handbook_rag.llm.factory import make_clients
from handbook_rag.mcp_server import configure, server
from handbook_rag.retrieval.service import SearchService

pytestmark = pytest.mark.integration

QUESTION = "Maaş bordromu nereden indirebilirim?"


@pytest.fixture
def configured(indexed: tuple[AsyncElasticsearch, Settings]) -> Iterator[Settings]:
    es, settings = indexed
    _, embedder = make_clients(settings)
    configure(SearchService(es, embedder, settings), CorpusStore(settings.data_dir), settings)
    yield settings


async def test_server_lists_and_calls_tools(configured: Settings) -> None:
    async with Client(server) as client:
        names = {t.name for t in (await client.list_tools()).tools}
        assert names == {"list_collections", "search_handbook", "get_clause"}
        result = await client.call_tool(
            "search_handbook", {"collection_id": "ornek-sirket", "query": QUESTION}
        )
    assert not result.is_error
    # The stub embedder hashes trigrams, so the dense side does not rank by meaning and the
    # clause may sit below rank 1; any of the returned rows may carry it.
    assert any("bordro/erisim" in c.text for c in result.content)  # type: ignore[union-attr]


async def test_search_rows_are_citable(configured: Settings) -> None:
    async with Client(server) as client:
        result = await client.call_tool(
            "search_handbook", {"collection_id": "ornek-sirket", "query": QUESTION, "top_n": 5}
        )
    rows = [json.loads(c.text) for c in result.content]  # type: ignore[union-attr]
    assert rows and [r["rank"] for r in rows] == list(range(1, len(rows) + 1))
    assert len({r["clause_id"] for r in rows}) == len(rows)
    assert all(r["text"] and r["doc_title"] and r["source_url"] is None for r in rows)


async def test_as_of_keeps_only_clauses_valid_that_day(configured: Settings) -> None:
    async with Client(server) as client:
        result = await client.call_tool(
            "search_handbook",
            {
                "collection_id": "ornek-sirket",
                "query": "eğitim desteği üst sınırı",
                "method": "bm25",
                "top_n": 10,
                "as_of": "2025-12-31",
            },
        )
    ids = [json.loads(c.text)["clause_id"] for c in result.content]  # type: ignore[union-attr]
    assert "egitim/2025/limit" in ids and "egitim/2026/limit" not in ids


async def test_get_clause_through_the_client(configured: Settings) -> None:
    async with Client(server) as client:
        result = await client.call_tool(
            "get_clause", {"collection_id": "ornek-sirket", "clause_id": "egitim/2025/limit"}
        )
        missing = await client.call_tool(
            "get_clause", {"collection_id": "ornek-sirket", "clause_id": "yok/yok"}
        )
    clause = json.loads(result.content[0].text)  # type: ignore[union-attr]
    assert clause["clause_id"] == "egitim/2025/limit" and clause["valid_to"] == "2025-12-31"
    assert "document" not in clause
    assert missing.is_error
    assert "unknown clause 'yok/yok' in collection 'ornek-sirket'" in missing.content[0].text  # type: ignore[union-attr]


async def test_unreachable_elasticsearch_gives_a_readable_error(configured: Settings) -> None:
    _, embedder = make_clients(configured)
    es = AsyncElasticsearch("http://127.0.0.1:1")
    try:
        configure(
            SearchService(es, embedder, configured), CorpusStore(configured.data_dir), configured
        )
        async with Client(server) as client:
            result = await client.call_tool(
                "search_handbook", {"collection_id": "clef", "query": "izin", "method": "bm25"}
            )
    finally:
        await es.close()
    assert result.is_error
    assert "search backend is not reachable" in result.content[0].text  # type: ignore[union-attr]
