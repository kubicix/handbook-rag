from datetime import date
from typing import Any, Literal

from elasticsearch import AsyncElasticsearch, NotFoundError, TransportError
from pydantic import BaseModel

from handbook_rag.config import Settings
from handbook_rag.index.mappings import index_name
from handbook_rag.llm.client import Embedder
from handbook_rag.retrieval.filters import build_filters

Method = Literal["bm25", "dense", "hybrid"]


class SearchUnavailable(Exception):
    """Elasticsearch cannot be reached, or the index for the request does not exist."""


class Hit(BaseModel):
    rank: int
    passage_id: str
    clause_ids: list[str]
    score: float
    doc_id: str
    doc_title: str
    heading: str
    text: str
    version: str | None
    valid_from: date | None
    valid_to: date | None
    validity_basis: str | None
    basis_question: str | None


class SearchService:
    def __init__(self, es: AsyncElasticsearch, embedder: Embedder, settings: Settings) -> None:
        self._es = es
        self._embedder = embedder
        self._settings = settings

    async def search(
        self,
        *,
        collection_id: str,
        query: str,
        method: Method,
        top_n: int = 3,
        as_of: date | None = None,
        restrict_clause_ids: list[str] | None = None,
        lang: str = "tr",
        chunker: str = "clause",
    ) -> list[Hit]:
        if method != "bm25":
            raise NotImplementedError(f"search method {method!r} is not implemented yet")
        match = {
            "multi_match": {
                "query": query,
                "fields": ["text", "text.folded"],
                "type": "most_fields",
            }
        }
        # Restricted passages are chosen by the user, so they are returned even without a
        # lexical match; matching ones rank first.
        clause = "should" if restrict_clause_ids is not None else "must"
        es_query: dict[str, Any] = {
            "bool": {
                "filter": build_filters(collection_id, as_of, restrict_clause_ids),
                clause: [match],
            }
        }
        name = index_name(lang, chunker, self._embedder.slug)
        try:
            resp = await self._es.search(
                index=name, query=es_query, size=top_n, source_excludes=["embedding"]
            )
        except NotFoundError as exc:
            raise SearchUnavailable(f"index {name} does not exist; run ingest") from exc
        except TransportError as exc:
            raise SearchUnavailable(f"Elasticsearch is unreachable: {exc}") from exc
        return [_hit(rank, raw) for rank, raw in enumerate(resp["hits"]["hits"], start=1)]


def _hit(rank: int, raw: dict[str, Any]) -> Hit:
    src = raw["_source"]
    return Hit(
        rank=rank,
        passage_id=src["passage_id"],
        clause_ids=src["clause_ids"],
        score=raw["_score"],
        doc_id=src["doc_id"],
        doc_title=src["doc_title"],
        heading=src["heading"],
        text=src["body"],
        version=src.get("version"),
        valid_from=src.get("valid_from"),
        valid_to=src.get("valid_to"),
        validity_basis=src.get("validity_basis"),
        basis_question=src.get("basis_question"),
    )
