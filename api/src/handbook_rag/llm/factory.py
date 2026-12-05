from handbook_rag.config import Settings
from handbook_rag.llm.client import ChatClient, Embedder
from handbook_rag.llm.openai_compat import OpenAICompatChat, OpenAICompatEmbedder
from handbook_rag.llm.stub import StubChat, StubEmbedder


def make_clients(settings: Settings) -> tuple[ChatClient, Embedder]:
    if settings.llm_provider == "stub":
        return StubChat(settings.stub_script), StubEmbedder()
    chat = OpenAICompatChat(
        settings.llm_base_url,
        settings.llm_api_key,
        settings.llm_model,
        settings.llm_timeout_s,
        reasoning_effort=settings.llm_reasoning_effort,
    )
    embedder = OpenAICompatEmbedder(
        settings.effective_embed_base_url,
        settings.llm_api_key,
        settings.embed_model,
        timeout_s=settings.llm_timeout_s,
    )
    return chat, embedder
