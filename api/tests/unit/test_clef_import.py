import io
import json
import tarfile
from pathlib import Path

import httpx
import pytest

from handbook_rag.cli import main
from handbook_rag.corpus.clef_import import git_blob_sha, import_clef, verify_sources

COMMIT = "a9a576eb7362d76a5435de69b83bdb650bd86e90"
TOP = f"handbook-{COMMIT}"
FILES = {
    "README.md": b"# Handbook\n",
    "LICENSE": b"CC0 1.0 Universal\n",
    "Mission Statement.md": b"# Mission\r\n\r\nWe\xe2\x80\x99re here.  \r\n",
    "Benefits and Perks/Vacation.md": b"# Vacation\n\nTake it.\n",
}


def _tarball() -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        top = tarfile.TarInfo(TOP + "/")
        top.type = tarfile.DIRTYPE
        tar.addfile(top)
        for name, content in FILES.items():
            info = tarfile.TarInfo(f"{TOP}/{name}")
            info.size = len(content)
            tar.addfile(info, io.BytesIO(content))
    return buffer.getvalue()


def _transport(seen: list[str]) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, content=_tarball())

    return httpx.MockTransport(handler)


def test_git_blob_sha_matches_git() -> None:
    assert git_blob_sha(b"hello\n") == "ce013625030ba8dba906f756967f9e9ca394464a"


async def test_import_writes_bytes_unchanged_and_a_sorted_manifest(tmp_path: Path) -> None:
    seen: list[str] = []
    count = await import_clef(tmp_path, COMMIT, transport=_transport(seen))
    assert count == 2
    assert seen == [f"https://codeload.github.com/clef/handbook/tar.gz/{COMMIT}"]
    en = tmp_path / "clef" / "en"
    assert (en / "Mission Statement.md").read_bytes() == FILES["Mission Statement.md"]
    assert not (en / "README.md").exists()
    manifest = json.loads((tmp_path / "clef" / "SOURCES.json").read_text(encoding="utf-8"))
    assert manifest["commit"] == COMMIT and manifest["license"] == "CC0-1.0"
    assert [f["path"] for f in manifest["files"]] == [
        "Benefits and Perks/Vacation.md",
        "Mission Statement.md",
    ]
    mission = manifest["files"][1]
    assert mission["bytes"] == len(FILES["Mission Statement.md"])
    assert mission["blob_sha"] == git_blob_sha(FILES["Mission Statement.md"])
    assert (tmp_path / "clef" / "LICENSE-CC0.txt").read_bytes() == FILES["LICENSE"]
    assert verify_sources(tmp_path) == []


async def test_verify_sources_reports_changed_missing_and_extra_files(tmp_path: Path) -> None:
    await import_clef(tmp_path, COMMIT, transport=_transport([]))
    en = tmp_path / "clef" / "en"
    (en / "Mission Statement.md").write_bytes(b"# Mission\n")
    (en / "Benefits and Perks" / "Vacation.md").unlink()
    (en / "Extra.md").write_bytes(b"# Extra\n")
    errors = verify_sources(tmp_path)
    assert len(errors) == 3, errors
    assert any("Mission Statement.md" in e and "changed" in e for e in errors)
    assert any("Vacation.md" in e and "missing" in e for e in errors)
    assert any("Extra.md" in e and "not in SOURCES.json" in e for e in errors)


def test_import_clef_command_prints_the_count(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls: list[tuple[Path, str]] = []

    async def fake_import(root: Path, commit: str) -> int:
        calls.append((root, commit))
        return 38

    monkeypatch.setattr("handbook_rag.cli.import_clef", fake_import)
    assert main(["corpus", "import-clef", "--commit", COMMIT, "--data-dir", str(tmp_path)]) == 0
    assert capsys.readouterr().out.strip() == "imported 38 files"
    assert calls == [(tmp_path, COMMIT)]
