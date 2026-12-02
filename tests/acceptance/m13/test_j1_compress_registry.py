"""M13-H1, E1, S0, O1 — the j_max = 1 registry, task specification and oracle of the compression loop (prompts/501 §2,
steps 13.1-13.2; docs/METHODS.md §14.10).

Design under test: the j_max = 1 loop has a registry, specification, builder, oracle, evaluation module and build worker of
its own under `su2plaq.j1.compress`.  It registers NOTHING in the shared tables (`encodings.registry`,
`encodings.base.NOMINAL_ANGLES`, `compress.spec._ENCODINGS`) and edits none of the 21 shared evaluator files, so the shared
evaluator hash and with it every j_max = 1/2 archive stay current (H1).  Its own archives are stamped with a hash over the
shared files AND its own files (E1), so a change of anything that can alter a verdict or a metric makes its entries stale.

Tolerances: 1e-10 for unitaries from matrix exponentials (two independent constructions, prompts/500 §6 T3), 1e-12 for
matrix entries.  Peak RSS < 1 GB; about 30 s."""
import hashlib
import importlib
import json
import os
import pathlib
import subprocess
import sys

import numpy as np
import pytest
from scipy.linalg import expm

from tests.acceptance._api import api
from tests.acceptance.m12 import _ref as ref12

HASH_AT_PLAN = "99663fa6cd2550d91f7a52c7aad6097840177cb3b13bff2b06f92a70e02b3e37"   # provenance.code_hash() at 26d3dc2 (= M12-H1)
OWN_FILES = ("exact/spinnet.py", "j1/exact.py", "j1/spinnet.py", "j1/evaluate.py", "j1/compress/registry.py",
             "j1/compress/spec.py", "j1/compress/builder.py", "j1/compress/oracle.py", "j1/compress/evaluate.py")
ENC = "spinnet_j1"

_PROBE = r"""
import json, sys
from su2plaq.encodings import registry as R, base as B
from su2plaq.compress import spec as S, provenance as P, evaluate as E, archive as A, metrics as M, builder as SB, robust as RB
def fns():
    return [R.lookup, R.names, S.get_encoding, S.default_spec, E.evaluate_program, E.evaluate_circuit, E._classify, E._gate_violations,
            A.entry_from_result, A.Archive.__dict__["insert"], A.Archive.__dict__["load"], M.metrics, SB.Builder.__dict__["__init__"],
            SB.Builder.__dict__["circuit"], SB.parse_program_header, P.code_hash, P.stamp_hash, RB.generic_angle_linear]
def snap():
    return {"names": list(R.names()), "nominal": sorted(B.NOMINAL_ANGLES), "alt": [list(p) for p in B.ALT_ANGLES], "cache": sorted(S._ENCODINGS),
            "files": list(P.EVALUATOR_FILES), "hash": P.code_hash(), "basis": sorted(SB.BASIS), "angle_set": RB.angle_set_sha256()}
before, f0 = snap(), fns()
try:
    from su2plaq.j1.compress import registry, spec, builder, oracle, evaluate, loop
    sp = loop.spec()
    enc = registry.get("spinnet_j1")
    b = builder.Builder(sp); b.x(0); b.x(0); qc = b.circuit()
    oracle.target(spec.default_spec("spinnet_j1", "UE"))
    r = evaluate.evaluate_circuit(qc, spec.default_spec("spinnet_j1", "UE").with_angles(0.0, 0.0), "trial")
    info = {"valid": bool(r.valid), "j1hash": registry.code_hash("spinnet_j1"), "j1names": list(registry.names())}
except ImportError as exc:
    print(json.dumps({"pending": str(exc)})); sys.exit(0)
print(json.dumps({"before": before, "after": snap(), "same_functions": all(a is b for a, b in zip(f0, fns())), **info}))
"""


def _j1(mod=""):
    return api("su2plaq.j1.compress" + ("." + mod if mod else ""))


