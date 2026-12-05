"""The serving chunker comes from Settings.chunker; callers pass it to SearchService.search."""

from pathlib import Path
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient

from handbook_rag import cli
from handbook_rag.answer.pipeline import AnswerPipeline
from handbook_rag.answer.schema import AskRequest
from handbook_rag.api.app import create_app
from handbook_rag.config import Settings, get_settings
from handbook_rag.corpus.store import CorpusStore
from handbook_rag.llm.stub import StubChat
from handbook_rag.retrieval.service import SearchService, SearchUnavailable

REPO_DATA = Path(__file__).parents[3] / "data" / "collections"


class RecordingSearch:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    async def search(self, **kwargs: Any) -> list[Any]:
        self.calls.append(kwargs)
        return []

    async def search_all(self, **kwargs: Any) -> dict[str, list[Any]]:
        self.calls.append(kwargs)
        return {"bm25": [], "dense": [], "hybrid": []}


@pytest.mark.parametrize("chunker", ["clause", "fixed"])
async def test_pipeline_searches_with_the_configured_chunker(chunker: str) -> None:
    settings = Settings(_env_file=None, llm_provider="stub", chunker=chunker)  # type: ignore[arg-type]
    search = RecordingSearch()
    store = CorpusStore(REPO_DATA)
    pipeline = AnswerPipeline(search, StubChat(None), store, settings)  # type: ignore[arg-type]
    await pipeline.ask(AskRequest(collection_id="ornek-sirket", question="izin"))
    assert [c["chunker"] for c in search.calls] == [chunker]
    assert [c["method"] for c in search.calls] == ["hybrid"]


@pytest.mark.parametrize("chunker", ["clause", "fixed"])
async def test_compare_searches_with_the_configured_chunker(
    monkeypatch: pytest.MonkeyPatch, chunker: str
) -> None:
    search = RecordingSearch()
    monkeypatch.setattr("handbook_rag.api.app.SearchService", lambda *a, **k: search)
    settings = Settings(
        _env_file=None,
        llm_provider="stub",
        data_dir=REPO_DATA,
        chunker=chunker,  # type: ignore[arg-type]
    )
    async with AsyncClient(transport=ASGITransport(create_app(settings)), base_url="http://t") as c:
        r = await c.post(
            "/api/search/compare", json={"collection_id": "ornek-sirket", "question": "izin"}
        )
    assert r.status_code == 200
    assert [c["chunker"] for c in search.calls] == [chunker]


def test_search_signature_default_stays_clause() -> None:
    import inspect

    default = inspect.signature(SearchService.search).parameters["chunker"].default
    assert default == "clause"


@pytest.fixture
def settings_env(monkeypatch: pytest.MonkeyPatch):  # type: ignore[no-untyped-def]
    """Set CHUNKER (or clear it) and drop the settings cache around the test."""

    def apply(chunker: str | None) -> None:
        if chunker is None:
            monkeypatch.delenv("CHUNKER", raising=False)
        else:
            monkeypatch.setenv("CHUNKER", chunker)
        get_settings.cache_clear()

    yield apply
    get_settings.cache_clear()


@pytest.mark.parametrize(
    ("env", "flag", "expected"),
    [(None, None, "fixed"), ("clause", None, "clause"), (None, "clause", "clause")],
)
def test_ingest_chunker_defaults_to_the_setting(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    settings_env,  # type: ignore[no-untyped-def]
    env: str | None,
    flag: str | None,
    expected: str,
) -> None:
    seen: list[str] = []

    async def fake_ingest(settings: Settings, *, lang: str, chunker: str) -> int:
        seen.append(chunker)
        return 0

    monkeypatch.setattr(cli, "ingest", fake_ingest)
    settings_env(env)
    argv = ["ingest", "--data-dir", str(tmp_path)] + (["--chunker", flag] if flag else [])
    assert cli.main(argv) == 0
    assert seen == [expected]


@pytest.mark.parametrize(
    ("env", "flag", "expected"),
    [(None, None, "fixed"), ("clause", None, "clause"), (None, "clause", "clause")],
)
def test_eval_retrieval_chunker_defaults_to_the_setting(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    settings_env,  # type: ignore[no-untyped-def]
    env: str | None,
    flag: str | None,
    expected: str,
) -> None:
    seen: list[str] = []

    async def fake_report(args: Any, repo: Path, settings: Settings) -> Any:
        seen.append(args.chunker)
        raise SearchUnavailable("stop here")

    monkeypatch.setattr(cli, "_retrieval_report", fake_report)
    monkeypatch.setenv("LLM_PROVIDER", "openai_compat")
    settings_env(env)
    argv = ["eval", "retrieval", "--split", "dev", "--out", str(tmp_path / "o.json")]
    argv += ["--repo", str(tmp_path)] + (["--chunker", flag] if flag else [])
    with pytest.raises(SystemExit):
        cli.main(argv)
    assert seen == [expected]
