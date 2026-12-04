from pathlib import Path
from typing import Any

import pytest

from handbook_rag.eval.dataset import Question, load_questions, validate_questions

DATA = Path(__file__).parents[3] / "data" / "collections"


def good(**over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "id": "os-dev-001",
        "collection": "ornek-sirket",
        "family": "direct",
        "tags": [],
        "question": "Maaş bordromu nereden indirebilirim?",
        "as_of": None,
        "expected_kinds": ["answer"],
        "gold_clause_ids": ["bordro/erisim"],
        "must_include": [],
        "must_not_match": [],
        "clarify_gold": None,
        "follow_up": None,
        "notes": "",
    }
    base.update(over)
    return base


def per_question(questions: list[Question], split: str = "dev") -> list[str]:
    """Messages about single questions; set-level composition messages have no id prefix."""
    errors = validate_questions(questions, DATA, split)  # type: ignore[arg-type]
    return [e for e in errors if e.startswith(("os-", "clef-"))]


@pytest.mark.parametrize(
    "change, fragment",
    [
        ({"gold_clause_ids": ["bordro/yok"]}, "unknown gold clause bordro/yok"),
        (
            {
                "collection": "clef",
                "id": "clef-dev-001",
                "gold_clause_ids": ["complaint-policy/p1"],
            },
            "gold clause complaint-policy/p1 is in a machine-translated document",
        ),
        ({"expected_kinds": []}, "expected_kinds is empty"),
        ({"expected_kinds": ["no_basis"]}, "no_basis must not have gold clauses"),
        ({"must_not_match": ["("]}, "must_not_match is not a valid regular expression"),
        ({"expected_kinds": ["clarify"]}, "clarify needs clarify_gold"),
        ({"tags": ["weird"]}, "unknown tag weird"),
        ({"id": "os-test-001"}, "id does not belong to split dev"),
    ],
)
def test_question_rules(change: dict[str, Any], fragment: str) -> None:
    errors = validate_questions([Question(**good(**change))], DATA, "dev")
    assert any(fragment in e for e in errors), errors


def test_split_composition_rule() -> None:
    errors = validate_questions([Question(**good())], DATA, "dev")
    assert any("dev needs 8 questions per family" in e for e in errors)
    assert any("dev needs 16 questions per collection" in e for e in errors)


def test_no_overlap_between_splits() -> None:
    a = Question(**good(question="Maaş bordromu nereden indirebilirim?"))
    b = Question(**good(id="os-test-001", question="maaş bordromu nereden indirebilirim"))
    assert any("repeats os-dev-001" in e for e in validate_questions([b], DATA, "test", other=[a]))


def test_a_valid_question_has_no_question_level_errors() -> None:
    assert per_question([Question(**good())]) == []


def test_every_message_starts_with_the_question_id() -> None:
    q = Question(**good(gold_clause_ids=["bordro/yok"]))
    errors = validate_questions([q], DATA, "dev")
    assert any(e.startswith("os-dev-001: ") for e in errors)


def test_follow_up_needs_clarify() -> None:
    follow_up = {
        "clarification": {"clause_ids": ["bordro/erisim"]},
        "expected_kinds": ["answer"],
        "gold_clause_ids": ["bordro/erisim"],
    }
    errors = validate_questions([Question(**good(follow_up=follow_up))], DATA, "dev")
    assert any(
        "follow_up is only allowed when expected_kinds contains clarify" in e for e in errors
    )


def test_follow_up_gold_and_regex_are_checked() -> None:
    follow_up = {
        "clarification": {"clause_ids": ["bordro/erisim"]},
        "expected_kinds": ["answer"],
        "gold_clause_ids": ["bordro/yok"],
        "must_not_match": ["("],
    }
    clarify_gold = {"expects": "option", "groups": [["bordro/erisim"], ["bordro/itiraz"]]}
    q = Question(
        **good(
            expected_kinds=["clarify"],
            clarify_gold=clarify_gold,
            follow_up=follow_up,
            gold_clause_ids=[],
        )
    )
    errors = validate_questions([q], DATA, "dev")
    assert any("unknown gold clause bordro/yok" in e for e in errors), errors
    assert any("must_not_match is not a valid regular expression" in e for e in errors), errors
    assert not any("only allowed" in e for e in errors), errors


@pytest.mark.parametrize(
    "clarify_gold, fragment",
    [
        ({"expects": "option", "groups": [["bordro/erisim"]]}, "at least 2 non-empty groups"),
        (
            {"expects": "option", "groups": [["bordro/erisim"], []]},
            "at least 2 non-empty groups",
        ),
        ({"expects": "date", "groups": [["bordro/erisim"]]}, "date must not have groups"),
        (
            {"expects": "option", "groups": [["bordro/erisim"], ["bordro/yok"]]},
            "unknown gold clause bordro/yok",
        ),
    ],
)
def test_clarify_gold_rules(clarify_gold: dict[str, Any], fragment: str) -> None:
    q = Question(**good(expected_kinds=["clarify"], gold_clause_ids=[], clarify_gold=clarify_gold))
    errors = validate_questions([q], DATA, "dev")
    assert any(fragment in e for e in errors), errors


def test_valid_clarify_questions_pass() -> None:
    options = {"expects": "option", "groups": [["bordro/erisim"], ["bordro/itiraz"]]}
    by_date = {"expects": "date", "groups": []}
    a = Question(**good(expected_kinds=["clarify"], gold_clause_ids=[], clarify_gold=options))
    b = Question(
        **good(
            id="os-dev-002",
            question="Başka bir soru nedir?",
            expected_kinds=["clarify"],
            clarify_gold=by_date,
        )
    )
    assert per_question([a, b]) == []


