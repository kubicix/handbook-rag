from datetime import date
from typing import Any

from handbook_rag.eval.dataset import Question
from handbook_rag.eval.retrieval_eval import run_retrieval_eval


class FakeHit:
    def __init__(self, rank: int, clause_ids: list[str]) -> None:
        self.rank = rank
        self.passage_id = f"p{rank}"
        self.clause_ids = clause_ids


class FakeSearch:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    async def search(self, **kwargs: Any) -> list[FakeHit]:
        self.calls.append(kwargs)
        return [FakeHit(1, ["x"]), FakeHit(2, ["gold"])]


def question(qid: str, gold: list[str], as_of: date | None = None) -> Question:
    return Question(
        id=qid, collection="clef", family="direct", tags=[], question=f"text {qid}",
        as_of=as_of, expected_kinds=["answer"], gold_clause_ids=gold, must_include=[],
        must_not_match=[], clarify_gold=None, follow_up=None,
    )  # fmt: skip


async def test_runner_skips_gold_less_passes_as_of_and_calls_once_per_method() -> None:
    fake = FakeSearch()
    day = date(2025, 12, 15)
    qs = [question("a", ["gold"], day), question("b", []), question("c", ["none"])]
    rows = await run_retrieval_eval(fake, qs, methods=("bm25", "hybrid"), depth=4)  # type: ignore[arg-type]
    assert [(r.question_id, r.method) for r in rows] == [
        ("a", "bm25"), ("a", "hybrid"), ("c", "bm25"), ("c", "hybrid"),
    ]  # fmt: skip
    assert len(fake.calls) == 4
    assert [c["method"] for c in fake.calls] == ["bm25", "hybrid"] * 2
    assert all(c["top_n"] == 4 and c["lang"] == "tr" for c in fake.calls)
    assert [c["as_of"] for c in fake.calls] == [day, day, None, None]
    assert [r.rank for r in rows] == [2, 2, None, None]
    assert rows[0].top_ids == ["p1", "p2"]
