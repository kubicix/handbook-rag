from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from elasticsearch import AsyncElasticsearch
from httpx import ASGITransport, AsyncClient

from handbook_rag.answer.prompts import PROMPT_VERSION
from handbook_rag.api.app import create_app
from handbook_rag.cli import ingest
from handbook_rag.config import Settings

DATA = Path(__file__).parents[3] / "data" / "collections"
FIXTURES = Path(__file__).parents[1] / "fixtures"


def stub_settings(es_url: str) -> Settings:
    return Settings(
        _env_file=None,
        es_url=es_url,
        llm_provider="stub",
        k_context=400,
        data_dir=DATA,
        stub_script=FIXTURES / "mini" / "stub_script.json",
    )


@pytest.fixture
async def client(
    es_url: str, indexed: tuple[AsyncElasticsearch, Settings]
) -> AsyncIterator[AsyncClient]:
    """The app in stub mode over the real corpus index that `indexed` built."""
    settings = stub_settings(es_url)
    async with AsyncClient(transport=ASGITransport(create_app(settings)), base_url="http://t") as c:
        yield c


@pytest.mark.integration
async def test_ask_returns_cited_answer(client: AsyncClient) -> None:
    r = await client.post(
        "/api/ask",
        json={"collection_id": "ornek-sirket", "question": "Maaş bordromu nereden indirebilirim?"},
    )
    body = r.json()
    assert r.status_code == 200 and body["kind"] == "answer"
    assert [c["clause_id"] for c in body["citations"]] == ["bordro/erisim"]
    # Real corpus, stub ranking: not a retrieval claim; only checks the passage is wired in.
    # A fixed window can span several clauses, so the clause is looked for inside each passage.
    assert "bordro/erisim" in {c for p in body["passages"] for c in p["clause_ids"]}
    assert (
        body["model"] == "stub"
        and body["prompt_version"] == PROMPT_VERSION
        and "retrieve" in body["timings_ms"]
    )


@pytest.mark.integration
async def test_unknown_collection_is_404_problem(client: AsyncClient) -> None:
    r = await client.post("/api/ask", json={"collection_id": "nope", "question": "x"})
    assert r.status_code == 404 and r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["code"] == "unknown_collection"


@pytest.mark.integration
async def test_health_ready(client: AsyncClient) -> None:
    assert (await client.get("/api/health/live")).status_code == 200
    assert (await client.get("/api/health/ready")).status_code == 200


@pytest.mark.integration
async def test_empty_question_is_422_problem(client: AsyncClient) -> None:
    r = await client.post("/api/ask", json={"collection_id": "ornek-sirket", "question": ""})
    assert r.status_code == 422 and r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["code"] == "invalid_request"


@pytest.mark.integration
async def test_missing_index_is_503_search_unavailable(
    es_url: str, indexed: tuple[AsyncElasticsearch, Settings]
) -> None:
    es, _ = indexed
    settings = stub_settings(es_url)
    await es.indices.delete(index="hb-tr-fixed-stub64", ignore_unavailable=True)
    try:
        async with AsyncClient(
            transport=ASGITransport(create_app(settings)), base_url="http://t"
        ) as c:
            r = await c.post("/api/ask", json={"collection_id": "ornek-sirket", "question": "x"})
    finally:
        await ingest(settings, lang="tr", chunker="fixed")  # restore the shared index
    assert r.status_code == 503 and r.json()["code"] == "search_unavailable"
    assert "retry-after" in r.headers


@pytest.mark.integration
async def test_unreachable_elasticsearch_is_503_search_unavailable() -> None:
    app = create_app(stub_settings("http://127.0.0.1:9"))
    async with AsyncClient(transport=ASGITransport(app), base_url="http://t") as c:
        r = await c.post("/api/ask", json={"collection_id": "ornek-sirket", "question": "x"})
        ready = await c.get("/api/health/ready")
    assert r.status_code == 503 and r.json()["code"] == "search_unavailable"
    assert "retry-after" in r.headers
    assert ready.status_code == 503 and ready.json()["code"] == "search_unavailable"
