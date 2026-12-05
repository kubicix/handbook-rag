"""The answer harness end to end: stub clients over the real, indexed corpus."""

from pathlib import Path

import pytest
from elasticsearch import AsyncElasticsearch
from test_ask import DATA, SCRIPT, samples_settings

from handbook_rag.answer.pipeline import AnswerPipeline
from handbook_rag.config import Settings
from handbook_rag.corpus.store import CorpusStore
from handbook_rag.eval.answer_eval import run_answer_eval
from handbook_rag.eval.dataset import load_questions
from handbook_rag.llm.factory import make_clients
from handbook_rag.llm.stub import StubChat
from handbook_rag.retrieval.service import SearchService

DEV = Path(__file__).parents[3] / "eval" / "questions" / "dev.jsonl"


@pytest.fixture
def pipeline_stub(es_url: str, indexed: tuple[AsyncElasticsearch, Settings]) -> AnswerPipeline:
    """Hybrid retrieval: "Promosyon ne zaman?" shares no word with kariyer/terfi (needs dense)."""
    es, _ = indexed
    settings = samples_settings(es_url, "hybrid")
    _, embedder = make_clients(settings)
    return AnswerPipeline(
        SearchService(es, embedder, settings), StubChat(SCRIPT), CorpusStore(DATA), settings
    )


@pytest.mark.integration
async def test_harness_runs_follow_ups_and_repeats(pipeline_stub: AnswerPipeline) -> None:
    qs = [q for q in load_questions(DEV) if q.id in {"os-dev-001", "os-dev-003"}]
    rows = await run_answer_eval(pipeline_stub, qs, repeats=2)
    assert len(rows) == 4 and {r.repeat for r in rows} == {1, 2}
    payslip = [r for r in rows if r.question_id == "os-dev-001"]
    assert all(r.kind == "answer" and not r.checks.failed() for r in payslip)
    promo = [r for r in rows if r.question_id == "os-dev-003"]
    assert all(r.kind == "clarify" and r.checks.clarify_ok for r in promo)
    assert all(r.follow_up is not None and r.follow_up.kind_ok for r in promo)
    assert all(r.follow_up is not None and not r.follow_up.failed() for r in promo)
    assert promo[0].timings_ms["total"] > 0 and promo[0].passage_ids
