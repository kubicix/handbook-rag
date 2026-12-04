from collections.abc import AsyncIterator, Iterator

import pytest
import pytest_asyncio
from elasticsearch import AsyncElasticsearch
from testcontainers.community.elasticsearch import ElasticSearchContainer

from handbook_rag.index.es import ensure_index
from handbook_rag.index.mappings import build_mapping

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
