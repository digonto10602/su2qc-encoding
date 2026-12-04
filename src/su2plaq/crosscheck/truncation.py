"""What the truncation j_max = 1/2 -> 1 changes in the spectrum of one plaquette (docs/METHODS.md §14.15; prompts/506 §3.2, §4.1).

Physical states of the isolated plaquette (433 at j_max = 1/2, 65 250 at j_max = 1) are labelled by the 8 outer spins plus an inner
label; H_B is block-diagonal in the outer spins and each block is the route-B operator K restricted to the inner labels admissible for
that outer pattern (METHODS §14.2).  Nothing here forms a matrix larger than the largest outer-pattern block (17 x 17 at j_max = 1/2,
152 x 152 at j_max = 1); the 65 250-dimensional space is never built as a dense matrix.

    physical_blocks   inner labels, K and the admissible inner labels of every outer pattern
    physical_levels   all levels of H = (g2/2) H_E + H_B / g2 on the physical states
    embedding         the j_max = 1/2 operator as a principal block of the j_max = 1 operator, and its "leak"
    closed_levels     levels of the closed sector (no flux on the outer links), any half-integer j_max
    closed_exact      the same without truncation (Mathieu characteristic value)

Not in any hash list; decides no verdict.  Deterministic; float64.
"""
from __future__ import annotations

import functools
import math

import numpy as np
from scipy.linalg import eigvalsh_tridiagonal
from scipy.special import mathieu_b

G2S = (0.5, 1.0, 2.0)
JMAX_BUILT = (0.5, 1.0)


def _check_g2(g2) -> float:
    g2 = float(g2)
    if not math.isfinite(g2) or g2 <= 0.0:
        raise ValueError(f"g2 must be a positive finite number, got {g2!r}")
    return g2


def _check_jmax_built(jmax) -> float:
    jmax = float(jmax)
    if jmax not in JMAX_BUILT:
        raise ValueError(f"physical states are built for j_max in {JMAX_BUILT} only, got {jmax!r}")
    return jmax


def _casimir(js) -> float:
    return float(sum(j * (j + 1.0) for j in js))


@functools.lru_cache(maxsize=None)
def _blocks(jmax: float):
    from su2plaq.exact import spinnet as sn

    inner = sn.inner_labels(jmax)
    K = sn.K_inner(jmax)
    pos = {lab: i for i, lab in enumerate(inner)}
    groups: dict = {}
    for jc, J in sn.labels(None, jmax):
        groups.setdefault(tuple(float(x) for x in jc[4:]), []).append(pos[(tuple(jc[:4]), tuple(J))])
    return inner, K, {o: np.array(sorted(v), dtype=np.int64) for o, v in groups.items()}


def physical_blocks(jmax: float):
    """(inner labels of `exact.spinnet.inner_labels(jmax)`, K = `exact.spinnet.K_inner(jmax)`, {outer spin pattern (8 floats): indices
    of the admissible inner labels}).  H_B is block-diagonal in the outer spins; the block of pattern o is K[idx, idx], idx = groups[o].
    ValueError unless jmax is 1/2 or 1."""
    inner, K, groups = _blocks(_check_jmax_built(jmax))
    return list(inner), K.copy(), {o: v.copy() for o, v in groups.items()}


def physical_levels(jmax: float, g2: float, include_outer_electric: bool = True) -> np.ndarray:
    """Sorted levels of H = (g2/2) H_E + H_B / g2 on the physical states (433 at j_max = 1/2, 65 250 at j_max = 1), one dense
    `eigvalsh` per outer pattern.  H_E = sum over links of j (j + 1); with `include_outer_electric=False` only the four inner links
    count.  ValueError for g2 <= 0 or not finite, or j_max not 1/2 or 1."""
    g2 = _check_g2(g2)
    inner, K, groups = _blocks(_check_jmax_built(jmax))
    he = np.array([_casimir(lab[0]) for lab in inner])
    out = []
    for o, idx in groups.items():
        shift = _casimir(o) if include_outer_electric else 0.0
        out.append(np.linalg.eigvalsh(K[np.ix_(idx, idx)] / g2 + np.diag(0.5 * g2 * (he[idx] + shift))))
    return np.sort(np.concatenate(out))


