import asyncio
from datetime import date
from typing import Any, Literal

from elasticsearch import ApiError, AsyncElasticsearch, NotFoundError, TransportError
from pydantic import BaseModel

from handbook_rag.config import Settings
from handbook_rag.index.mappings import index_name
from handbook_rag.llm.client import Embedder
from handbook_rag.retrieval.filters import build_filters
from handbook_rag.retrieval.fusion import rrf_fuse
from handbook_rag.telemetry import stage

Method = Literal["bm25", "dense", "hybrid"]


class SearchUnavailable(Exception):
    """Elasticsearch cannot be reached or is overloaded, or the index for the request is missing."""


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
        filters = build_filters(collection_id, as_of, restrict_clause_ids)
        name = index_name(lang, chunker, self._embedder.slug)
        depth = self._settings.candidate_depth
        if method == "bm25":
            return await self._bm25(name, filters, query, top_n, restrict_clause_ids)
        with stage("embed.query"):
            vector = (await self._embedder.embed([query]))[0]
        if method == "dense":
            return await self._dense(name, filters, vector, top_n)
        bm25, dense = await asyncio.gather(
            self._bm25(name, filters, query, depth, restrict_clause_ids),
            self._dense(name, filters, vector, depth),
        )
        with stage("fuse.rrf"):
            return _fuse(bm25, dense, top_n)

    async def search_all(
        self,
        *,
        collection_id: str,
        query: str,
        top_n: int = 3,
        as_of: date | None = None,
        restrict_clause_ids: list[str] | None = None,
        lang: str = "tr",
        chunker: str = "clause",
    ) -> dict[Method, list[Hit]]:
        """All three methods for one query: embeds once, runs both engine queries concurrently."""
        filters = build_filters(collection_id, as_of, restrict_clause_ids)
        name = index_name(lang, chunker, self._embedder.slug)
        depth = max(top_n, self._settings.candidate_depth)
        vector = (await self._embedder.embed([query]))[0]
        bm25, dense = await asyncio.gather(
            self._bm25(name, filters, query, depth, restrict_clause_ids),
            self._dense(name, filters, vector, depth),
        )
        hybrid_bm25, hybrid_dense = (
            bm25[: self._settings.candidate_depth],
            dense[: self._settings.candidate_depth],
        )
        return {
            "bm25": bm25[:top_n],
            "dense": dense[:top_n],
            "hybrid": _fuse(hybrid_bm25, hybrid_dense, top_n),
        }

    async def _bm25(
        self,
        index: str,
        filters: list[dict[str, Any]],
        query: str,
        size: int,
        restrict_clause_ids: list[str] | None,
    ) -> list[Hit]:
        with stage("retrieve.bm25", method="bm25"):
            return await self._bm25_query(index, filters, query, size, restrict_clause_ids)

    async def _bm25_query(
        self,
        index: str,
        filters: list[dict[str, Any]],
        query: str,
        size: int,
        restrict_clause_ids: list[str] | None,
    ) -> list[Hit]:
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
        es_query: dict[str, Any] = {"bool": {"filter": filters, clause: [match]}}
        return await self._run(index, size, query=es_query)

    async def _dense(
        self, index: str, filters: list[dict[str, Any]], vector: list[float], size: int
    ) -> list[Hit]:
        with stage("retrieve.dense", method="dense"):
            return await self._dense_query(index, filters, vector, size)

    async def _dense_query(
        self, index: str, filters: list[dict[str, Any]], vector: list[float], size: int
    ) -> list[Hit]:
        knn = {
            "field": "embedding",
            "query_vector": vector,
            "k": size,
            "num_candidates": max(100, 5 * size),
            "filter": filters,
        }
        return await self._run(index, size, knn=knn)

    async def _run(self, index: str, size: int, **body: Any) -> list[Hit]:
        try:
            resp = await self._es.search(
                index=index, size=size, source_excludes=["embedding"], **body
            )
        except NotFoundError as exc:
            raise SearchUnavailable(f"index {index} does not exist; run ingest") from exc
        except ApiError as exc:
            if exc.status_code == 429 or exc.status_code >= 500:
                raise SearchUnavailable(f"Elasticsearch answered {exc.status_code}") from exc
            raise
        except TransportError as exc:
            raise SearchUnavailable(f"Elasticsearch is unreachable: {exc}") from exc
        return [_hit(rank, raw) for rank, raw in enumerate(resp["hits"]["hits"], start=1)]


def _fuse(bm25: list[Hit], dense: list[Hit], top_n: int) -> list[Hit]:
    by_id = {h.passage_id: h for h in [*dense, *bm25]}
    # With restrict_clause_ids set, the BM25 list also holds restricted passages without a
    # lexical match (zero score, see _bm25); their ranks still earn RRF credit here.
    fused = rrf_fuse([[h.passage_id for h in bm25], [h.passage_id for h in dense]])[:top_n]
    return [
        by_id[pid].model_copy(update={"rank": rank, "score": score})
        for rank, (pid, score) in enumerate(fused, start=1)
    ]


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
