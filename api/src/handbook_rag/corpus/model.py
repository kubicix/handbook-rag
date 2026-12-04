from dataclasses import dataclass
from datetime import date
from typing import Literal


@dataclass(frozen=True)
class Clause:
    """One policy clause: an H2 section of a corpus document, with its metadata.

    start and end are character offsets of `text` within the source file as Python reads it
    with universal newlines, so file_text[start:end] == text.
    """

    collection_id: str
    clause_id: str
    doc_id: str
    doc_title: str
    heading: str
    lang: Literal["tr", "en"]
    text: str
    family: str
    version: str | None
    valid_from: date | None
    valid_to: date | None
    validity_basis: str | None
    basis_question: str | None
    source_path: str
    source_commit: str | None
    license: str
    translation_status: Literal["original", "reviewed", "machine"]
    start: int
    end: int


@dataclass(frozen=True)
class Passage:
    """A unit of retrieval produced by a chunker from one or more clauses."""

    passage_id: str
    clause_ids: tuple[str, ...]
    chunker: Literal["clause", "fixed"]
    indexed_text: str  # title + heading + text for the clause chunker
    clause: Clause  # metadata carrier (first overlapped clause)
    start: int
    end: int


@dataclass(frozen=True)
class CollectionInfo:
    """Display metadata of one collection, read from its `collection.yaml`."""

    id: str
    name: str
    kind: Literal["archive", "fictional"]
    license: str
    languages: list[str]
    sample_questions: list[str]
