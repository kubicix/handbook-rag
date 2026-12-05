from handbook_rag.corpus.store import CorpusStore
from handbook_rag.retrieval.service import Hit


def expand_to_clauses(
    hits: list[Hit],
    store: CorpusStore,
    collection_id: str,
    *,
    lang: str = "tr",
    only: list[str] | None = None,
) -> list[Hit]:
    """Turn window hits into one clause-level hit per distinct clause, in order of first appearance.

    A clause hit takes the score of the first window that carries it and its text, heading,
    title and validity from the store. With `only`, clauses outside it are dropped. Ranks are
    renumbered from 1. Clause IDs the store does not know are skipped.
    """
    keep = set(only) if only is not None else None
    seen: set[str] = set()
    out: list[Hit] = []
    for hit in hits:
        for clause_id in hit.clause_ids:
            if clause_id in seen or (keep is not None and clause_id not in keep):
                continue
            clause = store.clause(collection_id, clause_id, lang)
            if clause is None:
                continue
            seen.add(clause_id)
            out.append(
                Hit(
                    rank=len(out) + 1,
                    passage_id=clause_id,
                    clause_ids=[clause_id],
                    score=hit.score,
                    doc_id=clause.doc_id,
                    doc_title=clause.doc_title,
                    heading=clause.heading,
                    text=clause.text,
                    version=clause.version,
                    valid_from=clause.valid_from,
                    valid_to=clause.valid_to,
                    validity_basis=clause.validity_basis,
                    basis_question=clause.basis_question,
                )
            )
    return out
