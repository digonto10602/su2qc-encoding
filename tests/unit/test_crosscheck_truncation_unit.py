"""Unit tests of su2plaq.crosscheck.truncation (prompts/506 §4.1): closed sector against hand-written matrices, refusals, small-block
identities of the physical levels.  The expensive j_max = 1 levels are covered by tests/acceptance/m18 (X1-X4); here only j_max = 1/2."""
from __future__ import annotations

import numpy as np
import pytest

from su2plaq.crosscheck import truncation as T


def test_closed_levels_two_by_two_by_hand():
    g2 = 1.3
    expect = np.linalg.eigvalsh(np.array([[0.0, -2.0 / g2], [-2.0 / g2, 2.0 * g2 * 0.75]]))
    assert np.allclose(T.closed_levels(0.5, g2), expect, atol=1e-14, rtol=0)
    # closed form of Report 11: E = (3/4) g2 -+ sqrt((9/16) g2^2 + 4/g2^2)
    assert abs(T.closed_levels(0.5, g2)[0] - (0.75 * g2 - np.sqrt(0.5625 * g2 ** 2 + 4.0 / g2 ** 2))) <= 1e-14


def test_closed_levels_three_by_three_by_hand():
    g2 = 0.8
    M = np.array([[0.0, -2 / g2, 0.0], [-2 / g2, 1.5 * g2, -2 / g2], [0.0, -2 / g2, 4.0 * g2]])
    assert np.allclose(T.closed_levels(1.0, g2), np.linalg.eigvalsh(M), atol=1e-13, rtol=0)


def test_closed_levels_jmax_zero_and_count():
    assert T.closed_levels(0.0, 2.0).tolist() == [0.0]
    assert len(T.closed_levels(2.5, 1.0)) == 6


def test_closed_ground_level_decreases_to_the_mathieu_value():
    for g2 in T.G2S:
        e0 = [float(T.closed_levels(k / 2.0, g2)[0]) for k in range(0, 13)]
        assert all(b <= a + 1e-12 for a, b in zip(e0, e0[1:]))
        assert abs(T.closed_levels(20.0, g2)[0] - T.closed_exact(g2, 0)) <= 1e-10
        assert e0[1] - T.closed_exact(g2) > 0.0


def test_closed_exact_orders_levels():
    assert T.closed_exact(1.0, 1) > T.closed_exact(1.0, 0)


@pytest.mark.parametrize("bad", [
    lambda: T.closed_levels(0.75, 1.0), lambda: T.closed_levels(-0.5, 1.0), lambda: T.closed_levels(float("nan"), 1.0),
    lambda: T.closed_levels(float("inf"), 1.0), lambda: T.closed_levels(1.0, 0.0), lambda: T.closed_levels(1.0, float("nan")),
    lambda: T.closed_exact(0.0), lambda: T.closed_exact(-1.0), lambda: T.closed_exact(1.0, -1), lambda: T.closed_exact(1.0, 0.5),
    lambda: T.physical_blocks(2.0), lambda: T.physical_blocks(0.75), lambda: T.physical_levels(1.5, 1.0),
    lambda: T.physical_levels(0.5, -1.0), lambda: T.physical_levels(0.5, float("inf")),
    lambda: T.embedding(1.0, 0.5), lambda: T.embedding(0.5, 0.5), lambda: T.embedding(0.5, 2.0)])
def test_refusals(bad):
    with pytest.raises(ValueError):
        bad()


def test_physical_blocks_half_counts_and_shapes():
    inner, K, groups = T.physical_blocks(0.5)
    assert len(inner) == 47 and K.shape == (47, 47) and np.abs(K - K.T).max() <= 1e-14
    assert len(groups) == 128 and sum(len(v) for v in groups.values()) == 433 and max(len(v) for v in groups.values()) == 17
    inner2, K2, groups2 = T.physical_blocks(0.5)
    K2[0, 0] = 99.0                                   # copies: mutating the result must not change the cache
    assert T.physical_blocks(0.5)[1][0, 0] != 99.0 and set(groups2) == set(groups)


def test_physical_levels_half_sum_rule_and_closed_ground_level():
    g2 = 1.0
    lv = T.physical_levels(0.5, g2)
    inner, K, groups = T.physical_blocks(0.5)
    # trace of H = (g2/2) Tr H_E (K has no diagonal): recomputed here from the blocks
    tr = 0.0
    for o, idx in groups.items():
        tr += sum(0.5 * g2 * (sum(j * (j + 1) for j in inner[i][0]) + sum(j * (j + 1) for j in o)) for i in idx)
    assert len(lv) == 433 and np.all(np.diff(lv) >= 0) and abs(lv.sum() - tr) <= 1e-9
    assert abs(lv[0] - T.closed_levels(0.5, g2)[0]) <= 1e-10


def test_physical_levels_inner_only_is_shifted_by_outer_casimirs():
    g2 = 2.0
    with_o = T.physical_levels(0.5, g2, True)
    no_o = T.physical_levels(0.5, g2, False)
    assert len(with_o) == len(no_o) == 433 and no_o.sum() < with_o.sum()


def test_embedding_half_in_one_identities():
    e = T.embedding(0.5, 1.0)
    assert (e["n_small"], e["n_big"], e["n_phys_small"], e["n_phys_big"]) == (47, 650, 433, 65250)
    assert e["residual"] <= 1e-12 and e["physical_subset"] is True and 0.5 < e["leak"] <= 2.0 * np.sqrt(2.0) + 1e-10
    assert len(e["index"]) == 47 and len(set(e["index"])) == 47
