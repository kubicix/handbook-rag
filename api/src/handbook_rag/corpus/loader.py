import re
from datetime import date
from pathlib import Path
from typing import Any, Literal, cast

import yaml

from handbook_rag.corpus.model import Clause, CollectionInfo, Passage

CLAUSE_HEADING = re.compile(r"^## (?P<heading>.+?) \{#(?P<id>[a-z0-9/_-]+)\}\s*$")
FRONT_MATTER_FENCE = "---\n"
TRANSLATION_STATUSES = ("original", "reviewed", "machine")
REQUIRED_FRONT_MATTER = ("collection", "doc_id", "title", "lang", "license", "translation_status")
COLLECTION_KINDS = ("archive", "fictional")


class CorpusError(ValueError):
    """A corpus file that cannot be loaded. `message` is the problem without the path."""

    def __init__(self, path: Path, message: str) -> None:
        super().__init__(f"{path}: {message}")
        self.path = path
        self.message = message


def _optional_date(value: Any) -> date | None:
    if value is None or isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def _optional_str(value: Any) -> str | None:
    return None if value is None else str(value)


def split_front_matter(text: str, path: Path) -> tuple[dict[str, Any], int]:
    """Return the parsed front matter and the offset where the document body starts."""
    if not text.startswith(FRONT_MATTER_FENCE):
        raise CorpusError(path, "missing YAML front matter")
    close = text.find("\n" + FRONT_MATTER_FENCE, len(FRONT_MATTER_FENCE) - 1)
    if close < 0:
        raise CorpusError(path, "unterminated YAML front matter")
    try:
        meta = yaml.safe_load(text[len(FRONT_MATTER_FENCE) : close + 1])
    except (ValueError, yaml.YAMLError) as error:
        raise CorpusError(path, f"front matter is not valid YAML: {error}") from error
    if not isinstance(meta, dict):
        raise CorpusError(path, "front matter is not a mapping")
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
                raise CorpusError(path, f"H2 heading without a clause ID: {line.strip()}")
            if sections:
                clause_id, heading, start, _ = sections[-1]
                sections[-1] = (clause_id, heading, start, offset)
            sections.append((match["id"], match["heading"], offset + len(line), len(text)))
        offset += len(line)
    return sections


def load_file(path: Path, collection_root: Path, collection_id: str, lang: str) -> list[Clause]:
    """Load the clauses of one document; raise CorpusError when its front matter is wrong."""
    text = path.read_text(encoding="utf-8")
    meta, body_start = split_front_matter(text, path)
    missing = [key for key in REQUIRED_FRONT_MATTER if meta.get(key) is None]
    if missing:
        raise CorpusError(path, f"front matter lacks {', '.join(missing)}")
    if meta["collection"] != collection_id:
        raise CorpusError(path, f"front matter collection is not {collection_id!r}")
    if meta["lang"] != lang:
        raise CorpusError(
            path, f"front matter lang {meta['lang']!r} does not match directory {lang!r}"
        )
    if meta["translation_status"] not in TRANSLATION_STATUSES:
        raise CorpusError(
            path,
            f"translation_status {meta['translation_status']!r} must be one of "
            + ", ".join(TRANSLATION_STATUSES),
        )
    versions: dict[str, dict[str, Any]] = meta.get("clauses") or {}
    if not isinstance(versions, dict) or not all(
        v is None or isinstance(v, dict) for v in versions.values()
    ):
        raise CorpusError(path, "front matter clauses must map clause IDs to mappings")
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
        clauses.extend(load_file(path, collection_root, collection_id, lang))
    return clauses


def collection_ids(root: Path) -> list[str]:
    """Names of the directories under root that hold a `collection.yaml`, sorted."""
    return sorted(p.name for p in root.iterdir() if (p / "collection.yaml").is_file())


def load_collection_info(root: Path, collection_id: str) -> CollectionInfo:
    """Read `<root>/<collection_id>/collection.yaml`; raise CorpusError when it is wrong."""
    path = root / collection_id / "collection.yaml"
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, yaml.YAMLError) as error:
        raise CorpusError(path, f"cannot read collection.yaml: {error}") from error
    if not isinstance(raw, dict):
        raise CorpusError(path, "collection.yaml is not a mapping")
    keys = ("id", "name", "kind", "license", "languages", "sample_questions")
    missing = [key for key in keys if raw.get(key) is None]
    if missing:
        raise CorpusError(path, f"collection.yaml lacks {', '.join(missing)}")
    if raw["id"] != collection_id:
        raise CorpusError(path, f"id {raw['id']!r} does not match directory {collection_id!r}")
    if raw["kind"] not in COLLECTION_KINDS:
        raise CorpusError(
            path, f"kind {raw['kind']!r} must be one of {', '.join(COLLECTION_KINDS)}"
        )
    for key in ("languages", "sample_questions"):
        if not isinstance(raw[key], list):
            raise CorpusError(path, f"{key} must be a list")
    return CollectionInfo(
        id=str(raw["id"]),
        name=str(raw["name"]),
        kind=raw["kind"],
        license=str(raw["license"]),
        languages=[str(lang) for lang in raw["languages"]],
        sample_questions=[str(q) for q in raw["sample_questions"]],
    )


def list_collections(root: Path) -> list[CollectionInfo]:
    """Info of every collection under root, sorted by directory name."""
    return [load_collection_info(root, cid) for cid in collection_ids(root)]


def corpus_stats(root: Path) -> list[dict[str, Any]]:
    """One row per collection, language and translation status, over the loaded documents."""
    rows: list[dict[str, Any]] = []
    for info in list_collections(root):
        for lang in info.languages:
            if not (root / info.id / lang).is_dir():
                continue
            clauses = load_collection(root, info.id, lang)
            for status in TRANSLATION_STATUSES:
                group = [c for c in clauses if c.translation_status == status]
                if group:
                    rows.append(
                        {
                            "collection": info.id,
                            "lang": lang,
                            "translation_status": status,
                            "documents": len({c.source_path for c in group}),
                            "clauses": len(group),
                            "characters": sum(len(c.text) for c in group),
                        }
                    )
    return rows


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
