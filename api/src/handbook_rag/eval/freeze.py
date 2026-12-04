"""Pin the question sets and the corpus by hash.

`eval/MANIFEST.json` is a JSON object `{"entries": [...]}`. Each entry is
`{version, date, test_sha256, dev_sha256, corpus_tree_sha256, reason, approved_by}`.
Versions start at 1 and grow by one. The last entry is the current freeze.
"""

import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any

MANIFEST = "eval/MANIFEST.json"
TEST = "eval/questions/test.jsonl"
DEV = "eval/questions/dev.jsonl"
COLLECTIONS = "data/collections"


def file_sha256(path: Path) -> str:
    """SHA-256 of the file's bytes, as stored (line endings are not normalised)."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def corpus_tree_sha256(root: Path) -> str:
    """SHA-256 over every file under root (the `data/collections/` directory).

    Files are visited in order of their relative POSIX path (compared as UTF-8 bytes).
    For each file the hash receives: the relative path as UTF-8 bytes, a NUL byte, the
    file's bytes, a NUL byte. Files are read as bytes, so line endings count as stored.
    Directories add nothing, so an empty directory does not change the hash. Every file on
    disk is hashed, untracked and ignored ones included, so before freezing run
    `git status --porcelain --ignored data/collections` and expect empty output.
    """
    files = sorted((p.relative_to(root).as_posix(), p) for p in root.rglob("*") if p.is_file())
    files.sort(key=lambda item: item[0].encode("utf-8"))
    digest = hashlib.sha256()
    for relative, path in files:
        digest.update(relative.encode("utf-8") + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()


def _hashes(repo: Path) -> dict[str, str]:
    return {
        "test_sha256": file_sha256(repo / TEST),
        "dev_sha256": file_sha256(repo / DEV),
        "corpus_tree_sha256": corpus_tree_sha256(repo / COLLECTIONS),
    }


def _entries(repo: Path) -> list[dict[str, Any]]:
    path = repo / MANIFEST
    if not path.is_file():
        return []
    entries: list[dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))["entries"]
    return entries


def freeze(repo: Path, reason: str, approved_by: str) -> dict[str, Any]:
    """Append a manifest entry for the current hashes and return it."""
    if not reason.strip():
        raise ValueError("a freeze needs a reason")
    if not approved_by.strip():
        raise ValueError("a freeze needs the name of the approver")
    entries = _entries(repo)
    entry = {
        "version": entries[-1]["version"] + 1 if entries else 1,
        "date": date.today().isoformat(),
        **_hashes(repo),
        "reason": reason,
        "approved_by": approved_by,
    }
    text = json.dumps({"entries": [*entries, entry]}, indent=2, ensure_ascii=False)
    (repo / MANIFEST).write_text(text + "\n", encoding="utf-8", newline="\n")
    return entry


def check_frozen(repo: Path) -> list[str]:
    """Compare the current hashes with the last manifest entry; return one message per change."""
    if not (repo / MANIFEST).is_file():
        return [f"{MANIFEST} is missing"]
    entries = _entries(repo)
    if not entries:
        return [f"{MANIFEST} has no entries"]
    last = entries[-1]
    current = _hashes(repo)
    labels = (
        ("test_sha256", TEST),
        ("dev_sha256", DEV),
        ("corpus_tree_sha256", COLLECTIONS),
    )
    return [
        f"{label} changed since manifest version {last['version']}"
        for key, label in labels
        if current[key] != last[key]
    ]
