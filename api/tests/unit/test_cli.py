from pathlib import Path

import pytest

from handbook_rag.cli import main

FIXTURES = Path(__file__).parents[1] / "fixtures"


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
