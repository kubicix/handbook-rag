"""Run the retrieval methods over a question set and record the rank of the first gold hit."""

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from handbook_rag.eval.dataset import Question
from handbook_rag.eval.metrics import first_relevant_rank
from handbook_rag.eval.runinfo import RunInfo
from handbook_rag.retrieval.service import SearchService

CROSS_LINGUAL_COLLECTION = "clef"


class RetrievalRow(BaseModel):
    question_id: str
    collection: str
    family: str
    tags: list[str]
    method: str
    rank: int | None
    top_ids: list[str]


class RetrievalReport(BaseModel):
    info: RunInfo
    config: dict[str, Any]
    rows: list[RetrievalRow]


def load_report(path: Path) -> RetrievalReport:
    return RetrievalReport.model_validate_json(path.read_text(encoding="utf-8"))


def select_cross_lingual(
    questions: Sequence[Question], english_clause_ids: set[str]
) -> tuple[list[Question], int]:
    """Questions that can be scored against the English index, and how many were skipped.

    Only Clef questions qualify (Örnek Şirket has no English original), and only when every
    gold clause exists in the English clause set. Questions without gold are never scored, so
    they are not counted as skipped.
    """
    scored = [
        q
        for q in questions
        if q.gold_clause_ids
        and q.collection == CROSS_LINGUAL_COLLECTION
        and set(q.gold_clause_ids) <= english_clause_ids
    ]
    return scored, sum(1 for q in questions if q.gold_clause_ids) - len(scored)


async def run_retrieval_eval(
    search: SearchService,
    questions: Sequence[Question],
    *,
    methods: Sequence[str] = ("bm25", "dense", "hybrid"),
    lang: str = "tr",
    chunker: str = "clause",
    depth: int = 10,
) -> list[RetrievalRow]:
    """One row per scored question and method; questions without gold clauses are skipped.

    Each method gets its own `search` call with `top_n=depth` and the question's `as_of`.
    `top_ids` are the passage IDs in rank order; `rank` is the first hit whose clause IDs
    overlap the gold clauses.
    """
    rows = []
    for question in questions:
        if not question.gold_clause_ids:
            continue
        gold = set(question.gold_clause_ids)
        for method in methods:
            hits = await search.search(
                collection_id=question.collection,
                query=question.question,
                method=method,  # type: ignore[arg-type]
                top_n=depth,
                as_of=question.as_of,
                lang=lang,
                chunker=chunker,
            )
            rows.append(
                RetrievalRow(
                    question_id=question.id,
                    collection=question.collection,
                    family=question.family,
                    tags=list(question.tags),
                    method=method,
                    rank=first_relevant_rank([h.clause_ids for h in hits], gold),
                    top_ids=[h.passage_id for h in hits],
                )
            )
    return rows
