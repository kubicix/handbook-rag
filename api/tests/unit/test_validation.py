import datetime as dt

import pytest
from fakes import hit

from handbook_rag.answer.schema import ClarifyOption, LlmAnswer
from handbook_rag.answer.validation import numeral_readings, numerals, validate_answer


def ans(kind, text, citations, question=None, options=()):
    return LlmAnswer(
        kind=kind,
        answer_text=text,
        citations=citations,
        clarify_question=question,
        clarify_options=list(options),
    )


def opt(label, ids):
    return ClarifyOption(label=label, clause_ids=ids)


def test_numerals_normalise_turkish_formats():
    assert numerals("Üst sınır 6.000 TL, ayda 1,25 gün, 2025’te %10") == {
        "6000",
        "1.25",
        "2025",
        "10",
    }
    assert numerals("6000 TL") == numerals("6.000 TL") and numerals("sayı yok") == set()


HITS = [
    hit("egitim/2025/limit", text="… yıllık üst sınır 6.000 TL'dir …"),
    hit("egitim/basvuru", text="…"),
]


@pytest.mark.parametrize(
    "answer, question, expected",
    [
        (ans("answer", "Üst sınır 6000 TL.", ["egitim/2025/limit"]), "Limit ne?", []),
        (ans("answer", "2025 için 6.000 TL.", ["egitim/2025/limit"]), "2025 limiti ne?", []),
        (
            ans("answer", "Üst sınır 9.000 TL.", ["egitim/2025/limit"]),
            "Limit ne?",
            ["ungrounded_number:9000"],
        ),
        (
            ans("answer", "Üst sınır 6.000 TL.", ["egitim/2027/limit"]),
            "Limit ne?",
            ["unknown_citation:egitim/2027/limit"],
        ),
        (ans("answer", "Üst sınır var.", []), "Limit ne?", ["answer_without_citation"]),
        (ans("no_basis", "Belgelerde yok.", ["egitim/basvuru"]), "x", ["no_basis_with_citation"]),
        (
            ans("personal_record", "14 gün iznin kaldı.", ["egitim/basvuru"]),
            "x",
            ["ungrounded_number:14"],
        ),
        (ans("answer", "", ["egitim/basvuru"]), "x", ["empty_answer_text"]),
        (
            ans("clarify", "", [], question=None, options=[opt("A", ["egitim/basvuru"])]),
            "x",
            ["clarify_without_question", "clarify_needs_two_options"],
        ),
        (
            ans(
                "clarify",
                "",
                [],
                question="Hangisi?",
                options=[opt("A", ["egitim/basvuru"]), opt("B", ["x/y"])],
            ),
            "x",
            ["clarify_option_unknown_clause:x/y"],
        ),
    ],
)
def test_validate_answer(answer, question, expected):
    assert validate_answer(answer, HITS, question) == expected


def test_clarify_after_selection_is_a_violation():
    a = ans(
        "clarify",
        "",
        [],
        question="Hangisi?",
        options=[opt("A", ["egitim/basvuru"]), opt("B", ["egitim/2025/limit"])],
    )
    assert validate_answer(a, HITS, "x", selection_made=True) == ["clarify_after_selection"]


def test_cited_passage_means_what_the_prompt_shows():
    h = hit(
        "egitim/2025/limit",
        text="Limit 6.000 TL.",
        heading="Madde 7",
        valid_from=dt.date(2025, 1, 1),
        valid_to=dt.date(2025, 12, 31),
    )
    a = ans("answer", "Madde 7: 1 Ocak 2025 - 31 Aralık 2025, 6.000 TL.", ["egitim/2025/limit"])
    assert validate_answer(a, [h], "Limit ne?") == []
    a = ans("answer", "8 gün.", ["egitim/2025/limit"])
    assert validate_answer(a, [h], "Limit ne?") == ["ungrounded_number:8"]
    # a four-digit year in the question is allowed only within 1900-2100
    a = ans("answer", "3000 yılında 6.000 TL.", ["egitim/2025/limit"])
    assert validate_answer(a, [h], "3000 yılında limit ne?") == ["ungrounded_number:3000"]


def test_numerals_thousands_with_decimal_comma_and_dates():
    assert numerals("1.250,5") == {"1250.5"}
    assert numerals("31.12.2025") == {"31", "12", "2025"}


def test_clarify_is_fully_checked():
    a = ans(
        "clarify",
        "Limit 9.000 TL.",
        ["bordro/yok"],
        question="Hangisi 50.000?",
        options=[opt("A 7.777", ["egitim/basvuru"]), opt("B", [])],
    )
    assert validate_answer(a, HITS, "x") == [
        "clarify_with_citation",
        "clarify_option_without_clause:B",
        "ungrounded_number:50000",
        "ungrounded_number:7777",
        "ungrounded_number:9000",
    ]


