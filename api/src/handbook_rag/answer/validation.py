import re
from dataclasses import dataclass

from pydantic import ValidationError

from handbook_rag.answer.language import QuestionLang
from handbook_rag.answer.schema import LlmAnswer
from handbook_rag.llm.client import ChatClient, ChatResult, LlmOutputError
from handbook_rag.retrieval.service import Hit
from handbook_rag.telemetry import stage

FALLBACK_TEXT = (
    "Bu soruya doğrulanmış bir cevap üretemedim. En yakın maddeler aşağıda listelenmiştir."
)
FALLBACK_TEXT_EN = (
    "I could not produce a verified answer to this question. The closest clauses are listed below."
)
MAX_ATTEMPTS = 2
_NUMERAL = re.compile(r"\d{1,3}(?:\.\d{3})+(?!\d)(?:,\d+)?|\d+(?:,\d+)?")
_EN_NUMERAL = re.compile(r"\d+(?:[.,]\d+)*")
_SEPARATOR = re.compile(r"[.,]")
_YEAR = re.compile(r"\b(?:19\d\d|20\d\d|2100)\b")


@dataclass(frozen=True)
class Generated:
    answer: LlmAnswer
    fallback: bool
    attempts: int
    model: str
    violations: list[str]
    prompt_tokens: int | None = None
    completion_tokens: int | None = None


def numerals(text: str) -> set[str]:
    """Numbers in `text`, normalised: thousand dots removed, decimal comma to a dot."""
    return {m.replace(".", "").replace(",", ".") for m in _NUMERAL.findall(text)}


def _en_token_readings(token: str) -> list[tuple[str, frozenset[str]]]:
    """(as written, possible normalised values) for each numeral inside one English token."""
    seps = set(_SEPARATOR.findall(token))
    if not seps:
        return [(token, frozenset({token}))]
    if len(seps) == 1:
        sep = seps.pop()
        parts = token.split(sep)
        if len(parts) == 2:
            whole, frac = parts
            decimal = f"{whole}.{frac}"
            if len(frac) == 3 and len(whole) <= 3:  # 6,000 and 6.000 are each way round
                return [(token, frozenset({whole + frac, decimal}))]
            return [(token, frozenset({decimal}))]
        if len(parts[0]) <= 3 and all(len(p) == 3 for p in parts[1:]):
            return [(token, frozenset({"".join(parts)}))]  # 1,250,000 and 1.250.000
    else:
        last = max(token.rfind("."), token.rfind(","))
        group = "," if token[last] == "." else "."  # the other separator groups thousands
        whole, frac = token[:last], token[last + 1 :]
        if re.fullmatch(rf"\d{{1,3}}(?:{re.escape(group)}\d{{3}})+", whole):
            return [(token, frozenset({f"{whole.replace(group, '')}.{frac}"}))]
    return [(p, frozenset({p})) for p in _SEPARATOR.split(token)]  # 31.12.2025


def _en_numerals(text: str) -> list[tuple[str, frozenset[str]]]:
    return [r for m in _EN_NUMERAL.findall(text) for r in _en_token_readings(m)]


def numeral_readings(text: str) -> list[frozenset[str]]:
    """One entry per numeral of an English text: its possible normalised values.

    `6,000` and `6.000` may be six thousand or six; a comma is also read as a decimal comma, so
    `1,5` is 1.5. The values are in the form `numerals` gives for a Turkish passage.
    """
    return [readings for _, readings in _en_numerals(text)]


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


