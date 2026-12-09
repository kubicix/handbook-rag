"""Pin the question sets and the corpus by hash.

`eval/MANIFEST.json` is a JSON object `{"entries": [...]}`. Each entry is
`{version, date, test_sha256, dev_sha256, corpus_tree_sha256, reason, approved_by}`, plus
`dev_en_sha256` and `test_en_sha256` for each English question file that existed at the
freeze. Entries without the English keys stay valid. Versions start at 1 and grow by one.
The last entry is the current freeze.
"""

import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any

MANIFEST = "eval/MANIFEST.json"
TEST = "eval/questions/test.jsonl"
DEV = "eval/questions/dev.jsonl"
DEV_EN = "eval/questions/dev-en.jsonl"
TEST_EN = "eval/questions/test-en.jsonl"
ENGLISH = (("dev_en_sha256", DEV_EN), ("test_en_sha256", TEST_EN))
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
    """Hashes of the Turkish files and the corpus, and of each English file that exists."""
    hashes = {
        "test_sha256": file_sha256(repo / TEST),
        "dev_sha256": file_sha256(repo / DEV),
        "corpus_tree_sha256": corpus_tree_sha256(repo / COLLECTIONS),
    }
    for key, path in ENGLISH:
        if (repo / path).is_file():
            hashes[key] = file_sha256(repo / path)
    return hashes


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
    """Compare the current hashes with the last manifest entry; return one message per change.

    An English file that exists but has no key in the last entry, and a key of the last entry
    whose English file is gone, are reported too.
    """
    if not (repo / MANIFEST).is_file():
        return [f"{MANIFEST} is missing"]
    entries = _entries(repo)
    if not entries:
        return [f"{MANIFEST} has no entries"]
    last = entries[-1]
    current = _hashes(repo)
    version = last["version"]
    labels = (
        ("test_sha256", TEST),
        ("dev_sha256", DEV),
        ("corpus_tree_sha256", COLLECTIONS),
        *ENGLISH,
    )
    errors = []
    for key, label in labels:
        if key in current and key in last:
            if current[key] != last[key]:
                errors.append(f"{label} changed since manifest version {version}")
        elif key in current:
            errors.append(f"{label} is not in manifest version {version}")
        elif key in last:
            errors.append(f"{label} is missing (manifest version {version} records it)")
    return errors
