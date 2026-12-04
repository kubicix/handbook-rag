from typing import Literal

from handbook_rag.corpus.model import Clause, Passage

MIN_CLAUSE_OVERLAP = 50
CLAUSE_SEPARATOR = "\n\n"


def chunk(
    clauses: list[Clause],
    chunker: Literal["clause", "fixed"],
    *,
    size: int = 400,
    overlap: int = 80,
) -> list[Passage]:
    """Turn clauses into passages with the clause chunker or the fixed-window chunker.

    `size` and `overlap` apply to the fixed chunker only; they must satisfy 0 <= overlap < size.
    """
    if chunker == "clause":
        return _clause_passages(clauses)
    if chunker == "fixed":
        if not 0 <= overlap < size:
            raise ValueError(f"overlap must satisfy 0 <= overlap < size, got {overlap} and {size}")
        return _fixed_passages(clauses, size, overlap)
    raise ValueError(f"unknown chunker {chunker!r}")


def _clause_passages(clauses: list[Clause]) -> list[Passage]:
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


def _fixed_passages(clauses: list[Clause], size: int, overlap: int) -> list[Passage]:
    """Cut each document into overlapping windows of its clause texts joined by a blank line.

    Documents are the groups of clauses with the same (collection_id, doc_id), in input order.
    A window starts at 0, 320 (size - overlap), 640, ... and covers joined[s:s+size]; windows
    are emitted until one reaches the end of the joined text.
    The passage ID is `{doc_id}#f{n}` where n counts the windows of the document from 0 before
    any is dropped, so n * (size - overlap) is the window start and IDs stay unique when a
    window is dropped. A window keeps every clause that overlaps it by at least
    MIN_CLAUSE_OVERLAP characters or lies completely inside it, and is dropped when it keeps
    none. start and end are offsets in the joined text.
    """
    documents: dict[tuple[str, str], list[Clause]] = {}
    for c in clauses:
        documents.setdefault((c.collection_id, c.doc_id), []).append(c)
    step = size - overlap
    passages: list[Passage] = []
    for (_, doc_id), doc in documents.items():
        joined = CLAUSE_SEPARATOR.join(c.text for c in doc)
        spans: list[tuple[Clause, int, int]] = []
        offset = 0
        for c in doc:
            spans.append((c, offset, offset + len(c.text)))
            offset += len(c.text) + len(CLAUSE_SEPARATOR)
        n = 0
        while joined:
            start = n * step
            end = min(start + size, len(joined))
            members = [
                c
                for c, c_start, c_end in spans
                if min(end, c_end) - max(start, c_start) >= MIN_CLAUSE_OVERLAP
                or (start <= c_start and c_end <= end)
            ]
            if members:
                passages.append(
                    Passage(
                        passage_id=f"{doc_id}#f{n}",
                        clause_ids=tuple(c.clause_id for c in members),
                        chunker="fixed",
                        indexed_text=f"{members[0].doc_title}\n{joined[start:end]}",
                        clause=members[0],
                        start=start,
                        end=end,
                    )
                )
            if end == len(joined):
                break
            n += 1
    return passages
