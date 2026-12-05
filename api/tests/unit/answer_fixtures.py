"""Builders shared by the answer-evaluation unit tests."""

import csv
from pathlib import Path

from handbook_rag.answer.schema import (
    AskResponse,
    Citation,
    ClarificationPrompt,
    ClarifyOption,
    Kind,
)
from handbook_rag.eval.answer_eval import AnswerReport, AnswerRow, Checks
from handbook_rag.eval.runinfo import RunInfo


def resp(kind: Kind, text: str, cited: list[str]) -> AskResponse:
    return AskResponse(
        kind=kind,
        answer_text=text,
        citations=[Citation(clause_id=c, doc_title="d", heading="h", version=None) for c in cited],
        clarification=None,
        passages=[],
        fallback=False,
        attempts=1,
        timings_ms={},
        trace_id=None,
        model="stub",
        prompt_version="p",
    )


def clarify_resp(options: list[list[str]], expects: str = "option") -> AskResponse:
    base = resp("clarify", "", [])
    prompt = ClarificationPrompt(
        question="Hangisi?",
        expects=expects,  # type: ignore[arg-type]
        options=[ClarifyOption(label=f"o{i}", clause_ids=ids) for i, ids in enumerate(options)],
    )
    return base.model_copy(update={"clarification": prompt})


def passed() -> Checks:
    return Checks(
        kind_ok=True,
        citation_hit=True,
        citation_precision=1.0,
        must_include_ok=True,
        must_not_match_ok=True,
        clarify_ok=None,
    )


def make_rows(count: int = 2) -> list[AnswerRow]:
    return [
        AnswerRow(
            question_id=f"os-test-{i:03d}",
            question=f"Soru {i}?",
            repeat=1,
            collection="ornek-sirket",
            family="direct",
            tags=[],
            expected_kinds=["answer"],
            kind="answer",
            checks=passed(),
            follow_up=None,
            fallback=False,
            attempts=1,
            cited=["bordro/erisim"],
            timings_ms={"retrieve": 10.0 * i, "generate": 100.0 * i, "total": 120.0 * i},
            answer_text="Çalışan Portalı → Belgelerim → Bordrolar.",
            passage_ids=["bordro/erisim"],
        )
        for i in range(1, count + 1)
    ]


def make_answer_report() -> AnswerReport:
    rows = make_rows(3)
    rows[1] = rows[1].model_copy(
        update={
            "kind": "no_basis",
            "fallback": True,
            "attempts": 2,
            "checks": passed().model_copy(update={"kind_ok": False, "citation_hit": False}),
        }
    )
    rows.append(rows[0].model_copy(update={"repeat": 2, "kind": "clarify"}))
    info = RunInfo(
        date="2026-12-05",
        commit="abc123",
        dirty=False,
        corpus_sha256="c" * 64,
        questions_sha256="q" * 64,
        split="test",
        embed_model="bge-m3:567m",
        embed_digest="sha256:e1",
        llm_model="gemma4:12b",
        llm_digest="unknown",
        prompt_version="p0",
        hardware="RTX 4070 12 GB",
        repeats=2,
    )
    return AnswerReport(info=info, config={"retrieval_method": "hybrid"}, rows=rows)


class FakeStore:
    """Just the `clause` lookup that the label sheet needs."""

    def clause(self, collection_id: str, clause_id: str) -> object:
        class _Clause:
            text = f"Metin {clause_id}"

        return _Clause()


def fill(path: Path, labels: list[str]) -> None:
    """Write `labels` into the label column of the sheet, one per data row."""
    with path.open(encoding="utf-8-sig", newline="") as handle:
        table = list(csv.reader(handle))
    column = table[0].index("label")
    for row, label in zip(table[1:], labels, strict=True):
        row[column] = label
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        csv.writer(handle).writerows(table)
