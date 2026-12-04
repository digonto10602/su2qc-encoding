"""Angle rule of the KS-link wrap loop (prompts/505 section 3.6; decision Q3 of prompts/503): rho = 0 iff every gate parameter is linear in
(alpha, beta) OR a constant.  The generic rule of the other loops (`compress.robust.generic_angle_linear`, linear only) fails every KS-link
circuit because of the Clebsch-Gordan angle cos(phi/2) = sqrt(2/3)."""
from __future__ import annotations

import numpy as np

from su2plaq.compress import robust as RB

CONST_TOL = 1e-12     # spread of a constant parameter over all pairs (a few ulp; three orders below the linear tolerance LINEAR_TOL = 1e-9)


def linear_or_constant(circuits, pairs) -> tuple:
    """`circuits`: one circuit per pair of `pairs` (equal skeletons), the 20 pairs of `ANGLE_SET` FIRST, further pairs (the nominal one) after.
    Every gate parameter must be EITHER c_a alpha + c_b beta (least squares on the first 20 pairs, residual <= LINEAR_TOL = 1e-9 at all pairs) OR
    the same number at all pairs (spread <= CONST_TOL).  -> (ok, "ok" | reason, n_const) with n_const the number of constant non-zero parameters.
    With fewer than 20 pairs (the gate check uses 3) the linear fit uses the pairs given.  ValueError: a different number of circuits and pairs,
    or circuits with different numbers of parameters."""
    if len(circuits) != len(pairs):
        raise ValueError(f"{len(circuits)} circuits for {len(pairs)} angle pairs")
    n = len(RB.ANGLE_SET)
    rows = [RB.rotation_angles(c) for c in circuits]
    if len({len(r) for r in rows}) > 1:
        raise ValueError("the circuits have different numbers of gate parameters (the skeletons differ)")
    thetas = np.array(rows, dtype=float)
    if thetas.size == 0:
        return True, "ok", 0
    A = np.array(pairs, dtype=float)
    coef = np.linalg.lstsq(A[:n], thetas[:n], rcond=None)[0]
    lin = np.abs(A @ coef - thetas).max(axis=0) <= RB.LINEAR_TOL
    const = (thetas.max(axis=0) - thetas.min(axis=0)) <= CONST_TOL
    bad = np.flatnonzero(~lin & ~const)
    n_const = int((const & ~lin).sum())
    if bad.size:
        return False, f"angle_neither_linear_nor_constant: gate parameter {int(bad[0])}", n_const
    return True, "ok", n_const
