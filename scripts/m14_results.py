"""Step 14.9 (prompts/502 §4-5): LSH encoding at j_max = 1 -> results/j1/lsh/{UE,UB,step}.json.

    tools/run-capped python scripts/m14_results.py [--root R]

Per kind: verdict of `j1.evaluate.evaluate_j1` with the `LSHJ1` encoding object (method `inner_span`, 650 inputs; the circuit
with the outer register has 77 qubits, beyond the 62-bit key of the sparse simulator, and is not simulated: acceptance M14-S2 proves
it is gate for gate the verified circuit), logical counts, T(1e-6) at the nominal angles, T-bar over the 20 locked pairs, the
transcoder's own counts, and the split error ||U_B(beta) - exp(-i beta K)||_2 at the nominal beta (and at 0.23, 1.0).  Nominal
angles (alpha, beta) = (0.37, 0.61).  Provenance is taken once, before the first file is written (git_dirty = uncommitted tracked
changes at that moment).  `--root R` writes to R/results/j1/lsh (scratch location for a dry run).  About 3-4 minutes, < 1 GB."""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

ALPHA, BETA = 0.37, 0.61
SEEDS = {"angle_set": 20261107, "tests": 20261104}


def _verdict(v) -> dict:
    return {"ok": bool(v.ok), "reason": v.reason, "certified": bool(v.certified), "engine": v.engine, "method": v.method,
            "total_error": float(v.total_error), "block_error": float(v.block_error), "dropped_total": float(v.dropped_total),
            "leak_amplitude": float(v.leak_amplitude), "span_leak": float(v.span_leak),
            "gauss_residual": float(v.gauss_residual), "dirty_ancilla": float(v.dirty_ancilla), "n_inputs": int(v.n_inputs),
            "n_blocks": int(v.n_blocks), "outer_bits_read": int(v.outer_bits_read), "tolerances": v.tolerances,
            "seconds": float(v.seconds)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=None, help="project root holding results/ (default: this checkout)")
    a = ap.parse_args(argv)
    import numpy as np
    from scipy.linalg import expm

    from su2plaq.exact import spinnet as sn
    from su2plaq.j1 import exact
    from su2plaq.j1 import lsh_circuits as lc
    from su2plaq.j1 import metrics as jm
    from su2plaq.j1.evaluate import evaluate_j1
    from su2plaq.j1.lsh import LSHJ1
    from su2plaq.metrics.logical import logical_metrics
    from su2plaq.metrics.provenance import provenance

    root = pathlib.Path(a.root) if a.root else pathlib.Path(__file__).resolve().parents[1]
    out = root / "results" / "j1" / "lsh"
    out.mkdir(parents=True, exist_ok=True)
    prov = provenance(SEEDS)
    prov["command"] = "tools/run-capped python scripts/m14_results.py" + (f" --root {a.root}" if a.root else "")
    enc = LSHJ1()
    K = sn.K_inner(1.0)
    split = {f"{b}": float(np.linalg.norm(exact.inner_target("UB", beta=b) - expm(-1j * b * K), 2)) for b in (BETA, 0.23, 1.0)}
    T = lc.transcoder()
    lt = logical_metrics(T)
    kinds = {
        "UE": dict(params={"alpha": ALPHA, "beta": None}, build=lambda: lc.build_UE(ALPHA), tb=lambda al, be: lc.build_UE(al),
                   target=lambda: enc.inner_target("UE", alpha=ALPHA)),
        "UB": dict(params={"alpha": None, "beta": BETA}, build=lambda: lc.build_UB(BETA), tb=lambda al, be: lc.build_UB(be),
                   target=lambda: enc.inner_target("UB", beta=BETA)),
        "step": dict(params={"alpha": ALPHA, "beta": BETA}, build=lambda: lc.build_step(ALPHA, BETA), tb=lc.build_step,
                     target=lambda: enc.inner_target("step", alpha=ALPHA, beta=BETA)),
    }
    for kind, k in kinds.items():
        qc = k["build"]()
        ver = _verdict(evaluate_j1(qc, enc, k["target"]()))
        lm = logical_metrics(qc)
        tc = jm.t_count(qc, 1e-6)
        tb = jm.t_bar(k["tb"], 1e-6)
        extra = {"transcoder": {**{key: lt[key] for key in ("cx", "t_fixed", "n_rot", "depth")}, "qubits": T.num_qubits},
                 "outer_register_simulated": False,
                 "outer_register_note": "24 + 24 + ancillas qubits exceed the 62-bit key of the sparse simulator; M14-S2 proves "
                                        "gate identity with the verified circuit (24 idle wires inserted)",
                 "split_error_nominal": split[f"{BETA}"], "split_error_by_beta": split,
                 "note": "U_B is the ordered product over the 16 classes (docs/METHODS.md §14.3), not the exact exponential; "
                         "general circuit = transcoder^dagger . spin-network circuit . transcoder (docs/METHODS.md §14.11)"}
        rec = {"encoding": "lsh_j1", "kind": kind, "jmax": 1.0, "provenance": prov, "params": k["params"],
               "verification": ver,
               "metrics": {"logical": {**{key: lm[key] for key in ("cx", "n_rot", "t_fixed", "depth")},
                                       "qubits": qc.num_qubits, "ancilla": qc.num_qubits - enc.n_data},
                           "t_1e-6": {key: tc[key] for key in ("t_total", "t_fixed", "n_rot", "t_estimate", "eps")},
                           "t_bar": tb},
               "extra": extra}
        (out / f"{kind}.json").write_text(json.dumps(rec, indent=1, default=float) + "\n")
        print(f"{kind}: ok={ver['ok']} err={ver['total_error']:.2e} cx={lm['cx']} n_rot={lm['n_rot']} t_fixed={lm['t_fixed']} "
              f"T(1e-6)={tc['t_total']} Tbar={tb['mean']:.1f}+-{tb['sem']:.1f} qubits={qc.num_qubits}", flush=True)
    print("split error", split)


if __name__ == "__main__":
    main()
