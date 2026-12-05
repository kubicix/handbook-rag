import re
from dataclasses import dataclass

from pydantic import ValidationError

from handbook_rag.answer.schema import LlmAnswer
from handbook_rag.llm.client import ChatClient, LlmOutputError
from handbook_rag.retrieval.service import Hit

FALLBACK_TEXT = (
    "Bu soruya doğrulanmış bir cevap üretemedim. En yakın maddeler aşağıda listelenmiştir."
)
MAX_ATTEMPTS = 2
_NUMERAL = re.compile(r"\d{1,3}(?:\.\d{3})+(?!\d)(?:,\d+)?|\d+(?:,\d+)?")
_YEAR = re.compile(r"\b(?:19\d\d|20\d\d|2100)\b")


@dataclass(frozen=True)
class Generated:
    answer: LlmAnswer
    fallback: bool
    attempts: int
    model: str
    violations: list[str]


def numerals(text: str) -> set[str]:
    """Numbers in `text`, normalised: thousand dots removed, decimal comma to a dot."""
    return {m.replace(".", "").replace(",", ".") for m in _NUMERAL.findall(text)}


def _date_numbers(hit: Hit) -> set[str]:
    return {
        str(n)
        for d in (hit.valid_from, hit.valid_to)
        if d is not None
        for n in (d.year, d.month, d.day)
    }


def _allowed_numerals(cited: list[Hit], question: str) -> set[str]:
    allowed = set(_YEAR.findall(question))
    for h in cited:
        allowed |= numerals(h.heading) | numerals(h.text) | _date_numbers(h)
    return allowed


def _check_citations(answer: LlmAnswer, known: set[str]) -> list[str]:
    codes = [f"unknown_citation:{c}" for c in answer.citations if c not in known]
    if answer.kind == "answer" and not answer.citations:
        codes.append("answer_without_citation")
    if answer.kind == "no_basis" and answer.citations:
        codes.append("no_basis_with_citation")
    return codes


def _check_clarify(answer: LlmAnswer, known: set[str], selection_made: bool) -> list[str]:
    codes = []
    if selection_made:
        codes.append("clarify_after_selection")
    if answer.citations:
        codes.append("clarify_with_citation")
    if not answer.clarify_question:
        codes.append("clarify_without_question")
    if len(answer.clarify_options) < 2:
        codes.append("clarify_needs_two_options")
    for option in answer.clarify_options:
        if not option.clause_ids:
            codes.append(f"clarify_option_without_clause:{option.label}")
        codes += [f"clarify_option_unknown_clause:{c}" for c in option.clause_ids if c not in known]
    return codes


def _check_numbers(answer: LlmAnswer, hits: list[Hit], question: str) -> list[str]:
    """Numerals in every text the user will read must appear in the passages shown."""
    if answer.kind == "clarify":
        cited, texts = hits, [answer.answer_text, answer.clarify_question or ""]
        texts += [o.label for o in answer.clarify_options]
    else:
        cited = [h for h in hits if set(h.clause_ids) & set(answer.citations)]
        if answer.citations and not cited:
            return []  # only unknown citations: that violation is reported alone
        texts = [answer.answer_text]
    found = set().union(*(numerals(t) for t in texts))
    return [f"ungrounded_number:{n}" for n in sorted(found - _allowed_numerals(cited, question))]


def validate_answer(
    answer: LlmAnswer, hits: list[Hit], question: str, *, selection_made: bool = False
) -> list[str]:
    """Violation codes for `answer`; an empty list means it may be returned."""
    known = {c for h in hits for c in h.clause_ids}
    if answer.kind == "clarify":
        codes = _check_clarify(answer, known, selection_made)
    else:
        codes = _check_citations(answer, known)
        if not answer.answer_text.strip():
            codes.append("empty_answer_text")
    return codes + _check_numbers(answer, hits, question)


def _retry_user(user: str, violations: list[str]) -> str:
    tags = "\n".join(f"<validator>{v}</validator>" for v in violations)
    return (
        f"{user}\n\n{tags}\n"
        "Your previous answer was rejected for the reasons above. Fix them and answer again."
    )


async def generate_validated(
    chat: ChatClient,
    system: str,
    user: str,
    hits: list[Hit],
    question: str,
    *,
    selection_made: bool = False,
) -> Generated:
    """Ask the model, validate, retry once with the violations, else fall back."""
    violations: list[str] = []
    model = ""
    current = user
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            result = await chat.complete_json(
                system=system, user=current, schema=LlmAnswer.model_json_schema()
            )
            model = result.model
            answer = LlmAnswer.model_validate(result.data)
            found = validate_answer(answer, hits, question, selection_made=selection_made)
        except LlmOutputError:
            found = ["malformed_output"]
        except ValidationError:
            found = ["schema_violation"]
        if not found:
            return Generated(answer, False, attempt, model, violations)
        violations += found
        current = _retry_user(user, found)
    fallback = LlmAnswer(kind="no_basis", answer_text=FALLBACK_TEXT, citations=[])
    return Generated(fallback, True, MAX_ATTEMPTS, model, violations)