def _check_numbers(
    answer: LlmAnswer, hits: list[Hit], question: str, lang: QuestionLang = "tr"
) -> list[str]:
    """Numerals in every text the user will read must appear in the passages shown."""
    if answer.kind == "clarify":
        cited, texts = hits, [answer.answer_text, answer.clarify_question or ""]
        texts += [o.label for o in answer.clarify_options]
    else:
        cited = [h for h in hits if set(h.clause_ids) & set(answer.citations)]
        if answer.citations and not cited:
            return []  # only unknown citations: that violation is reported alone
        texts = [answer.answer_text]
    allowed = _allowed_numerals(cited, question)
    if lang == "en":  # grounded when any reading of the numeral is allowed
        written = {w for t in texts for w, readings in _en_numerals(t) if not readings & allowed}
        return [f"ungrounded_number:{w}" for w in sorted(written)]
    found = set().union(*(numerals(t) for t in texts))
    return [f"ungrounded_number:{n}" for n in sorted(found - allowed)]


def validate_answer(
    answer: LlmAnswer,
    hits: list[Hit],
    question: str,
    *,
    selection_made: bool = False,
    lang: QuestionLang = "tr",
) -> list[str]:
    """Violation codes for `answer`; an empty list means it may be returned.

    `lang` picks how the numerals of the answer are read: Turkish formats, or English ones.
    """
    known = {c for h in hits for c in h.clause_ids}
    if answer.kind == "clarify":
        codes = _check_clarify(answer, known, selection_made)
    else:
        codes = _check_citations(answer, known)
        if not answer.answer_text.strip():
            codes.append("empty_answer_text")
    return codes + _check_numbers(answer, hits, question, lang)


def _retry_user(user: str, violations: list[str]) -> str:
    tags = "\n".join(f"<validator>{v}</validator>" for v in violations)
    return (
        f"{user}\n\n{tags}\n"
        "Your previous answer was rejected for the reasons above. Fix them and answer again."
    )


async def _attempt(
    chat: ChatClient,
    system: str,
    current: str,
    hits: list[Hit],
    question: str,
    selection_made: bool,
    timings: dict[str, float] | None,
    lang: QuestionLang,
) -> tuple[LlmAnswer | None, ChatResult | None, list[str]]:
    """One model call and its validation: the answer when valid, the raw result, the violations."""
    result: ChatResult | None = None
    try:
        with stage("generate", timings):
            result = await chat.complete_json(
                system=system, user=current, schema=LlmAnswer.model_json_schema()
            )
        answer = LlmAnswer.model_validate(result.data)
        with stage("validate", timings):
            found = validate_answer(
                answer, hits, question, selection_made=selection_made, lang=lang
            )
    except LlmOutputError:
        return None, result, ["malformed_output"]
    except ValidationError:
        return None, result, ["schema_violation"]
    return (None if found else answer), result, found


def _add(total: int | None, part: int | None) -> int | None:
    return total if part is None else (total or 0) + part


async def generate_validated(
    chat: ChatClient,
    system: str,
    user: str,
    hits: list[Hit],
    question: str,
    *,
    selection_made: bool = False,
    timings: dict[str, float] | None = None,
    lang: QuestionLang = "tr",
) -> Generated:
    """Ask the model, validate, retry once with the violations, else fall back.

    With `timings`, the milliseconds of the model calls and of the validation are added to
    its `generate` and `validate` keys, summed over attempts; token counts are summed too.
    `lang` picks the language of the fallback text and how numerals are read.
    """
    violations: list[str] = []
    model = ""
    tokens: list[int | None] = [None, None]
    current = user
    for attempt in range(1, MAX_ATTEMPTS + 1):
        answer, result, found = await _attempt(
            chat, system, current, hits, question, selection_made, timings, lang
        )
        if result is not None:
            model = result.model
            tokens = [
                _add(tokens[0], result.prompt_tokens),
                _add(tokens[1], result.completion_tokens),
            ]
        if answer is not None:
            return Generated(answer, False, attempt, model, violations, *tokens)
        violations += found
        current = _retry_user(user, found)
    text = FALLBACK_TEXT_EN if lang == "en" else FALLBACK_TEXT
    fallback = LlmAnswer(kind="no_basis", answer_text=text, citations=[])
    return Generated(fallback, True, MAX_ATTEMPTS, model, violations, *tokens)
