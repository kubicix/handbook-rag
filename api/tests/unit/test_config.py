import pytest

from handbook_rag.config import Settings


def test_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "ES_URL",
        "LLM_PROVIDER",
        "K_CONTEXT",
        "EMBED_BASE_URL",
        "EMBED_MODEL",
        "CHUNKER",
        "LLM_REASONING_EFFORT",
    ):
        monkeypatch.delenv(name, raising=False)
    s = Settings(_env_file=None)
    assert s.llm_reasoning_effort == "none"
    assert s.llm_model == "gemma4:12b" and s.embed_model == "bge-m3:567m"
    assert s.k_context == 5 and s.version_trigger_rank == 2
    assert s.chunker == "fixed" and s.candidate_depth == 20
    assert s.effective_embed_base_url == s.llm_base_url


def test_retrieval_method_defaults_to_hybrid(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("RETRIEVAL_METHOD", raising=False)
    assert Settings(_env_file=None).retrieval_method == "hybrid"
    monkeypatch.setenv("RETRIEVAL_METHOD", "bm25")
    assert Settings(_env_file=None).retrieval_method == "bm25"


def test_retrieval_method_en_defaults_to_dense(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("RETRIEVAL_METHOD_EN", raising=False)
    assert Settings(_env_file=None).retrieval_method_en == "dense"
    monkeypatch.setenv("RETRIEVAL_METHOD_EN", "hybrid")
    assert Settings(_env_file=None).retrieval_method_en == "hybrid"


def test_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "stub")
    monkeypatch.setenv("K_CONTEXT", "8")
    monkeypatch.setenv("CHUNKER", "clause")
    s = Settings(_env_file=None)
    assert s.llm_provider == "stub" and s.k_context == 8 and s.chunker == "clause"


def test_empty_optional_values_are_none(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "EMBED_BASE_URL",
        "STUB_SCRIPT",
        "OTEL_EXPORTER_OTLP_ENDPOINT",
        "LLM_REASONING_EFFORT",
    ):
        monkeypatch.setenv(name, "")
    s = Settings(_env_file=None)
    assert s.embed_base_url is None and s.stub_script is None
    assert s.llm_reasoning_effort is None
    assert s.otel_exporter_otlp_endpoint is None
    assert s.effective_embed_base_url == s.llm_base_url
