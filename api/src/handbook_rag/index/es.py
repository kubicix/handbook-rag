from typing import Any

from elasticsearch import AsyncElasticsearch

from handbook_rag.config import Settings


def make_es(settings: Settings) -> AsyncElasticsearch:
    return AsyncElasticsearch(settings.es_url)


async def ensure_index(
    es: AsyncElasticsearch, name: str, body: dict[str, Any], recreate: bool = False
) -> None:
    """Create the index if missing; with recreate=True drop and rebuild an existing one."""
    exists = await es.indices.exists(index=name)
    if exists and recreate:
        await es.indices.delete(index=name)
    elif exists:
        return
    await es.indices.create(index=name, settings=body["settings"], mappings=body["mappings"])
