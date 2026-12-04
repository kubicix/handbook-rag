from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
import pytest_asyncio
from elasticsearch import AsyncElasticsearch
from testcontainers.community.elasticsearch import ElasticSearchContainer

from handbook_rag.cli import ingest
from handbook_rag.config import Settings
from handbook_rag.index.es import ensure_index
from handbook_rag.index.mappings import build_mapping
from handbook_rag.llm.factory import make_clients
from handbook_rag.retrieval.service import SearchService

DATA = Path(__file__).parents[3] / "data" / "collections"
ES_IMAGE = "docker.elastic.co/elasticsearch/elasticsearch:9.5.7"


@pytest.fixture(scope="session")
def es_url() -> Iterator[str]:
    """HTTP URL of a throwaway single-node Elasticsearch with security off."""
    container = ElasticSearchContainer(ES_IMAGE, mem_limit="2G")
    container.with_env("discovery.type", "single-node")
    container.with_env("ES_JAVA_OPTS", "-Xms512m -Xmx512m")
    with container:
        host = container.get_container_host_ip()
        port = container.get_exposed_port(container.port)
        yield f"http://{host}:{port}"


@pytest_asyncio.fixture(scope="session")
async def es(es_url: str) -> AsyncIterator[AsyncElasticsearch]:
    client = AsyncElasticsearch(es_url)
    await client.cluster.health(wait_for_status="yellow", timeout="60s")
    try:
        yield client
    finally:
        await client.close()


@pytest_asyncio.fixture(scope="session")
async def tr_index(es: AsyncElasticsearch) -> str:
    name = "hb-test-analyzer"
    await ensure_index(es, name, build_mapping("tr", 64), recreate=True)
    return name


@pytest_asyncio.fixture(scope="session")
async def indexed(es_url: str, es: AsyncElasticsearch) -> tuple[AsyncElasticsearch, Settings]:
    """The real corpus indexed with the stub embedder: tr/clause, tr/fixed and en/clause."""
    settings = Settings(_env_file=None, es_url=es_url, llm_provider="stub", data_dir=DATA)
    for lang, chunker in (("tr", "clause"), ("tr", "fixed"), ("en", "clause")):
        await ingest(settings, lang=lang, chunker=chunker)
    return es, settings


@pytest.fixture
def search(indexed: tuple[AsyncElasticsearch, Settings]) -> SearchService:
    es, settings = indexed
    _, embedder = make_clients(settings)
    return SearchService(es, embedder, settings)
