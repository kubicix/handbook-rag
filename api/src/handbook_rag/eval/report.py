"""Render retrieval and answer reports as Markdown: stamped header, tables, slices, misses."""

from collections import defaultdict
from collections.abc import Callable, Iterable
from itertools import combinations
from typing import Any, get_args

from handbook_rag.answer.schema import Kind
from handbook_rag.eval.answer_eval import AnswerReport, AnswerRow, Checks
from handbook_rag.eval.labels import Label
from handbook_rag.eval.metrics import (
    hit_at,
    paired_counts,
    percentile,
    reciprocal_rank,
    wilson_interval,
)
from handbook_rag.eval.retrieval_eval import RetrievalReport, RetrievalRow
from handbook_rag.eval.runinfo import RunInfo


def _header(title: str, info: RunInfo, config: dict[str, Any]) -> list[str]:
    commit = f"{info.commit} (dirty working tree)" if info.dirty else info.commit
    lines = [
        f"# {title}",
        "",
        f"- date: {info.date}",
        f"- commit: {commit}",
        f"- corpus sha256: {info.corpus_sha256}",
        f"- questions sha256 ({info.split}): {info.questions_sha256}",
        f"- embedding model: {info.embed_model} ({info.embed_digest})",
        f"- generation model: {info.llm_model} ({info.llm_digest})",
        f"- prompt version: {info.prompt_version}",
        f"- question language: {info.question_lang}",
        f"- hardware: {info.hardware}",
        f"- repeats: {info.repeats}",
    ]
    lines += [f"- {key}: {value}" for key, value in config.items()]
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
        _header("Retrieval evaluation", report.info, report.config),
        ["", "## All questions", "", *_metrics_table(rows, depth), ""],
        _slices("By collection", rows, lambda r: [r.collection], depth),
        _slices("By family", rows, lambda r: [r.family], depth),
        _slices("By tag", rows, lambda r: r.tags, depth),
        _paired(rows),
        _missed(rows),
    ]
    return "\n".join(line for section in sections for line in section) + "\n"


KINDS: tuple[Kind, ...] = ("answer", "clarify", "personal_record", "no_basis")


def _share(successes: int, total: int) -> str:
    if not total:
        return f"{successes}/{total} (n/a)"
    low, high = wilson_interval(successes, total)
    share = successes / total
    return f"{successes}/{total} ({share:.1%}) [{low:.1%}, {high:.1%}]"


def _rate(values: list[bool | None]) -> str:
    applicable = [v for v in values if v is not None]
    return _share(sum(applicable), len(applicable))


def _mean(values: list[float]) -> str:
    return f"{sum(values) / len(values):.3f}" if values else "n/a"


def _answer_block(rows: list[AnswerRow]) -> list[str]:
    """The headline numbers of a set of rows (a row is one question in one repeat)."""
    checks = [r.checks for r in rows]
    follow = [r.follow_up for r in rows if r.follow_up is not None]
    precision = [c.citation_precision for c in checks if c.citation_precision is not None]
    generated = [r for r in rows if r.attempts > 0]
    first = sum(r.attempts == 1 and not r.fallback for r in generated)
    return [
        f"- Kind accuracy: {_share(sum(c.kind_ok for c in checks), len(rows))}",
        f"- Citation hit: {_rate([c.citation_hit for c in checks])}",
        f"- Citation precision (mean): {_mean(precision)}",
        f"- must_include pass: {_rate([c.must_include_ok for c in checks])}",
        f"- must_not_match pass: {_rate([c.must_not_match_ok for c in checks])}",
        f"- Clarify options pass: {_rate([c.clarify_ok for c in checks])}",
        f"- Follow-up pass: {_share(sum(not c.failed() for c in follow), len(follow))}",
        f"- First-attempt validation pass: {_share(first, len(generated))}",
        f"- Fallback rate: {_share(sum(r.fallback for r in rows), len(rows))}",
        f"- Attempts (mean): {_mean([float(r.attempts) for r in generated])}",
    ]


