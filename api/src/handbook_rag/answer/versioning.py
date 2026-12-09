import re
from dataclasses import dataclass
from datetime import date

from pydantic import ValidationError

from handbook_rag.answer.language import QuestionLang
from handbook_rag.answer.prompts import BASIS_QUESTION_EN, build_date_prompt
from handbook_rag.answer.schema import AskRequest, BasisDate, ClarificationPrompt
from handbook_rag.llm.client import ChatClient, LlmOutputError
from handbook_rag.retrieval.service import Hit
from handbook_rag.telemetry import stage


@dataclass(frozen=True)
class VersionDecision:
    as_of: date | None
    clarify: ClarificationPrompt | None
    extracted: bool


def family_in_play(hits: list[Hit], trigger_rank: int) -> Hit | None:
    """The first versioned hit among ranks 1 to `trigger_rank`."""
    for hit in hits:
        if hit.rank <= trigger_rank and hit.version is not None:
            return hit
    return None


async def extract_basis_date(
    chat: ChatClient, question: str, validity_basis: str, lang: QuestionLang = "tr"
) -> date | None:
    """The date the question states, or None. A year the question does not contain is rejected."""
    system, user = build_date_prompt(question, validity_basis, lang)
    try:
        with stage("version.extract_date"):
            result = await chat.complete_json(
                system=system, user=user, schema=BasisDate.model_json_schema()
            )
        found = BasisDate.model_validate(result.data).date
    except (LlmOutputError, ValidationError):
        return None
    if found is None or not re.search(rf"(?<!\d){found.year}(?!\d)", question):
        return None
    return found


async def select_version(
    chat: ChatClient,
    hits: list[Hit],
    req: AskRequest,
    trigger_rank: int,
    lang: QuestionLang = "tr",
) -> VersionDecision:
    hit = family_in_play(hits, trigger_rank)
    if hit is None:
        return VersionDecision(None, None, False)
    if req.clarification is not None and req.clarification.date is not None:
        return VersionDecision(req.clarification.date, None, False)
    if hit.validity_basis is None or hit.basis_question is None:
        return VersionDecision(None, None, False)
    found = await extract_basis_date(chat, req.question, hit.validity_basis, lang)
    if found is not None:
        return VersionDecision(found, None, True)
    question = hit.basis_question
    if lang == "en":
        question = BASIS_QUESTION_EN.get(question, question)
    prompt = ClarificationPrompt(question=question, expects="date", options=[])
    return VersionDecision(None, prompt, False)
