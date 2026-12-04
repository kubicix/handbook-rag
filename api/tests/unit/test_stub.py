import json
import math
from pathlib import Path

from handbook_rag.config import Settings
from handbook_rag.llm.factory import make_clients
from handbook_rag.llm.openai_compat import OpenAICompatChat, OpenAICompatEmbedder
from handbook_rag.llm.stub import StubChat, StubEmbedder


def dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


async def test_stub_embedder_is_deterministic_unit_length_and_lexical() -> None:
    e = StubEmbedder()
    a, b, c = await e.embed(["yıllık izin hakkı", "yıllık izin hakları", "banka promosyonu"])
    assert len(a) == 64 == await e.dimension()
    assert abs(sum(x * x for x in a) - 1.0) < 1e-6
    assert a == (await e.embed(["yıllık izin hakkı"]))[0]
    assert dot(a, b) > dot(a, c)
    assert e.slug == "stub64"


async def test_stub_embedder_handles_empty_and_short_text() -> None:
    e = StubEmbedder()
    for text in ("", "a", "ab"):
        (v,) = await e.embed([text])
        assert len(v) == 64 and all(math.isfinite(x) for x in v)
        assert abs(sum(x * x for x in v) - 1.0) < 1e-6


async def test_stub_chat_matches_script_by_schema_title_and_substring(tmp_path: Path) -> None:
    script = tmp_path / "s.json"
    script.write_text(
        json.dumps(
            [
                {
                    "schema": "LlmAnswer",
                    "match": "bordromu",
                    "data": {"kind": "answer", "answer_text": "x", "citations": ["bordro/erisim"]},
                }
            ]
        ),
        encoding="utf-8",
    )
    chat = StubChat(script)
    hit = await chat.complete_json(
        system="", user="Soru: Maaş bordromu nereden…", schema={"title": "LlmAnswer"}
    )
    miss = await chat.complete_json(system="", user="Soru: başka", schema={"title": "LlmAnswer"})
    date = await chat.complete_json(system="", user="anything", schema={"title": "BasisDate"})
    assert hit.data["citations"] == ["bordro/erisim"] and hit.model == "stub"
    assert hit.prompt_tokens is None and hit.completion_tokens is None
    assert miss.data == {"kind": "no_basis", "answer_text": "", "citations": []}
    assert date.data == {"date": None}


async def test_stub_chat_first_match_wins_and_schema_must_match(tmp_path: Path) -> None:
    script = tmp_path / "s.json"
    script.write_text(
        json.dumps(
            [
                {"schema": "BasisDate", "match": "izin", "data": {"date": "2025-01-01"}},
                {"schema": "LlmAnswer", "match": "izin", "data": {"kind": "answer", "n": 1}},
                {"schema": "LlmAnswer", "match": "izin", "data": {"kind": "answer", "n": 2}},
            ]
        ),
        encoding="utf-8",
    )
    chat = StubChat(script)
    result = await chat.complete_json(system="", user="yıllık izin", schema={"title": "LlmAnswer"})
    assert result.data["n"] == 1


async def test_stub_chat_without_script_uses_defaults() -> None:
    chat = StubChat(None)
    result = await chat.complete_json(system="", user="x", schema={"title": "LlmAnswer"})
    assert result.data["kind"] == "no_basis"


def test_make_clients_returns_stubs_or_http_clients() -> None:
    chat, embedder = make_clients(Settings(_env_file=None, llm_provider="stub"))
    assert isinstance(chat, StubChat) and isinstance(embedder, StubEmbedder)

    chat, embedder = make_clients(Settings(_env_file=None, llm_provider="openai_compat"))
    assert isinstance(chat, OpenAICompatChat) and isinstance(embedder, OpenAICompatEmbedder)
    assert embedder.slug == "embeddinggemma-300m"


def test_make_clients_passes_the_configured_timeout_to_both_clients() -> None:
    chat, embedder = make_clients(Settings(_env_file=None, llm_timeout_s=12.5))
    assert isinstance(chat, OpenAICompatChat) and isinstance(embedder, OpenAICompatEmbedder)
    assert chat._http.timeout.read == 12.5
    assert embedder._http.timeout.read == 12.5
