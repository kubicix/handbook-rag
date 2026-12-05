import pytest
from pydantic import ValidationError

from handbook_rag.answer.schema import BasisDate, ClarifyOption, LlmAnswer


def test_llm_answer_rejects_unknown_fields_and_kinds():
    with pytest.raises(ValidationError):
        LlmAnswer(kind="answer", answer_text="x", citations=[], confidence=0.9)
    with pytest.raises(ValidationError):
        LlmAnswer(kind="maybe", answer_text="x", citations=[])
    with pytest.raises(ValidationError):
        ClarifyOption(label="a", clause_ids=[], extra=1)


def test_basis_date_schema_title():
    assert BasisDate.model_json_schema()["title"] == "BasisDate"
    assert BasisDate(date=None).date is None