def embedding(jmax_small: float = 0.5, jmax_big: float = 1.0) -> dict:
    """The smaller truncation as a principal block of the larger one.  Keys: `n_small`, `n_big` (inner labels), `index` (positions of
    the small inner labels in the big list), `residual` = max |K_big[S, S] - K_small|, `leak` = ||(1 - P) K_big P||_2 (the coupling of
    the block to the new labels, P the projector on S), `n_phys_small`, `n_phys_big`, `physical_subset` (every physical state of the
    small truncation is one of the big truncation with the same outer pattern)."""
    jmax_small, jmax_big = _check_jmax_built(jmax_small), _check_jmax_built(jmax_big)
    if not jmax_small < jmax_big:
        raise ValueError(f"need jmax_small < jmax_big, got {jmax_small!r}, {jmax_big!r}")
    in_s, K_s, g_s = _blocks(jmax_small)
    in_b, K_b, g_b = _blocks(jmax_big)
    pos = {lab: i for i, lab in enumerate(in_b)}
    missing = [lab for lab in in_s if lab not in pos]
    if missing:
        raise ValueError(f"{len(missing)} inner labels of j_max = {jmax_small} are not inner labels of j_max = {jmax_big}")
    S = np.array([pos[lab] for lab in in_s], dtype=np.int64)
    rest = np.setdiff1d(np.arange(len(in_b)), S)
    subset = all(o in g_b and set(S[idx].tolist()) <= set(g_b[o].tolist()) for o, idx in g_s.items())
    return {"n_small": len(in_s), "n_big": len(in_b), "index": S.tolist(),
            "residual": float(np.abs(K_b[np.ix_(S, S)] - K_s).max()),
            "leak": float(np.linalg.norm(K_b[np.ix_(rest, S)], 2)),
            "n_phys_small": int(sum(len(v) for v in g_s.values())), "n_phys_big": int(sum(len(v) for v in g_b.values())),
            "physical_subset": bool(subset)}


def closed_levels(jmax: float, g2: float) -> np.ndarray:
    """Levels of the closed sector (no flux on the outer links): loop states j = 0, 1/2, ..., j_max; diagonal 2 g2 j (j + 1) (four
    inner links), off-diagonal -2 / g2 (Tr U chi_j = chi_{j-1/2} + chi_{j+1/2}); 2 j_max + 1 sorted levels, j_max = 0 gives [0.0].
    Any half-integer j_max >= 0; ValueError otherwise or for g2 <= 0 or not finite."""
    g2 = _check_g2(g2)
    n2 = 2.0 * float(jmax)
    if not math.isfinite(n2) or n2 < 0 or abs(n2 - round(n2)) > 1e-12:
        raise ValueError(f"j_max must be a non-negative half-integer, got {jmax!r}")
    n = int(round(n2)) + 1
    if n == 1:
        return np.array([0.0])
    j = np.arange(n) / 2.0
    return eigvalsh_tridiagonal(2.0 * g2 * j * (j + 1.0), np.full(n - 1, -2.0 / g2))


def closed_exact(g2: float, k: int = 0) -> float:
    """Level k of the closed sector without truncation: (g2/8) (b_{2k+2}(q) - 4), q = 16 / g2^2, b_n = characteristic value of the odd
    Mathieu functions (DLMF 28.2; `scipy.special.mathieu_b`; derivation in METHODS §14.15(d)).  ValueError for g2 <= 0 or k < 0."""
    g2 = _check_g2(g2)
    if not isinstance(k, (int, np.integer)) or k < 0:
        raise ValueError(f"k must be a non-negative integer, got {k!r}")
    return float(g2 / 8.0 * (mathieu_b(2 * int(k) + 2, 16.0 / g2 ** 2) - 4.0))
