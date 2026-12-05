"""Error mapping of /api/ask and /api/health/ready, with fake Elasticsearch and model clients."""

from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from elastic_transport import ApiResponseMeta, HttpHeaders, NodeConfig
from elasticsearch import ApiError
from elasticsearch import ConnectionError as EsConnectionError
from fakes import FakeChat
from httpx import ASGITransport, AsyncClient

from handbook_rag.api.app import create_app
from handbook_rag.config import Settings
from handbook_rag.llm.client import LlmUnavailable
from handbook_rag.llm.stub import StubEmbedder
from handbook_rag.retrieval.service import SearchService, SearchUnavailable

DATA = Path(__file__).parents[3] / "data" / "collections"

BORDRO_WINDOW = {
    "_score": 1.0,
    "_source": {
        "passage_id": "bordro#f0",
        "clause_ids": ["bordro/erisim"],
        "doc_id": "bordro",
        "doc_title": "Bordro",
        "heading": "Bordroya erişim",
        "body": "Çalışan bordrosunu Çalışan Portalı → Belgelerim → Bordrolar yolundan açar.",
    },
}


def api_error(status: int) -> ApiError:
    meta = ApiResponseMeta(
        status=status,
        http_version="1.1",
        headers=HttpHeaders(),
        duration=0.0,
        node=NodeConfig("http", "localhost", 9200),
    )
    return ApiError(f"HTTP {status}", meta=meta, body={})


class FakeIndices:
    def __init__(self, exists: bool) -> None:
        self._exists = exists

    async def exists(self, *, index: str) -> bool:
        return self._exists


class FakeEs:
    """Answers `search` with canned windows, or raises `error` when one is given."""

    def __init__(
        self, *, error: Exception | None = None, index_exists: bool = True, ping: bool = True
    ) -> None:
        self._error = error
        self._ping = ping
        self.indices = FakeIndices(index_exists)

    async def search(self, **_: Any) -> dict[str, Any]:
        if self._error is not None:
            raise self._error
        return {"hits": {"hits": [BORDRO_WINDOW]}}

    async def ping(self) -> bool:
        return self._ping

    async def close(self) -> None:
        return None


class FailingEmbedder:
    slug = "stub64"

    async def embed(self, texts: list[str]) -> list[list[float]]:
        raise LlmUnavailable("down")

    async def dimension(self) -> int:
        raise LlmUnavailable("down")


def settings() -> Settings:
    return Settings(_env_file=None, llm_provider="stub", data_dir=DATA)


async def client_for(**clients: Any) -> AsyncIterator[AsyncClient]:
    clients.setdefault("es", FakeEs())
    clients.setdefault("embedder", StubEmbedder())
    app = create_app(settings(), **clients)
    async with AsyncClient(transport=ASGITransport(app), base_url="http://t") as c:
        yield c


@pytest.fixture
async def model_down() -> AsyncIterator[AsyncClient]:
    async for c in client_for(chat=FakeChat([LlmUnavailable("down")])):
        yield c


@pytest.fixture
async def search_down() -> AsyncIterator[AsyncClient]:
    async for c in client_for(es=FakeEs(error=EsConnectionError("es")), chat=FakeChat([])):
        yield c


@pytest.fixture
async def embedder_down() -> AsyncIterator[AsyncClient]:
    async for c in client_for(embedder=FailingEmbedder(), chat=FakeChat([])):
        yield c


async def test_model_down_is_503_with_retry_after(model_down: AsyncClient) -> None:
    r = await model_down.post(
        "/api/ask", json={"collection_id": "ornek-sirket", "question": "Maaş bordrom nerede?"}
    )
    assert r.status_code == 503 and r.json()["code"] == "llm_unavailable"
    assert r.headers["retry-after"] == "5"


async def test_search_down_is_503(search_down: AsyncClient) -> None:
    r = await search_down.post("/api/ask", json={"collection_id": "ornek-sirket", "question": "x"})
    assert r.status_code == 503 and r.json()["code"] == "search_unavailable"
    assert r.headers["retry-after"] == "5"


async def test_ready_reports_a_missing_model_endpoint(embedder_down: AsyncClient) -> None:
    # Ready never calls the chat model; the embedding call is where the endpoint is probed.
    r = await embedder_down.get("/api/health/ready")
    assert r.status_code == 503 and r.json()["code"] == "llm_unavailable"


async def test_ready_reports_a_missing_index() -> None:
    async for c in client_for(es=FakeEs(index_exists=False), chat=FakeChat([])):
        r = await c.get("/api/health/ready")
        assert r.status_code == 503 and r.json()["code"] == "search_unavailable"
        assert (await c.get("/api/health/live")).status_code == 200


async def test_ready_when_everything_answers() -> None:
    async for c in client_for(chat=FakeChat([])):
        assert (await c.get("/api/health/ready")).status_code == 200


async def test_unknown_collection_is_404_before_search() -> None:
    async for c in client_for(es=FakeEs(error=EsConnectionError("es")), chat=FakeChat([])):
        r = await c.post("/api/ask", json={"collection_id": "nope", "question": "x"})
        assert r.status_code == 404 and r.json()["code"] == "unknown_collection"


async def test_body_that_is_not_utf8_is_422_problem() -> None:
    async for c in client_for(chat=FakeChat([])):
        body = b'{"collection_id": "clef", "question": "\xff\xfe"}'
        r = await c.post("/api/ask", content=body, headers={"content-type": "application/json"})
        assert r.status_code == 422 and r.json()["code"] == "invalid_request"
        assert r.headers["content-type"].startswith("application/problem+json")


@pytest.mark.parametrize("status", [429, 500, 503])
@pytest.mark.parametrize("call", ["search", "search_all"])
async def test_overloaded_or_failing_elasticsearch_is_search_unavailable(
    status: int, call: str
) -> None:
    service = SearchService(FakeEs(error=api_error(status)), StubEmbedder(), settings())  # type: ignore[arg-type]
    with pytest.raises(SearchUnavailable):
        if call == "search":
            await service.search(collection_id="clef", query="x", method="hybrid")
        else:
            await service.search_all(collection_id="clef", query="x")


async def test_a_bad_request_to_elasticsearch_is_not_hidden() -> None:
    service = SearchService(FakeEs(error=api_error(400)), StubEmbedder(), settings())  # type: ignore[arg-type]
    with pytest.raises(ApiError):
        await service.search(collection_id="clef", query="x", method="bm25")


@pytest.mark.parametrize(
    "body",
    [
        {"collection_id": "ornek-sirket", "question": "x", "clarification": {"clauseIds": ["a"]}},
        {"collection_id": "ornek-sirket", "question": "x", "top_n": 3},
    ],
)
async def test_unknown_request_keys_are_422(body: dict[str, Any]) -> None:
    async for c in client_for(chat=FakeChat([])):
        r = await c.post("/api/ask", json=body)
        assert r.status_code == 422 and r.json()["code"] == "invalid_request"


async def test_an_unexpected_error_is_a_500_problem_without_its_message() -> None:
    chat = FakeChat([RuntimeError("secret detail")])
    app = create_app(settings(), es=FakeEs(), embedder=StubEmbedder(), chat=chat)
    transport = ASGITransport(app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://t") as c:
        r = await c.post(
            "/api/ask", json={"collection_id": "ornek-sirket", "question": "Maaş bordrom nerede?"}
        )
    assert r.status_code == 500 and r.json()["code"] == "internal_error"
    assert r.headers["content-type"].startswith("application/problem+json")
    assert "secret" not in r.text
