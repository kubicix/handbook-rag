"""Render a retrieval report as Markdown: stamped header, per-method tables, slices, misses."""

from collections import defaultdict
from collections.abc import Callable, Iterable
from itertools import combinations

from handbook_rag.eval.metrics import hit_at, paired_counts, reciprocal_rank, wilson_interval
from handbook_rag.eval.retrieval_eval import RetrievalReport, RetrievalRow


def _header(report: RetrievalReport) -> list[str]:
    info = report.info
    commit = f"{info.commit} (dirty working tree)" if info.dirty else info.commit
    lines = [
        "# Retrieval evaluation",
        "",
        f"- date: {info.date}",
        f"- commit: {commit}",
        f"- corpus sha256: {info.corpus_sha256}",
        f"- questions sha256 ({info.split}): {info.questions_sha256}",
        f"- embedding model: {info.embed_model} ({info.embed_digest})",
        f"- generation model: {info.llm_model} ({info.llm_digest})",
        f"- prompt version: {info.prompt_version}",
        f"- hardware: {info.hardware}",
        f"- repeats: {info.repeats}",
    ]
    lines += [f"- {key}: {value}" for key, value in report.config.items()]
    return lines


def _by_method(rows: Iterable[RetrievalRow]) -> dict[str, list[RetrievalRow]]:
    grouped: dict[str, list[RetrievalRow]] = {}
    for r in rows:
        grouped.setdefault(r.method, []).append(r)
    return grouped


def _proportion(rows: list[RetrievalRow], k: int) -> str:
    hits = sum(hit_at(r.rank, k) for r in rows)
    low, high = wilson_interval(hits, len(rows))
    share = hits / len(rows) if rows else 0.0
    return f"{hits}/{len(rows)} ({share:.1%}) [{low:.1%}, {high:.1%}]"


def _metrics_table(rows: list[RetrievalRow], depth: int) -> list[str]:
    cutoff = min(10, depth)
    lines = [
        f"| method | n | Hit@1 | Hit@3 | MRR@{cutoff} | Hit@{depth} |",
        "| --- | ---: | --- | --- | ---: | --- |",
    ]
    for method, method_rows in _by_method(rows).items():
        mrr = sum(reciprocal_rank(r.rank, cutoff) for r in method_rows) / len(method_rows)
        lines.append(
            f"| {method} | {len(method_rows)} | {_proportion(method_rows, 1)} "
            f"| {_proportion(method_rows, 3)} | {mrr:.3f} "
            f"| {_proportion(method_rows, depth)} |"
        )
    return lines


def _slices(
    title: str,
    rows: list[RetrievalRow],
    keys: Callable[[RetrievalRow], Iterable[str]],
    depth: int,
) -> list[str]:
    groups: dict[str, list[RetrievalRow]] = defaultdict(list)
    for r in rows:
        for key in keys(r):
            groups[key].append(r)
    lines = [f"## {title}", ""]
    if not groups:
        return [*lines, "No questions carry a value.", ""]
    for key in sorted(groups):
        lines += [f"### {key}", "", *_metrics_table(groups[key], depth), ""]
    return lines


def _paired(rows: list[RetrievalRow]) -> list[str]:
    outcomes = {
        method: {r.question_id: hit_at(r.rank, 3) for r in method_rows}
        for method, method_rows in _by_method(rows).items()
    }
    lines = ["## Paired comparison at Hit@3", "", "Format: only first / only second / same.", ""]
    for first, second in combinations(outcomes, 2):
        ids = [q for q in outcomes[first] if q in outcomes[second]]
        a, b, same = paired_counts(
            [outcomes[first][q] for q in ids], [outcomes[second][q] for q in ids]
        )
        lines.append(f"- {first} vs {second}: {a} / {b} / {same}")
    return [*lines, ""]


def _missed(rows: list[RetrievalRow]) -> list[str]:
    methods = _by_method(rows)
    found = {r.question_id for r in rows if r.rank is not None}
    missed = [r for r in next(iter(methods.values()), []) if r.question_id not in found]
    lines = [f"## Missed by every method ({len(missed)})", ""]
    if not missed:
        return [*lines, "None."]
    return [*lines, *(f"- {r.question_id} ({r.collection}, {r.family})" for r in missed)]


def render_retrieval_markdown(report: RetrievalReport) -> str:
    rows = report.rows
    depth = int(report.config.get("depth", 10))
    sections = [
        _header(report),
        ["", "## All questions", "", *_metrics_table(rows, depth), ""],
        _slices("By collection", rows, lambda r: [r.collection], depth),
        _slices("By family", rows, lambda r: [r.family], depth),
        _slices("By tag", rows, lambda r: r.tags, depth),
        _paired(rows),
        _missed(rows),
    ]
    return "\n".join(line for section in sections for line in section) + "\n"
