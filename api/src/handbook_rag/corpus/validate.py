from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

import yaml

from handbook_rag.corpus.loader import (
    CorpusError,
    load_collection,
    load_collection_info,
    load_file,
    split_front_matter,
)
from handbook_rag.corpus.model import Clause, CollectionInfo

BANNER = "Örnek Şirket · kurgusal politika"
MAX_CLAUSE_CHARS = 1500


def _relative(path: Path, collection_root: Path) -> str:
    try:
        return path.relative_to(collection_root).as_posix()
    except ValueError:
        return path.as_posix()


def _duplicates(clauses: list[Clause]) -> list[str]:
    first: dict[str, Clause] = {}
    errors = []
    for c in clauses:
        earlier = first.setdefault(c.clause_id, c)
        if earlier is not c:
            also = (
                f" (also in {earlier.source_path})" if earlier.source_path != c.source_path else ""
            )
            errors.append(f"{c.source_path}: duplicate clause id {c.clause_id}{also}")
    return errors


def _check_turkish_file(
    path: Path, collection_root: Path, clauses: list[Clause], fictional: bool
) -> list[str]:
    """Rules of one Turkish document: banner, orphan front-matter entries, clause size."""
    rel = _relative(path, collection_root)
    text = path.read_text(encoding="utf-8")
    meta, body_start = split_front_matter(text, path)
    errors = []
    if fictional and text[body_start:].split("\n", 1)[0].strip() != BANNER:
        errors.append(f"{rel}: first body line must be '{BANNER}'")
    headings = {c.clause_id for c in clauses}
    for clause_id in meta.get("clauses") or {}:
        if clause_id not in headings:
            errors.append(f"{rel}: front matter names {clause_id} but no heading has it")
    for c in clauses:
        if not c.text:
            errors.append(f"{rel}: {c.clause_id}: clause text is empty")
        elif len(c.text) > MAX_CLAUSE_CHARS:
            errors.append(
                f"{rel}: {c.clause_id}: clause text exceeds {MAX_CLAUSE_CHARS} characters"
            )
    return errors


def _check_families(clauses: list[Clause]) -> list[str]:
    """Rules of versioned families: two or more versions, a basis, no overlapping intervals."""
    families: dict[str, list[Clause]] = defaultdict(list)
    for c in clauses:
        if c.version is not None:
            families[c.family].append(c)
    errors = []
    for family, members in families.items():
        if len(members) < 2:
            errors.append(
                f"{members[0].source_path}: {family}: "
                "a versioned family needs at least two versions"
            )
        for c in members:
            if not c.validity_basis or not c.basis_question:
                errors.append(
                    f"{c.source_path}: {c.clause_id}: "
                    "validity_basis and basis_question are required"
                )
            if c.valid_from is None:
                errors.append(f"{c.source_path}: {c.clause_id}: valid_from is required")
        dated = sorted((c for c in members if c.valid_from is not None), key=_valid_from)
        for earlier, later in zip(dated, dated[1:], strict=False):
            if earlier.clause_id == later.clause_id:
                continue  # a duplicated ID is reported by _duplicates
            if later.valid_from is not None and later.valid_from <= (earlier.valid_to or date.max):
                errors.append(
                    f"{earlier.source_path}: {family}: validity intervals overlap "
                    f"({earlier.clause_id} and {later.clause_id})"
                )
                break
    return errors


def _valid_from(clause: Clause) -> date:
    return clause.valid_from or date.min


def _check_catalog(collection_root: Path, clause_ids: set[str]) -> list[str]:
    path = collection_root / "catalog.yaml"
    try:
        catalog: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, yaml.YAMLError) as error:
        return [f"catalog.yaml: cannot read catalog.yaml: {error}"]
    if not isinstance(catalog, dict):
        return ["catalog.yaml: catalog.yaml must map clause IDs to rules"]
    keys = {str(key) for key in catalog}
    if keys == clause_ids:
        return []
    only_catalog = ", ".join(sorted(keys - clause_ids)) or "none"
    only_documents = ", ".join(sorted(clause_ids - keys)) or "none"
    return [
        "catalog.yaml: catalog.yaml and documents differ "
        f"(only in catalog: {only_catalog}; only in documents: {only_documents})"
    ]


def _load_turkish(
    collection_root: Path, info: CollectionInfo, errors: list[str]
) -> tuple[list[Clause], bool]:
    """Load every Turkish file on its own, so one broken file does not hide the others.

    Returns the clauses and whether any file failed to load.
    """
    clauses: list[Clause] = []
    failed = False
    for path in sorted((collection_root / "tr").rglob("*.md")):
        try:
            loaded = load_file(path, collection_root, info.id, "tr")
        except CorpusError as error:
            errors.append(f"{_relative(path, collection_root)}: {error.message}")
            failed = True
            continue
        except (ValueError, TypeError) as error:
            errors.append(f"{_relative(path, collection_root)}: invalid front matter: {error}")
            failed = True
            continue
        errors.extend(_check_turkish_file(path, collection_root, loaded, info.kind == "fictional"))
        clauses.extend(loaded)
    return clauses, failed


def validate_collection(root: Path, collection_id: str) -> list[str]:
    """Return one message per problem in a collection; an empty list means it is valid.

    Every message starts with the file it is about, relative to the collection root. The
    function reports problems on which the loader raises; it does not raise itself.
    """
    collection_root = root / collection_id
    try:
        info = load_collection_info(root, collection_id)
    except CorpusError as error:
        return [f"collection.yaml: {error.message}"]
    errors: list[str] = []
    for lang in info.languages:
        if lang not in ("tr", "en"):
            errors.append(f"collection.yaml: unsupported language {lang!r}")
        elif (collection_root / lang).is_dir():
            if lang == "tr":
                tr_clauses, load_failed = _load_turkish(collection_root, info, errors)
                errors.extend(_duplicates(tr_clauses))
                errors.extend(_check_families(tr_clauses))
                if (collection_root / "catalog.yaml").is_file() and not load_failed:
                    errors.extend(
                        _check_catalog(collection_root, {c.clause_id for c in tr_clauses})
                    )
            else:
                try:
                    errors.extend(_duplicates(load_collection(root, collection_id, lang)))
                except CorpusError as error:
                    errors.append(f"{_relative(error.path, collection_root)}: {error.message}")
                except (ValueError, TypeError) as error:
                    errors.append(f"{lang}/: invalid document: {error}")
    return errors
