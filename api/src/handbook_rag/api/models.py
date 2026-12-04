from datetime import date
from typing import Literal
from urllib.parse import quote

from pydantic import BaseModel, Field

from handbook_rag.corpus.model import Clause
from handbook_rag.retrieval.service import Hit

CLEF_BLOB_URL = "https://github.com/clef/handbook/blob"


class CompareRequest(BaseModel):
    collection_id: str
    question: str = Field(min_length=1, max_length=500)
    top_n: int = Field(default=3, ge=1, le=10)
    as_of: date | None = None


class CompareResponse(BaseModel):
    bm25: list[Hit]
    dense: list[Hit]
    hybrid: list[Hit]
    timings_ms: dict[str, float]


class ClauseInDoc(BaseModel):
    clause_id: str
    heading: str
    text: str


class OriginalText(BaseModel):
    lang: Literal["tr", "en"]
    heading: str
    text: str


class ClauseView(BaseModel):
    clause_id: str
    collection_id: str
    doc_id: str
    doc_title: str
    heading: str
    text: str
    lang: Literal["tr", "en"]
    version: str | None
    valid_from: date | None
    valid_to: date | None
    translation_status: Literal["original", "reviewed", "machine"]
    license: str
    source_path: str
    source_commit: str | None
    source_url: str | None
    document: list[ClauseInDoc]
    original: OriginalText | None


def clef_source_url(original: Clause | None) -> str | None:
    """Link to the English original in the Clef repository; the `en/` prefix is not in the repo."""
    if original is None or original.source_commit is None:
        return None
    path = original.source_path.removeprefix("en/")
    return f"{CLEF_BLOB_URL}/{original.source_commit}/{quote(path)}"
