import math

import pytest

from handbook_rag.config import Settings
from handbook_rag.llm.openai_compat import OpenAICompatChat, OpenAICompatEmbedder

pytestmark = pytest.mark.live

PROBE_SCHEMA = {
    "title": "Probe",
    "type": "object",
    "properties": {"city": {"type": "string"}},
    "required": ["city"],
}


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None)


@pytest.fixture
def chat(settings: Settings) -> OpenAICompatChat:
    return OpenAICompatChat(
        settings.llm_base_url, settings.llm_api_key, settings.llm_model, settings.llm_timeout_s
    )


@pytest.fixture
def embedder(settings: Settings) -> OpenAICompatEmbedder:
    return OpenAICompatEmbedder(
        settings.effective_embed_base_url, settings.llm_api_key, settings.embed_model
    )


async def test_chat_returns_object_valid_against_schema(chat: OpenAICompatChat) -> None:
    result = await chat.complete_json(
        system="Answer with a JSON object only.",
        user="Türkiye'nin başkenti neresidir?",
        schema=PROBE_SCHEMA,
    )
    assert isinstance(result.data.get("city"), str) and result.data["city"]
    print(f"chat model={result.model} data={result.data}")


async def test_embedder_reports_positive_dimension(embedder: OpenAICompatEmbedder) -> None:
    dimension = await embedder.dimension()
    assert dimension > 0
    print(f"embedding dimension={dimension}")


async def test_turkish_paraphrase_is_closer_than_unrelated_text(
    embedder: OpenAICompatEmbedder,
) -> None:
    anchor, near, far = await embedder.embed(
        ["yıllık izin", "senelik tatil hakkı", "banka promosyonu"]
    )
    print(f"cosine near={cosine(anchor, near):.4f} far={cosine(anchor, far):.4f}")
    assert cosine(anchor, near) > cosine(anchor, far)
