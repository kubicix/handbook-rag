import asyncio
import json
from pathlib import Path

import pytest

from handbook_rag.cli import TEST_RUNS, _log_test_run, main
from handbook_rag.config import Settings
from handbook_rag.eval.answer_eval import AnswerReport
from handbook_rag.eval.freeze import file_sha256
from handbook_rag.eval.retrieval_eval import RetrievalReport
from handbook_rag.eval.runinfo import collect_run_info

FIXTURES = Path(__file__).parents[1] / "fixtures"
RESULTS = Path(__file__).parents[3] / "docs" / "results" / "data"
M3_DEV_FINAL = RESULTS / "m3-dev-final.json"


@pytest.fixture
def tmp_repo(tmp_path: Path) -> Path:
    (tmp_path / "eval/questions").mkdir(parents=True)
    (tmp_path / "eval/questions/dev.jsonl").write_text('{"id": "d"}\n', encoding="utf-8")
    (tmp_path / "eval/questions/dev-en.jsonl").write_text('{"id": "d-en"}\n', encoding="utf-8")
    (tmp_path / "data/collections/x").mkdir(parents=True)
    (tmp_path / "data/collections/x/a.md").write_text("# A\n", encoding="utf-8")
    return tmp_path


def test_ingest_names_the_missing_data_dir(tmp_path: Path) -> None:
    missing = tmp_path / "nope"
    with pytest.raises(SystemExit) as exc:
        main(["ingest", "--data-dir", str(missing)])
    message = str(exc.value)
    assert "Data directory not found" in message
    assert str(missing.resolve()) in message


def test_corpus_validate_prints_the_counts(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["corpus", "validate", "--data-dir", str(FIXTURES / "versions")]) == 0
    assert capsys.readouterr().out.strip() == "OK: 1 collection, 3 clauses"


def test_corpus_validate_prints_one_line_per_error_and_exits_1(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["corpus", "validate", "--data-dir", str(FIXTURES / "bad" / "duplicate_id")]) == 1
    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) == 1 and lines[0].startswith("ornek-sirket/tr/bordro.md: duplicate clause id")


def test_corpus_validate_fails_when_no_collection_is_found(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["corpus", "validate", "--data-dir", str(tmp_path)]) == 1
    assert "No collection.yaml found" in capsys.readouterr().out


def test_corpus_stats_prints_a_markdown_table(capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        main(["corpus", "stats", "--format", "md", "--data-dir", str(FIXTURES / "versions")]) == 0
    )
    lines = capsys.readouterr().out.strip().splitlines()
    assert (
        lines[0] == "| collection | lang | translation_status | documents | clauses | characters |"
    )
    assert lines[1] == "| --- | --- | --- | ---: | ---: | ---: |"
    assert lines[2].startswith("| ornek-sirket | tr | original | 1 | 3 | ")


def test_corpus_validate_writes_utf_8(capfd: pytest.CaptureFixture[str]) -> None:
    root = FIXTURES / "bad" / "missing_banner"
    assert main(["corpus", "validate", "--data-dir", str(root)]) == 1
    assert "Örnek Şirket · kurgusal politika" in capfd.readouterr().out


def test_corpus_commands_find_the_repo_data_dir_without_a_flag(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("DATA_DIR", raising=False)
    monkeypatch.chdir(Path(__file__).parents[1])  # api/, where "data/collections" does not exist
    assert main(["corpus", "validate"]) == 0
    assert capsys.readouterr().out.startswith("OK: ")
    assert main(["corpus", "stats"]) == 0
    assert "| clef | " in capsys.readouterr().out


def test_question_lang_selects_the_english_file(tmp_repo: Path) -> None:
    stub = Settings(llm_provider="stub", data_dir=tmp_repo / "data/collections")
    info = asyncio.run(collect_run_info(stub, "dev", repo=tmp_repo, question_lang="en"))
    assert info.question_lang == "en" and info.prompt_version == "p7"
    assert info.questions_sha256 == file_sha256(tmp_repo / "eval/questions/dev-en.jsonl")
    turkish = asyncio.run(collect_run_info(stub, "dev", repo=tmp_repo))
    assert turkish.question_lang == "tr" and turkish.prompt_version == "p4"
    assert turkish.questions_sha256 == file_sha256(tmp_repo / "eval/questions/dev.jsonl")


def test_old_results_files_load_as_turkish() -> None:
    report = AnswerReport.model_validate_json(M3_DEV_FINAL.read_text(encoding="utf-8"))
    assert report.info.question_lang == "tr"


def test_every_published_results_file_loads_with_its_question_language() -> None:
    files = sorted(RESULTS.glob("*.json"))
    assert len(files) > 30
    for path in files:
        text = path.read_text(encoding="utf-8")
        raw = json.loads(text)
        model = AnswerReport if raw.get("kind") == "answers" else RetrievalReport
        stamped = raw["info"].get("question_lang", "tr")
        assert model.model_validate_json(text).info.question_lang == stamped, path.name


def test_an_english_test_run_is_logged_with_its_language(tmp_repo: Path) -> None:
    stub = Settings(llm_provider="stub", data_dir=tmp_repo / "data/collections")
    info = asyncio.run(collect_run_info(stub, "dev", repo=tmp_repo, question_lang="en"))
    _log_test_run(tmp_repo, info, "answers", tmp_repo / "docs/results/data/x.json")
    line = (tmp_repo / TEST_RUNS).read_text(encoding="utf-8")
    assert line == f"| {info.date} | {info.commit} | answers (en) | docs/results/data/x.json |\n"


def test_english_questions_on_the_english_index_are_refused(
    capsys: pytest.CaptureFixture[str],
) -> None:
    argv = ["eval", "retrieval", "--split", "dev", "--question-lang", "en"]
    assert main([*argv, "--index-lang", "en", "--out", "x.json"]) == 2
    assert "English questions run on the Turkish index only" in capsys.readouterr().err


@pytest.mark.parametrize(
    "langs",
    [
        ["--lang", "en", "--index-lang", "tr"],
        ["--lang", "en"],
        ["--lang", "tr", "--index-lang", "en"],
    ],
)
def test_english_questions_need_both_languages_turkish(
    langs: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    argv = ["eval", "retrieval", "--split", "dev", "--question-lang", "en", *langs]
    assert main([*argv, "--out", "x.json"]) == 2
    assert "English questions run on the Turkish index only" in capsys.readouterr().err


def test_question_lang_only_accepts_tr_and_en() -> None:
    with pytest.raises(SystemExit) as exit_:
        main(["eval", "answers", "--split", "dev", "--question-lang", "de", "--out", "x.json"])
    assert exit_.value.code == 2
