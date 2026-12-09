import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date

from opentelemetry import trace
from opentelemetry.trace import Span

from handbook_rag.answer.expand import expand_to_clauses
from handbook_rag.answer.language import QuestionLang, detect_question_language
from handbook_rag.answer.prompts import PROMPTS, build_answer_prompt
from handbook_rag.answer.schema import (
    AskRequest,
    AskResponse,
    Citation,
    ClarificationPrompt,
    LlmAnswer,
)
from handbook_rag.answer.validation import Generated, generate_validated
from handbook_rag.answer.versioning import select_version
from handbook_rag.api.errors import InvalidRequest, UnknownCollection
from handbook_rag.config import Settings
from handbook_rag.corpus.store import CorpusStore
from handbook_rag.llm.client import ChatClient
from handbook_rag.retrieval.service import Hit, SearchService
from handbook_rag.telemetry import get_tracer, set_attributes


@contextmanager
def _timed(timings: dict[str, float], name: str) -> Iterator[None]:
    """Add the elapsed milliseconds of the block to `timings[name]`."""
    start = time.perf_counter()
    try:
        yield
    finally:
        timings[name] = timings.get(name, 0.0) + (time.perf_counter() - start) * 1000


class AnswerPipeline:
    """Check the request, retrieve, select the version, generate with validation, respond.

    Retrieval runs on windows and expands them into clauses; every later stage and the
    response's passages see clause-level hits.
    """

    def __init__(
        self, search: SearchService, chat: ChatClient, store: CorpusStore, settings: Settings
    ) -> None:
        self._search = search
        self._chat = chat
        self._store = store
        self._settings = settings
        self._configured_model = "stub" if settings.llm_provider == "stub" else settings.llm_model

    async def ask(self, req: AskRequest) -> AskResponse:
        """One trace per request: the root span `rag.ask` holds the stage spans."""
        started = time.perf_counter()
        with get_tracer().start_as_current_span("rag.ask") as span:
            set_attributes(span, {"rag.collection": req.collection_id})
            resp = await self._ask(req, {})
            resp.timings_ms["total"] = (time.perf_counter() - started) * 1000
            self._describe(span, resp)
            return resp.model_copy(
                update={"trace_id": format(span.get_span_context().trace_id, "032x")}
            )

    def _describe(self, span: Span, resp: AskResponse) -> None:
        set_attributes(
            span,
            {
                "rag.kind": resp.kind,
                "rag.fallback": resp.fallback,
                "rag.attempts": resp.attempts,
                "rag.prompt_version": resp.prompt_version,
                "rag.passage_ids": [p.passage_id for p in resp.passages],
                "llm.model": resp.model,
            },
        )

    async def _ask(self, req: AskRequest, timings: dict[str, float]) -> AskResponse:
        chosen = self._chosen_clause_ids(req)
        lang = detect_question_language(req.question)
        set_attributes(trace.get_current_span(), {"rag.question_lang": lang})
        hits = await self._retrieve(req, chosen, None, timings, lang)
        with _timed(timings, "version"):
            decision = await select_version(
                self._chat, hits, req, self._settings.version_trigger_rank, lang
            )
        if decision.clarify is not None:
            return self._date_clarify(decision.clarify, hits, timings, lang)
        if decision.as_of is not None:
            hits = await self._retrieve(req, chosen, decision.as_of, timings, lang)
        generated = await self._generate(req, hits, chosen, timings, lang)
        timings.setdefault("validate", 0.0)
        set_attributes(
            trace.get_current_span(),
            {
                "llm.prompt_tokens": generated.prompt_tokens,
                "llm.completion_tokens": generated.completion_tokens,
                "rag.violations": generated.violations,
            },
        )
        return self._respond(req.collection_id, generated, hits, timings, lang)

    def _chosen_clause_ids(self, req: AskRequest) -> list[str] | None:
        """Stages 1 and 2: the collection exists and every selected clause belongs to it."""
        if not self._store.has_collection(req.collection_id):
            raise UnknownCollection(f"unknown collection {req.collection_id!r}")
        if req.clarification is None or not req.clarification.clause_ids:
            return None
        known = self._store.clause_ids(req.collection_id)
        foreign = [c for c in req.clarification.clause_ids if c not in known]
        if foreign:
            raise InvalidRequest(f"clauses {foreign} are not in collection {req.collection_id!r}")
        return list(dict.fromkeys(req.clarification.clause_ids))

    async def _retrieve(
        self,
        req: AskRequest,
        chosen: list[str] | None,
        as_of: date | None,
        timings: dict[str, float],
        lang: QuestionLang,
    ) -> list[Hit]:
        method = (
            self._settings.retrieval_method_en if lang == "en" else self._settings.retrieval_method
        )
        with _timed(timings, "retrieve"):
            windows = await self._search.search(
                collection_id=req.collection_id,
                query=req.question,
                method=method,
                top_n=self._settings.k_context,
                as_of=as_of,
                restrict_clause_ids=chosen,
                chunker=self._settings.chunker,
            )
            return expand_to_clauses(windows, self._store, req.collection_id, only=chosen)

    async def _generate(
        self,
        req: AskRequest,
        hits: list[Hit],
        chosen: list[str] | None,
        timings: dict[str, float],
        lang: QuestionLang,
    ) -> Generated:
        clauses = [self._store.clause(req.collection_id, c) for c in chosen or []]
        headings = [c.heading for c in clauses if c is not None]
        system, user = build_answer_prompt(req.question, hits, chosen=headings or None, lang=lang)
        return await generate_validated(
            self._chat,
            system,
            user,
            hits,
            req.question,
            selection_made=_selection_made(req, chosen),
            timings=timings,
            lang=lang,
        )

    def _date_clarify(
        self,
        prompt: ClarificationPrompt,
        hits: list[Hit],
        timings: dict[str, float],
        lang: QuestionLang,
    ) -> AskResponse:
        return AskResponse(
            kind="clarify",
            answer_text="",
            citations=[],
            clarification=prompt,
            passages=hits,
            fallback=False,
            attempts=0,
            timings_ms=timings,
            trace_id=None,
            model=self._configured_model,
            prompt_version=PROMPTS[lang][0],
            answer_lang=lang,
        )

    def _respond(
        self,
        collection_id: str,
        generated: Generated,
        hits: list[Hit],
        timings: dict[str, float],
        lang: QuestionLang,
    ) -> AskResponse:
        answer = generated.answer
        return AskResponse(
            kind=answer.kind,
            answer_text=answer.answer_text,
            citations=self._citations(collection_id, answer.citations),
            clarification=_option_prompt(answer),
            passages=hits,
            fallback=generated.fallback,
            attempts=generated.attempts,
            timings_ms=timings,
            trace_id=None,
            model=generated.model or self._configured_model,
            prompt_version=PROMPTS[lang][0],
            answer_lang=lang,
        )

    def _citations(self, collection_id: str, clause_ids: list[str]) -> list[Citation]:
        """Citations built from the store, in order and without repeats.

        Validation has already rejected clause IDs outside the passages, so every ID resolves.
        """
        citations = []
        for clause_id in dict.fromkeys(clause_ids):
            clause = self._store.clause(collection_id, clause_id)
            if clause is not None:
                citations.append(
                    Citation(
                        clause_id=clause_id,
                        doc_title=clause.doc_title,
                        heading=clause.heading,
                        version=clause.version,
                    )
                )
        return citations


def _selection_made(req: AskRequest, chosen: list[str] | None) -> bool:
    """The client chose headings or gave a date; an empty clarification chose nothing."""
    return chosen is not None or (
        req.clarification is not None and req.clarification.date is not None
    )


def _option_prompt(answer: LlmAnswer) -> ClarificationPrompt | None:
    if answer.kind != "clarify":
        return None
    return ClarificationPrompt(
        question=answer.clarify_question or "",
        expects="option",
        options=answer.clarify_options,
    )
