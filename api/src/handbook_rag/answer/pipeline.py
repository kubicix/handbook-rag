import time

from pydantic import ValidationError

from handbook_rag.answer.prompts import PROMPT_VERSION, build_answer_prompt
from handbook_rag.answer.schema import AskRequest, AskResponse, Citation, LlmAnswer
from handbook_rag.config import Settings
from handbook_rag.llm.client import ChatClient, LlmOutputError
from handbook_rag.retrieval.service import Hit, SearchService

FALLBACK_TEXT = (
    "Bu soruya belgelere dayalı, doğrulanmış bir yanıt üretilemedi. "
    "İlgili olabilecek bölümler aşağıda listelenmiştir."
)


def _elapsed_ms(start: float) -> float:
    return (time.perf_counter() - start) * 1000


class AnswerPipeline:
    """Retrieve, generate, keep only citations of retrieved clauses.

    M0 runs BM25 retrieval and one generation call. Version selection, output validation with
    one retry and the clarify flow arrive in M3.
    """

    def __init__(self, search: SearchService, chat: ChatClient, settings: Settings) -> None:
        self._search = search
        self._chat = chat
        self._settings = settings
        self._configured_model = "stub" if settings.llm_provider == "stub" else settings.llm_model

    async def ask(self, req: AskRequest) -> AskResponse:
        timings: dict[str, float] = {}
        start = time.perf_counter()
        hits = await self._search.search(
            collection_id=req.collection_id,
            query=req.question,
            method="bm25",
            top_n=self._settings.k_context,
            chunker=self._settings.chunker,
        )
        timings["retrieve"] = _elapsed_ms(start)

        system, user = build_answer_prompt(req.question, hits)
        start = time.perf_counter()
        try:
            result = await self._chat.complete_json(
                system=system, user=user, schema=LlmAnswer.model_json_schema()
            )
            answer = LlmAnswer.model_validate(result.data)
        except (LlmOutputError, ValidationError):
            timings["generate"] = _elapsed_ms(start)
            return self._fallback(hits, timings)
        timings["generate"] = _elapsed_ms(start)

        return AskResponse(
            kind=answer.kind,
            answer_text=answer.answer_text,
            citations=_resolve_citations(answer.citations, hits),
            clarification=None,
            passages=hits,
            fallback=False,
            attempts=1,
            timings_ms=timings,
            trace_id=None,
            model=result.model,
            prompt_version=PROMPT_VERSION,
        )

    def _fallback(self, hits: list[Hit], timings: dict[str, float]) -> AskResponse:
        return AskResponse(
            kind="no_basis",
            answer_text=FALLBACK_TEXT,
            citations=[],
            clarification=None,
            passages=hits,
            fallback=True,
            attempts=1,
            timings_ms=timings,
            trace_id=None,
            model=self._configured_model,
            prompt_version=PROMPT_VERSION,
        )


def _resolve_citations(clause_ids: list[str], hits: list[Hit]) -> list[Citation]:
    """Keep cited clause IDs that belong to retrieved passages, in order, without repeats."""
    by_clause: dict[str, Hit] = {}
    for hit in hits:
        for clause_id in hit.clause_ids:
            by_clause.setdefault(clause_id, hit)
    citations: list[Citation] = []
    for clause_id in dict.fromkeys(clause_ids):
        cited = by_clause.get(clause_id)
        if cited is not None:
            citations.append(
                Citation(
                    clause_id=clause_id,
                    doc_title=cited.doc_title,
                    heading=cited.heading,
                    version=cited.version,
                )
            )
    return citations
