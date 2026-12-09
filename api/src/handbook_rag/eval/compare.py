"""Compare two retrieval runs on one method: paired Hit@k counts and the net wins."""

from pydantic import BaseModel

from handbook_rag.eval.metrics import hit_at, paired_counts
from handbook_rag.eval.retrieval_eval import RetrievalReport

SEPARATION = 3  # M2 decision rule: a difference counts from 3 net wins


class CompareResult(BaseModel):
    method: str
    k: int
    n: int
    hits_a: int
    hits_b: int
    only_a: int
    only_b: int
    same: int

    @property
    def net(self) -> int:
        return self.only_a - self.only_b

    @property
    def separated(self) -> bool:
        return abs(self.net) >= SEPARATION


def _outcomes(report: RetrievalReport, method: str, k: int, label: str) -> dict[str, bool]:
    outcomes = {r.question_id: hit_at(r.rank, k) for r in report.rows if r.method == method}
    if not outcomes:
        raise ValueError(f"run {label} has no '{method}' rows")
    return outcomes


def compare_runs(
    a: RetrievalReport,
    b: RetrievalReport,
    *,
    method: str = "hybrid",
    k: int = 3,
    pair_by_id: bool = False,
) -> CompareResult:
    """Join the `method` rows of two runs on question_id and count Hit@k outcomes.

    Raises ValueError when the runs used different question files, lack the method, or scored
    different question sets. With `pair_by_id` the question files may differ (the Turkish and
    the English file of a split); the question IDs must still match.
    """
    if not pair_by_id and a.info.questions_sha256 != b.info.questions_sha256:
        raise ValueError(
            "runs used different question files (questions_sha256 differs: "
            f"{a.info.questions_sha256} and {b.info.questions_sha256}); "
            "use --pair-by-id to pair the Turkish and English files by question ID"
        )
    first = _outcomes(a, method, k, "a")
    second = _outcomes(b, method, k, "b")
    if first.keys() != second.keys():
        diff = sorted(first.keys() ^ second.keys())
        raise ValueError(f"question IDs differ between the runs for '{method}': {', '.join(diff)}")
    ids = sorted(first)
    only_a, only_b, same = paired_counts([first[q] for q in ids], [second[q] for q in ids])
    return CompareResult(
        method=method,
        k=k,
        n=len(ids),
        hits_a=sum(first.values()),
        hits_b=sum(second.values()),
        only_a=only_a,
        only_b=only_b,
        same=same,
    )
