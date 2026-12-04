from pathlib import Path

import pytest

from handbook_rag.eval.dataset import load_questions
from handbook_rag.eval.retrieval_eval import run_retrieval_eval
from handbook_rag.retrieval.service import SearchService

DEV = Path(__file__).parents[3] / "eval" / "questions" / "dev.jsonl"


@pytest.mark.integration
async def test_harness_scores_fixed_chunks_against_clause_gold(search: SearchService) -> None:
    qs = [q for q in load_questions(DEV) if q.gold_clause_ids][:6]
    clause_rows = await run_retrieval_eval(search, qs, chunker="clause")
    fixed_rows = await run_retrieval_eval(search, qs, chunker="fixed")
    assert len(clause_rows) == len(fixed_rows) == 18
    assert all(r.rank is None or 1 <= r.rank <= 10 for r in clause_rows + fixed_rows)
    assert all(len(r.top_ids) <= 10 for r in clause_rows + fixed_rows)
