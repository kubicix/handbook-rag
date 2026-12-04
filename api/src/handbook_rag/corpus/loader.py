import re
from datetime import date
from pathlib import Path
from typing import Any, Literal, cast

import yaml

from handbook_rag.corpus.model import Clause, Passage

CLAUSE_HEADING = re.compile(r"^## (?P<heading>.+?) \{#(?P<id>[a-z0-9/_-]+)\}\s*$")
FRONT_MATTER_FENCE = "---\n"


def _optional_date(value: Any) -> date | None:
    if value is None or isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def _optional_str(value: Any) -> str | None:
    return None if value is None else str(value)


def _split_front_matter(text: str, path: Path) -> tuple[dict[str, Any], int]:
    """Return the parsed front matter and the offset where the document body starts."""
    if not text.startswith(FRONT_MATTER_FENCE):
        raise ValueError(f"{path}: missing YAML front matter")
    close = text.find("\n" + FRONT_MATTER_FENCE, len(FRONT_MATTER_FENCE) - 1)
    if close < 0:
        raise ValueError(f"{path}: unterminated YAML front matter")
    meta = yaml.safe_load(text[len(FRONT_MATTER_FENCE) : close + 1])
    if not isinstance(meta, dict):
        raise ValueError(f"{path}: front matter is not a mapping")
    return meta, close + 1 + len(FRONT_MATTER_FENCE)


def _sections(text: str, body_start: int, path: Path) -> list[tuple[str, str, int, int]]:
    """Split the body into (clause_id, heading, start, end) of each clause's raw section text.

    A clause runs from the line after its H2 heading to the next H2 line or the end of the file.
    Text before the first H2 belongs to no clause.
    """
    sections: list[tuple[str, str, int, int]] = []
    offset = body_start
    for line in text[body_start:].splitlines(keepends=True):
        if line.startswith("## "):
            match = CLAUSE_HEADING.match(line.rstrip("\n"))
            if match is None:
                raise ValueError(f"{path}: H2 heading without a clause ID: {line.strip()}")
            if sections:
                clause_id, heading, start, _ = sections[-1]
                sections[-1] = (clause_id, heading, start, offset)
            sections.append((match["id"], match["heading"], offset + len(line), len(text)))
        offset += len(line)
    return sections


def _load_file(path: Path, collection_root: Path, collection_id: str, lang: str) -> list[Clause]:
    text = path.read_text(encoding="utf-8")
    meta, body_start = _split_front_matter(text, path)
    if meta.get("collection") != collection_id:
        raise ValueError(f"{path}: front matter collection is not {collection_id!r}")
    versions: dict[str, dict[str, Any]] = meta.get("clauses") or {}
    clauses = []
    for clause_id, heading, raw_start, raw_end in _sections(text, body_start, path):
        raw = text[raw_start:raw_end]
        stripped = raw.strip()
        start = raw_start + (len(raw) - len(raw.lstrip()))
        extra = versions.get(clause_id) or {}
        clauses.append(
            Clause(
                collection_id=collection_id,
                clause_id=clause_id,
                doc_id=str(meta["doc_id"]),
                doc_title=str(meta["title"]),
                heading=heading,
                lang=cast(Literal["tr", "en"], lang),
                text=stripped,
                family=str(extra.get("family", clause_id)),
                version=_optional_str(extra.get("version")),
                valid_from=_optional_date(extra.get("valid_from")),
                valid_to=_optional_date(extra.get("valid_to")),
                validity_basis=_optional_str(extra.get("validity_basis")),
                basis_question=_optional_str(extra.get("basis_question")),
                source_path=path.relative_to(collection_root).as_posix(),
                source_commit=None,
                license=str(meta["license"]),
                translation_status=meta["translation_status"],
                start=start,
                end=start + len(stripped),
            )
        )
    return clauses


def load_collection(root: Path, collection_id: str, lang: str) -> list[Clause]:
    """Load every clause of `<root>/<collection_id>/<lang>/**/*.md`, in path order."""
    if lang not in ("tr", "en"):
        raise ValueError(f"unsupported language {lang!r}")
    collection_root = root / collection_id
    clauses: list[Clause] = []
    for path in sorted((collection_root / lang).rglob("*.md")):
        clauses.extend(_load_file(path, collection_root, collection_id, lang))
    return clauses


def chunk(clauses: list[Clause], chunker: Literal["clause", "fixed"]) -> list[Passage]:
    """Turn clauses into passages. Only the clause chunker exists in M0."""
    if chunker != "clause":
        raise NotImplementedError(f"chunker {chunker!r} is not implemented yet")
    return [
        Passage(
            passage_id=c.clause_id,
            clause_ids=(c.clause_id,),
            chunker="clause",
            indexed_text=f"{c.doc_title}\n{c.heading}\n{c.text}",
            clause=c,
            start=c.start,
            end=c.end,
        )
        for c in clauses
    ]
