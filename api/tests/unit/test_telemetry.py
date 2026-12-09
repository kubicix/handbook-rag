"""One /ask produces one trace with the stage spans of design section 12."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fakes import FakeChat
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from test_pipeline_errors import FakeEs

from handbook_rag.answer.pipeline import AnswerPipeline
from handbook_rag.answer.prompts import PROMPT_VERSION
from handbook_rag.answer.schema import AskRequest
from handbook_rag.config import Settings
from handbook_rag.corpus.store import CorpusStore
from handbook_rag.llm.stub import StubEmbedder
from handbook_rag.retrieval.service import SearchService
from handbook_rag.telemetry import setup_telemetry

DATA = Path(__file__).parents[3] / "data" / "collections"
STAGES = {"rag.ask", "retrieve.bm25", "retrieve.dense", "embed.query", "fuse.rrf"}


def _window(clause_id: str) -> dict[str, Any]:
    return {
        "_score": 1.0,
        "_source": {
            "passage_id": f"{clause_id}#f0",
            "clause_ids": [clause_id],
            "doc_id": clause_id.split("/")[0],
            "doc_title": "x",
            "heading": "x",
            "body": "x",
        },
    }


@pytest.fixture
def exporter() -> Iterator[InMemorySpanExporter]:
    exporter = InMemorySpanExporter()
    setup_telemetry(Settings(_env_file=None), span_exporter=exporter)
    yield exporter
    setup_telemetry(Settings(_env_file=None))


def _pipeline(chat: FakeChat, clause_id: str) -> AnswerPipeline:
    settings = Settings(_env_file=None, llm_provider="stub", data_dir=DATA)
    es = FakeEs()

    async def search(**_: Any) -> dict[str, Any]:
        return {"hits": {"hits": [_window(clause_id)]}}

    es.search = search  # type: ignore[method-assign]
    service = SearchService(es, StubEmbedder(), settings)  # type: ignore[arg-type]
    return AnswerPipeline(service, chat, CorpusStore(DATA), settings)


async def test_one_ask_produces_one_trace_with_all_stages(exporter: InMemorySpanExporter) -> None:
    answer = {
        "kind": "answer",
        "answer_text": "Bordro portaldan açılır.",
        "citations": ["bordro/erisim"],
    }
    pipeline = _pipeline(FakeChat([answer]), "bordro/erisim")
    resp = await pipeline.ask(
        AskRequest(collection_id="ornek-sirket", question="Maaş bordromu nereden indirebilirim?")
    )
    spans = {s.name: s for s in exporter.get_finished_spans()}
    assert STAGES | {"generate", "validate"} <= set(spans)
    assert "version.extract_date" not in spans
    root = spans["rag.ask"]
    assert len({s.context.trace_id for s in spans.values()}) == 1
    assert resp.trace_id == format(root.context.trace_id, "032x")
    assert root.attributes["rag.kind"] == resp.kind
    assert root.attributes["rag.collection"] == "ornek-sirket"
    assert root.attributes["rag.prompt_version"] == PROMPT_VERSION
    assert root.attributes["rag.question_lang"] == "tr"
    assert root.attributes["rag.fallback"] is False
    assert root.attributes["rag.attempts"] == 1
    assert root.attributes["rag.passage_ids"] == ("bordro/erisim",)
    assert root.attributes["llm.model"] == "fake-model"
    assert root.attributes["rag.violations"] == ()
    assert {"retrieve", "version", "generate", "validate", "total"} <= set(resp.timings_ms)
    assert resp.timings_ms["total"] >= resp.timings_ms["generate"]


async def test_violations_of_a_retried_answer_are_on_the_root_span(
    exporter: InMemorySpanExporter,
) -> None:
    bad = {"kind": "answer", "answer_text": "Portaldan.", "citations": ["yok/madde"]}
    good = {"kind": "answer", "answer_text": "Portaldan.", "citations": ["bordro/erisim"]}
    resp = await _pipeline(FakeChat([bad, good]), "bordro/erisim").ask(
        AskRequest(collection_id="ornek-sirket", question="Maaş bordromu nereden indirebilirim?")
    )
    root = next(s for s in exporter.get_finished_spans() if s.name == "rag.ask")
    assert resp.attempts == 2 and resp.fallback is False
    assert root.attributes["rag.violations"] == ("unknown_citation:yok/madde",)


async def test_version_stage_is_traced_only_when_it_runs(exporter: InMemorySpanExporter) -> None:
    answer = {
        "kind": "answer",
        "answer_text": "Günlük tutar 265 TL.",
        "citations": ["yemek/2025/gunluk-tutar"],
    }
    chat = FakeChat([{"date": "2025-03-01"}, answer])
    pipeline = _pipeline(chat, "yemek/2025/gunluk-tutar")
    resp = await pipeline.ask(
        AskRequest(collection_id="ornek-sirket", question="2025'te yemek kartı tutarı nedir?")
    )
    names = [s.name for s in exporter.get_finished_spans()]
    assert resp.kind == "answer"
    assert names.count("version.extract_date") == 1
    assert names.count("retrieve.bm25") == 2  # searched again with the event date


async def test_trace_id_is_set_without_an_exporter() -> None:
    setup_telemetry(Settings(_env_file=None))
    answer = {"kind": "answer", "answer_text": "Portaldan.", "citations": ["bordro/erisim"]}
    resp = await _pipeline(FakeChat([answer]), "bordro/erisim").ask(
        AskRequest(collection_id="ornek-sirket", question="bordro nerede?")
    )
    assert resp.trace_id is not None and len(resp.trace_id) == 32
