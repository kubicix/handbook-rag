import json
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
SIDECAR = "en.clauses.yaml"
SOURCES = "SOURCES.json"
GROUP_CHARS = 800
H1 = re.compile(r"^#(?!#)\s*(\S.*?)\s*$")
HEADING = re.compile(r"^(#{2,6})\s*(\S.*?)\s*$")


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


def doc_slug(stem: str) -> str:
    """Lower-case the stem, replace each run of characters outside [a-z0-9] by one hyphen, trim."""
    return re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-")


def _lines(text: str) -> list[tuple[int, str]]:
    """Offset and content (without newline) of each line."""
    lines = []
    offset = 0
    for line in text.splitlines(keepends=True):
        lines.append((offset, line.rstrip("\n")))
        offset += len(line)
    return lines


def _title_and_body(text: str, stem: str) -> tuple[str, int]:
    """The text of the H1 line and the offset after it; a file without an H1 is titled by stem."""
    for offset, line in _lines(text):
        if not line.strip():
            continue
        match = H1.match(line)
        if match is None:
            break
        return match[1], offset + len(line) + 1
    return stem, 0


def _headings(text: str, body_start: int) -> list[tuple[int, int, int, str]]:
    """(line start, line end, level, text) of each H2 to H6 line outside code fences."""
    found = []
    in_fence = False
    for offset, line in _lines(text):
        if line.startswith("```"):
            in_fence = not in_fence
        elif offset >= body_start and not in_fence:
            match = HEADING.match(line)
            if match is not None:
                found.append((offset, offset + len(line), len(match[1]), match[2]))
    return found


def _paragraphs(text: str, body_start: int) -> list[tuple[int, int]]:
    """(start, end) of each block of non-blank lines after body_start, without outer whitespace."""
    spans: list[tuple[int, int]] = []
    open_span: tuple[int, int] | None = None
    for offset, line in _lines(text):
        if offset < body_start:
            continue
        if line.strip():
            start = open_span[0] if open_span else offset + len(line) - len(line.lstrip())
            open_span = (start, offset + len(line.rstrip()))
        elif open_span:
            spans.append(open_span)
            open_span = None
    if open_span:
        spans.append(open_span)
    return spans


def _trim(text: str, start: int, end: int) -> tuple[int, int] | None:
    chunk = text[start:end]
    stripped = chunk.strip()
    if not stripped:
        return None
    start += len(chunk) - len(chunk.lstrip())
    return start, start + len(stripped)


def _english_spans(
    text: str, body_start: int, title: str, ranges: dict[str, list[int]] | None, path: Path
) -> list[tuple[str, str, int, int]]:
    """(clause_id suffix or "", heading, start, end) of each English clause of one file.

    With a sidecar entry, a clause is a paragraph range and the heading is the last heading
    before it. Without one, a clause is an H2 section (the text before the first H2 is the
    first clause); a file without H2 headings is cut into groups of whole paragraphs of at most
    GROUP_CHARS characters.
    """
    headings = _headings(text, body_start)
    paragraphs = _paragraphs(text, body_start)

    def heading_before(offset: int) -> str:
        return next((h[3] for h in reversed(headings) if h[0] <= offset), title)

    if ranges is not None:
        spans = []
        claimed = -1
        for clause_id, (first, last) in ranges.items():
            if not 0 <= first <= last < len(paragraphs) or first <= claimed:
                raise CorpusError(
                    path,
                    f"{SIDECAR}: {clause_id} paragraphs {[first, last]} are out of range "
                    f"or overlap the previous clause (the file has {len(paragraphs)})",
                )
            claimed = last
            start, end = paragraphs[first][0], paragraphs[last][1]
            spans.append((clause_id, heading_before(start), start, end))
        return spans
    h2 = [h for h in headings if h[2] == 2]
    if h2:
        cuts = [(body_start, body_start, title)]
        cuts += [(h[0], h[1], h[3]) for h in h2]
        ends = [c[0] for c in cuts[1:]] + [len(text)]
        sections = [(cut[2], _trim(text, cut[1], end)) for cut, end in zip(cuts, ends, strict=True)]
        return [("", name, *span) for name, span in sections if span is not None]
    groups: list[tuple[str, str, int, int]] = []
    for start, end in paragraphs:
        if groups and end - groups[-1][2] <= GROUP_CHARS:
            groups[-1] = ("", title, groups[-1][2], end)
        else:
            groups.append(("", title, start, end))
    return groups


