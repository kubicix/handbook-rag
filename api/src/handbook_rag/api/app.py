import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Literal

import httpx
from elasticsearch import ApiError, AsyncElasticsearch, TransportError
from fastapi import FastAPI

from handbook_rag.answer.pipeline import AnswerPipeline
from handbook_rag.answer.schema import AskRequest, AskResponse
from handbook_rag.api.errors import (
    LlmUnavailable,
    SearchUnavailable,
    UnknownClause,
    UnknownCollection,
    install_handlers,
)
from handbook_rag.api.models import (
    ClauseInDoc,
    ClauseView,
    CompareRequest,
    CompareResponse,
    OriginalText,
    clef_source_url,
)
from handbook_rag.config import Settings, get_settings
from handbook_rag.corpus.model import CollectionInfo
from handbook_rag.corpus.store import CorpusStore
from handbook_rag.index.es import make_es
from handbook_rag.index.mappings import index_name
from handbook_rag.llm.client import ChatClient, Embedder, LlmOutputError
from handbook_rag.llm.factory import make_clients
from handbook_rag.retrieval.service import SearchService
from handbook_rag.telemetry import setup_telemetry

MODEL_PROBE_TIMEOUT_S = 2.0


async def _model_endpoint_answers(settings: Settings) -> bool:
    url = f"{settings.llm_base_url.rstrip('/')}/models"
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
    try:
        async with httpx.AsyncClient(timeout=MODEL_PROBE_TIMEOUT_S) as http:
            return (await http.get(url, headers=headers)).is_success
    except httpx.HTTPError:
        return False


async def _index_exists(es: AsyncElasticsearch, name: str) -> bool:
    try:
        return bool(await es.indices.exists(index=name))
    except (ApiError, TransportError):
        return False


async def _check_ready(es: AsyncElasticsearch, embedder: Embedder, settings: Settings) -> None:
    """Raise SearchUnavailable or LlmUnavailable unless every dependency of /api/ask answers."""
    if not await es.ping():
        raise SearchUnavailable("Elasticsearch is unreachable")
    name = index_name("tr", settings.chunker, embedder.slug)
    if not await _index_exists(es, name):
        raise SearchUnavailable(f"index {name} does not exist; run ingest")
    if settings.llm_provider == "openai_compat" and not await _model_endpoint_answers(settings):
        raise LlmUnavailable("the model endpoint is unreachable")
    try:
        await embedder.embed(["hazır"])
    except LlmOutputError as exc:
        raise LlmUnavailable(f"the embedding endpoint gave an unusable answer: {exc}") from exc


def create_app(
    settings: Settings | None = None,
    *,
    es: AsyncElasticsearch | None = None,
    chat: ChatClient | None = None,
    embedder: Embedder | None = None,
) -> FastAPI:
    """Build the API. Clients are created here, so the app works without lifespan startup.

    Tests may pass their own clients; a given Elasticsearch client is not closed by the app.
    """
    settings = settings or get_settings()
    setup_telemetry(settings)
    owns_es = es is None
    es_client = es if es is not None else make_es(settings)
    if chat is None or embedder is None:
        made_chat, made_embedder = make_clients(settings)
        chat, embedder = chat or made_chat, embedder or made_embedder
    search = SearchService(es_client, embedder, settings)
    store = CorpusStore(settings.data_dir)
    pipeline = AnswerPipeline(search, chat, store, settings)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        if owns_es:
            await es_client.close()

    app = FastAPI(title="Handbook RAG", lifespan=lifespan)
    install_handlers(app)

    @app.get("/api/health/live")
    async def live() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/health/ready")
    async def ready() -> dict[str, str]:
        # Ready needs the index, so a fresh stack is not ready until ingest has run; the
        # Compose healthcheck therefore probes /api/health/live.
        await _check_ready(es_client, embedder, settings)
        return {"status": "ready"}

    @app.post("/api/ask")
    async def ask(req: AskRequest) -> AskResponse:
        return await pipeline.ask(req)

    @app.get("/api/collections")
    async def collections() -> list[CollectionInfo]:
        return store.collections()

    @app.post("/api/search/compare")
    async def compare(req: CompareRequest) -> CompareResponse:
        if not store.has_collection(req.collection_id):
            raise UnknownCollection(f"unknown collection {req.collection_id!r}")
        started = time.perf_counter()
        rankings = await search.search_all(
            collection_id=req.collection_id,
            query=req.question,
            top_n=req.top_n,
            as_of=req.as_of,
            chunker=settings.chunker,
        )
        total = (time.perf_counter() - started) * 1000
        # The three rankings come from one embedding call and two concurrent engine queries,
        # so only the whole call is measured.
        return CompareResponse(
            bm25=rankings["bm25"],
            dense=rankings["dense"],
            hybrid=rankings["hybrid"],
            timings_ms={"embed_and_search": round(total, 1), "total": round(total, 1)},
        )

    @app.get("/api/clauses/{collection_id}/{clause_id:path}")
    async def clause(
        collection_id: str, clause_id: str, lang: Literal["tr", "en"] = "tr"
    ) -> ClauseView:
        if not store.has_collection(collection_id):
            raise UnknownCollection(f"unknown collection {collection_id!r}")
        found = store.clause(collection_id, clause_id, lang)
        if found is None:
            raise UnknownClause(f"unknown clause {clause_id!r} in {collection_id!r}")
        english = store.clause(collection_id, clause_id, "en") if lang == "tr" else None
        original = (
            OriginalText(lang="en", heading=english.heading, text=english.text)
            if english is not None and found.translation_status != "original"
            else None
        )
        # The link names the English file of the same document, even for clauses the
        # translation split differently from the original.
        source = english or next(iter(store.document(collection_id, found.doc_id, "en")), None)
        return ClauseView(
            **{k: getattr(found, k) for k in ClauseView.model_fields if hasattr(found, k)},
            source_url=clef_source_url(source) if collection_id == "clef" else None,
            document=[
                ClauseInDoc(clause_id=c.clause_id, heading=c.heading, text=c.text)
                for c in store.document(collection_id, found.doc_id, lang)
            ],
            original=original,
        )

    return app
