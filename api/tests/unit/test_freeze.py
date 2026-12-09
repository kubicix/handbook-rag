import hashlib
import json
from pathlib import Path

import pytest

from handbook_rag.cli import main
from handbook_rag.eval.freeze import (
    DEV_EN,
    check_frozen,
    corpus_tree_sha256,
    file_sha256,
    freeze,
)

REPO = Path(__file__).resolve().parents[3]


@pytest.fixture
def tmp_repo(tmp_path: Path) -> Path:
    (tmp_path / "eval/questions").mkdir(parents=True)
    (tmp_path / "eval/questions/dev.jsonl").write_text('{"id": "d"}\n', encoding="utf-8")
    (tmp_path / "eval/questions/test.jsonl").write_text('{"id": "t"}\n', encoding="utf-8")
    (tmp_path / "data/collections/x").mkdir(parents=True)
    (tmp_path / "data/collections/x/a.md").write_text("# A\n", encoding="utf-8")
    return tmp_path


def test_freeze_appends_and_check_passes(tmp_repo: Path) -> None:
    entry = freeze(tmp_repo, reason="initial freeze", approved_by="Kubilay Birer")
    assert entry["version"] == 1 and len(entry["test_sha256"]) == 64
    assert check_frozen(tmp_repo) == []


def test_check_reports_changed_test_set(tmp_repo: Path) -> None:
    freeze(tmp_repo, reason="initial freeze", approved_by="K")
    (tmp_repo / "eval/questions/test.jsonl").write_text("{}\n", encoding="utf-8")
    assert check_frozen(tmp_repo) == ["eval/questions/test.jsonl changed since manifest version 1"]


def test_check_reports_changed_dev_set(tmp_repo: Path) -> None:
    freeze(tmp_repo, reason="initial freeze", approved_by="K")
    (tmp_repo / "eval/questions/dev.jsonl").write_text("{}\n", encoding="utf-8")
    assert check_frozen(tmp_repo) == ["eval/questions/dev.jsonl changed since manifest version 1"]


def test_check_reports_changed_corpus(tmp_repo: Path) -> None:
    freeze(tmp_repo, reason="initial freeze", approved_by="K")
    (tmp_repo / "data/collections/x/a.md").write_text("# B\n", encoding="utf-8")
    assert check_frozen(tmp_repo) == ["data/collections changed since manifest version 1"]


def test_check_reports_a_missing_manifest(tmp_repo: Path) -> None:
    assert check_frozen(tmp_repo) == ["eval/MANIFEST.json is missing"]


@pytest.mark.parametrize(
    ("reason", "approver"), [("", "K"), ("  ", "K"), ("why", ""), ("why", " ")]
)
def test_freeze_requires_a_reason_and_an_approver(
    tmp_repo: Path, reason: str, approver: str
) -> None:
    with pytest.raises(ValueError):
        freeze(tmp_repo, reason=reason, approved_by=approver)
    assert not (tmp_repo / "eval/MANIFEST.json").exists()


def test_second_freeze_gets_the_next_version_and_the_last_entry_counts(tmp_repo: Path) -> None:
    freeze(tmp_repo, reason="initial freeze", approved_by="K")
    (tmp_repo / "eval/questions/test.jsonl").write_text("{}\n", encoding="utf-8")
    second = freeze(tmp_repo, reason="fixed a gold clause", approved_by="K")
    assert second["version"] == 2
    assert check_frozen(tmp_repo) == []
    entries = json.loads((tmp_repo / "eval/MANIFEST.json").read_text(encoding="utf-8"))["entries"]
    assert [e["version"] for e in entries] == [1, 2]
    assert set(entries[0]) == {
        "version",
        "date",
        "test_sha256",
        "dev_sha256",
        "corpus_tree_sha256",
        "reason",
        "approved_by",
    }


