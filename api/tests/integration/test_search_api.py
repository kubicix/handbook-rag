from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from elasticsearch import AsyncElasticsearch
from httpx import ASGITransport, AsyncClient

from handbook_rag.api.app import create_app
from handbook_rag.config import Settings

DATA = Path(__file__).parents[3] / "data" / "collections"


@pytest.fixture
async def client(
    indexed: tuple[AsyncElasticsearch, Settings],
) -> AsyncIterator[AsyncClient]:
    """The app over the real corpus index that `indexed` built (stub embedder)."""
    _, settings = indexed
    async with AsyncClient(transport=ASGITransport(create_app(settings)), base_url="http://t") as c:
        yield c


@pytest.mark.integration
async def test_collections_endpoint(client: AsyncClient) -> None:
    body = (await client.get("/api/collections")).json()
    assert [c["id"] for c in body] == ["clef", "ornek-sirket"]
    assert body[1]["kind"] == "fictional" and len(body[1]["sample_questions"]) == 4


@pytest.mark.integration
async def test_compare_returns_three_rankings(client: AsyncClient) -> None:
    r = await client.post(
        "/api/search/compare",
        json={"collection_id": "ornek-sirket", "question": "Promosyon ne zaman?"},
    )
    body = r.json()
    assert r.status_code == 200 and len(body["dense"]) == 3 == len(body["hybrid"])
    assert 0 <= len(body["bm25"]) <= 3  # BM25 returns only passages that match a term
    assert body["hybrid"][0]["rank"] == 1 and "heading" in body["hybrid"][0]
    assert set(body["timings_ms"]) == {"embed_and_search", "total"}


@pytest.mark.integration
async def test_compare_unknown_collection_is_404(client: AsyncClient) -> None:
    r = await client.post("/api/search/compare", json={"collection_id": "nope", "question": "x"})
    assert r.status_code == 404 and r.json()["code"] == "unknown_collection"


@pytest.mark.integration
async def test_clause_endpoint(client: AsyncClient) -> None:
    r = await client.get("/api/clauses/clef/vacation-sick/vacation")
    body = r.json()
    assert body["original"]["lang"] == "en" and body["license"] == "CC0-1.0"
    assert body["source_url"].startswith("https://github.com/clef/handbook/blob/a9a576eb")
    assert "Vacation%20and%20Sick%20Leave.md" in body["source_url"]
    assert len(body["document"]) == 4
    r = await client.get("/api/clauses/ornek-sirket/yok/yok")
    assert r.status_code == 404 and r.json()["code"] == "unknown_clause"
    unknown = await client.get("/api/clauses/nope/a/b")
    assert unknown.json()["code"] == "unknown_collection"
    ornek = (await client.get("/api/clauses/ornek-sirket/bordro/erisim")).json()
    assert ornek["source_url"] is None and ornek["original"] is None


@pytest.mark.integration
@pytest.mark.parametrize(
    "payload",
    [
        {"collection_id": "clef", "question": ""},
        {"collection_id": "clef", "question": "x" * 501},
        {"collection_id": "clef", "question": "x", "top_n": 11},
    ],
)
async def test_compare_rejects_bad_input(client: AsyncClient, payload: dict[str, object]) -> None:
    r = await client.post("/api/search/compare", json=payload)
    assert r.status_code == 422 and r.json()["code"] == "invalid_request"
