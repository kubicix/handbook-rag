from pathlib import Path

from handbook_rag.eval.dataset import load_questions, validate_questions, validate_translation

ROOT = Path(__file__).parents[3]
DATA = ROOT / "data" / "collections"
DEV = ROOT / "eval" / "questions" / "dev.jsonl"
TEST = ROOT / "eval" / "questions" / "test.jsonl"
DEV_EN = ROOT / "eval" / "questions" / "dev-en.jsonl"
TEST_EN = ROOT / "eval" / "questions" / "test-en.jsonl"


def test_dev_set_is_valid() -> None:
    assert validate_questions(load_questions(DEV), DATA, "dev") == []


def test_test_set_is_valid() -> None:
    errors = validate_questions(load_questions(TEST), DATA, "test", other=load_questions(DEV))
    assert errors == []


def test_english_dev_set_is_valid_and_parallel() -> None:
    en = load_questions(DEV_EN)
    tr = load_questions(DEV)
    assert validate_questions(en, DATA, "dev") == []
    assert validate_translation(en, tr) == []


def test_english_test_set_is_valid_and_parallel() -> None:
    en = load_questions(TEST_EN)
    tr = load_questions(TEST)
    assert validate_questions(en, DATA, "test", other=load_questions(DEV_EN)) == []
    assert validate_translation(en, tr) == []


def test_translation_differences_are_reported() -> None:
    tr = load_questions(DEV)[:2]
    en = [
        tr[0].model_copy(
            update={
                "question": "Where can I download my payslip?",
                "gold_clause_ids": ["bordro/itiraz"],
            }
        ),
        tr[1],
    ]
    problems = validate_translation(en, tr)
    assert "os-dev-001: gold_clause_ids differs from the Turkish question" in problems
    assert "os-dev-002: question is the Turkish text" in problems
    assert "ids differ from the Turkish file: os-dev-002" in validate_translation(en[:1], tr)
