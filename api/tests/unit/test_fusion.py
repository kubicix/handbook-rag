import pytest

from handbook_rag.retrieval.fusion import rrf_fuse


def test_rrf_scores_and_order():
    fused = rrf_fuse([["a", "b", "c"], ["b", "a", "d"]])
    assert [pid for pid, _ in fused] == ["a", "b", "c", "d"]
    assert fused[0][1] == pytest.approx(1 / 61 + 1 / 62) == fused[1][1]
    assert fused[2][1] == pytest.approx(1 / 63)


def test_rrf_item_in_one_ranking_only_and_empty_input():
    assert rrf_fuse([["a"], []]) == [("a", pytest.approx(1 / 61))]
    assert rrf_fuse([[], []]) == []


def test_rrf_agreement_beats_a_single_top_rank():
    fused = dict(rrf_fuse([["x", "y"], ["z", "y"]]))
    assert fused["y"] > fused["x"]
