from datetime import date
from typing import Literal
from urllib.parse import quote

from pydantic import BaseModel, Field

from handbook_rag.corpus.model import Clause
from handbook_rag.corpus.store import CorpusStore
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


def _source_url(
    store: CorpusStore, collection_id: str, doc_id: str, english: Clause | None
) -> str | None:
    if collection_id != "clef":
        return None
    # The link names the English file of the same document, even for clauses the
    # translation split differently from the original.
    source = english or next(iter(store.document(collection_id, doc_id, "en")), None)
    return clef_source_url(source)


def clause_source_url(store: CorpusStore, collection_id: str, found: Clause) -> str | None:
    """The source link of one clause: the Clef original for the Clef collection, else None."""
    english = store.clause(collection_id, found.clause_id, "en")
    return _source_url(store, collection_id, found.doc_id, english)


def build_clause_view(
    store: CorpusStore, collection_id: str, found: Clause, lang: Literal["tr", "en"]
) -> ClauseView:
    """The clause endpoint's answer for a clause the store has: text, links and its document."""
    english = store.clause(collection_id, found.clause_id, "en") if lang == "tr" else None
    original = (
        OriginalText(lang="en", heading=english.heading, text=english.text)
        if english is not None and found.translation_status != "original"
        else None
    )
    return ClauseView(
        **{k: getattr(found, k) for k in ClauseView.model_fields if hasattr(found, k)},
        source_url=_source_url(store, collection_id, found.doc_id, english),
        document=[
            ClauseInDoc(clause_id=c.clause_id, heading=c.heading, text=c.text)
            for c in store.document(collection_id, found.doc_id, lang)
        ],
        original=original,
    )
