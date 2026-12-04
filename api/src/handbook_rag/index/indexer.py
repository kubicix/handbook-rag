from typing import Any

from elasticsearch import AsyncElasticsearch
from elasticsearch.helpers import async_bulk

from handbook_rag.corpus.model import Passage
from handbook_rag.index.es import ensure_index
from handbook_rag.index.mappings import build_mapping
from handbook_rag.llm.client import Embedder

EMBED_BATCH = 32


def _document(p: Passage, embedding: list[float]) -> dict[str, Any]:
    c = p.clause
    return {
        "collection_id": c.collection_id,
        "passage_id": p.passage_id,
        "clause_ids": list(p.clause_ids),
        "doc_id": c.doc_id,
        "doc_title": c.doc_title,
        "heading": c.heading,
        "text": p.indexed_text,
        "body": c.text,
        "embedding": embedding,
        "family": c.family,
        "version": c.version,
        "valid_from": c.valid_from.isoformat() if c.valid_from else None,
        "valid_to": c.valid_to.isoformat() if c.valid_to else None,
        "validity_basis": c.validity_basis,
        "basis_question": c.basis_question,
        "translation_status": c.translation_status,
        "source_path": c.source_path,
        "source_commit": c.source_commit,
        "license": c.license,
        "start": p.start,
        "end": p.end,
    }


async def build_index(
    es: AsyncElasticsearch, embedder: Embedder, passages: list[Passage], name: str
) -> int:
    """Recreate index `name` and fill it with the passages; return the document count.

    The index language comes from the passages, which must all share one language. The
    passage ID is the document ID, so passage IDs must be unique within the index.
    """
    if not passages:
        raise ValueError("no passages to index")
    langs = {p.clause.lang for p in passages}
    if len(langs) != 1:
        raise ValueError(f"passages mix languages: {sorted(langs)}")
    ids = [p.passage_id for p in passages]
    if len(set(ids)) != len(ids):
        raise ValueError("passage IDs are not unique")
    await ensure_index(es, name, build_mapping(langs.pop(), await embedder.dimension()), True)
    actions: list[dict[str, Any]] = []
    for i in range(0, len(passages), EMBED_BATCH):
        batch = passages[i : i + EMBED_BATCH]
        vectors = await embedder.embed([p.indexed_text for p in batch])
        actions.extend(
            {"_index": name, "_id": p.passage_id, "_source": _document(p, v)}
            for p, v in zip(batch, vectors, strict=True)
        )
    count, _ = await async_bulk(es, actions)
    await es.indices.refresh(index=name)
    return count