def test_no_basis_text_is_number_checked():
    a = ans("no_basis", "Belgelerde yok; genelde 9.000 TL.", [])
    assert validate_answer(a, HITS, "x") == ["ungrounded_number:9000"]
    assert validate_answer(ans("no_basis", "2025 için yok.", []), HITS, "2025 limiti?") == []


def test_unknown_and_ungrounded_reported_together_when_some_citation_is_known():
    a = ans("answer", "Limit 9.000 TL.", ["egitim/2025/limit", "bordro/yok"])
    assert validate_answer(a, HITS, "x") == [
        "unknown_citation:bordro/yok",
        "ungrounded_number:9000",
    ]


def test_turkish_parsing_is_unchanged():
    assert numerals("Üst sınır 6.000 TL, ayda 1,25 gün, 2025’te %10") == {
        "6000",
        "1.25",
        "2025",
        "10",
    }


@pytest.mark.parametrize(
    "text, readings",
    [
        ("6,000", [{"6000", "6.000"}]),
        ("6.000", [{"6000", "6.000"}]),
        ("1.5", [{"1.5"}]),
        ("1,5", [{"1.5"}]),
        ("1,25", [{"1.25"}]),
        ("15", [{"15"}]),
        ("1,250,000", [{"1250000"}]),
        ("1.250.000", [{"1250000"}]),
        ("1,250.50", [{"1250.50"}]),
        ("1.250,50", [{"1250.50"}]),
        ("31.12.2025", [{"31"}, {"12"}, {"2025"}]),
        ("It is 6,000. Then 2025.", [{"6000", "6.000"}, {"2025"}]),
    ],
)
def test_numeral_readings(text, readings):
    assert numeral_readings(text) == [frozenset(r) for r in readings]


@pytest.mark.parametrize(
    "text, allowed",
    [
        ("The limit is 6,000 TL.", True),
        ("The limit is TRY 6,000.", True),
        ("The limit is 6.000 TL.", True),
        ("The limit is 6000 TL.", True),
        ("The limit is 9,000 TL.", False),
        ("It is 1.5 days per month.", True),
        ("It is 1,5 days per month.", True),
        ("It is 15 days.", False),
    ],
)
def test_english_answer_numbers_against_a_turkish_passage(text, allowed):
    hits = [hit("egitim/2025/limit", text="Üst sınır 6.000 TL; ayda 1,5 gün.")]
    answer = LlmAnswer(kind="answer", answer_text=text, citations=["egitim/2025/limit"])
    codes = validate_answer(answer, hits, "What is the limit?", lang="en")
    assert (not any(c.startswith("ungrounded_number") for c in codes)) is allowed


def test_english_violation_names_the_numeral_as_written():
    hits = [hit("egitim/2025/limit", text="Üst sınır 6.000 TL.")]
    answer = LlmAnswer(
        kind="answer", answer_text="The limit is 9,000 TL.", citations=["egitim/2025/limit"]
    )
    codes = validate_answer(answer, hits, "What is the limit?", lang="en")
    assert codes == ["ungrounded_number:9,000"]


def test_turkish_answer_still_reads_a_comma_as_a_decimal():
    hits = [hit("egitim/2025/limit", text="Üst sınır 6.000 TL.")]
    answer = LlmAnswer(
        kind="answer", answer_text="Üst sınır 6,000 TL.", citations=["egitim/2025/limit"]
    )
    assert validate_answer(answer, hits, "Limit ne?") == ["ungrounded_number:6.000"]


def test_english_answer_may_repeat_a_year_from_the_question():
    hits = [hit("egitim/2025/limit", text="Üst sınır 6.000 TL.")]
    answer = LlmAnswer(
        kind="answer",
        answer_text="In 2025 the limit is 6,000 TL.",
        citations=["egitim/2025/limit"],
    )
    assert validate_answer(answer, hits, "What was the limit in 2025?", lang="en") == []


def test_english_clarify_texts_are_read_the_english_way():
    hits = [hit("egitim/2025/limit", text="Üst sınır 6.000 TL.")]
    answer = ans(
        "clarify",
        "",
        [],
        question="Is the limit 6,000 TL?",
        options=[opt("6,000 TL", ["egitim/2025/limit"]), opt("Other", ["egitim/2025/limit"])],
    )
    assert validate_answer(answer, hits, "x", lang="en") == []
