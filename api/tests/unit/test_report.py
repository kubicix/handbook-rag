from pathlib import Path

import httpx
import pytest

from handbook_rag.cli import main
from handbook_rag.eval.report import render_retrieval_markdown
from handbook_rag.eval.retrieval_eval import RetrievalReport, RetrievalRow
from handbook_rag.eval.runinfo import RunInfo, git_state, ollama_digest


def make_info() -> RunInfo:
    return RunInfo(
        date="2026-12-04",
        commit="abc123",
        dirty=False,
        corpus_sha256="c" * 64,
        questions_sha256="q" * 64,
        split="dev",
        embed_model="bge-m3:567m",
        embed_digest="sha256:e1",
        llm_model="gemma4:12b",
        llm_digest="unknown",
        prompt_version="p0",
        hardware="RTX 4070 12 GB",
        repeats=1,
    )


def make_report(rows: list[RetrievalRow]) -> RetrievalReport:
    config = {"lang": "tr", "chunker": "clause", "depth": 10, "candidate_depth": 20}
    return RetrievalReport(info=make_info(), config=config, rows=rows)


def row(
    qid: str,
    method: str,
    rank: int | None,
    collection: str = "ornek-sirket",
    family: str = "direct",
    tags: list[str] | None = None,
) -> RetrievalRow:
    return RetrievalRow(
        question_id=qid,
        collection=collection,
        family=family,
        tags=tags or [],
        method=method,
        rank=rank,
        top_ids=[],
    )


def test_markdown_report_has_counts_intervals_and_misses() -> None:
    md = render_retrieval_markdown(
        make_report(
            rows=[
                row("q1", "bm25", 1),
                row("q1", "dense", None),
                row("q1", "hybrid", 2),
                row("q2", "bm25", None),
                row("q2", "dense", None),
                row("q2", "hybrid", None),
            ]
        )
    )
    assert "| bm25 | 2 | 1/2 (50.0%)" in md and "[9.5%, 90.5%]" in md
    assert "bm25 vs dense: 1 / 0 / 1" in md
    assert "Missed by every method" in md and "q2" in md
    assert "q1" not in md.split("Missed by every method")[1]
    assert "commit" in md and "corpus" in md and "hardware" in md


def test_markdown_report_slices_by_collection_family_and_tag() -> None:
    md = render_retrieval_markdown(
        make_report(
            rows=[
                row("q1", "bm25", 1, collection="clef", family="limits", tags=["ascii"]),
                row("q2", "bm25", None, collection="ornek-sirket", tags=["ascii", "versioned"]),
            ]
        )
    )
    for heading in ("### clef", "### ornek-sirket", "### limits", "### ascii", "### versioned"):
        assert heading in md
    assert "### ascii\n\n| method | n |" in md


def test_report_round_trips_through_json() -> None:
    report = make_report([row("q1", "bm25", 3)])
    assert RetrievalReport.model_validate_json(report.model_dump_json()) == report


def test_eval_report_command_prints_markdown(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "r.json"
    path.write_text(make_report([row("q1", "bm25", 1)]).model_dump_json(), encoding="utf-8")
    assert main(["eval", "report", "--in", str(path)]) == 0
    assert "| bm25 | 1 | 1/1 (100.0%)" in capsys.readouterr().out


@pytest.fixture
def run_cli(capsys: pytest.CaptureFixture[str]):  # type: ignore[no-untyped-def]
    def run(*args: str) -> tuple[int, str]:
        try:
            code = main(list(args))
        except SystemExit as exit_:
            code = exit_.code if isinstance(exit_.code, int) else 1
        captured = capsys.readouterr()
        return code, captured.out + captured.err

    return run


def test_cli_refuses_test_split_without_final(run_cli) -> None:  # type: ignore[no-untyped-def]
    code, out = run_cli("eval", "retrieval", "--split", "test", "--out", "x.json")
    assert code == 2 and "needs --final" in out
    assert "eval/TEST_RUNS.md" in out


def test_cli_refuses_final_on_the_dev_split(tmp_path: Path, run_cli) -> None:  # type: ignore[no-untyped-def]
    runs = tmp_path / "eval" / "TEST_RUNS.md"
    code, out = run_cli(
        "eval", "retrieval", "--split", "dev", "--final", "--out", "x.json", "--repo", str(tmp_path)
    )
    assert code == 2 and "--final is only for --split test" in out
    assert not runs.exists()


@pytest.mark.parametrize("depth", ["0", "-3"])
def test_cli_refuses_a_depth_below_one(run_cli, depth: str) -> None:  # type: ignore[no-untyped-def]
    code, out = run_cli("eval", "retrieval", "--split", "dev", "--depth", depth, "--out", "x.json")
    assert code == 2 and "must be at least 1" in out


def test_ollama_digest_matches_by_model_name() -> None:
    tags = {"models": [{"name": "bge-m3:567m", "digest": "aa"}, {"name": "x:1", "digest": "bb"}]}
    client = httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json=tags))
    )
    import asyncio

    assert asyncio.run(ollama_digest(client, "http://h:11434/v1", "bge-m3:567m")) == "aa"
    assert asyncio.run(ollama_digest(client, "http://h:11434/v1", "other:1")) == "unknown"


