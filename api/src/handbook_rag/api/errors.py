from http import HTTPStatus

from fastapi.responses import JSONResponse

PROBLEM_MEDIA_TYPE = "application/problem+json"


class UnknownCollection(Exception):
    """The request names a collection that has no directory under the data directory."""


class UnknownClause(Exception):
    """The request names a clause that the collection does not contain."""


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