def test_duplicate_ids_are_an_error() -> None:
    a = Question(**good())
    b = Question(**good(question="Başka bir soru nedir?"))
    errors = validate_questions([a, b], DATA, "dev")
    assert any(e.startswith("os-dev-001: ") and "duplicate id" in e for e in errors), errors


def test_same_text_within_one_set_is_an_error() -> None:
    a = Question(**good())
    b = Question(**good(id="os-dev-002", question="MAAŞ bordromu nereden, indirebilirim?!"))
    errors = validate_questions([a, b], DATA, "dev")
    assert any(e.startswith("os-dev-002: ") and "repeats os-dev-001" in e for e in errors), errors


def test_overlap_check_folds_turkish_case() -> None:
    a = Question(**good(question="İZİN hakkım ne kadar? Işık ve ılık"))
    b = Question(**good(id="os-test-001", question="izin hakkım ne kadar ışık ve ılık"))
    errors = validate_questions([b], DATA, "test", other=[a])
    assert any("repeats os-dev-001" in e for e in errors), errors


def test_overlap_check_ignores_typographic_punctuation() -> None:
    a = Question(**good(question="Bordro’yu “nereden” indirebilirim?"))
    b = Question(**good(id="os-test-001", question="bordro'yu  nereden\tindirebilirim"))
    errors = validate_questions([b], DATA, "test", other=[a])
    assert any("repeats os-dev-001" in e for e in errors), errors


def test_id_pattern_and_collection_prefix() -> None:
    bad_pattern = Question(**good(id="os-dev-1"))
    wrong_prefix = Question(**good(id="clef-dev-001"))
    assert any("id does not match" in e for e in validate_questions([bad_pattern], DATA, "dev"))
    assert any(
        "does not match collection" in e for e in validate_questions([wrong_prefix], DATA, "dev")
    )


def test_no_basis_with_another_kind_may_keep_gold() -> None:
    q = Question(**good(expected_kinds=["no_basis", "answer"]))
    assert not any("no_basis must not have gold" in e for e in validate_questions([q], DATA, "dev"))


def _full_dev_set() -> list[Question]:
    questions: list[Question] = []
    number = 0
    for family in ("direct", "colloquial", "ambiguous", "limits"):
        for collection, prefix in (("clef", "clef"), ("ornek-sirket", "os")):
            for index in range(4):
                number += 1
                kinds = ["answer"]
                if family == "limits":
                    kinds = ["personal_record"] if index < 2 else ["no_basis"]
                gold = [] if collection == "clef" or kinds == ["no_basis"] else ["bordro/erisim"]
                questions.append(
                    Question(
                        **good(
                            id=f"{prefix}-dev-{number:03d}",
                            collection=collection,
                            family=family,
                            question=f"Soru numarası {number}",
                            expected_kinds=kinds,
                            gold_clause_ids=gold,
                        )
                    )
                )
    return questions


def test_a_full_dev_set_passes_composition() -> None:
    assert validate_questions(_full_dev_set(), DATA, "dev") == []


def test_limits_family_must_split_half_and_half() -> None:
    questions = _full_dev_set()
    index = next(i for i, q in enumerate(questions) if q.expected_kinds == ["no_basis"])
    questions[index] = questions[index].model_copy(
        update={"expected_kinds": ["personal_record"], "gold_clause_ids": []}
    )
    errors = validate_questions(questions, DATA, "dev")
    assert any("limits needs half personal_record and half no_basis" in e for e in errors), errors


def test_a_question_may_not_expect_both_personal_record_and_no_basis() -> None:
    q = Question(**good(expected_kinds=["personal_record", "no_basis"], gold_clause_ids=[]))
    errors = validate_questions([q], DATA, "dev")
    assert any("personal_record and no_basis" in e for e in errors), errors


def test_test_split_sizes() -> None:
    errors = validate_questions([Question(**good(id="os-test-001"))], DATA, "test")
    assert any("test needs 24 questions per family" in e for e in errors)
    assert any("test needs 48 questions per collection" in e for e in errors)


def test_load_questions_reads_jsonl_and_skips_blank_lines(tmp_path: Path) -> None:
    import json

    path = tmp_path / "dev.jsonl"
    path.write_text(
        json.dumps(good(), ensure_ascii=False)
        + "\n\n"
        + json.dumps(good(id="os-dev-002", question="İzin nasıl alınır?"), ensure_ascii=False)
        + "\n",
        encoding="utf-8",
    )
    loaded = load_questions(path)
    assert [q.id for q in loaded] == ["os-dev-001", "os-dev-002"]
    assert loaded[1].question == "İzin nasıl alınır?"


def test_load_questions_reports_the_line_of_a_bad_record(tmp_path: Path) -> None:
    import json

    path = tmp_path / "dev.jsonl"
    path.write_text(
        json.dumps(good()) + "\n\n" + json.dumps(good(family="nonsense")) + "\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match=r"dev\.jsonl:3:"):
        load_questions(path)


def test_load_questions_reports_the_line_of_invalid_json(tmp_path: Path) -> None:
    path = tmp_path / "dev.jsonl"
    path.write_text("{not json}\n", encoding="utf-8")
    with pytest.raises(ValueError, match=r"dev\.jsonl:1:"):
        load_questions(path)
