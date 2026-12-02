"""CX and T counts at j_max = 1 (docs/METHODS.md §7, §12.4, §14.7; prompts/500 step 12.9).

T(eps) = T_fixed + sum over generic rotations of the pygridsynth T count at eps per rotation (Ross-Selinger,
arXiv:1403.2975); T-bar = mean over the 20 locked angle pairs `compress.robust.ANGLE_SET`."""
from __future__ import annotations

import numpy as np

from su2plaq.compress.robust import ANGLE_SET
from su2plaq.metrics.cliffordt import pygridsynth_tcount
from su2plaq.metrics.logical import logical_metrics


def t_count(qc, eps: float) -> dict:
    lm = logical_metrics(qc)
    synth = sum(pygridsynth_tcount(a, eps) for a in lm["rz_angles"])
    return {"t_fixed": lm["t_fixed"], "n_rot": lm["n_rot"], "t_total": lm["t_fixed"] + synth,
            "t_estimate": lm["t_fixed"] + 3 * np.log2(1 / eps) * lm["n_rot"], "eps": eps}


def _skeleton(qc):
    return [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits)) for i in qc.data]


def t_bar(build, eps: float = 1e-6) -> dict:
    """T(eps) of `build(alpha, beta)` at the 20 locked angle pairs, their mean and standard error (ddof = 1).  The gate skeleton
    must be identical at all pairs, else ValueError."""
    vals, skel = [], None
    for a, b in ANGLE_SET:
        qc = build(a, b)
        sk = _skeleton(qc)
        if skel is not None and sk != skel:
            raise ValueError("gate skeleton changes inside the locked angle set")
        skel = sk
        vals.append(int(t_count(qc, eps)["t_total"]))
    return {"pairs": [list(p) for p in ANGLE_SET], "values": vals, "mean": float(np.mean(vals)),
            "sem": float(np.std(vals, ddof=1) / np.sqrt(len(vals))), "eps": eps}
