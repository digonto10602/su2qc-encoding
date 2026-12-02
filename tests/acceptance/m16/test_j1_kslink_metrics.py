"""M16-M1, M2, R1 — CX and T counts of the KS-link general circuits at j_max = 1 (prompts/503 §3.5, steps 16.8-16.9;
docs/METHODS.md §7, §14.7, §14.12).  Same counting rules as M12 and M14: `logical_metrics` on the circuit as written,
T(eps) = T_fixed + pygridsynth T-count of every generic rotation at eps = 1e-6, T-bar = mean over the 20 locked angle
pairs (`compress.robust.ANGLE_SET`, seed 20261107).  The step is the spin-network step conjugated by the basis change, so
its counts are bounded by (spin-network counts) + 2 (basis-change counts).  Unlike the LSH transcoder the basis change is
not a classical circuit: it contains rotations by a fixed irrational angle (cos(PHI / 2) = sqrt(2/3), a Clebsch-Gordan
coefficient of 1/2 (x) 1 and 1 (x) 1), which cost T gates at every eps and do not depend on (alpha, beta).
Peak RSS < 1 GB."""
import json

import numpy as np
import pytest

from tests.acceptance._api import api
from tests.acceptance.m16 import _util as U


def test_M16_M1_counts_bounded_by_spinnet_plus_two_basis_changes():
    """Step at the nominal angles: CX_sn < CX <= CX_sn + 2 CX_T and T_fixed <= T_fixed,sn + 2 T_fixed,T (equality for
    plain concatenation; a builder may cancel gates at the two seams); generic rotations = those of the spin-network step
    (same multiset of angles to 1e-12) plus those of T and of T^dagger; scratch qubits <= max(spin-network ancillas, scratch
    of T); T(1e-6) - T_fixed = the spin-network value + twice the value of T (the inverse of T has the same multiset of
    angles up to sign, checked; pygridsynth is deterministic); the same bounds for the magnetic layer."""
    t_count = api("su2plaq.j1.metrics:t_count")
    a, b = 0.37, 0.61
    C, SC = U.circ(), U.sn()
    step, snq, T, Ti = C.build_step(a, b), SC.build_step(a, b), C.basis_change(), C.basis_change(inverse=True)
    ls, lsn, lt = U.lm(step), U.lm(snq), U.lm(T)
    assert lsn["cx"] < ls["cx"] <= lsn["cx"] + 2 * lt["cx"]
    assert ls["t_fixed"] <= lsn["t_fixed"] + 2 * lt["t_fixed"]
    assert ls["n_rot"] == lsn["n_rot"] + 2 * lt["n_rot"]
    ang = lambda q: sorted(round(x, 12) for _, _, x in U.rot(q))
    assert ang(step) == sorted(ang(snq) + ang(T) + ang(Ti))
    assert step.num_qubits - 28 <= max(snq.num_qubits - 16, T.num_qubits - 28)
    ts, tsn, tt, tti = t_count(step, 1e-6), t_count(snq, 1e-6), t_count(T, 1e-6), t_count(Ti, 1e-6)
    assert ts["t_fixed"] == ls["t_fixed"] and ts["n_rot"] == ls["n_rot"]
    assert ts["t_total"] - ts["t_fixed"] == (tsn["t_total"] - tsn["t_fixed"]) + (tt["t_total"] - tt["t_fixed"]) + (tti["t_total"] - tti["t_fixed"])
    ub, ubn = U.lm(C.build_UB(b)), U.lm(SC.build_UB(b))
    assert ubn["cx"] < ub["cx"] <= ubn["cx"] + 2 * lt["cx"] and ub["n_rot"] == ubn["n_rot"] + 2 * lt["n_rot"]


