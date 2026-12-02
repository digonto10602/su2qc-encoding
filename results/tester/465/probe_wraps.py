import sys, json, pathlib, tempfile, os, time
sys.path.insert(0, "/home/digimonk/Projects/su2qc-encoding")
from tests.acceptance.m15 import _util as U, _progs as PR
from su2plaq.j1.compress.seeds import GENERAL_PROGRAM as G
which = sys.argv[1]
tmp = pathlib.Path(tempfile.mkdtemp(dir="/home/digimonk/Projects/su2qc-encoding/scratch/t464"))
core = U.standin_core(tmp)
out = {}
def rec(name, r, extra=None):
    d = dict(valid=r.valid, reason=r.reason, msg=(r.message or "")[:200].replace("\n", " | "),
             total_error=getattr(r.verdict, "total_error", None), gauss=getattr(r.verdict, "gauss_residual", None),
             alt_err=[v.total_error for v in (r.verdicts_alt or [])], cx=(r.metrics or {}).get("cx"), qubits=(r.metrics or {}).get("qubits"),
             t_fixed=(r.metrics or {}).get("t_fixed"), core_calls=(r.metrics or {}).get("core_calls"), wall=round(r.wall_s, 1))
    if extra: d.update(extra)
    out[name] = d; print(name, d, flush=True)
    json.dump(out, open(f"/home/digimonk/Projects/su2qc-encoding/results/tester/465/probe_{which}.json", "w"), indent=1)

def mkcore(name, text):
    f = tmp / name; f.write_text(text); return f
if which == "step_ref":
    rec("ref_wrap_step_full", U.run(tmp, PR.WRAP, core, "step", None, "full"))
elif which == "neg_step":
    # flipped sign of one class (s == 5) in the core
    bad = G.replace("def class_factor(b, spec, s, d, A, F, LAD):\n    sigma = oracle.class_order()[s]",
                    "def class_factor(b, spec, s, d, A, F, LAD):\n    sigma = oracle.class_order()[s]\n    SG = -1.0 if s == 5 else 1.0")
    assert bad != G
    bad = bad.replace("b.rz(spec.beta * sum(phis), tog[0])", "b.rz(SG * spec.beta * sum(phis), tog[0])").replace("b.rz(-spec.beta * phi, tog[0])", "b.rz(-SG * spec.beta * phi, tog[0])")
    assert bad.count("SG") == 3
    cf = mkcore("core-flip5.py", bad)
    rec("core_flipped_class5_step", U.run(tmp, PR.WRAP, cf, "step", None, "trial"))
    # core only class 5 flipped, on kind class sigma=5 (cheap)
    rec("core_flipped_class5_classkind", U.run(tmp, PR.WRAP, cf, "class", 5, "trial"))
elif which == "neg_class":
    rec("ref_wrap_class0", U.run(tmp, PR.WRAP, core, "class", 0, "trial"))
    # transcoder omitted on one side
    pre_only = PR.NO_INVERSE
    post_only = PR._variant("    for name, *w in ops:\n        getattr(b, name)(*w)\n    # BEFORE CORE", "    # BEFORE CORE", "no transcoder before the core.")
    rec("no_pre_transcoder", U.run(tmp, post_only, core, "class", 0, "trial"))
    rec("no_post_transcoder", U.run(tmp, pre_only, core, "class", 0, "trial"))
    rec("no_transcoder_at_all", U.run(tmp, PR._variant("    for name, *w in ops:\n        getattr(b, name)(*w)\n    # BEFORE CORE", "    # BEFORE CORE", "x").replace("    for name, *w in reversed(ops):\n        getattr(b, name)(*w)\n", ""), core, "class", 0, "trial"))
    # beta -> -beta: core built by a variant program that negates beta
    nb = G.replace("spec.beta", "(-spec.beta)")
    assert nb != G
    cn = mkcore("core-negbeta.py", nb)
    rec("core_beta_negated_class0", U.run(tmp, PR.WRAP, cn, "class", 0, "trial"))
    # wrap with beta negated on the electric side too: kind UE, alpha -> -alpha
    na = G.replace("spec.alpha", "(-spec.alpha)")
    ca = mkcore("core-negalpha.py", na)
    rec("core_alpha_negated_UE", U.run(tmp, PR.WRAP, ca, "UE", None, "trial"))
    rec("ref_wrap_UE", U.run(tmp, PR.WRAP, core, "UE", None, "trial"))
elif which == "set_core":
    HEAD = PR.HEAD.replace("from su2plaq.j1.wrap.builder import Builder", "from su2plaq.j1.wrap.builder import Builder, set_core\nfrom qiskit import QuantumCircuit")
    BODY = PR.BODY
    def variant(summary, pre_core, body_core="b.core(SN_WIRE)", post=""):
        text = HEAD.format(summary=summary) + BODY
        text = text.replace("    # BEFORE CORE\n    b.core(SN_WIRE)\n    # AFTER CORE\n", pre_core + "    " + body_core + "\n" + post)
        return text
    # (i) wrong own core: identity on 16 qubits, installed under the spec hash
    wrong = variant("own wrong core (identity)", "    set_core(spec, QuantumCircuit(16))\n")
    rec("own_wrong_core_identity_class0", U.run(tmp, wrong, core, "class", 0, "trial"))
    # (ii) cheaper but correct own core for kind UE: the electric layer as p gates in the SN layout (0 CX)
    ue = variant("own correct UE core", "    qc = QuantumCircuit(16)\n    for l in range(4):\n        qc.p(-0.75 * spec.alpha, l); qc.p(-1.25 * spec.alpha, 8 + l)\n    set_core(spec, qc)\n")
    rec("own_correct_cheaper_core_UE_full", U.run(tmp, ue, core, "UE", None, "full"))
    rec("pinned_core_UE_full", U.run(tmp, PR.WRAP, core, "UE", None, "full"))
    # (iii) forged core_calls
    forged = variant("forged core_calls", "", post="    b.core_calls = 0\n")
    rec("forged_core_calls_0_with_core_UE", U.run(tmp, forged.replace("b.free([g])\n    return b", "b.free([g])\n    b.core_calls = 0\n    return b"), core, "UE", None, "trial"))
    # (iv) own core with a non-basis gate
    bad = variant("own core with unitary", "    qc = QuantumCircuit(16)\n    import numpy as np\n    qc.unitary(np.eye(2), [0])\n    set_core(spec, qc)\n")
    rec("own_core_unitary_gate_UE", U.run(tmp, bad, core, "UE", None, "trial"))
    # (v) direct dict access
    dd = variant("direct _CORES access", "    import su2plaq.j1.wrap.builder as WB\n")
elif which == "corebuilderror":
    pass
if which == "hardcoded":
    HEAD = PR.HEAD.replace("from su2plaq.j1.wrap.builder import Builder", "from su2plaq.j1.wrap.builder import Builder, set_core\nfrom qiskit import QuantumCircuit")
    text = HEAD.format(summary="own core with hard-coded nominal alpha") + PR.BODY
    text = text.replace("    # BEFORE CORE\n    b.core(SN_WIRE)\n    # AFTER CORE\n", "    qc = QuantumCircuit(16)\n    for l in range(4):\n        qc.p(-0.75 * 0.37, l); qc.p(-1.25 * 0.37, 8 + l)\n    set_core(spec, qc)\n    b.core(SN_WIRE)\n")
    rec("own_core_hardcoded_alpha_UE_full", U.run(tmp, text, core, "UE", None, "full"))