def _sidecar(collection_root: Path) -> dict[str, dict[str, list[int]]]:
    """Paragraph ranges of `en.clauses.yaml` by file path relative to `en/`."""
    path = collection_root / SIDECAR
    if not path.is_file():
        return {}
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        return {
            str(entry["file"]): {
                str(cid): [int(n) for n in spec["paragraphs"]]
                for cid, spec in entry["clauses"].items()
            }
            for entry in raw
        }
    except (OSError, ValueError, TypeError, KeyError, AttributeError, yaml.YAMLError) as error:
        raise CorpusError(path, f"cannot read {SIDECAR}: {error}") from error


def load_english_file(
    path: Path,
    collection_root: Path,
    info: CollectionInfo,
    commit: str | None,
    ranges: dict[str, list[int]] | None,
) -> list[Clause]:
    """Load one English original, a Markdown file without front matter.

    The document ID is `doc_slug` of the file stem and the title is the first H1 (the stem
    when the file has none). Clauses come from the sidecar ranges `ranges`, or else from H2
    sections or paragraph groups, with IDs `<doc-slug>/p<n>`, n counted from 1.
    Paragraphs are counted from 0. The clause text is a slice of the file as Python reads it
    with universal newlines, so file_text[start:end] == text.
    """
    text = path.read_text(encoding="utf-8")
    title, body_start = _title_and_body(text, path.stem)
    slug = doc_slug(path.stem)
    clauses = []
    for number, (clause_id, heading, start, end) in enumerate(
        _english_spans(text, body_start, title, ranges, path), start=1
    ):
        clause_id = clause_id or f"{slug}/p{number}"
        clauses.append(
            Clause(
                collection_id=info.id,
                clause_id=clause_id,
                doc_id=slug,
                doc_title=title,
                heading=heading,
                lang="en",
                text=text[start:end],
                family=clause_id,
                version=None,
                valid_from=None,
                valid_to=None,
                validity_basis=None,
                basis_question=None,
                source_path=path.relative_to(collection_root).as_posix(),
                source_commit=commit,
                license=info.license,
                translation_status="original",
                start=start,
                end=end,
            )
        )
    return clauses


def load_collection(root: Path, collection_id: str, lang: str) -> list[Clause]:
    """Load every clause of `<root>/<collection_id>/<lang>/**/*.md`, in path order.

    A Turkish file, or an English file that starts with front matter, is a corpus document
    (`load_file`). Any other English file is an original (`load_english_file`).
    """
    if lang not in ("tr", "en"):
        raise ValueError(f"unsupported language {lang!r}")
    collection_root = root / collection_id
    clauses: list[Clause] = []
    english: tuple[CollectionInfo, str | None, dict[str, dict[str, list[int]]]] | None = None
    for path in sorted((collection_root / lang).rglob("*.md")):
        if lang != "en" or path.read_text(encoding="utf-8").startswith(FRONT_MATTER_FENCE):
            clauses.extend(load_file(path, collection_root, collection_id, lang))
            continue
        if english is None:
            sources = collection_root / SOURCES
            commit = (
                json.loads(sources.read_text(encoding="utf-8"))["commit"]
                if sources.is_file()
                else None
            )
            english = (load_collection_info(root, collection_id), commit, _sidecar(collection_root))
        info, commit, sidecar = english
        key = path.relative_to(collection_root / lang).as_posix()
        clauses.extend(load_english_file(path, collection_root, info, commit, sidecar.get(key)))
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
