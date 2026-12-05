from pathlib import Path

import pytest
from answer_fixtures import fill, make_answer_report

from handbook_rag.cli import main
from handbook_rag.eval.answer_eval import AnswerReport
from handbook_rag.eval.report import _share, render_answer_markdown


def test_answer_report_sections() -> None:
    md = render_answer_markdown(make_answer_report())
    for part in (
        "Kind accuracy",
        "Confusion matrix",
        "Citation",
        "Fallback rate",
        "Same kind in every repeat",
        "Latency",
        "p95",
        "Failed questions",
    ):
        assert part in md
    assert "Faithfulness" not in md
    labelled = render_answer_markdown(make_answer_report(), labels={"os-test-001": "supported"})
    assert "Faithfulness" in labelled


def test_answer_report_numbers() -> None:
    md = render_answer_markdown(make_answer_report())
    assert "2/3 (66.7%)" in md  # kind accuracy, repeat 1: one of three questions failed
    assert "r1 2/3, r2 1/1" in md
    assert "| answer | 2 | 0 | 0 | 1 |" in md  # repeat 1 only; one no_basis
    assert "| clarify | 0 | 0 | 0 | 0 |" in md
    assert "### ornek-sirket" in md and "### direct" in md
    assert "os-test-002" in md.split("Failed questions")[1]
    assert "os-test-001" not in md.split("Failed questions")[1]
    assert "## Same kind in every repeat\n\n2/3 (66.7%)" in md  # os-test-001 varied


def test_share_of_nothing_is_not_a_percentage() -> None:
    assert _share(0, 0) == "0/0 (n/a)"
    assert _share(1, 2).startswith("1/2 (50.0%) [")


def test_answer_report_round_trips_through_json() -> None:
    report = make_answer_report()
    assert AnswerReport.model_validate_json(report.model_dump_json()) == report


def _run(*args: str) -> tuple[int, str]:
    try:
        code = main(list(args))
    except SystemExit as exit_:
        code = exit_.code if isinstance(exit_.code, int) else 1
    return code, ""


def test_answers_command_refuses_test_split_without_final(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code, _ = _run("eval", "answers", "--split", "test", "--out", "x.json")
    assert code == 2 and "needs --final" in capsys.readouterr().err


def test_answers_command_refuses_final_on_dev_and_leaves_the_log(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    args = ("eval", "answers", "--split", "dev", "--final", "--out", "x.json")
    code, _ = _run(*args, "--repo", str(tmp_path))
    assert code == 2 and "--final is only for --split test" in capsys.readouterr().err
    assert not (tmp_path / "eval" / "TEST_RUNS.md").exists()


def test_answers_final_refuses_an_unfrozen_repository(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _ = _run(
        "eval", "answers", "--split", "test", "--final", "--out", "x.json", "--repo", str(tmp_path)
    )
    assert code == 2 and "MANIFEST.json is missing" in capsys.readouterr().err


def test_report_command_renders_answers_files_with_labels(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    results = tmp_path / "a.json"
    results.write_text(make_answer_report().model_dump_json(), encoding="utf-8")
    sheet = tmp_path / "l.csv"
    assert main(["eval", "labels", "export", "--in", str(results), "--out", str(sheet)]) == 0
    fill(sheet, ["supported", "partly", "unsupported"])
    capsys.readouterr()
    assert main(["eval", "report", "--in", str(results), "--labels", str(sheet)]) == 0
    out = capsys.readouterr().out
    assert "# Answer evaluation" in out and "supported share: 1/3" in out


def test_pooled_repeats_do_not_widen_the_counts() -> None:
    report = make_answer_report()
    md = render_answer_markdown(report)
    assert "repeat 1 only: n = 3 questions" in md
    assert "Kind accuracy: 2/3" in md and "/4" not in md.split("## Confusion")[0]


def test_report_warns_about_labels_for_other_runs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    results = tmp_path / "a.json"
    results.write_text(make_answer_report().model_dump_json(), encoding="utf-8")
    sheet = tmp_path / "l.csv"
    sheet.write_text(
        "question_id,label\nos-test-001,supported\nos-zzz-999,partly\n", encoding="utf-8-sig"
    )
    assert main(["eval", "report", "--in", str(results), "--labels", str(sheet)]) == 0
    assert "os-zzz-999" in capsys.readouterr().err
