"""The answer harness end to end: stub clients over the real, indexed corpus."""

from pathlib import Path
from typing import Any

import pytest
from elasticsearch import AsyncElasticsearch
from test_ask import DATA, SCRIPT, samples_settings

from handbook_rag.answer.language import QuestionLang
from handbook_rag.answer.pipeline import AnswerPipeline
from handbook_rag.answer.schema import (
    AskRequest,
    AskResponse,
    Citation,
    ClarificationPrompt,
    ClarifyOption,
)
from handbook_rag.config import Settings
from handbook_rag.corpus.store import CorpusStore
from handbook_rag.eval.answer_eval import run_answer_eval
from handbook_rag.eval.dataset import Question, load_questions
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


class _Scripted:
    """A pipeline double: the first question gets `first`, the follow-up gets `second`."""

    def __init__(self, first: AskResponse, second: AskResponse | None = None) -> None:
        self.responses = [first] if second is None else [first, second]

    async def ask(self, req: AskRequest) -> AskResponse:
        return self.responses.pop(0)


def _response(text: str, *, clarify: bool = False, lang: QuestionLang = "tr") -> AskResponse:
    prompt = ClarificationPrompt(
        question="Which one?",
        expects="option",
        options=[ClarifyOption(label="Raise", clause_ids=["a/b"])],
    )
    return AskResponse(
        kind="clarify" if clarify else "answer",
        answer_text="" if clarify else text,
        citations=[]
        if clarify
        else [Citation(clause_id="a/b", doc_title="d", heading="h", version=None)],
        clarification=prompt if clarify else None,
        passages=[],
        fallback=False,
        attempts=1,
        timings_ms={},
        trace_id=None,
        model="stub",
        prompt_version="p",
        answer_lang=lang,
    )


def _question(text: str, include: list[str], **extra: Any) -> Question:
    base = {
        "id": "os-dev-901", "collection": "ornek-sirket", "family": "direct", "tags": [],
        "question": text, "as_of": None, "expected_kinds": ["answer"], "gold_clause_ids": ["a/b"],
        "must_include": include, "must_not_match": [], "clarify_gold": None, "follow_up": None,
    }  # fmt: skip
    return Question.model_validate({**base, **extra})


async def test_english_rows_are_scored_with_english_number_formats() -> None:
    english = _question("How much is the fee, in total?", ["6000"])
    reply = _response("The fee is 6,000 TL.", lang="en")
    rows = await run_answer_eval(_Scripted(reply), [english], repeats=1)
    assert rows[0].checks.must_include_ok is True and rows[0].answer_lang == "en"
    turkish = _question("Ücret toplam ne kadar?", ["6000"])
    rows = await run_answer_eval(_Scripted(_response("Ücret 6,000 TL.")), [turkish], repeats=1)
    assert rows[0].checks.must_include_ok is False  # Turkish reads "6,000" as six
    assert rows[0].answer_lang == "tr"


async def test_rows_record_and_score_the_language_the_pipeline_answered_in() -> None:
    """An English question the pipeline answered in Turkish (p4) is scored and recorded as tr."""
    english = _question("How much is the fee, in total?", ["6000"])
    rows = await run_answer_eval(_Scripted(_response("Ücret 6,000 TL.")), [english], repeats=1)
    assert rows[0].answer_lang == "tr"
    assert rows[0].checks.must_include_ok is False  # read the Turkish way, not re-detected


async def test_english_follow_up_is_scored_in_the_language_of_the_question() -> None:
    follow = {
        "clarification": {"clause_ids": ["a/b"], "date": None},
        "expected_kinds": ["answer"], "gold_clause_ids": ["a/b"], "must_include": ["6000"],
    }  # fmt: skip
    gold = {"expects": "option", "groups": [["a/b"]]}
    english = _question(
        "When do we get the promotion?", [], expected_kinds=["clarify"], clarify_gold=gold,
        follow_up=follow,
    )  # fmt: skip
    scripted = _Scripted(
        _response("", clarify=True, lang="en"), _response("It is 6,000 TL.", lang="en")
    )
    rows = await run_answer_eval(scripted, [english], repeats=1)
    assert rows[0].follow_up is not None and rows[0].follow_up.must_include_ok is True
