"""M14-M1, M2, R1 — CX and T counts of the LSH general circuits at j_max = 1 (prompts/502 §3.5, steps 14.8-14.9;
docs/METHODS.md §7, §14.7, §14.11).  Same counting rules as M12: `logical_metrics` on the circuit as written,
T(eps) = T_fixed + pygridsynth T-count of every generic rotation at eps = 1e-6, T-bar = mean over the 20 locked angle pairs
(`compress.robust.ANGLE_SET`, seed 20261107).  The step is the spin-network step conjugated by the transcoder, so its counts
are bounded by (spin-network counts) + 2 (transcoder counts) and it has the same generic rotations.
Peak RSS < 1 GB."""
import json

import numpy as np
import pytest

from tests.acceptance._api import api


def _circ():
    return api("su2plaq.j1.lsh_circuits")


def _sn():
    return api("su2plaq.j1.spinnet_circuits")


def _lm(qc):
    return api("su2plaq.metrics.logical:logical_metrics")(qc)


def test_M14_M1_counts_bounded_by_spinnet_plus_two_transcoders():
    """Step at the nominal angles: CX <= CX_sn + 2 CX_T, T_fixed <= T_fixed,sn + 2 T_fixed,T (equality for plain
    concatenation; a builder may cancel gates at the two seams), exactly the 159-type generic rotations of the spin-network
    step (same count, same multiset of angles to 1e-12: the transcoder is a classical circuit and conjugation does not
    change a rotation angle), ancillas <= max(spin-network ancillas, transcoder ancillas), and T(1e-6) - T_fixed equal to
    the spin-network value (same angles, deterministic synthesis)."""
    t_count = api("su2plaq.j1.metrics:t_count")
    a, b = 0.37, 0.61
    step, sn, T = _circ().build_step(a, b), _sn().build_step(a, b), _circ().transcoder()
    ls, lsn, lt = _lm(step), _lm(sn), _lm(T)
    assert lt["n_rot"] == 0
    assert lsn["cx"] < ls["cx"] <= lsn["cx"] + 2 * lt["cx"]
    assert ls["t_fixed"] <= lsn["t_fixed"] + 2 * lt["t_fixed"]
    assert ls["n_rot"] == lsn["n_rot"]
    assert step.num_qubits - 24 <= max(sn.num_qubits - 16, T.num_qubits - 24)
    ts, tsn = t_count(step, 1e-6), t_count(sn, 1e-6)
    assert ts["t_fixed"] == ls["t_fixed"] and ts["n_rot"] == ls["n_rot"]
    assert ts["t_total"] - ts["t_fixed"] == tsn["t_total"] - tsn["t_fixed"]
    ub, ubn = _lm(_circ().build_UB(b)), _lm(_sn().build_UB(b))
    assert ubn["cx"] < ub["cx"] <= ubn["cx"] + 2 * lt["cx"] and ub["n_rot"] == ubn["n_rot"]


@pytest.mark.slow
def test_M14_M2_t_bar_over_locked_angle_set():
    """`j1.metrics.t_bar(build_step, 1e-6)` over the 20 locked pairs: 20 values, mean and standard error; two values
    recomputed; pair by pair T - T_fixed equals the spin-network step's (same rotations)."""
    ANGLE_SET = api("su2plaq.compress.robust:ANGLE_SET")
    mod = api("su2plaq.j1.metrics")
    r = mod.t_bar(_circ().build_step, 1e-6)
    assert [tuple(p) for p in r["pairs"]] == [tuple(p) for p in ANGLE_SET] and len(r["values"]) == 20
    assert abs(r["mean"] - np.mean(r["values"])) <= 1e-9 and abs(r["sem"] - np.std(r["values"], ddof=1) / np.sqrt(20)) <= 1e-9
    for i in (0, 7):
        assert r["values"][i] == mod.t_count(_circ().build_step(*ANGLE_SET[i]), 1e-6)["t_total"]
    rs = mod.t_bar(_sn().build_step, 1e-6)
    off = _lm(_circ().build_step(0.37, 0.61))["t_fixed"] - _lm(_sn().build_step(0.37, 0.61))["t_fixed"]
    assert [x - y for x, y in zip(r["values"], rs["values"])] == [off] * 20


@pytest.mark.parametrize("kind", ["UE", "UB", "step"])
def test_M14_R1_results_files(kind, root):
    """results/j1/lsh/<kind>.json (written by scripts/m14_results.py): provenance with the git commit; nominal parameters;
    the verdict (ok, certified, sparse, inner_span, total_error <= 1e-10, 650 inputs); logical counts equal to a live
    recount; T(1e-6) at the nominal pair; the transcoder's own counts; for 'step' the T-bar record and the split error at
    the nominal beta; the statement that the circuit with the outer register was not simulated."""
    p = root / "results" / "j1" / "lsh" / f"{kind}.json"
    assert p.exists(), f"missing {p}"
    d = json.loads(p.read_text())
    assert d["encoding"] == "lsh_j1" and d["kind"] == kind and d["jmax"] == 1.0
    assert len(d["provenance"]["git_commit"]) >= 7 and "seeds" in d["provenance"] and "versions" in d["provenance"]
    assert d["params"]["alpha"] in (0.37, None) and d["params"]["beta"] in (0.61, None)
    ver = d["verification"]
    assert ver["ok"] and ver["certified"] and ver["engine"] == "sparse" and ver["method"] == "inner_span"
    assert ver["total_error"] <= 1e-10 and ver["gauss_residual"] <= 1e-10 and ver["n_inputs"] == 650
    c = _circ()
    qc = {"UE": lambda: c.build_UE(0.37), "UB": lambda: c.build_UB(0.61), "step": lambda: c.build_step(0.37, 0.61)}[kind]()
    lm = _lm(qc)
    got = d["metrics"]["logical"]
    assert all(got[k] == lm[k] for k in ("cx", "n_rot", "t_fixed", "depth"))
    assert got["qubits"] == qc.num_qubits and got["ancilla"] == qc.num_qubits - 24
    assert d["metrics"]["t_1e-6"]["t_total"] == api("su2plaq.j1.metrics:t_count")(qc, 1e-6)["t_total"]
    lt = _lm(c.transcoder())
    assert all(d["extra"]["transcoder"][k] == lt[k] for k in ("cx", "t_fixed", "n_rot"))
    assert d["extra"]["outer_register_simulated"] is False
    if kind == "step":
        tb = d["metrics"]["t_bar"]
        assert len(tb["values"]) == 20 and abs(tb["mean"] - np.mean(tb["values"])) <= 1e-9
        assert 0.67 <= d["extra"]["split_error_nominal"] <= 0.68
