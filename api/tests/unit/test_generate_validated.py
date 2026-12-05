import pytest
from fakes import FakeChat
from test_validation import HITS

from handbook_rag.answer.validation import FALLBACK_TEXT, generate_validated
from handbook_rag.llm.client import LlmOutputError, LlmUnavailable

GOOD = {"kind": "answer", "answer_text": "Üst sınır 6.000 TL.", "citations": ["egitim/2025/limit"]}
BAD_ID = {**GOOD, "citations": ["bordro/yok"]}
BAD_NUM = {**GOOD, "answer_text": "Üst sınır 50.000 TL."}


async def test_first_answer_valid():
    g = await generate_validated(FakeChat([GOOD]), "s", "u", HITS, "q")
    assert (g.fallback, g.attempts, g.answer.kind) == (False, 1, "answer")
    assert g.model == "fake-model" and g.violations == []


async def test_retry_carries_the_violation_and_succeeds():
    chat = FakeChat([BAD_ID, GOOD])
    g = await generate_validated(chat, "s", "u", HITS, "q")
    assert (g.fallback, g.attempts) == (False, 2)
    assert "<validator>unknown_citation:bordro/yok</validator>" in chat.users[1]
    assert chat.users[1].startswith("u")
    assert g.violations == ["unknown_citation:bordro/yok"]


@pytest.mark.parametrize(
    "outputs",
    [
        [LlmOutputError("not json"), LlmOutputError("not json")],
        [BAD_NUM, BAD_NUM],
        [{"kind": "answer"}, BAD_ID],  # schema violation, then unknown citation
    ],
)
async def test_second_failure_gives_the_fallback(outputs):
    g = await generate_validated(FakeChat(outputs), "s", "u", HITS, "q")
    assert g.fallback and g.attempts == 2 and g.violations
    assert (g.answer.kind, g.answer.answer_text, g.answer.citations) == (
        "no_basis",
        FALLBACK_TEXT,
        [],
    )


async def test_unavailable_model_is_not_swallowed():
    with pytest.raises(LlmUnavailable):
        await generate_validated(FakeChat([LlmUnavailable("down")]), "s", "u", HITS, "q")


async def test_malformed_then_good_retries_once():
    chat = FakeChat([LlmOutputError("x"), GOOD])
    g = await generate_validated(chat, "s", "u", HITS, "q")
    assert (g.fallback, g.attempts) == (False, 2)
    assert "<validator>malformed_output</validator>" in chat.users[1]
