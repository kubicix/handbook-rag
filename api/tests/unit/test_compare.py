from pathlib import Path

import pytest

from handbook_rag.cli import main
from handbook_rag.eval.compare import compare_runs
from handbook_rag.eval.retrieval_eval import RetrievalReport, RetrievalRow
from handbook_rag.eval.runinfo import RunInfo


def make_info(questions_sha256: str, question_lang: str = "tr") -> RunInfo:
    return RunInfo(
        date="2026-12-04",
        commit="abc123",
        dirty=False,
        corpus_sha256="c" * 64,
        questions_sha256=questions_sha256,
        split="dev",
        embed_model="bge-m3:567m",
        embed_digest="sha256:e1",
        llm_model="gemma4:12b",
        llm_digest="unknown",
        prompt_version="p0",
        hardware="RTX 4070 12 GB",
        repeats=1,
        question_lang=question_lang,
    )


def make_run(
    ranks: dict[str, int | None],
    *,
    method: str = "hybrid",
    chunker: str = "clause",
    questions_sha256: str = "q" * 64,
    question_lang: str = "tr",
) -> RetrievalReport:
    rows = [
        RetrievalRow(
            question_id=qid,
            collection="ornek-sirket",
            family="direct",
            tags=[],
            method=method,
            rank=rank,
            top_ids=[],
        )
        for qid, rank in ranks.items()
    ]
    config = {"lang": "tr", "chunker": chunker, "depth": 10, "candidate_depth": 20}
    return RetrievalReport(
        info=make_info(questions_sha256, question_lang), config=config, rows=rows
    )


# Hit@3 per question: q1 a-only, q2 b-only, q3 both, q4 neither (rank 4 is not a Hit@3), q5 a-only.
A = {"q1": 1, "q2": None, "q3": 3, "q4": 4, "q5": 2}
B = {"q1": None, "q2": 2, "q3": 1, "q4": None, "q5": 5}


def test_compare_counts_paired_outcomes_at_k() -> None:
    result = compare_runs(make_run(A), make_run(B))
    assert (result.only_a, result.only_b, result.same) == (2, 1, 2)
    assert (result.hits_a, result.hits_b, result.n) == (3, 2, 5)
    assert result.net == 1
    assert result.method == "hybrid" and result.k == 3


def test_compare_respects_method_and_k() -> None:
    a = make_run(A)
    b = make_run(B)
    a.rows += make_run({"q1": 1, "q2": 1, "q3": 1, "q4": 1, "q5": 1}, method="bm25").rows
    b.rows += make_run(
        {"q1": None, "q2": None, "q3": None, "q4": None, "q5": 2}, method="bm25"
    ).rows
    bm25 = compare_runs(a, b, method="bm25")
    assert (bm25.only_a, bm25.only_b, bm25.same, bm25.net) == (4, 0, 1, 4)
    at1 = compare_runs(a, b, k=1)
    assert (at1.only_a, at1.only_b, at1.same, at1.net) == (1, 1, 3, 0)


def test_compare_is_antisymmetric() -> None:
    forward = compare_runs(make_run(A), make_run(B))
    backward = compare_runs(make_run(B), make_run(A))
    assert (backward.only_a, backward.only_b, backward.net) == (forward.only_b, forward.only_a, -1)


def test_compare_refuses_different_question_files() -> None:
    with pytest.raises(ValueError, match="questions_sha256"):
        compare_runs(make_run(A), make_run(B, questions_sha256="z" * 64))


def test_compare_refuses_different_question_sets() -> None:
    other = {**B, "q6": 1}
    with pytest.raises(ValueError, match="question IDs differ"):
        compare_runs(make_run(A), make_run(other))


def test_compare_refuses_a_missing_method() -> None:
    with pytest.raises(ValueError, match="no 'hybrid' rows"):
        compare_runs(make_run(A), make_run(B, method="bm25"))
    with pytest.raises(ValueError, match="no 'hybrid' rows"):
        compare_runs(make_run(A, method="dense"), make_run(B))


def _write(path: Path, report: RetrievalReport) -> str:
    path.write_text(report.model_dump_json(), encoding="utf-8")
    return str(path)


