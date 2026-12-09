from pathlib import Path

import pytest

from handbook_rag.answer.language import detect_question_language
from handbook_rag.eval.dataset import load_questions

ROOT = Path(__file__).parents[3]
DEV = ROOT / "eval" / "questions" / "dev.jsonl"
DEV_EN = ROOT / "eval" / "questions" / "dev-en.jsonl"


@pytest.mark.parametrize("question", [q.question for q in load_questions(DEV)])
def test_every_turkish_dev_question_is_turkish(question: str) -> None:
    assert detect_question_language(question) == "tr"


@pytest.mark.parametrize("question", [q.question for q in load_questions(DEV_EN)])
def test_every_english_dev_question_is_english(question: str) -> None:
    assert detect_question_language(question) == "en"


@pytest.mark.parametrize(
    "question, lang",
    [
        ("maas bordromu nereden indirebilirim", "tr"),
        ("on gun izin hakkim var mi", "tr"),
        ("is yerinde yemek karti ne kadar", "tr"),
        ("How many days of yıllık izin do I get?", "en"),
        ("Where is my payslip?", "en"),  # "is" counts for neither, "where" and "my" as English
        ("Vacation policy?", "en"),  # one English word, short, no Turkish word
        ("izin policy?", "tr"),  # a tie goes to the default
        ("6.000 TL?", "tr"),  # no words of either list: default
        ("Hangi limit geçerli?", "tr"),
        ("yemek karti limit", "tr"),  # "limit" is Turkish too, so not in EN_WORDS
        ("Limit?", "tr"),
    ],
)
def test_edge_cases(question: str, lang: str) -> None:
    assert detect_question_language(question) == lang


@pytest.mark.parametrize(
    "question, lang",
    [
        ("I’m taking the PMP next week", "en"),  # typographic apostrophe in an English word
        ("I'm taking the PMP next week", "en"),
        ("PMP’ye girecegim, o gun ofise gelmezsem izin gider mi", "tr"),
        ("Where is the payslip", "en"),
        ("İzin politikası nedir? What is it?", "tr"),  # Turkish dotted capital is handled
        ("", "tr"),
    ],
)
def test_apostrophes_and_odd_input(question: str, lang: str) -> None:
    assert detect_question_language(question) == lang


@pytest.mark.parametrize(
    "question",
    [
        "What is overtime?",
        "Is overtime paid?",
        "How is overtime calculated?",
        "Which form is needed?",
        "What happens on public holidays?",
        "Who approves overtime on weekends?",
        "What's the overtime rate?",
        "I'll be off next week, who do I tell?",
    ],
)
def test_english_questions_with_is_on_and_contractions_are_english(question: str) -> None:
    assert detect_question_language(question) == "en"


@pytest.mark.parametrize(
    "question",
    [
        "on gun izin hakkim var mi",  # "on" is ten
        "is yerinde yemek karti ne kadar",  # "is" is "iş"
        "is ilani nerede",
        "on bes gun izin",
        "maas ne zaman yatar",
        "izin policy?",  # a tie goes to the default
        "günlük izin",  # decomposed "ü"
        "policy günlük?",  # without NFC the "ü" splits the word and this is "en"
    ],
)
def test_ascii_and_decomposed_turkish_questions_are_turkish(question: str) -> None:
    assert detect_question_language(question) == "tr"
