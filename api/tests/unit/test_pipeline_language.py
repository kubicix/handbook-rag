"""The pipeline answers English questions with prompt p7 and Turkish ones exactly as before."""

from datetime import date
from pathlib import Path
from typing import Any

import pytest
from fakes import FakeChat, FakeSearch, hit

from handbook_rag.answer.pipeline import AnswerPipeline
from handbook_rag.answer.prompts import BASIS_EN, BASIS_QUESTION_EN, PROMPTS, SYSTEM
from handbook_rag.answer.schema import AskRequest
from handbook_rag.answer.validation import FALLBACK_TEXT_EN
from handbook_rag.config import Settings
from handbook_rag.corpus.loader import collection_ids, load_collection
from handbook_rag.corpus.store import CorpusStore

DATA = Path(__file__).parents[3] / "data" / "collections"

versioned_limit_hit = hit(
    "egitim/2025/limit",
    version="2025",
    valid_from=date(2025, 1, 1),
    valid_to=date(2025, 12, 31),
    validity_basis="harcama tarihi",
    basis_question="Harcama hangi tarihte yapıldı?",
    text="Üst sınır 6.000 TL.",
)

_searches: dict[int, FakeSearch] = {}


def pipe_search(pipe: AnswerPipeline) -> FakeSearch:
    return _searches[id(pipe)]


@pytest.fixture
def pipeline_with():
    def build(outputs: list[Any], hits: list | None = None) -> tuple[AnswerPipeline, FakeChat]:
        search = FakeSearch(hits if hits is not None else [hit("bordro/erisim")])
        chat = FakeChat(outputs)
        settings = Settings(_env_file=None, llm_provider="stub", k_context=5, data_dir=DATA)
        pipe = AnswerPipeline(search, chat, CorpusStore(DATA), settings)  # type: ignore[arg-type]
        _searches[id(pipe)] = search
        return pipe, chat

    yield build
    _searches.clear()


async def test_english_question_uses_p7_and_reports_it(pipeline_with):
    pipe, chat = pipeline_with(
        [
            {
                "kind": "answer",
                "answer_text": "Download it from Belgelerim.",
                "citations": ["bordro/erisim"],
            }
        ]
    )
    resp = await pipe.ask(
        AskRequest(collection_id="ornek-sirket", question="Where can I download my payslip?")
    )
    assert chat.calls[0]["system"] == PROMPTS["en"][1]
    assert resp.prompt_version == "p7" and resp.answer_lang == "en"
    assert [c.clause_id for c in resp.citations] == ["bordro/erisim"]


async def test_turkish_question_is_unchanged(pipeline_with):
    pipe, chat = pipeline_with(
        [
            {
                "kind": "answer",
                "answer_text": "Belgelerim > Bordrolar.",
                "citations": ["bordro/erisim"],
            }
        ]
    )
    resp = await pipe.ask(
        AskRequest(collection_id="ornek-sirket", question="Maaş bordromu nereden indirebilirim?")
    )
    assert chat.calls[0]["system"] == SYSTEM and resp.prompt_version == "p4"
    assert resp.answer_lang == "tr"


_ANSWER = {"kind": "answer", "answer_text": "Ok.", "citations": ["bordro/erisim"]}


async def test_english_question_retrieves_with_dense_by_default(pipeline_with):
    pipe, _ = pipeline_with([_ANSWER])
    await pipe.ask(AskRequest(collection_id="ornek-sirket", question="Where can I get my payslip?"))
    assert [c["method"] for c in pipe_search(pipe).calls] == ["dense"]


async def test_turkish_question_retrieves_with_hybrid_by_default(pipeline_with):
    pipe, _ = pipeline_with([_ANSWER])
    await pipe.ask(
        AskRequest(collection_id="ornek-sirket", question="Maaş bordromu nereden indirebilirim?")
    )
    assert [c["method"] for c in pipe_search(pipe).calls] == ["hybrid"]


async def test_english_retrieval_method_is_configurable():
    search = FakeSearch([hit("bordro/erisim")])
    settings = Settings(
        _env_file=None,
        llm_provider="stub",
        k_context=5,
        data_dir=DATA,
        retrieval_method_en="hybrid",
    )
    pipe = AnswerPipeline(search, FakeChat([_ANSWER]), CorpusStore(DATA), settings)  # type: ignore[arg-type]
    await pipe.ask(AskRequest(collection_id="ornek-sirket", question="Where can I get my payslip?"))
    assert [c["method"] for c in search.calls] == ["hybrid"]


async def test_english_dated_question_keeps_dense_on_the_second_search(pipeline_with):
    answer = {
        "kind": "answer",
        "answer_text": "The 2025 limit is 6,000 TL.",
        "citations": ["egitim/2025/limit"],
    }
    pipe, _ = pipeline_with([{"date": "2025-12-31"}, answer], hits=[versioned_limit_hit])
    await pipe.ask(
        AskRequest(
            collection_id="ornek-sirket",
            question="I paid for a course on 31 December 2025. What is the limit?",
        )
    )
    assert [c["method"] for c in pipe_search(pipe).calls] == ["dense", "dense"]


async def test_english_fallback_text(pipeline_with):
    bad = {"kind": "answer", "answer_text": "It is 99,000.", "citations": ["bordro/erisim"]}
    pipe, _ = pipeline_with([bad, bad])
    resp = await pipe.ask(AskRequest(collection_id="ornek-sirket", question="What is my limit?"))
    assert resp.fallback and resp.answer_text == FALLBACK_TEXT_EN
    assert resp.kind == "no_basis" and resp.passages
    assert resp.prompt_version == "p7" and resp.answer_lang == "en"


async def test_english_versioned_question_without_year_gets_an_english_date_question(
    pipeline_with,
):
    pipe, chat = pipeline_with([{"date": None}], hits=[versioned_limit_hit])
    resp = await pipe.ask(
        AskRequest(collection_id="ornek-sirket", question="What is the training budget limit?")
    )
    assert resp.kind == "clarify" and resp.attempts == 0
    assert resp.clarification is not None
    assert resp.clarification.question == "On what date was the expense made?"
    assert resp.prompt_version == "p7" and resp.answer_lang == "en"
    assert len(chat.calls) == 1  # the date extraction only, no generation


async def test_english_dated_question_selects_the_version(pipeline_with):
    answer = {
        "kind": "answer",
        "answer_text": "The 2025 limit is 6,000 TL.",
        "citations": ["egitim/2025/limit"],
    }
    pipe, chat = pipeline_with([{"date": "2025-12-31"}, answer], hits=[versioned_limit_hit])
    resp = await pipe.ask(
        AskRequest(
            collection_id="ornek-sirket",
            question="I paid for a course on 31 December 2025. What is the limit?",
        )
    )
    assert pipe_search(pipe).calls[-1]["as_of"] == date(2025, 12, 31)
    assert resp.kind == "answer" and chat.calls[0]["user"].startswith(
        "Date wanted: the expense date"
    )


def test_every_basis_in_the_corpus_has_an_english_text():
    for collection_id in collection_ids(DATA):
        for clause in load_collection(DATA, collection_id, "tr"):
            if clause.validity_basis is not None:
                assert clause.validity_basis in BASIS_EN, clause.clause_id
            if clause.basis_question is not None:
                assert clause.basis_question in BASIS_QUESTION_EN, clause.clause_id
