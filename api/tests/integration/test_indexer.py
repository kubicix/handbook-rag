from pathlib import Path

import pytest
from elasticsearch import AsyncElasticsearch

from handbook_rag.cli import ingest
from handbook_rag.config import Settings
from handbook_rag.corpus.loader import list_collections, load_collection
from handbook_rag.index.mappings import index_name

DATA = Path(__file__).parents[3] / "data" / "collections"


@pytest.mark.integration
async def test_ingest_indexes_every_passage_with_metadata(
    indexed: tuple[AsyncElasticsearch, Settings],
) -> None:
    es, settings = indexed
    name = index_name("tr", "clause", "stub64")
    expected = sum(len(load_collection(DATA, c.id, "tr")) for c in list_collections(DATA))
    assert (await es.count(index=name))["count"] == expected
    got = await es.get(index=name, id="egitim/2025/limit", source_exclude_vectors=False)
    doc = got["_source"]
    assert doc["collection_id"] == "ornek-sirket" and doc["family"] == "egitim/limit"
    assert doc["valid_from"] == "2025-01-01" and doc["valid_to"] == "2025-12-31"
    assert doc["clause_ids"] == ["egitim/2025/limit"] and len(doc["embedding"]) == 64


@pytest.mark.integration
async def test_ingest_is_idempotent(indexed: tuple[AsyncElasticsearch, Settings]) -> None:
    es, settings = indexed
    before = (await es.count(index=index_name("tr", "clause", "stub64")))["count"]
    assert await ingest(settings, lang="tr", chunker="clause") == before


@pytest.mark.integration
async def test_english_index_holds_only_clef(indexed: tuple[AsyncElasticsearch, Settings]) -> None:
    es, _ = indexed
    agg = await es.search(
        index=index_name("en", "clause", "stub64"),
        size=0,
        aggs={"c": {"terms": {"field": "collection_id"}}},
    )
    assert [b["key"] for b in agg["aggregations"]["c"]["buckets"]] == ["clef"]
