"""M13-S5, S6 — round 0 of the j_max = 1 spin-network loop (prompts/501 §4, step 13.7; docs/METHODS.md §14.10).

Archived seeds, in this order: `general` (the M12 general circuit as a generative program) and `general+polish` (the same
circuit after the two exact structural rewrites of `compress.passes`: cancel adjacent inverse pairs, merge adjacent
rotations; stored as a gate-list program).  The windowed Qiskit level-3 circuit is an EXTERNAL comparison row, not an
archive entry: its verdict takes 550-840 s (measured by the planner at two angle pairs; transpilation replaces the
compute/uncompute ladders by gates that keep 20 times more amplitudes alive), which is beyond the 300 s evaluation budget
every candidate must respect, so it cannot be a parent.  Slow (S5 about 8 minutes on the loaded machine, < 1 GB)."""
import json

import pytest
from qiskit import QuantumCircuit, transpile

from tests.acceptance._api import api

ENC = "spinnet_j1"


def _j1(mod):
    return api("su2plaq.j1.compress." + mod)


def _lm(qc):
    return api("su2plaq.metrics.logical:logical_metrics")(qc)


@pytest.mark.slow
def test_M13_S5_seed_round(tmp_path):
    """`seed_round(root, dry_run=True, external=False)` in a temporary root: both seeds valid at the three angle pairs
    (total_error <= 1e-10) and archived; `general` has exactly the counts of the production `build_step(with_outer=True)`;
    `general+polish` has no more CX, fixed T or rotations than `general`; the round file lists them under their labels with
    program paths under compress/programs/spinnet_j1/seed/, carries the split error, and no external row; the stop state
    starts with round 0 as a gain; the headline of round 0 is the entry with the smaller robust key and its CX count is the
    smaller of the two; a dry run writes no evaluation cache."""
    L = _j1("loop")
    info = L.seed_round(root=tmp_path, dry_run=True, external=False)
    assert (info["round"], info["n_valid"], info["n_invalid"]) == (0, 2, 0)
    rdir = tmp_path / "results" / "compress" / ENC
    d = json.loads((rdir / "round-000.json").read_text())
    cands = d["candidates"]
    assert [c["label"] for c in cands] == list(L.SEED_LABELS) == ["general", "general+polish"]
    for c in cands:
        assert c["valid"] and c["reason"] == "ok" and c["family"] == "seed" and c["parent"] is None and c["skeleton_equal"]
        assert c["verdict"]["ok"] and c["verdict"]["certified"] and c["verdict"]["total_error"] <= 1e-10 and c["alt_ok"] == [True, True]
        assert c["program_path"].startswith(f"compress/programs/{ENC}/seed/") and (tmp_path / c["program_path"]).exists()
        assert c["metrics"]["measured"] and c["wall_s"] <= 3 * 300.0
    g, p = cands[0]["metrics"], cands[1]["metrics"]
    sp = L.spec()
    qc = api("su2plaq.j1.spinnet_circuits").build_step(sp.alpha, sp.beta, with_outer=True)
    lm = _lm(qc)
    assert (g["cx"], g["t_fixed"], g["n_rot"], g["qubits"]) == (lm["cx"], lm["t_fixed"], lm["n_rot"], qc.num_qubits)
    assert p["cx"] <= g["cx"] and p["t_fixed"] <= g["t_fixed"] and p["n_rot"] <= g["n_rot"] and p["qubits"] <= g["qubits"]
    assert cands[0]["program_path"].endswith("seed/000-general.py") and (tmp_path / cands[0]["program_path"]).stat().st_size < 20_000
    assert d["external"] == [] and 0.67 <= d["split_error"]["value"] <= 0.68 and d["kind"] == "step"
    assert not (tmp_path / "compress" / "cache").exists()
    arch = api("su2plaq.compress.archive").Archive.load(ENC, root=tmp_path, n_alt=2, strict=True)
    assert len(arch.entries()) == 2 and arch.rejected == []
    hl = L.headline(root=tmp_path)
    assert len(hl["ranking"]) == 2 and hl["unrankable"] == [] and hl["robust_key"][0] == min(g["cx"], p["cx"])
    assert all(r["angle_linear"] and r["robust_key"][2] == 0 for r in hl["ranking"])
    st = json.loads((rdir / "stop.json").read_text())
    assert len(st["rounds"]) == 1 and st["rounds"][0]["round"] == 0 and st["rounds"][0]["improved"] is True
    assert st["rounds"][0]["headline_id"] == hl["id"] and st["stop"] is False and st["sessions"] == 0 and st["streak"] == 0
    assert 0.67 <= st["split_error_nominal"] <= 0.68


@pytest.mark.slow
def test_M13_S6_external_level3_row():
    """`external_l3(spec, verify=False)`: the comparison row of the windowed Qiskit level-3 transpilation of the general
    circuit (windows of 32 instructions, transpiler seed 12345, the Builder's gate basis), never archived; its CX count is
    reproduced here by an independent re-transpilation and is below the general circuit's."""
    L = _j1("loop")
    B = api("su2plaq.compress.builder")
    sp = L.spec()
    row = L.external_l3(sp, verify=False)
    assert row["source"] == "qiskit_l3" and row["archived"] is False and row["verified"] is None
    assert (row["window"], row["seed"]) == (32, 12345)
    qc = api("su2plaq.j1.spinnet_circuits").build_step(sp.alpha, sp.beta, with_outer=True)
    out = QuantumCircuit(*qc.qregs, global_phase=qc.global_phase)
    data = list(qc.data)
    for s0 in range(0, len(data), 32):
        chunk = data[s0:s0 + 32]
        qs = sorted({qc.find_bit(q).index for i in chunk for q in i.qubits})
        idx = {q: k for k, q in enumerate(qs)}
        sub = QuantumCircuit(len(qs))
        for i in chunk:
            sub.append(i.operation, [idx[qc.find_bit(q).index] for q in i.qubits])
        t = transpile(sub, basis_gates=sorted(B.BASIS), optimization_level=3, seed_transpiler=12345, qubits_initially_zero=False)
        out.compose(t, qubits=[out.qubits[q] for q in qs], inplace=True)
    assert row["metrics"]["cx"] == _lm(out)["cx"] < _lm(qc)["cx"] and row["metrics"]["qubits"] == qc.num_qubits
