"""M12-T1, T2, R1 — CX and T counts of the j_max = 1 spin-network general circuits (prompts/500 §4 steps 12.9-12.10;
docs/METHODS.md §7, §12.4, §14.7).  T(eps) = T_fixed + sum over rotations of the pygridsynth T-count (Ross-Selinger,
arXiv:1403.2975) at eps = 1e-6 per rotation; T-bar = mean over the 20 locked angle pairs (`default_rng(20261107)`).
No synthesised circuit is simulated at M12 (159 rotations in the prototype: the second-order error branches exceed the sparse
engine's cap; the error of the synthesised step is bounded by N_rot eps through the triangle inequality, METHODS §6).
Peak RSS < 1 GB."""
import json

import numpy as np
import pytest
from qiskit import transpile

from tests.acceptance._api import api, ross_selinger_band

LOGICAL_BASIS = ["cx", "h", "s", "sdg", "t", "tdg", "x", "z", "rz"]


def _circ():
    return api("su2plaq.j1.spinnet_circuits")


def test_M12_T1_logical_counts_and_t_count():
    """Step circuit at the nominal angles: `logical_metrics` equals an independent recount on Qiskit's level-0 lowering
    (seed 20261104): CX, and the split of the rz gates into fixed T (odd multiples of pi/4) and generic rotations;
    n_rot(step) = n_rot(UB) + 8; every generic rotation's T-count at 1e-6 lies in the Ross-Selinger band; the per-rotation
    counts sum to T(1e-6) - T_fixed."""
    logical_metrics = api("su2plaq.metrics.logical:logical_metrics")
    tcount = api("su2plaq.metrics.cliffordt:pygridsynth_tcount")
    qc = _circ().build_step(0.37, 0.61)
    lm = logical_metrics(qc)
    low = transpile(qc, basis_gates=LOGICAL_BASIS, optimization_level=0, seed_transpiler=20261104)
    ops = low.count_ops()
    assert lm["cx"] == ops.get("cx", 0) and set(ops) <= set(LOGICAL_BASIS)
    ang = [float(i.operation.params[0]) for i in low.data if i.operation.name == "rz"]
    k = [a / (np.pi / 4) for a in ang]
    generic = [a for a, x in zip(ang, k) if abs(x - round(x)) > 1e-9]
    fixed = sum(1 for x in k if abs(x - round(x)) <= 1e-9 and round(x) % 2)
    assert lm["n_rot"] == len(generic) and lm["t_fixed"] == ops.get("t", 0) + ops.get("tdg", 0) + fixed
    assert lm["n_rot"] == logical_metrics(_circ().build_UB(0.61))["n_rot"] + 8
    lo, hi = ross_selinger_band(1e-6)
    per = [tcount(a, 1e-6) for a in generic]
    assert all(lo <= t <= hi for t in per)
    row = api("su2plaq.j1.metrics:t_count")(qc, 1e-6)
    assert row["t_fixed"] == lm["t_fixed"] and row["n_rot"] == lm["n_rot"] and row["t_total"] == lm["t_fixed"] + sum(per)
    assert abs(row["t_estimate"] - (lm["t_fixed"] + 3 * np.log2(1e6) * lm["n_rot"])) <= 1e-6


@pytest.mark.slow
def test_M12_T2_t_bar_over_locked_angle_set():
    """`t_bar(build, eps)`: the 20 values T(1e-6) of build(alpha_i, beta_i) over `compress.robust.ANGLE_SET`, their mean and
    standard error (ddof = 1); identical skeleton at all 20 pairs, else ValueError; two of the 20 values are recomputed here."""
    ANGLE_SET = api("su2plaq.compress.robust:ANGLE_SET")
    mod = api("su2plaq.j1.metrics")
    build = _circ().build_step
    r = mod.t_bar(build, 1e-6)
    assert [tuple(p) for p in r["pairs"]] == [tuple(p) for p in ANGLE_SET] and len(r["values"]) == 20
    assert abs(r["mean"] - np.mean(r["values"])) <= 1e-9 and abs(r["sem"] - np.std(r["values"], ddof=1) / np.sqrt(20)) <= 1e-9
    for i in (0, 7):
        assert r["values"][i] == mod.t_count(build(*ANGLE_SET[i]), 1e-6)["t_total"]
    with pytest.raises(ValueError):
        mod.t_bar(lambda a, b: _circ().build_UE(a) if a > 1.0 else _circ().build_step(a, b), 1e-6)


@pytest.mark.parametrize("kind", ["UE", "UB", "step"])
def test_M12_R1_results_files(kind, root):
    """results/j1/spinnet/<kind>.json (written by scripts/m12_results.py): provenance with the git commit; nominal
    parameters; the verdict (ok, certified, sparse, total_error <= 1e-10, n_inputs 650 or 65 250); logical counts equal to a
    live recount; T(1e-6) at the nominal pair; for 'step' the T-bar record (20 values) and the split error at the nominal
    beta (0.6748, quoted next to every T count of the step so that nobody mistakes U_B for the exact exponential)."""
    p = root / "results" / "j1" / "spinnet" / f"{kind}.json"
    assert p.exists(), f"missing {p}"
    d = json.loads(p.read_text())
    assert d["encoding"] == "spinnet_j1" and d["kind"] == kind and d["jmax"] == 1.0
    assert len(d["provenance"]["git_commit"]) >= 7 and "seeds" in d["provenance"] and "versions" in d["provenance"]
    assert d["params"]["alpha"] in (0.37, None) and d["params"]["beta"] in (0.61, None)
    ver = d["verification"]
    assert ver["ok"] and ver["certified"] and ver["engine"] == "sparse" and ver["total_error"] <= 1e-10
    assert ver["gauss_residual"] <= 1e-10 and ver["n_inputs"] in (650, 65250)
    c = _circ()
    qc = {"UE": lambda: c.build_UE(0.37), "UB": lambda: c.build_UB(0.61), "step": lambda: c.build_step(0.37, 0.61)}[kind]()
    lm = api("su2plaq.metrics.logical:logical_metrics")(qc)
    got = d["metrics"]["logical"]
    assert all(got[k] == lm[k] for k in ("cx", "n_rot", "t_fixed", "depth", "qubits", "ancilla"))
    assert d["metrics"]["t_1e-6"]["t_total"] == api("su2plaq.j1.metrics:t_count")(qc, 1e-6)["t_total"]
    if kind == "step":
        tb = d["metrics"]["t_bar"]
        assert len(tb["values"]) == 20 and abs(tb["mean"] - np.mean(tb["values"])) <= 1e-9
        assert 0.67 <= d["extra"]["split_error_nominal"] <= 0.68
