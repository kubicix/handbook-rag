import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date

from handbook_rag.answer.expand import expand_to_clauses
from handbook_rag.answer.prompts import PROMPT_VERSION, build_answer_prompt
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
        timings: dict[str, float] = {}
        chosen = self._chosen_clause_ids(req)
        hits = await self._retrieve(req, chosen, None, timings)
        with _timed(timings, "version"):
            decision = await select_version(
                self._chat, hits, req, self._settings.version_trigger_rank
            )
        if decision.clarify is not None:
            return self._date_clarify(decision.clarify, hits, timings)
        if decision.as_of is not None:
            hits = await self._retrieve(req, chosen, decision.as_of, timings)
        with _timed(timings, "generate"):
            generated = await self._generate(req, hits, chosen)
        return self._respond(req.collection_id, generated, hits, timings)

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
    ) -> list[Hit]:
        with _timed(timings, "retrieve"):
            windows = await self._search.search(
                collection_id=req.collection_id,
                query=req.question,
                method=self._settings.retrieval_method,
                top_n=self._settings.k_context,
                as_of=as_of,
                restrict_clause_ids=chosen,
                chunker=self._settings.chunker,
            )
            return expand_to_clauses(windows, self._store, req.collection_id, only=chosen)

    async def _generate(
        self, req: AskRequest, hits: list[Hit], chosen: list[str] | None
    ) -> Generated:
        clauses = [self._store.clause(req.collection_id, c) for c in chosen or []]
        headings = [c.heading for c in clauses if c is not None]
        system, user = build_answer_prompt(req.question, hits, chosen=headings or None)
        return await generate_validated(
            self._chat,
            system,
            user,
            hits,
            req.question,
            selection_made=req.clarification is not None,
        )

    def _date_clarify(
        self, prompt: ClarificationPrompt, hits: list[Hit], timings: dict[str, float]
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
            prompt_version=PROMPT_VERSION,
        )

    def _respond(
        self,
        collection_id: str,
        generated: Generated,
        hits: list[Hit],
        timings: dict[str, float],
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
            prompt_version=PROMPT_VERSION,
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


def _option_prompt(answer: LlmAnswer) -> ClarificationPrompt | None:
    if answer.kind != "clarify":
        return None
    return ClarificationPrompt(
        question=answer.clarify_question or "",
        expects="option",
        options=answer.clarify_options,
    )
