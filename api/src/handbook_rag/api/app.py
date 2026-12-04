from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from handbook_rag.answer.pipeline import AnswerPipeline
from handbook_rag.answer.schema import AskRequest, AskResponse
from handbook_rag.api.errors import UnknownCollection, problem
from handbook_rag.config import Settings, get_settings
from handbook_rag.index.es import make_es
from handbook_rag.llm.client import LlmUnavailable
from handbook_rag.llm.factory import make_clients
from handbook_rag.retrieval.service import SearchService, SearchUnavailable

RETRY_AFTER_S = 5
MODEL_PROBE_TIMEOUT_S = 2.0


def _is_known_collection(data_dir: Path, collection_id: str) -> bool:
    """A collection is known when it is the name of a directory directly under data_dir."""
    return data_dir.is_dir() and collection_id in {p.name for p in data_dir.iterdir() if p.is_dir()}


async def _model_endpoint_answers(settings: Settings) -> bool:
    url = f"{settings.llm_base_url.rstrip('/')}/models"
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
    try:
        async with httpx.AsyncClient(timeout=MODEL_PROBE_TIMEOUT_S) as http:
            return (await http.get(url, headers=headers)).is_success
    except httpx.HTTPError:
        return False


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the API. Clients are created here, so the app works without lifespan startup."""
    settings = settings or get_settings()
    es = make_es(settings)
    chat, embedder = make_clients(settings)
    pipeline = AnswerPipeline(SearchService(es, embedder, settings), chat, settings)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await es.close()

    app = FastAPI(title="Handbook RAG", lifespan=lifespan)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, exc: RequestValidationError) -> JSONResponse:
        detail = "; ".join(
            f"{'.'.join(str(part) for part in err['loc'])}: {err['msg']}" for err in exc.errors()
        )
        return problem(422, "invalid_request", detail)

    @app.exception_handler(UnknownCollection)
    async def unknown_collection(_: Request, exc: UnknownCollection) -> JSONResponse:
        return problem(404, "unknown_collection", str(exc))

    @app.exception_handler(SearchUnavailable)
    async def search_unavailable(_: Request, exc: SearchUnavailable) -> JSONResponse:
        return problem(503, "search_unavailable", str(exc), retry_after=RETRY_AFTER_S)

    @app.exception_handler(LlmUnavailable)
    async def llm_unavailable(_: Request, exc: LlmUnavailable) -> JSONResponse:
        return problem(503, "llm_unavailable", str(exc), retry_after=RETRY_AFTER_S)

    @app.get("/api/health/live")
    async def live() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/health/ready")
    async def ready() -> dict[str, str]:
        # M0 readiness does not require the index, so a fresh stack can report ready before
        # ingest runs.
        if not await es.ping():
            raise SearchUnavailable("Elasticsearch is unreachable")
        if settings.llm_provider == "openai_compat" and not await _model_endpoint_answers(settings):
            raise LlmUnavailable("the model endpoint is unreachable")
        return {"status": "ready"}

    @app.post("/api/ask")
    async def ask(req: AskRequest) -> AskResponse:
        if not _is_known_collection(settings.data_dir, req.collection_id):
            raise UnknownCollection(f"unknown collection {req.collection_id!r}")
        return await pipeline.ask(req)

    return app
