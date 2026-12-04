from handbook_rag.eval.metrics import (
    first_relevant_rank,
    hit_at,
    paired_counts,
    reciprocal_rank,
    wilson_interval,
)


def test_first_relevant_rank_uses_any_overlapping_clause() -> None:
    assert first_relevant_rank([["a"], ["b", "c"], ["d"]], {"c"}) == 2
    assert first_relevant_rank([["a"]], {"z"}) is None


def test_hit_and_reciprocal_rank() -> None:
    assert hit_at(3, 3) and not hit_at(4, 3) and not hit_at(None, 3)
    assert (
        reciprocal_rank(4) == 0.25 and reciprocal_rank(11) == 0.0 and reciprocal_rank(None) == 0.0
    )


def test_wilson_interval_known_values() -> None:
    lo, hi = wilson_interval(8, 10)
    assert (round(lo, 3), round(hi, 3)) == (0.490, 0.943)
    assert wilson_interval(0, 0) == (0.0, 0.0)
    assert wilson_interval(10, 10)[1] == 1.0


def test_paired_counts() -> None:
    assert paired_counts([True, True, False, False], [True, False, True, False]) == (1, 1, 2)
