from datetime import date

import pytest
from fakes import FakeChat, hit

from handbook_rag.answer.schema import AskRequest, Clarification
from handbook_rag.answer.versioning import extract_basis_date, family_in_play, select_version
from handbook_rag.llm.client import LlmOutputError, LlmUnavailable

VERSIONED = hit(
    "egitim/2025/limit",
    rank=1,
    version="2025",
    validity_basis="harcama tarihi",
    basis_question="Harcama hangi tarihte yapıldı?",
)
PLAIN = hit("egitim/basvuru", rank=2)


def ask(question: str, on: date | None = None) -> AskRequest:
    clarification = Clarification(date=on) if on else None
    return AskRequest(collection_id="c", question=question, clarification=clarification)


def test_family_in_play_respects_the_trigger_rank():
    assert family_in_play([VERSIONED, PLAIN], 2) is VERSIONED
    far = [PLAIN, PLAIN.model_copy(update={"rank": 2}), VERSIONED.model_copy(update={"rank": 3})]
    assert family_in_play(far, 2) is None


@pytest.mark.parametrize(
    "question, model_date, expected",
    [
        ("Harcamayı 15 Aralık 2025'te yaptım", "2025-12-15", date(2025, 12, 15)),
        ("Harcamayı 31.12.2025 tarihinde yaptım", "2025-12-31", date(2025, 12, 31)),
        ("Harcamayı 1 Ocak 2026'da yaptım", "2026-01-01", date(2026, 1, 1)),
        ("Harcamayı Aralık'ta yaptım", "2025-12-01", None),
        ("Limit ne kadar?", None, None),
    ],
)
async def test_extract_accepts_only_dates_whose_year_is_in_the_question(
    question, model_date, expected
):
    chat = FakeChat([{"date": model_date}])
    assert await extract_basis_date(chat, question, "harcama tarihi") == expected


async def test_extract_treats_bad_output_as_no_date():
    assert (
        await extract_basis_date(FakeChat([LlmOutputError("x")]), "2025", "harcama tarihi") is None
    )
    assert await extract_basis_date(FakeChat([{"date": "yarın"}]), "2025", "harcama tarihi") is None


async def test_not_in_play_makes_no_model_call():
    chat = FakeChat([])
    d = await select_version(chat, [PLAIN], ask("Başvuru nasıl yapılır?"), 2)
    assert (d.as_of, d.clarify, chat.calls) == (None, None, [])


async def test_clarification_date_wins_without_a_model_call():
    chat = FakeChat([])
    d = await select_version(chat, [VERSIONED], ask("Limit ne?", on=date(2026, 1, 1)), 2)
    assert (d.as_of, d.clarify, chat.calls) == (date(2026, 1, 1), None, [])


async def test_extracted_date_is_used():
    d = await select_version(
        FakeChat([{"date": "2025-12-15"}]), [VERSIONED], ask("15 Aralık 2025 limit ne?"), 2
    )
    assert (d.as_of, d.clarify, d.extracted) == (date(2025, 12, 15), None, True)


async def test_missing_date_asks_the_basis_question():
    d = await select_version(FakeChat([{"date": None}]), [VERSIONED], ask("Limit ne?"), 2)
    assert d.as_of is None and d.clarify is not None and d.clarify.expects == "date"
    assert d.clarify.question == "Harcama hangi tarihte yapıldı?" and d.clarify.options == []


async def test_in_play_hit_without_basis_asks_nothing():
    bare = hit("egitim/2025/x", rank=1, version="2025")
    chat = FakeChat([])
    d = await select_version(chat, [bare], ask("Limit ne?"), 2)
    assert (d.as_of, d.clarify, d.extracted, chat.calls) == (None, None, False, [])


@pytest.mark.parametrize(
    "question", ["Limit 12025 TL, harcamayı Aralık'ta yaptım", "20250 ve 31.12.20251"]
)
async def test_year_inside_a_longer_number_is_not_a_year(question):
    chat = FakeChat([{"date": "2025-12-01"}])
    assert await extract_basis_date(chat, question, "harcama tarihi") is None


async def test_llm_unavailable_propagates():
    with pytest.raises(LlmUnavailable):
        await extract_basis_date(FakeChat([LlmUnavailable("x")]), "2025", "harcama tarihi")