def test_ollama_digest_is_unknown_for_other_servers() -> None:
    import asyncio

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/tags"
        return httpx.Response(404, text="nope")

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    assert asyncio.run(ollama_digest(client, "https://api.example.com/v1", "m")) == "unknown"

    def unreachable(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    client = httpx.AsyncClient(transport=httpx.MockTransport(unreachable))
    assert asyncio.run(ollama_digest(client, "http://localhost:1/v1", "m")) == "unknown"


def test_git_state_reports_commit_and_dirty(tmp_path: Path) -> None:
    import subprocess

    def git(*args: str) -> None:
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
            cwd=tmp_path,
            check=True,
            capture_output=True,
        )

    git("init", "-q")
    (tmp_path / "a.txt").write_text("a")
    git("add", ".")
    git("commit", "-q", "-m", "init")
    commit, dirty = git_state(tmp_path)
    assert len(commit) == 40 and not dirty
    (tmp_path / "a.txt").write_text("b")
    assert git_state(tmp_path)[1] is True
    assert git_state(tmp_path / "nowhere") == ("unknown", True)


def test_markdown_report_labels_follow_the_depth() -> None:
    report = make_report([row("q1", "bm25", 4), row("q2", "bm25", 2)])
    report.config["depth"] = 5
    md = render_retrieval_markdown(report)
    assert "| method | n | Hit@1 | Hit@3 | MRR@5 | Hit@5 |" in md
    assert (
        "| bm25 | 2 | 0/2 (0.0%) [0.0%, 65.8%] | 1/2 (50.0%) [9.5%, 90.5%] | 0.375 | 2/2 (100.0%)"
        in md
    )
    report.config["depth"] = 20
    assert "MRR@10 | Hit@20 |" in render_retrieval_markdown(report)


def test_cli_refuses_stub_mode(
    run_cli,
    monkeypatch: pytest.MonkeyPatch,  # type: ignore[no-untyped-def]
) -> None:
    from handbook_rag.config import get_settings

    monkeypatch.setenv("LLM_PROVIDER", "stub")
    get_settings.cache_clear()
    try:
        code, out = run_cli("eval", "retrieval", "--split", "dev", "--out", "x.json")
    finally:
        get_settings.cache_clear()
    assert code == 2 and "stub mode cannot measure retrieval" in out


def _commit_all(repo: Path) -> None:
    import subprocess

    for args in (["add", "."], ["commit", "-q", "-m", "c"]):
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
            cwd=repo,
            check=True,
            capture_output=True,
        )


def test_dirty_ignores_untracked_and_result_files_but_not_other_changes(tmp_path: Path) -> None:
    import subprocess

    from handbook_rag.cli import _final_refusals

    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "eval").mkdir()
    (tmp_path / "docs" / "results").mkdir(parents=True)
    for name in ("eval/TEST_RUNS.md", "docs/results/r.md", "code.py"):
        (tmp_path / name).write_text("a")
    _commit_all(tmp_path)
    (tmp_path / "untracked.txt").write_text("u")
    (tmp_path / "eval/TEST_RUNS.md").write_text("b")
    (tmp_path / "docs/results/r.md").write_text("b")
    assert git_state(tmp_path)[1] is False
    assert not any("uncommitted" in m for m in _final_refusals(tmp_path))
    (tmp_path / "code.py").write_text("b")
    assert git_state(tmp_path)[1] is True
    assert any("uncommitted" in m for m in _final_refusals(tmp_path))


def test_final_refuses_unfrozen_repository(tmp_path: Path, run_cli) -> None:  # type: ignore[no-untyped-def]
    code, out = run_cli(
        "eval",
        "retrieval",
        "--split",
        "test",
        "--final",
        "--out",
        "x.json",
        "--repo",
        str(tmp_path),
    )
    assert code == 2 and "MANIFEST.json is missing" in out


def test_test_runs_line_uses_the_repo_relative_path(tmp_path: Path) -> None:
    from handbook_rag.cli import _out_label

    assert _out_label(tmp_path / "eval" / "runs" / "a.json", tmp_path) == "eval/runs/a.json"


def test_report_header_names_the_question_language() -> None:
    report = make_report([row("q1", "hybrid", 1)])
    assert "- question language: tr" in render_retrieval_markdown(report)
    english = report.model_copy(
        update={"info": report.info.model_copy(update={"question_lang": "en"})}
    )
    assert "- question language: en" in render_retrieval_markdown(english)
