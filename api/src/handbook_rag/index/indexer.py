from typing import Any, Literal, cast

from elasticsearch import AsyncElasticsearch
from elasticsearch.helpers import async_bulk

from handbook_rag.config import Settings
from handbook_rag.corpus.chunking import chunk
from handbook_rag.corpus.loader import list_collections, load_collection
from handbook_rag.corpus.model import Passage
from handbook_rag.index.es import ensure_index, make_es
from handbook_rag.index.mappings import build_mapping, index_name
from handbook_rag.llm.client import Embedder
from handbook_rag.llm.factory import make_clients

EMBED_BATCH = 32
CHUNKERS = ("clause", "fixed")


def _document(p: Passage, embedding: list[float]) -> dict[str, Any]:
    c = p.clause
    # the passage's own text: the clause text, or the window without the prepended title
    body = p.indexed_text.split("\n", 1)[1] if p.chunker == "fixed" else c.text
    return {
        "collection_id": c.collection_id,
        "passage_id": p.passage_id,
        "clause_ids": list(p.clause_ids),
        "doc_id": c.doc_id,
        "doc_title": c.doc_title,
        "heading": c.heading,
        "text": p.indexed_text,
        "body": body,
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


async def ingest(
    settings: Settings,
    *,
    lang: str = "tr",
    chunker: str = "clause",
    embedder: Embedder | None = None,
) -> int:
    """Index every collection that has `lang` into one index; return the passage count.

    Passage IDs are the document IDs, so they must be unique across collections; a clash
    raises ValueError naming the passage and both collections.
    """
    if chunker not in CHUNKERS:
        raise ValueError(f"unknown chunker {chunker!r}")
    if embedder is None:
        _, embedder = make_clients(settings)
    root = settings.data_dir
    passages: list[Passage] = []
    owner: dict[str, str] = {}
    for info in list_collections(root):
        if not (root / info.id / lang).is_dir():
            continue
        clauses = load_collection(root, info.id, lang)
        for passage in chunk(clauses, cast(Literal["clause", "fixed"], chunker)):
            other = owner.setdefault(passage.passage_id, info.id)
            if other != info.id:
                raise ValueError(
                    f"passage ID {passage.passage_id!r} occurs in collections "
                    f"{other!r} and {info.id!r}"
                )
            passages.append(passage)
    es = make_es(settings)
    try:
        return await build_index(es, embedder, passages, index_name(lang, chunker, embedder.slug))
    finally:
        await es.close()
