import hashlib
import io
import json
import posixpath
import tarfile
from pathlib import Path

import httpx

ARCHIVE_URL = "https://codeload.github.com/clef/handbook/tar.gz/{commit}"
LICENSE_ID = "CC0-1.0"


def git_blob_sha(content: bytes) -> str:
    """The SHA-1 Git gives a file with this content (its blob object ID)."""
    return hashlib.sha1(b"blob %d\0" % len(content) + content).hexdigest()


def _archive_members(archive: bytes) -> dict[str, bytes]:
    """Regular files of the tarball by path below its top directory; nothing is executed."""
    members: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
        for member in tar.getmembers():
            if not member.isfile():
                continue
            _, _, relative = member.name.partition("/")
            if not relative or relative.startswith("/") or ".." in relative.split("/"):
                continue
            extracted = tar.extractfile(member)
            if extracted is not None:
                members[posixpath.normpath(relative)] = extracted.read()
    return members


async def import_clef(
    root: Path, commit: str, *, transport: httpx.AsyncBaseTransport | None = None
) -> int:
    """Download the Clef handbook at `commit` and write it under `<root>/clef`; return the count.

    Every `.md` file except README.md is written byte for byte to `clef/en/` with its original
    relative path. `SOURCES.json` records the commit, the licence and, for each file, its path
    relative to `clef/en/`, its Git blob SHA and its size. The licence text goes to
    `LICENSE-CC0.txt`.
    """
    async with httpx.AsyncClient(
        transport=transport, follow_redirects=True, timeout=60.0
    ) as client:
        response = await client.get(ARCHIVE_URL.format(commit=commit))
        response.raise_for_status()
    members = _archive_members(response.content)
    documents = {
        path: content
        for path, content in members.items()
        if path.endswith(".md") and posixpath.basename(path) != "README.md"
    }
    collection = root / "clef"
    files = []
    for path in sorted(documents):
        target = collection / "en" / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(documents[path])
        files.append(
            {"path": path, "blob_sha": git_blob_sha(documents[path]), "bytes": len(documents[path])}
        )
    if "LICENSE" in members:
        (collection / "LICENSE-CC0.txt").write_bytes(members["LICENSE"])
    manifest = {"commit": commit, "license": LICENSE_ID, "files": files}
    (collection / "SOURCES.json").write_bytes(
        (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    )
    return len(files)


def verify_sources(root: Path) -> list[str]:
    """Compare `clef/en/` with `SOURCES.json`; return one message per difference."""
    collection = root / "clef"
    try:
        manifest = json.loads((collection / "SOURCES.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return [f"SOURCES.json: cannot read SOURCES.json: {error}"]
    errors = []
    listed = set()
    for entry in manifest["files"]:
        path = entry["path"]
        listed.add(path)
        target = collection / "en" / path
        if not target.is_file():
            errors.append(f"en/{path}: file is missing")
            continue
        content = target.read_bytes()
        if git_blob_sha(content) != entry["blob_sha"] or len(content) != entry["bytes"]:
            errors.append(f"en/{path}: file changed since the import")
    for target in sorted((collection / "en").rglob("*.md")):
        path = target.relative_to(collection / "en").as_posix()
        if path not in listed:
            errors.append(f"en/{path}: file is not in SOURCES.json")
    return errors
