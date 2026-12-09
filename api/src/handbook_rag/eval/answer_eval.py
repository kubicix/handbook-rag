"""Run the answer pipeline over a question set and check every response against the gold."""

import re
import unicodedata
from collections.abc import Sequence
from typing import Any

from pydantic import BaseModel

from handbook_rag.answer.language import QuestionLang
from handbook_rag.answer.pipeline import AnswerPipeline
from handbook_rag.answer.schema import AskRequest, AskResponse, Clarification, Kind
from handbook_rag.answer.validation import numeral_readings, numerals
from handbook_rag.eval.dataset import ClarifyGold, Question
from handbook_rag.eval.runinfo import RunInfo

_NUMBER_ITEM = re.compile(r"\d[\d.,]*")


def tr_fold(text: str) -> str:
    """Turkish-aware lower case: İ to i, I to ı, then casefold."""
    return unicodedata.normalize("NFC", text).replace("İ", "i").replace("I", "ı").casefold()


class Checks(BaseModel):
    kind_ok: bool
    citation_hit: bool | None
    citation_precision: float | None
    must_include_ok: bool | None  # None for a clarify response: there is no answer text
    must_not_match_ok: bool | None
    clarify_ok: bool | None

    def failed(self) -> list[str]:
        """Names of the checks that failed; None means not applicable."""
        names = ("kind_ok", "citation_hit", "must_include_ok", "must_not_match_ok", "clarify_ok")
        return [n.removesuffix("_ok") for n in names if getattr(self, n) is False]


class AnswerRow(BaseModel):
    question_id: str
    question: str
    repeat: int
    collection: str
    family: str
    tags: list[str]
    expected_kinds: list[Kind]
    kind: Kind
    checks: Checks
    follow_up: Checks | None
    fallback: bool
    attempts: int
    cited: list[str]
    timings_ms: dict[str, float]
    answer_text: str
    passage_ids: list[str]
    answer_lang: QuestionLang = "tr"  # results files from before M7 carry no language: Turkish


class AnswerReport(BaseModel):
    """Everything `eval report` needs to render a run again: the stamp, the setup, the rows."""

    kind: str = "answers"
    info: RunInfo
    config: dict[str, Any]
    rows: list[AnswerRow]


def en_fold(text: str) -> str:
    """Lower case for English text: İ to i, then lower; a capital I stays an i."""
    return unicodedata.normalize("NFC", text).replace("İ", "i").lower()


def _includes(item: str, text: str, folded: str, lang: QuestionLang = "tr") -> bool:
    if _NUMBER_ITEM.fullmatch(item.strip()):
        if lang == "en":
            return any(numerals(item) & readings for readings in numeral_readings(text))
        return bool(numerals(item) & numerals(text))
    return (en_fold(item) if lang == "en" else tr_fold(item)) in folded


def _citation_scores(gold: list[str], resp: AskResponse) -> tuple[bool | None, float | None]:
    """(hit, precision); clarify responses carry no citations, so they are not scored."""
    if not gold or resp.kind == "clarify":
        return (None, None)
    cited = [c.clause_id for c in resp.citations]
    hits = sum(c in gold for c in cited)
    return (hits > 0, hits / len(cited) if cited else None)


def _clarify_ok(gold: ClarifyGold | None, resp: AskResponse) -> bool | None:
    if gold is None or resp.kind != "clarify" or resp.clarification is None:
        return None
    if resp.clarification.expects != gold.expects:
        return False
    options = [set(o.clause_ids) for o in resp.clarification.options]
    return all(any(set(group) & option for option in options) for group in gold.groups)


def check_answer(
    expected_kinds: Sequence[Kind],
    gold_clause_ids: list[str],
    must_include: list[str],
    must_not_match: list[str],
    clarify_gold: ClarifyGold | None,
    resp: AskResponse,
    lang: QuestionLang = "tr",
) -> Checks:
    """Score one response. `must_include` items match after folding (Turkish, or English for
    `lang="en"`); numerals by value, read with the formats of `lang`."""
    folded = en_fold(resp.answer_text) if lang == "en" else tr_fold(resp.answer_text)
    scored = resp.kind != "clarify"
    hit, precision = _citation_scores(gold_clause_ids, resp)
    return Checks(
        kind_ok=resp.kind in expected_kinds,
        citation_hit=hit,
        citation_precision=precision,
        must_include_ok=(
            all(_includes(i, resp.answer_text, folded, lang) for i in must_include)
            if scored
            else None
        ),
        must_not_match_ok=(
            not any(re.search(p, resp.answer_text, re.IGNORECASE) for p in must_not_match)
            if scored
            else None
        ),
        clarify_ok=_clarify_ok(clarify_gold, resp),
    )


def _shown_text(resp: AskResponse) -> str:
    """What the reader sees: the answer, or for a clarify the question and its options."""
    if resp.answer_text or resp.clarification is None:
        return resp.answer_text
    options = " | ".join(o.label for o in resp.clarification.options)
    return f"{resp.clarification.question} [{options}]"


def _linked_clause_ids(resp: AskResponse) -> list[str]:
    """Clauses cited by the answer; for a clarify, the clauses behind its options."""
    ids = [c.clause_id for c in resp.citations]
    if resp.clarification is not None:
        ids += [cid for o in resp.clarification.options for cid in o.clause_ids]
    return list(dict.fromkeys(ids))


async def _follow_up_checks(
    pipeline: AnswerPipeline, q: Question, lang: QuestionLang
) -> Checks | None:
    follow = q.follow_up
    if follow is None:
        return None
    selection = Clarification(**follow.clarification.model_dump())
    req = AskRequest(collection_id=q.collection, question=q.question, clarification=selection)
    second = await pipeline.ask(req)
    return check_answer(
        follow.expected_kinds,
        follow.gold_clause_ids,
        follow.must_include,
        follow.must_not_match,
        None,
        second,
        lang,
    )


async def _run_once(pipeline: AnswerPipeline, q: Question, repeat: int) -> AnswerRow:
    resp = await pipeline.ask(AskRequest(collection_id=q.collection, question=q.question))
    lang = resp.answer_lang  # the language the pipeline detected and answered in
    checks = check_answer(
        q.expected_kinds,
        q.gold_clause_ids,
        q.must_include,
        q.must_not_match,
        q.clarify_gold,
        resp,
        lang,
    )
    follow_up = await _follow_up_checks(pipeline, q, lang) if resp.kind == "clarify" else None
    return AnswerRow(
        question_id=q.id,
        question=q.question,
        repeat=repeat,
        collection=q.collection,
        family=q.family,
        tags=list(q.tags),
        expected_kinds=q.expected_kinds,
        kind=resp.kind,
        checks=checks,
        follow_up=follow_up,
        fallback=resp.fallback,
        attempts=resp.attempts,
        cited=_linked_clause_ids(resp),
        timings_ms=dict(resp.timings_ms),
        answer_text=_shown_text(resp),
        passage_ids=[h.passage_id for h in resp.passages],
        answer_lang=lang,
    )


async def run_answer_eval(
    pipeline: AnswerPipeline, questions: Sequence[Question], repeats: int = 3
) -> list[AnswerRow]:
    """One row per question and repeat; a clarify response gets the question's `follow_up`.

    Each row, and its follow-up, is scored in the language the pipeline answered in
    (`answer_lang` of the first response), which the row records; the follow-up request
    repeats the original question, so its answer is in that language too.
    """
    return [
        await _run_once(pipeline, q, repeat) for q in questions for repeat in range(1, repeats + 1)
    ]
