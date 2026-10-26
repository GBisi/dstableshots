import numpy as np
import pytest
from dstableshots.rq0_core import allocate, draw_from_counts, estimate_all, stable_seed, subsets, tvd

def test_subsets_are_exhaustive():
    s = list(subsets([f"q{i}" for i in range(8)], 2, 4))
    assert len(s) == 154 and len(set(s)) == 154

def test_tvd_and_consensus_binary_example():
    source = np.array([[80, 20], [75, 25], [20, 80]], dtype=int)
    est = estimate_all(source, lam=5, shrinkage=0.5)
    assert tvd(est["uniform"][0], np.array([.7, .3])) == pytest.approx(.11666666666666664)
    for merged, weights in est.values():
        assert abs(sum(weights) - 1) < 1e-12
        assert np.all(weights >= 0)
        assert abs(merged.sum() - 1) < 1e-12
    assert est["consensus"][1][2] < est["consensus"][1][0]
    assert est["robust_consensus"][1][2] > est["consensus"][1][2]

def test_equal_counts_uniform_equals_pool():
    a = estimate_all(np.array([[7, 3], [2, 8], [4, 6]]))
    assert np.allclose(a["uniform"][0], a["pool"][0])

def test_unequal_counts_are_not_equal():
    a = estimate_all(np.array([[90, 10], [1, 9]]))
    assert not np.allclose(a["uniform"][0], a["pool"][0])

def test_two_qpu_consensus_is_uniform():
    w = estimate_all(np.array([[999, 1], [1, 999]]), lam=15)["consensus"][1]
    assert np.allclose(w, [0.5, 0.5])

def test_shot_ledger_and_draw():
    for mode in ("equal", "unequal"):
        n = allocate(10001, ("A", "B", "C"), mode, stable_seed("v1", mode))
        assert n.sum() == 10001 and np.all(n >= 1)
    source = np.array([10, 20, 70])
    draw = draw_from_counts(source, 37, np.random.default_rng(7))
    assert draw.sum() == 37 and np.all(draw <= source)
    assert np.array_equal(draw, draw_from_counts(source, 37, np.random.default_rng(7)))

def test_invalid_input():
    with pytest.raises(ValueError):
        allocate(1, ("A", "B"), "equal", 1)
    with pytest.raises(ValueError):
        estimate_all(np.array([[0, 0], [2, 3]]))
