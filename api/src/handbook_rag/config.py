from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration, read from environment variables and an optional .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", env_parse_none_str="")

    es_url: str = "http://localhost:9200"
    llm_base_url: str = "http://localhost:11434/v1"
    llm_api_key: str = "ollama"
    llm_model: str = "gemma4:12b"
    embed_base_url: str | None = None
    embed_model: str = "bge-m3:567m"
    llm_provider: Literal["openai_compat", "stub"] = "openai_compat"
    stub_script: Path | None = None
    k_context: int = 5
    chunker: Literal["clause", "fixed"] = "fixed"
    candidate_depth: int = 20
    # `retrieval_method` serves Turkish questions; `retrieval_method_en` serves questions
    # detected as English (owner decision D12).
    retrieval_method: Literal["bm25", "dense", "hybrid"] = "hybrid"
    retrieval_method_en: Literal["bm25", "dense", "hybrid"] = "dense"
    version_trigger_rank: int = 2
    data_dir: Path = Path("data/collections")
    otel_exporter_otlp_endpoint: str | None = None
    llm_timeout_s: float = 60.0
    llm_reasoning_effort: str | None = "none"

    @property
    def effective_embed_base_url(self) -> str:
        return self.embed_base_url or self.llm_base_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
