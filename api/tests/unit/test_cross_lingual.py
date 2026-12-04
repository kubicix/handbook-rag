"""`eval retrieval --index-lang en`: Turkish questions against the English index."""

import argparse
from pathlib import Path
from typing import Any

import pytest

from handbook_rag import cli
from handbook_rag.config import Settings
from handbook_rag.eval.dataset import load_questions
from handbook_rag.eval.report import render_retrieval_markdown
from handbook_rag.eval.retrieval_eval import RetrievalReport
from handbook_rag.eval.runinfo import RunInfo
from handbook_rag.retrieval.service import SearchUnavailable

REPO = Path(__file__).parents[3]


def make_info() -> RunInfo:
    return RunInfo(
        date="2026-12-04", commit="abc123", dirty=False, corpus_sha256="c" * 64,
        questions_sha256="q" * 64, split="dev", embed_model="bge-m3:567m",
        embed_digest="sha256:e1", llm_model="gemma4:12b", llm_digest="unknown",
        prompt_version="p0", hardware="test", repeats=1,
    )  # fmt: skip


class FakeHit:
    rank = 1
    passage_id = "p1"
    clause_ids: list[str] = []


class FakeSearch:
    calls: list[dict[str, Any]] = []

    def __init__(self, *_: Any) -> None:
        FakeSearch.calls = []

    async def search(self, **kwargs: Any) -> list[FakeHit]:
        FakeSearch.calls.append(kwargs)
        return [FakeHit()]


class FakeEs:
    async def close(self) -> None:
        return None


async def _info(*_: Any, **__: Any) -> Any:
    return make_info()


def _args(index_lang: str) -> argparse.Namespace:
    return argparse.Namespace(
        split="dev", lang="tr", index_lang=index_lang, chunker="clause", depth=10
    )


async def test_english_index_run_scores_only_clef_questions_with_english_gold(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(cli, "make_es", lambda _: FakeEs())
    monkeypatch.setattr(cli, "make_clients", lambda _: (None, None))
    monkeypatch.setattr(cli, "SearchService", FakeSearch)
    monkeypatch.setattr(cli, "collect_run_info", _info)
    settings = Settings(_env_file=None, data_dir=REPO / "data" / "collections")
    report = await cli._retrieval_report(_args("en"), REPO, settings)

    with_gold = [q for q in load_questions(REPO / "eval/questions/dev.jsonl") if q.gold_clause_ids]
    scored = {r.question_id for r in report.rows}
    assert scored and {r.collection for r in report.rows} == {"clef"}
    assert {c["lang"] for c in FakeSearch.calls} == {"en"}
    assert {c["collection_id"] for c in FakeSearch.calls} == {"clef"}
    assert report.config["lang"] == "tr" and report.config["index_lang"] == "en"
    skipped = report.config["questions skipped (gold not in the English set)"]
    assert skipped == len(with_gold) - len(scored) > 0  # the Örnek Şirket questions at least
    assert report.config["questions scored (with gold clauses)"] == len(scored)


async def test_same_language_run_skips_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "make_es", lambda _: FakeEs())
    monkeypatch.setattr(cli, "make_clients", lambda _: (None, None))
    monkeypatch.setattr(cli, "SearchService", FakeSearch)
    monkeypatch.setattr(cli, "collect_run_info", _info)
    settings = Settings(_env_file=None, data_dir=REPO / "data" / "collections")
    report = await cli._retrieval_report(_args("tr"), REPO, settings)
    with_gold = [q for q in load_questions(REPO / "eval/questions/dev.jsonl") if q.gold_clause_ids]
    assert {r.question_id for r in report.rows} == {q.id for q in with_gold}
    assert {c["lang"] for c in FakeSearch.calls} == {"tr"}
    assert report.config["index_lang"] == "tr"
    assert report.config["questions skipped (gold not in the English set)"] == 0


def test_index_lang_defaults_to_lang(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    seen: list[tuple[str, str]] = []

    async def fake_report(args: Any, repo: Path, settings: Settings) -> Any:
        seen.append((args.lang, args.index_lang))
        raise SearchUnavailable("stop here")

    monkeypatch.setattr(cli, "_retrieval_report", fake_report)
    monkeypatch.setenv("LLM_PROVIDER", "openai_compat")
    out = ["--out", str(tmp_path / "o.json"), "--repo", str(tmp_path)]
    for extra in ([], ["--index-lang", "en"], ["--lang", "en"]):
        with pytest.raises(SystemExit):
            cli.main(["eval", "retrieval", "--split", "dev", *out, *extra])
    assert seen == [("tr", "tr"), ("tr", "en"), ("en", "en")]


def test_report_header_shows_index_lang_and_skipped() -> None:
    report = RetrievalReport(
        info=make_info(),
        config={
            "lang": "tr",
            "index_lang": "en",
            "questions skipped (gold not in the English set)": 14,
        },
        rows=[],
    )
    header = render_retrieval_markdown(report)
    assert "- index_lang: en" in header
    assert "- questions skipped (gold not in the English set): 14" in header