def test_cli_compare_prints_the_markdown_block(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    a = _write(tmp_path / "a.json", make_run({"q1": 1, "q2": 1, "q3": 1, "q4": None}))
    b = _write(
        tmp_path / "b.json",
        make_run({"q1": None, "q2": None, "q3": None, "q4": None}, chunker="fixed"),
    )
    assert main(["eval", "compare", "--a", a, "--b", b]) == 0
    out = capsys.readouterr().out
    assert "a.json" in out and "b.json" in out
    assert "chunker: fixed" in out and "chunker: clause" in out
    assert "Hit@3 a: 3/4, b: 0/4" in out
    assert "paired (only a / only b / same): 3 / 0 / 1" in out
    assert "net wins: a +3" in out
    assert "separated: yes" in out


def test_cli_compare_not_separated_and_b_wins(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    a = _write(tmp_path / "a.json", make_run({"q1": 1, "q2": None, "q3": None}))
    b = _write(tmp_path / "b.json", make_run({"q1": None, "q2": 1, "q3": 1}))
    assert main(["eval", "compare", "--a", a, "--b", b, "--k", "3"]) == 0
    out = capsys.readouterr().out
    assert "net wins: b +1" in out and "separated: no" in out
    assert main(["eval", "compare", "--a", b, "--b", a]) == 0
    assert "net wins: a +1" in capsys.readouterr().out


def test_cli_compare_net_zero_and_exactly_three(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    same = make_run({"q1": 1})
    p = _write(tmp_path / "a.json", same)
    assert main(["eval", "compare", "--a", p, "--b", p]) == 0
    out = capsys.readouterr().out
    assert "net wins: none" in out and "separated: no" in out
    a = _write(tmp_path / "c.json", make_run({"q1": 1, "q2": 1, "q3": 1}))
    b = _write(tmp_path / "d.json", make_run({"q1": None, "q2": None, "q3": None}))
    assert main(["eval", "compare", "--a", a, "--b", b]) == 0
    assert "separated: yes" in capsys.readouterr().out


def test_cli_compare_exits_2_with_the_refusal_message(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    a = _write(tmp_path / "a.json", make_run(A))
    b = _write(tmp_path / "b.json", make_run(B, questions_sha256="z" * 64))
    assert main(["eval", "compare", "--a", a, "--b", b]) == 2
    captured = capsys.readouterr()
    assert "questions_sha256" in captured.err and captured.out == ""


def test_cli_compare_exits_2_for_missing_or_malformed_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    good = _write(tmp_path / "a.json", make_run(A))
    bad = tmp_path / "bad.json"
    bad.write_text("{not a report", encoding="utf-8")
    for other in (str(tmp_path / "missing.json"), str(bad)):
        assert main(["eval", "compare", "--a", good, "--b", other]) == 2
        captured = capsys.readouterr()
        assert "cannot compare" in captured.err and "Traceback" not in captured.err
        assert captured.out == ""


def test_cli_compare_rejects_k_below_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _write(tmp_path / "a.json", make_run(A))
    for k in ("0", "-1"):
        with pytest.raises(SystemExit) as exit_:
            main(["eval", "compare", "--a", path, "--b", path, "--k", k])
        assert exit_.value.code == 2
        assert "at least 1" in capsys.readouterr().err


def test_compare_across_languages_needs_pair_by_id() -> None:
    tr = make_run(A, questions_sha256="tr-hash")
    en = make_run(B, questions_sha256="en-hash", question_lang="en")
    with pytest.raises(ValueError, match="different question files"):
        compare_runs(tr, en)
    paired = compare_runs(tr, en, pair_by_id=True)
    assert (paired.n, paired.only_a, paired.only_b, paired.same) == (5, 2, 1, 2)


def test_pair_by_id_still_needs_the_same_question_ids() -> None:
    tr = make_run(A, questions_sha256="tr-hash")
    en = make_run({**B, "q6": 1}, questions_sha256="en-hash", question_lang="en")
    with pytest.raises(ValueError, match="question IDs differ"):
        compare_runs(tr, en, pair_by_id=True)


def test_cli_compare_pair_by_id(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    a = _write(tmp_path / "tr.json", make_run(A, questions_sha256="tr-hash"))
    b = _write(tmp_path / "en.json", make_run(B, questions_sha256="en-hash", question_lang="en"))
    assert main(["eval", "compare", "--a", a, "--b", b]) == 2
    assert "different question files" in capsys.readouterr().err
    assert main(["eval", "compare", "--a", a, "--b", b, "--pair-by-id"]) == 0
    out = capsys.readouterr().out
    assert "paired by question ID across question files" in out
    assert "question language: tr" in out and "question language: en" in out
    assert "paired (only a / only b / same): 2 / 1 / 2" in out
    same = _write(tmp_path / "same.json", make_run(A))
    assert main(["eval", "compare", "--a", same, "--b", same, "--pair-by-id"]) == 0
    assert "paired by question ID across question files" not in capsys.readouterr().out
