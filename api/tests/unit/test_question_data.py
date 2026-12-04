from pathlib import Path

from handbook_rag.eval.dataset import load_questions, validate_questions

ROOT = Path(__file__).parents[3]
DATA = ROOT / "data" / "collections"
DEV = ROOT / "eval" / "questions" / "dev.jsonl"


def test_dev_set_is_valid() -> None:
    assert validate_questions(load_questions(DEV), DATA, "dev") == []
