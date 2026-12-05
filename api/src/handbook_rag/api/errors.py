import logging
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from starlette.exceptions import HTTPException

from handbook_rag.llm.client import LlmUnavailable
from handbook_rag.retrieval.service import SearchUnavailable

__all__ = [
    "InvalidRequest",
    "LlmUnavailable",
    "SearchUnavailable",
    "UnknownClause",
    "UnknownCollection",
    "install_handlers",
    "problem",
]

_log = logging.getLogger(__name__)

PROBLEM_MEDIA_TYPE = "application/problem+json"
RETRY_AFTER_S = 5


class UnknownCollection(Exception):
    """The request names a collection that has no directory under the data directory."""


class UnknownClause(Exception):
    """The request names a clause that the collection does not contain."""


class InvalidRequest(Exception):
    """The request is well-formed but names something it may not, such as a foreign clause."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


def problem(status: int, code: str, detail: str, retry_after: int | None = None) -> JSONResponse:
    """An RFC 9457 problem response with the project's error code."""
    headers = {"Retry-After": str(retry_after)} if retry_after is not None else None
    body = {
        "type": "about:blank",
        "title": HTTPStatus(status).phrase,
        "status": status,
        "code": code,
        "detail": detail,
    }
    return JSONResponse(body, status_code=status, headers=headers, media_type=PROBLEM_MEDIA_TYPE)


async def _validation_failed(_: Request, exc: RequestValidationError) -> JSONResponse:
    detail = "; ".join(
        f"{'.'.join(str(part) for part in err['loc'])}: {err['msg']}" for err in exc.errors()
    )
    return problem(422, "invalid_request", detail)


async def _http_error(request: Request, exc: HTTPException) -> Response:
    # FastAPI answers a JSON body that is not valid UTF-8 with a plain 400 raised from the
    # decode error; the API reports it as invalid_request like any other unusable body.
    if exc.status_code == 400 and isinstance(exc.__cause__, UnicodeDecodeError):
        return problem(422, "invalid_request", "the request body is not valid UTF-8")
    return await http_exception_handler(request, exc)


async def _invalid_request(_: Request, exc: InvalidRequest) -> JSONResponse:
    return problem(422, "invalid_request", exc.detail)


async def _unknown_collection(_: Request, exc: UnknownCollection) -> JSONResponse:
    return problem(404, "unknown_collection", str(exc))


async def _unknown_clause(_: Request, exc: UnknownClause) -> JSONResponse:
    return problem(404, "unknown_clause", str(exc))


async def _search_unavailable(_: Request, exc: SearchUnavailable) -> JSONResponse:
    return problem(503, "search_unavailable", str(exc), retry_after=RETRY_AFTER_S)


async def _llm_unavailable(_: Request, exc: LlmUnavailable) -> JSONResponse:
    return problem(503, "llm_unavailable", str(exc), retry_after=RETRY_AFTER_S)


async def _internal_error(request: Request, exc: Exception) -> JSONResponse:
    # The exception text may hold internals, so it goes to the log, not to the client.
    _log.error("unhandled error on %s %s", request.method, request.url.path, exc_info=exc)
    return problem(500, "internal_error", "internal error")


def install_handlers(app: FastAPI) -> None:
    """Map the API's exceptions to the problem responses of design section 9."""
    app.add_exception_handler(RequestValidationError, _validation_failed)  # type: ignore[arg-type]
    app.add_exception_handler(HTTPException, _http_error)  # type: ignore[arg-type]
    app.add_exception_handler(InvalidRequest, _invalid_request)  # type: ignore[arg-type]
    app.add_exception_handler(UnknownCollection, _unknown_collection)  # type: ignore[arg-type]
    app.add_exception_handler(UnknownClause, _unknown_clause)  # type: ignore[arg-type]
    app.add_exception_handler(SearchUnavailable, _search_unavailable)  # type: ignore[arg-type]
    app.add_exception_handler(LlmUnavailable, _llm_unavailable)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, _internal_error)
