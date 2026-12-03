"""Step 16.8 (prompts/503 §4-5): KS link basis at j_max = 1 -> results/j1/kslink/{UE,UB,step}.json.

    tools/run-capped python scripts/m16_results.py [--root R]

Per kind: layered verdict of `j1.kslink_evaluate.evaluate_kslink` (method "layered" for UB and step, "j_diagonal" for UE; 38 416
inner electric states, core on 650 spin-network codes; total_error = 2 basis_error + core_error), the label-space Gauss residual
of the core and `gauss_bound` = 4 total_error, logical counts, T(1e-6) at the nominal angles, T-bar over the 20 locked pairs, the
basis change's own counts and error record (`basis_change_error`), qubits with the 32-qubit outer register (never simulated:
24 + 32 + 4 + 29 = 89 qubits exceed the 62-bit key of the sparse simulator; acceptance M16-S2 proves it is gate for gate the verified
circuit), and for UB and step ONLY the split error ||U_B(beta) - exp(-i beta K)||_2 at the nominal beta (and at 0.23, 1.0): the
electric layer has none (audit note N1 of reports/audits/312).  Nominal angles (alpha, beta) = (0.37, 0.61).  Provenance is taken
once, before the first file is written (git_dirty = uncommitted tracked changes at that moment).  `--root R` writes to
R/results/j1/kslink (scratch location for a dry run).  Prints wall time and peak RSS."""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import resource
import sys
import time

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

ALPHA, BETA = 0.37, 0.61
SEEDS = {"angle_set": 20261107, "tests": 20261104}


def _verdict(v) -> dict:
    core = v.core
    return {"ok": bool(v.ok), "reason": v.reason, "certified": bool(v.certified), "engine": v.engine, "method": v.method,
            "total_error": float(v.total_error), "basis_error": float(v.basis_error), "core_error": float(v.core_error),
            "n_inputs": int(v.n_inputs), "n_core_inputs": int(v.n_core_inputs),
            "gauss_residual_core": float(core.gauss_residual), "gauss_bound": float(v.gauss_bound),
            "tolerances": v.tolerances,
            "core": {"ok": bool(core.ok), "method": core.method, "total_error": float(core.total_error),
                     "block_error": float(core.block_error), "dropped_total": float(core.dropped_total),
                     "leak_amplitude": float(core.leak_amplitude), "span_leak": float(core.span_leak),
                     "dirty_ancilla": float(core.dirty_ancilla), "n_inputs": int(core.n_inputs), "seconds": float(core.seconds)}}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=None, help="project root holding results/ (default: this checkout)")
    a = ap.parse_args(argv)
    t_start = time.time()
    import numpy as np
    from scipy.linalg import expm

    from su2plaq.exact import spinnet as sn
    from su2plaq.j1 import exact
    from su2plaq.j1 import kslink_circuits as kc
    from su2plaq.j1 import kslink_evaluate as ke
    from su2plaq.j1 import metrics as jm
    from su2plaq.j1.kslink import KSLinkJ1
    from su2plaq.metrics.logical import logical_metrics
    from su2plaq.metrics.provenance import provenance

    root = pathlib.Path(a.root) if a.root else pathlib.Path(__file__).resolve().parents[1]
    out = root / "results" / "j1" / "kslink"
    out.mkdir(parents=True, exist_ok=True)
    prov = provenance(SEEDS)
    prov["command"] = "tools/run-capped python scripts/m16_results.py" + (f" --root {a.root}" if a.root else "")
    enc = KSLinkJ1()
    K = sn.K_inner(1.0)
    split = {f"{b}": float(np.linalg.norm(exact.inner_target("UB", beta=b) - expm(-1j * b * K), 2)) for b in (BETA, 0.23, 1.0)}
    T = kc.basis_change()
    lt = logical_metrics(T)
    be = ke.basis_change_error()
    be["phase"] = [be["phase"].real, be["phase"].imag]
    kinds = {
        "UE": dict(params={"alpha": ALPHA, "beta": None}, build=lambda: kc.build_UE(ALPHA), tb=lambda al, be_: kc.build_UE(al),
                   target=lambda: enc.inner_target("UE", alpha=ALPHA)),
        "UB": dict(params={"alpha": None, "beta": BETA}, build=lambda: kc.build_UB(BETA), tb=lambda al, be_: kc.build_UB(be_),
                   target=lambda: enc.inner_target("UB", beta=BETA)),
        "step": dict(params={"alpha": ALPHA, "beta": BETA}, build=lambda: kc.build_step(ALPHA, BETA), tb=kc.build_step,
                     target=lambda: enc.inner_target("step", alpha=ALPHA, beta=BETA)),
    }
    for kind, k in kinds.items():
        t0 = time.time()
        qc = k["build"]()
        ver = _verdict(ke.evaluate_kslink(qc, k["target"]()))
        lm = logical_metrics(qc)
        tc = jm.t_count(qc, 1e-6)
        tb = jm.t_bar(k["tb"], 1e-6)
        extra = {"basis_change": {**{key: lt[key] for key in ("cx", "t_fixed", "n_rot", "depth")}, "qubits": T.num_qubits,
                                  "error": be},
                 "outer_register_simulated": False,
                 "outer_register_note": "24 + 32 + 4 + scratch qubits exceed the 62-bit key of the sparse simulator; M16-S2 proves "
                                        "gate identity with the verified circuit (32 idle wires inserted)",
                 "note": "U_B is the ordered product over the 16 classes (docs/METHODS.md §14.3), not the exact exponential; "
                         "general circuit = T^dagger . spin-network circuit . T with T the Clebsch-Gordan basis change "
                         "(docs/METHODS.md §14.12); verdict = 2 basis_error + core_error"}
        if kind != "UE":
            extra["split_error_nominal"] = split[f"{BETA}"]
            extra["split_error_by_beta"] = split
        rec = {"encoding": "kslink_j1", "kind": kind, "jmax": 1.0, "provenance": prov, "params": k["params"],
               "verification": ver,
               "metrics": {"logical": {**{key: lm[key] for key in ("cx", "n_rot", "t_fixed", "depth")},
                                       "qubits": qc.num_qubits, "ancilla": qc.num_qubits - enc.n_data,
                                       "qubits_with_outer": qc.num_qubits + enc.n_outer},
                           "t_1e-6": {key: tc[key] for key in ("t_total", "t_fixed", "n_rot", "t_estimate", "eps")},
                           "t_bar": tb},
               "extra": extra}
        (out / f"{kind}.json").write_text(json.dumps(rec, indent=1, default=float) + "\n")
        print(f"{kind}: ok={ver['ok']} method={ver['method']} err={ver['total_error']:.2e} (basis {ver['basis_error']:.2e}, "
              f"core {ver['core_error']:.2e}) cx={lm['cx']} n_rot={lm['n_rot']} t_fixed={lm['t_fixed']} "
              f"T(1e-6)={tc['t_total']} Tbar={tb['mean']:.1f}+-{tb['sem']:.1f} qubits={qc.num_qubits} "
              f"({time.time() - t0:.0f} s)", flush=True)
    print("split error", split)
    print(f"wall {time.time() - t_start:.0f} s, peak RSS {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576:.2f} GiB")


if __name__ == "__main__":
    main()