def test_M13_H1_shared_tables_and_hash_untouched(root):
    """In a fresh interpreter: snapshot of the shared registry names, NOMINAL_ANGLES, ALT_ANGLES, the spec cache, the
    evaluator file list, the shared hash, the Builder basis, the angle-set hash and the identity of 18 shared functions;
    then the whole j_max = 1 machinery is imported and USED (spec, encoding object, Builder, oracle, one evaluation);
    the snapshot afterwards is identical.  'spinnet_j1' is not a shared-registry name, and the shared hash is the value
    recorded at plan time (prompts/500 M12-H1): no shared evaluator file was edited."""
    env = {**os.environ, "PYTHONPATH": str(root / "src") + os.pathsep + os.environ.get("PYTHONPATH", ""),
           "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
    p = subprocess.run([sys.executable, "-c", _PROBE], capture_output=True, text=True, timeout=300, env=env, cwd=str(root))
    assert p.returncode == 0, p.stderr[-2000:]
    d = json.loads(p.stdout.strip().splitlines()[-1])
    if "pending" in d:
        pytest.fail(f"PENDING: {d['pending']}", pytrace=False)
    assert d["before"] == d["after"] and d["same_functions"] is True
    assert d["before"]["hash"] == HASH_AT_PLAN
    assert ENC not in d["before"]["names"] and ENC not in d["before"]["nominal"] and ENC not in d["after"]["cache"]
    assert d["valid"] is True and ENC in d["j1names"] and d["j1hash"] != HASH_AT_PLAN
    assert api("su2plaq.compress.provenance:code_hash")() == HASH_AT_PLAN


def test_M13_E1_registry_and_code_hash(root):
    """`j1.compress.registry`: 'spinnet_j1' with its factory (the M12 encoding object), kinds, loop kind 'step', the 62-qubit
    cap, the nominal angles, the four named sub-registers of d.  `evaluator_files(name)` = the existing shared evaluator
    files in `EVALUATOR_FILES` order followed by the nine own files (the exact reference, the codec, the block evaluator and
    the five verdict-relevant modules of j1/compress); `code_hash(name)` is the sha256 over (file name, NUL, bytes, NUL) of
    that list, recomputed here; an unknown name is a ValueError."""
    reg = _j1("registry")
    P = api("su2plaq.compress.provenance")
    info = reg.info(ENC)
    assert ENC in reg.names() and info.name == ENC and info.loop_kind == "step" and set(info.kinds) == {"step", "UB", "UE", "class"}
    assert info.max_qubits == 62 and tuple(info.nominal) == (0.37, 0.61)
    enc = reg.get(ENC)
    assert type(enc) is api("su2plaq.j1.spinnet:SpinNetJ1") and reg.get(ENC) is enc and (enc.n_data, enc.n_outer) == (16, 16)
    assert dict(info.registers) == {"link_lo": (0, 1, 2, 3), "corner_lo": (4, 5, 6, 7), "link_hi": (8, 9, 10, 11),
                                    "corner_hi": (12, 13, 14, 15)}
    files = [pathlib.Path(f) for f in reg.evaluator_files(ENC)]
    src = root / "src" / "su2plaq"
    shared = [src / f for f in P.EVALUATOR_FILES if (src / f).exists()]
    assert len(shared) >= 20 and files[:len(shared)] == shared
    own = files[len(shared):]
    assert len(own) == len(OWN_FILES)
    for f, o in zip(own, OWN_FILES):                       # each is the file that Python imports for that module
        mod = importlib.import_module("su2plaq." + o[:-3].replace("/", "."))
        assert f.exists() and f.resolve() == pathlib.Path(mod.__file__).resolve() and f.name == o.rsplit("/", 1)[1], o
    h = hashlib.sha256()
    for f in files:
        h.update(f.name.encode() + b"\0" + f.read_bytes() + b"\0")
    assert reg.code_hash(ENC) == h.hexdigest() != P.code_hash()
    with pytest.raises(ValueError):
        reg.info("spinnet")
    with pytest.raises(ValueError):
        reg.code_hash("nope")


def test_M13_S0_task_specification():
    """`J1Spec` / `default_spec`: the loop target is ('spinnet_j1', 'step') at (alpha, beta) = (0.37, 0.61), alternates
    (0.91, 0.23), (1.70, 1.00), tolerances 1e-10 / 1e-10, eps 1e-6, 300 s per evaluation, 62 qubits, cell_k 8; kind 'class'
    needs sigma = 0..15 and no other kind takes one; the hash distinguishes kinds, classes and angles and survives a JSON
    round trip (the build worker receives the spec as JSON).  The rendered text states what a proposer must know: 650 codes,
    the fixed class order, the split error of the target (4 decimals), the qubit cap, the tools, the program contract, the
    headline rule."""
    S = _j1("spec")
    sp = S.default_spec()
    assert (sp.encoding, sp.kind, sp.alpha, sp.beta, sp.sigma) == (ENC, "step", 0.37, 0.61, None)
    assert tuple(map(tuple, sp.alt_angles)) == ((0.91, 0.23), (1.70, 1.00))
    assert (sp.tol_err, sp.tol_gauss, sp.eps, sp.eval_budget_s, sp.cell_k) == (1e-10, 1e-10, 1e-6, 300.0, 8)
    assert sp.peak_qubit_cap() == 62
    c0, c1 = S.default_spec(ENC, "class", 0), S.default_spec(ENC, "class", 1)
    hashes = {sp.sha256(), c0.sha256(), c1.sha256(), S.default_spec(ENC, "UE").sha256(), S.default_spec(ENC, "UB").sha256(),
              sp.with_angles(0.91, 0.23).sha256()}
    assert len(hashes) == 6 and sp.with_angles(0.91, 0.23).alpha == 0.91 and sp.alpha == 0.37
    d = json.loads(json.dumps(c1.to_dict()))
    d["alt_angles"] = tuple(tuple(x) for x in d["alt_angles"])
    assert S.J1Spec(**d).sha256() == c1.sha256()
    for bad in (dict(kind="plaquette"), dict(kind="class"), dict(kind="class", sigma=16), dict(kind="class", sigma=True),
                dict(kind="step", sigma=3), dict(encoding="spinnet")):
        with pytest.raises(ValueError):
            S.J1Spec(**{"encoding": ENC, "kind": "step", "alpha": 0.37, "beta": 0.61, **bad})
    text = sp.render()
    split = float(np.linalg.norm(api("su2plaq.j1.exact:inner_target")("UB", beta=0.61)
                                 - expm(-0.61j * np.asarray(api("su2plaq.exact.spinnet:K_inner")(1.0))), 2))
    assert 0.67 <= split <= 0.68 and f"{split:.4f}" in text and "split error" in text
    for needle in ("650", "65250", "62 qubits", "order of the 16 factors", "U_{15}", "tools/run-capped", "su2plaq.j1.compress.loop candidate",
                   "su2plaq.j1.compress.oracle", "--kind class --sigma", "SUMMARY:", "FAMILY", "PARENT", "Headline rule",
                   "link_lo", "corner_hi", "skeleton"):
        assert needle in text, needle


def test_M13_O1_oracle_against_independent_tables():
    """The oracle a proposer program may import: class order, labels and 16-bit codes (rule recomputed by the M12 reference),
    electric energies; per class the list of pairs (code_i, code_j, coupling): the locked pair counts (376 in total), pairs
    disjoint inside a class, every code a valid code, and sum_s H_s = K rebuilt from the pairs equals `K_inner(1)` (tied to
    the electric basis by M12-X1) to 1e-12; the targets 'class' (three classes), 'UE', 'UB' and 'step' equal the same
    objects rebuilt here from the pairs and the energies alone (1e-10); targets are read-only arrays."""
    O, S = _j1("oracle"), _j1("spec")
    sp = S.default_spec()
    labels = api("su2plaq.exact.spinnet:inner_labels")(1.0)
    assert tuple(O.class_order()) == ref12.CLASS_ORDER and list(O.labels(sp)) == list(labels)
    codes = np.asarray(O.codes(sp))
    assert codes.tolist() == [ref12.inner_code(lab) for lab in labels]
    E = ref12.electric_diagonal(labels)
    assert np.abs(np.asarray(O.electric_energies(sp)) - E).max() <= 1e-12
    pos = {int(c): k for k, c in enumerate(codes)}
    K = np.zeros((650, 650))
    H = []
    for s, sigma in enumerate(ref12.CLASS_ORDER):
        pairs = O.class_pairs(sp, s)
        assert len(pairs) == ref12.CLASS_PAIRS_J1[sigma]
        touched = [c for ci, cj, _ in pairs for c in (ci, cj)]
        assert len(set(touched)) == 2 * len(pairs) and set(touched) <= set(pos)
        proj = ref12.class_projector(labels, sigma)
        assert all(proj[pos[c]] == 1.0 for c in touched)
        Hs = np.zeros((650, 650))
        for ci, cj, v in pairs:
            Hs[pos[ci], pos[cj]] = Hs[pos[cj], pos[ci]] = v
        assert np.abs(np.asarray(O.class_hamiltonian(s)) - Hs).max() <= 1e-12
        H.append(Hs)
        K += Hs
    assert np.abs(K - np.asarray(api("su2plaq.exact.spinnet:K_inner")(1.0))).max() <= 1e-12
    a, b = sp.alpha, sp.beta
    UE = np.diag(np.exp(-1j * a * E))
    UB = np.eye(650, dtype=complex)
    for s in range(16):
        U = expm(-1j * b * H[s])
        if s in (0, 9, 15):
            assert np.abs(O.target(S.default_spec(ENC, "class", s)) - U).max() <= 1e-10, s
        UB = U @ UB
    assert np.abs(O.target(S.default_spec(ENC, "UE")) - UE).max() <= 1e-10
    assert np.abs(O.target(S.default_spec(ENC, "UB")) - UB).max() <= 1e-10
    T = O.target(sp)
    assert np.abs(T - UB @ UE).max() <= 1e-10 and not T.flags.writeable
    assert abs(O.element(sp, 3, 5) - T[3, 5]) <= 1e-15 and O.column(sp, 0, top=5)[0][0] == int(np.argmax(np.abs(T[:, 0])))
    assert "link_hi" in O.codec(sp)
