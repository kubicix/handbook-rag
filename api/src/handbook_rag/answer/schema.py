import datetime as dt
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

from handbook_rag.retrieval.service import Hit

Kind = Literal["answer", "clarify", "personal_record", "no_basis"]


class ClarifyOption(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str
    clause_ids: list[str]


class LlmAnswer(BaseModel):
    """What the model must return."""

    model_config = ConfigDict(extra="forbid")

    kind: Kind
    answer_text: str
    citations: list[str]
    clarify_question: str | None = None
    clarify_options: list[ClarifyOption] = []


class BasisDate(BaseModel):
    """What the model must return when asked for the date a question states."""

    date: dt.date | None


class Clarification(BaseModel):
    """What the client sends back after a clarify response."""

    model_config = ConfigDict(extra="forbid")

    clause_ids: list[str] | None = None
    date: dt.date | None = None


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    collection_id: str
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    clarification: Clarification | None = None


class Citation(BaseModel):
    clause_id: str
    doc_title: str
    heading: str
    version: str | None


class ClarificationPrompt(BaseModel):
    question: str
    expects: Literal["option", "date"]
    options: list[ClarifyOption] = []


class AskResponse(BaseModel):
    kind: Kind
    answer_text: str
    citations: list[Citation]
    clarification: ClarificationPrompt | None
    passages: list[Hit]
    fallback: bool
    attempts: int  # 0 when no generation call ran
    timings_ms: dict[str, float]
    trace_id: str | None
    model: str
    prompt_version: str
    answer_lang: Literal["tr", "en"] = "tr"
