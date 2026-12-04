import json
import re
import unicodedata
from collections import Counter
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError

from handbook_rag.answer.schema import Clarification, Kind
from handbook_rag.corpus.loader import load_collection
from handbook_rag.corpus.model import Clause

Family = Literal["direct", "colloquial", "ambiguous", "limits"]
Collection = Literal["clef", "ornek-sirket"]
Split = Literal["dev", "test"]

FAMILIES: tuple[Family, ...] = ("direct", "colloquial", "ambiguous", "limits")
ALLOWED_TAGS = frozenset(
    {"ascii", "colloquial", "versioned", "cross_collection_trap", "lexical_trap"}
)
ID_PATTERN = re.compile(r"^(clef|os)-(dev|test)-\d{3}$")
ID_PREFIX: dict[str, str] = {"clef": "clef", "ornek-sirket": "os"}
PER_FAMILY: dict[str, int] = {"dev": 8, "test": 24}
PER_COLLECTION: dict[str, int] = {"dev": 16, "test": 48}

# Quotes and apostrophes are dropped (bordro'yu -> bordroyu); other punctuation becomes a space.
_QUOTES = dict.fromkeys(map(ord, "'\"`´‘’‚‛“”„‟′″"), None)
_PUNCTUATION = re.compile(r"[^\w\s]|_")


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ClarifyGold(_Model):
    expects: Literal["option", "date"]
    groups: list[list[str]] = []


class FollowUp(_Model):
    clarification: Clarification
    expected_kinds: list[Kind]
    gold_clause_ids: list[str]
    must_include: list[str] = []
    must_not_match: list[str] = []


class Question(_Model):
    id: str
    collection: Collection
    family: Family
    tags: list[str]
    question: str
    as_of: date | None
    expected_kinds: list[Kind]
    gold_clause_ids: list[str]
    must_include: list[str]
    must_not_match: list[str]
    clarify_gold: ClarifyGold | None
    follow_up: FollowUp | None
    notes: str = ""


def load_questions(path: Path) -> list[Question]:
    """Read a JSONL question file (UTF-8); blank lines are skipped.

    Raises ValueError("<path>:<line>: ...") for the first line that is not valid JSON or does
    not fit the Question model.
    """
    questions = []
    for number, line in enumerate(path.read_text(encoding="utf-8").split("\n"), start=1):
        if not line.strip():
            continue
        try:
            questions.append(Question.model_validate(json.loads(line)))
        except json.JSONDecodeError as error:
            raise ValueError(f"{path}:{number}: invalid JSON: {error}") from error
        except ValidationError as error:
            raise ValueError(f"{path}:{number}: {error}") from error
    return questions


def normalise(text: str) -> str:
    """Compare-key of a question text: Turkish-aware lower case, no punctuation, folded space."""
    text = unicodedata.normalize("NFC", text).replace("I", "ı").replace("İ", "i").lower()
    text = _PUNCTUATION.sub(" ", text.translate(_QUOTES))
    return " ".join(text.split())


def _regex_errors(patterns: list[str], label: str) -> list[str]:
    errors = []
    for pattern in patterns:
        try:
            re.compile(pattern)
        except re.error as error:
            errors.append(f"{label} is not a valid regular expression: {pattern!r} ({error})")
    return errors


def _kinds_errors(
    kinds: list[Kind], gold: list[str], label: str, known: dict[str, Clause]
) -> list[str]:
    """Rules shared by a question and its follow-up.

    no_basis is checked only when it is the sole expected kind: a question that also accepts
    another kind (for example no_basis or clarify) may keep gold clauses for that other kind.
    """
    prefix = f"{label} " if label else ""
    errors = []
    if not kinds:
        errors.append(f"{prefix}expected_kinds is empty")
    if kinds == ["no_basis"] and gold:
        errors.append(f"{prefix}no_basis must not have gold clauses")
    errors.extend(_gold_errors(gold, known))
    return errors


def _gold_errors(clause_ids: list[str], known: dict[str, Clause]) -> list[str]:
    errors = []
    for clause_id in clause_ids:
        clause = known.get(clause_id)
        if clause is None:
            errors.append(f"unknown gold clause {clause_id}")
        elif clause.translation_status == "machine":
            errors.append(f"gold clause {clause_id} is in a machine-translated document")
    return errors


def _clarify_gold_errors(gold: ClarifyGold, known: dict[str, Clause]) -> list[str]:
    errors = []
    if gold.expects == "option":
        if sum(1 for group in gold.groups if group) < 2:
            errors.append("clarify_gold option needs at least 2 non-empty groups")
    elif gold.groups:
        errors.append("clarify_gold date must not have groups")
    for group in gold.groups:
        errors.extend(_gold_errors(group, known))
    return errors


