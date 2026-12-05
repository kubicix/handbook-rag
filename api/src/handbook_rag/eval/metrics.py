"""Metrics: first relevant rank, Hit@k, reciprocal rank, Wilson interval, pairing, percentile."""

from math import ceil, sqrt


def first_relevant_rank(retrieved: list[list[str]], gold: set[str]) -> int | None:
    """1-based rank of the first passage whose clause IDs overlap the gold set, else None.

    Each inner list holds the clause IDs of one retrieved passage, in rank order.
    """
    for rank, clause_ids in enumerate(retrieved, start=1):
        if gold.intersection(clause_ids):
            return rank
    return None


def hit_at(rank: int | None, k: int) -> bool:
    return rank is not None and rank <= k


def reciprocal_rank(rank: int | None, cutoff: int = 10) -> float:
    """1/rank, or 0.0 when there is no relevant passage within the cutoff."""
    if rank is None or rank > cutoff:
        return 0.0
    return 1 / rank


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for a proportion; (0.0, 0.0) when n is 0."""
    if n == 0:
        return (0.0, 0.0)
    p = successes / n
    denominator = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denominator
    half = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denominator
    low = 0.0 if successes == 0 else max(0.0, centre - half)
    high = 1.0 if successes == n else min(1.0, centre + half)
    return (low, high)


def paired_counts(a: list[bool], b: list[bool]) -> tuple[int, int, int]:
    """(only a succeeded, only b succeeded, same outcome) over aligned per-question outcomes."""
    if len(a) != len(b):
        raise ValueError(f"paired outcomes differ in length: {len(a)} and {len(b)}")
    only_a = sum(x and not y for x, y in zip(a, b, strict=True))
    only_b = sum(y and not x for x, y in zip(a, b, strict=True))
    return (only_a, only_b, len(a) - only_a - only_b)


def percentile(values: list[float], p: float) -> float:
    """Nearest-rank percentile (p in 0..100); 0.0 for an empty list."""
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[max(1, ceil(p / 100 * len(ordered))) - 1]