def test_manifest_is_utf8_lf_with_a_trailing_newline(tmp_repo: Path) -> None:
    freeze(tmp_repo, reason="ilk dondurma, İ ş ğ", approved_by="Kubilay")
    raw = (tmp_repo / "eval/MANIFEST.json").read_bytes()
    assert b"\r" not in raw and raw.endswith(b"}\n") and "İ ş ğ".encode() in raw


def test_file_sha256_hashes_bytes_as_stored(tmp_path: Path) -> None:
    lf, crlf = tmp_path / "lf.txt", tmp_path / "crlf.txt"
    lf.write_bytes(b"a\nb\n")
    crlf.write_bytes(b"a\r\nb\r\n")
    assert file_sha256(lf) != file_sha256(crlf)
    assert file_sha256(lf) == hashlib.sha256(b"a\nb\n").hexdigest()


def _tree(root: Path, files: dict[str, bytes]) -> Path:
    for name, data in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return root


def test_corpus_hash_changes_when_one_byte_changes(tmp_path: Path) -> None:
    a = _tree(tmp_path / "a", {"x/a.md": b"hello", "y/b.md": b"world"})
    b = _tree(tmp_path / "b", {"x/a.md": b"hellp", "y/b.md": b"world"})
    assert corpus_tree_sha256(a) != corpus_tree_sha256(b)


def test_corpus_hash_changes_when_a_file_is_renamed(tmp_path: Path) -> None:
    a = _tree(tmp_path / "a", {"x/a.md": b"hello"})
    b = _tree(tmp_path / "b", {"x/c.md": b"hello"})
    assert corpus_tree_sha256(a) != corpus_tree_sha256(b)


def test_corpus_hash_does_not_depend_on_creation_order(tmp_path: Path) -> None:
    files = {"x/a.md": b"1", "x/b.md": b"2", "y/c.md": b"3", "a.md": b"4"}
    a = _tree(tmp_path / "a", files)
    b = _tree(tmp_path / "b", dict(reversed(list(files.items()))))
    assert corpus_tree_sha256(a) == corpus_tree_sha256(b)


def test_corpus_hash_separates_path_from_content(tmp_path: Path) -> None:
    a = _tree(tmp_path / "a", {"ab": b"c"})
    b = _tree(tmp_path / "b", {"a": b"bc"})
    assert corpus_tree_sha256(a) != corpus_tree_sha256(b)


def test_cli_freeze_then_check_frozen(tmp_repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = ["--repo", str(tmp_repo)]
    assert main(["eval", "check-frozen", *repo]) == 1
    assert capsys.readouterr().out.strip() == "eval/MANIFEST.json is missing"
    assert main(["eval", "freeze", "--reason", "r", "--approved-by", "K", *repo]) == 0
    assert json.loads(capsys.readouterr().out)["version"] == 1
    assert main(["eval", "check-frozen", *repo]) == 0
    assert capsys.readouterr().out.strip() == "OK"


def test_english_files_enter_the_manifest(tmp_repo: Path) -> None:
    freeze(tmp_repo, reason="initial", approved_by="Owner")
    assert check_frozen(tmp_repo) == []
    (tmp_repo / DEV_EN).write_text('{"id": "d"}\n', encoding="utf-8")
    assert check_frozen(tmp_repo) == [f"{DEV_EN} is not in manifest version 1"]
    entry = freeze(tmp_repo, reason="add English dev", approved_by="Owner")
    assert entry["dev_en_sha256"] == file_sha256(tmp_repo / DEV_EN)
    assert "test_en_sha256" not in entry and check_frozen(tmp_repo) == []
    (tmp_repo / DEV_EN).write_text('{"id": "e"}\n', encoding="utf-8")
    assert check_frozen(tmp_repo) == [f"{DEV_EN} changed since manifest version 2"]
    (tmp_repo / DEV_EN).unlink()
    assert check_frozen(tmp_repo) == [f"{DEV_EN} is missing (manifest version 2 records it)"]


def test_repository_is_frozen() -> None:
    assert check_frozen(REPO) == []