def _confusion(rows: list[AnswerRow]) -> list[str]:
    counts = {(e, k): 0 for e in KINDS for k in KINDS}
    for r in rows:
        counts[(r.expected_kinds[0], r.kind)] += 1
    lines = [
        "## Confusion matrix",
        "",
        "Rows: first expected kind. Columns: returned kind.",
        "",
        "| expected \\ returned | " + " | ".join(KINDS) + " |",
        "| --- | " + " | ".join("---:" for _ in KINDS) + " |",
    ]
    lines += [f"| {e} | " + " | ".join(str(counts[(e, k)]) for k in KINDS) + " |" for e in KINDS]
    return [*lines, ""]


def _answer_slices(
    title: str, rows: list[AnswerRow], keys: Callable[[AnswerRow], list[str]]
) -> list[str]:
    groups: dict[str, list[AnswerRow]] = defaultdict(list)
    for r in rows:
        for key in keys(r):
            groups[key].append(r)
    lines = [f"## {title}", ""]
    if not groups:
        return [*lines, "No questions carry a value.", ""]
    for key in sorted(groups):
        lines += [f"### {key}", "", *_answer_block(groups[key]), ""]
    return lines


def _stability(rows: list[AnswerRow]) -> list[str]:
    kinds: dict[str, set[str]] = defaultdict(set)
    for r in rows:
        kinds[r.question_id].add(r.kind)
    same = sum(len(k) == 1 for k in kinds.values())
    return ["## Same kind in every repeat", "", _share(same, len(kinds)), ""]


def _latency(rows: list[AnswerRow]) -> list[str]:
    stages = sorted({s for r in rows for s in r.timings_ms}, key=lambda s: (s == "total", s))
    lines = [
        "## Latency (ms)",
        "",
        "| stage | n | p50 | p95 |",
        "| --- | ---: | ---: | ---: |",
    ]
    for stage in stages:
        values = [r.timings_ms[stage] for r in rows if stage in r.timings_ms]
        p50, p95 = percentile(values, 50), percentile(values, 95)
        lines.append(f"| {stage} | {len(values)} | {p50:.0f} | {p95:.0f} |")
    return [*lines, ""]


def _faithfulness(rows: list[AnswerRow], labels: dict[str, Label]) -> list[str]:
    first = [r for r in rows if r.repeat == 1 and r.question_id in labels]
    counts = {name: sum(labels[r.question_id] == name for r in first) for name in get_args(Label)}
    lines = ["## Faithfulness (manual labels)", "", f"Labelled answers: {len(first)}", ""]
    lines += [f"- {name}: {n}" for name, n in counts.items()]
    return [*lines, f"- supported share: {_share(counts['supported'], len(first))}", ""]


def _failed(rows: list[AnswerRow]) -> list[str]:
    lines = []
    for r in rows:
        names = r.checks.failed() + [f"follow_up {n}" for n in _failed_follow_up(r.follow_up)]
        if names:
            lines.append(f"- {r.question_id} (repeat {r.repeat}): {', '.join(names)}")
    return ["## Failed questions", "", *(lines or ["None."]), ""]


def _failed_follow_up(checks: Checks | None) -> list[str]:
    return checks.failed() if checks is not None else []


def _per_repeat(rows: list[AnswerRow]) -> str:
    repeats = sorted({r.repeat for r in rows})
    parts = []
    for n in repeats:
        in_repeat = [r for r in rows if r.repeat == n]
        parts.append(f"r{n} {sum(r.checks.kind_ok for r in in_repeat)}/{len(in_repeat)}")
    return "- Kind accuracy per repeat: " + ", ".join(parts)


def render_answer_markdown(report: AnswerReport, labels: dict[str, Label] | None = None) -> str:
    rows = report.rows
    first = [r for r in rows if r.repeat == 1]
    note = (
        f"Counts, rates and intervals use repeat 1 only: n = {len(first)} questions "
        "(repeats at temperature 0 are near-duplicates, so pooling would narrow the "
        f"intervals). Latency is pooled over all {len(rows)} rows."
    )
    sections = [
        _header("Answer evaluation", report.info, report.config),
        ["", note, "", "## All questions", ""],
        _answer_block(first),
        [_per_repeat(rows), ""],
        _confusion(first),
        _answer_slices("By collection", first, lambda r: [r.collection]),
        _answer_slices("By family", first, lambda r: [r.family]),
        _answer_slices("By tag", first, lambda r: r.tags),
        _stability(rows),
        _latency(rows),
        _faithfulness(rows, labels) if labels else [],
        _failed(first),
    ]
    return "\n".join(line for section in sections for line in section) + "\n"