@pytest.mark.slow
def test_M16_M2_t_bar_over_locked_angle_set():
    """`j1.metrics.t_bar(build_step, 1e-6)` over the 20 locked pairs: 20 values, mean and standard error; two values
    recomputed; pair by pair T equals the spin-network step's plus one constant (the fixed T gates and the fixed-angle
    rotations of the two basis changes do not depend on the pair)."""
    ANGLE_SET = api("su2plaq.compress.robust:ANGLE_SET")
    mod = api("su2plaq.j1.metrics")
    r = mod.t_bar(U.circ().build_step, 1e-6)
    assert [tuple(p) for p in r["pairs"]] == [tuple(p) for p in ANGLE_SET] and len(r["values"]) == 20
    assert abs(r["mean"] - np.mean(r["values"])) <= 1e-9 and abs(r["sem"] - np.std(r["values"], ddof=1) / np.sqrt(20)) <= 1e-9
    for i in (0, 7):
        assert r["values"][i] == mod.t_count(U.circ().build_step(*ANGLE_SET[i]), 1e-6)["t_total"]
    rs = mod.t_bar(U.sn().build_step, 1e-6)
    assert len({x - y for x, y in zip(r["values"], rs["values"])}) == 1


@pytest.mark.parametrize("kind", ["UE", "UB", "step"])
def test_M16_R1_results_files(kind, root):
    """results/j1/kslink/<kind>.json (written by scripts/m16_results.py): provenance with the git commit; nominal
    parameters; the verdict (ok, certified, sparse; method "layered" with basis and core errors for UB and step,
    "j_diagonal" for UE; total_error <= 1e-10 on 38 416 inner states, core on 650 codes); logical counts equal to a live
    recount; T(1e-6) at the nominal pair; the basis change's own counts and error record; qubits with the outer register;
    for 'step' the T-bar record; the split error at the nominal beta for 'UB' and 'step' ONLY (audit note N1 of
    reports/audits/312: the electric layer has no split error); the statement that the circuit with the outer register was
    not simulated."""
    p = root / "results" / "j1" / "kslink" / f"{kind}.json"
    assert p.exists(), f"missing {p}"
    d = json.loads(p.read_text())
    assert d["encoding"] == "kslink_j1" and d["kind"] == kind and d["jmax"] == 1.0
    assert len(d["provenance"]["git_commit"]) >= 7 and "seeds" in d["provenance"] and "versions" in d["provenance"]
    assert d["params"]["alpha"] in (0.37, None) and d["params"]["beta"] in (0.61, None)
    ver = d["verification"]
    assert ver["ok"] and ver["certified"] and ver["engine"] == "sparse"
    assert ver["method"] == ("j_diagonal" if kind == "UE" else "layered")
    assert ver["total_error"] <= 1e-10 and ver["n_inputs"] == 38416 and ver["n_core_inputs"] == 650
    assert abs(ver["total_error"] - (2 * ver["basis_error"] + ver["core_error"])) <= 1e-18
    assert ver["gauss_residual_core"] <= 1e-10 and abs(ver["gauss_bound"] - 4 * ver["total_error"]) <= 1e-18
    c = U.circ()
    qc = {"UE": lambda: c.build_UE(0.37), "UB": lambda: c.build_UB(0.61), "step": lambda: c.build_step(0.37, 0.61)}[kind]()
    lm = U.lm(qc)
    got = d["metrics"]["logical"]
    assert all(got[k] == lm[k] for k in ("cx", "n_rot", "t_fixed", "depth"))
    assert got["qubits"] == qc.num_qubits and got["ancilla"] == qc.num_qubits - 24
    assert got["qubits_with_outer"] == qc.num_qubits + 32
    assert d["metrics"]["t_1e-6"]["t_total"] == api("su2plaq.j1.metrics:t_count")(qc, 1e-6)["t_total"]
    lt = U.lm(c.basis_change())
    bc = d["extra"]["basis_change"]
    assert all(bc[k] == lt[k] for k in ("cx", "t_fixed", "n_rot")) and bc["qubits"] == c.basis_change().num_qubits
    assert bc["error"]["n_inputs"] == 38416 and 0 < bc["error"]["error"] <= 2e-11
    assert d["extra"]["outer_register_simulated"] is False
    if kind == "step":
        tb = d["metrics"]["t_bar"]
        assert len(tb["values"]) == 20 and abs(tb["mean"] - np.mean(tb["values"])) <= 1e-9
    if kind == "UE":
        assert "split_error_nominal" not in d["extra"]
    else:
        assert 0.67 <= d["extra"]["split_error_nominal"] <= 0.68