def _question_errors(q: Question, split: Split, known: dict[str, Clause]) -> list[str]:
    errors = []
    match = ID_PATTERN.match(q.id)
    if match is None:
        errors.append(f"id does not match {ID_PATTERN.pattern}")
    else:
        if match[2] != split:
            errors.append(f"id does not belong to split {split}")
        if match[1] != ID_PREFIX[q.collection]:
            errors.append(f"id prefix {match[1]}- does not match collection {q.collection}")
    errors.extend(f"unknown tag {tag}" for tag in q.tags if tag not in ALLOWED_TAGS)
    errors.extend(_kinds_errors(q.expected_kinds, q.gold_clause_ids, "", known))
    if "personal_record" in q.expected_kinds and "no_basis" in q.expected_kinds:
        errors.append("expected_kinds may not contain both personal_record and no_basis")
    errors.extend(_regex_errors(q.must_not_match, "must_not_match"))
    if "clarify" in q.expected_kinds and q.clarify_gold is None:
        errors.append("clarify needs clarify_gold")
    if q.clarify_gold is not None:
        errors.extend(_clarify_gold_errors(q.clarify_gold, known))
    if q.follow_up is not None:
        if "clarify" not in q.expected_kinds:
            errors.append("follow_up is only allowed when expected_kinds contains clarify")
        follow_up = q.follow_up
        errors.extend(
            _kinds_errors(follow_up.expected_kinds, follow_up.gold_clause_ids, "follow_up", known)
        )
        errors.extend(_regex_errors(follow_up.must_not_match, "follow_up must_not_match"))
    return errors


def _composition_errors(questions: list[Question], split: Split) -> list[str]:
    errors = []
    families = Counter(q.family for q in questions)
    collections: Counter[str] = Counter(q.collection for q in questions)
    for family in FAMILIES:
        if families[family] != PER_FAMILY[split]:
            errors.append(
                f"{split} needs {PER_FAMILY[split]} questions per family: "
                f"{family} has {families[family]}"
            )
    for collection in ID_PREFIX:
        if collections[collection] != PER_COLLECTION[split]:
            errors.append(
                f"{split} needs {PER_COLLECTION[split]} questions per collection: "
                f"{collection} has {collections[collection]}"
            )
    limits = [q for q in questions if q.family == "limits"]
    personal = sum("personal_record" in q.expected_kinds for q in limits)
    no_basis = sum("no_basis" in q.expected_kinds for q in limits)
    if limits and (personal * 2 != len(limits) or no_basis * 2 != len(limits)):
        errors.append(
            f"limits needs half personal_record and half no_basis questions: "
            f"{len(limits)} questions, {personal} personal_record, {no_basis} no_basis"
        )
    return errors


def validate_questions(
    questions: list[Question],
    data_root: Path,
    split: Split,
    other: Sequence[Question] = (),
) -> list[str]:
    """Check a question set against the corpus and the rules of its split; return the problems.

    `data_root` is the directory that holds the collections (`data/collections`). The corpus is
    loaded once per call. Messages about one question start with `<id>: `; composition messages
    are set-level and carry no prefix. Content problems never raise.

    Rules: IDs match `^(clef|os)-(dev|test)-\\d{3}$`, belong to `split`, agree with the
    collection and are unique; every gold clause (question, clarify_gold groups, follow_up)
    exists in the Turkish clauses of the collection and is not machine-translated;
    expected_kinds is not empty; `no_basis` as the sole expected kind allows no gold clauses
    (a question that also accepts another kind may keep them); `clarify` needs clarify_gold;
    `option` needs two non-empty groups, `date` none; follow_up needs `clarify`; every
    must_not_match compiles; tags are known; a question may not expect both personal_record and
    no_basis. Composition: per family, per collection, and half/half in `limits`. Texts are
    compared after normalisation within the set and against `other` ("repeats <id>").
    """
    known: dict[str, dict[str, Clause]] = {}
    for collection in {q.collection for q in questions}:
        known[collection] = {c.clause_id: c for c in load_collection(data_root, collection, "tr")}

    errors: list[str] = []
    seen_ids: set[str] = set()
    for q in questions:
        problems = _question_errors(q, split, known[q.collection])
        if q.id in seen_ids:
            problems.append("duplicate id")
        seen_ids.add(q.id)
        errors.extend(f"{q.id}: {problem}" for problem in problems)

    first_with_text: dict[str, str] = {normalise(q.question): q.id for q in other}
    for q in questions:
        key = normalise(q.question)
        if key in first_with_text and first_with_text[key] != q.id:
            errors.append(f"{q.id}: repeats {first_with_text[key]}")
        first_with_text.setdefault(key, q.id)

    errors.extend(_composition_errors(questions, split))
    return errors
