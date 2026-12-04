"""Shared helpers of the M17 tests (LOCKED): thin wrappers around the production entry points named in prompts/505 §4, the
stand-in core of the machinery tests, and the assembly of a wrap circuit from gate lists."""
from __future__ import annotations

import functools
import hashlib
import pathlib

from qiskit import QuantumCircuit, QuantumRegister

from tests.acceptance._api import api
from tests.acceptance.m12 import _ref as ref12
from tests.acceptance.m17 import _progs

ENC = "kslink_j1"
# hashes that M17 must leave alone (values at planning time, commit bf2ebde; the first is the constant of M12-H1 / M15-R2)
HASH_AT_PLAN = "99663fa6cd2550d91f7a52c7aad6097840177cb3b13bff2b06f92a70e02b3e37"   # su2plaq.compress.provenance.code_hash()
M13_HASH = "e5412ae996aa8434551b71d4cfa2a906695be19a484969acad7855c95dd94082"       # j1.compress.registry.code_hash("spinnet_j1")
LSH_WRAP_HASH = "8b88a5f05cf1e87fe31b42280b8e8c0502dae538320a3cbdd00ce8ab6149bd76"  # j1.wrap.registry.code_hash("lsh_j1")
BASIS_CHANGE_CX = 972                   # M16 basis change T (results/j1/kslink/step.json, extra.basis_change.cx); recounted in E1
N_CODES = 38416                         # 14^4 inner electric states
FRAME0, SCRATCH0 = 24, 28               # first frame ancilla, first scratch ancilla of the reference basis change


def K(mod):
    return api("su2plaq.j1.kswrap." + mod)


def lm(qc):
    return api("su2plaq.metrics.logical:logical_metrics")(qc)


def standin_core(tmp_path) -> pathlib.Path:
    """The stand-in core of the machinery tests: the general spin-network program of the M13 loop (handles the kinds step, UE
    and class and reads no outer qubit)."""
    f = tmp_path / "core-general.py"
    f.write_text(api("su2plaq.j1.compress.seeds:GENERAL_PROGRAM"))
    return f


def sha(path) -> str:
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def spec(core, kind="class", sigma=0, **kw):
    sp = K("spec").default_spec(ENC, kind, sigma if kind == "class" else None, core_sha256=sha(core))
    for k, v in kw.items():
        setattr(sp, k, v)
    return sp


def write(tmp_path, name, text) -> pathlib.Path:
    f = tmp_path / name
    f.write_text(text)
    return f


def run(tmp_path, text, core, kind="class", sigma=0, mode="trial", **kw):
    return K("evaluate").evaluate_program(write(tmp_path, "prog.py", text), spec(core, kind, sigma, **kw), mode, core=core)


# ------------------------------------------------------------------------------------------------ circuit-level helpers
@functools.lru_cache(maxsize=None)
def class_core(s: int = 0, beta: float = 0.61):
    """The M12 general circuit of the class factor s (register d[16] + ancillas, no outer register): the core of the
    circuit-level tests.  Class 0 = (0,0,0,0): 1 104 CX, 29 ancillas."""
    return api("su2plaq.j1.spinnet_circuits").build_class(ref12.CLASS_ORDER[s], beta)


def class_target(s: int = 0, beta: float = 0.61):
    return api("su2plaq.j1.exact:inner_target")("class", beta=beta, sigma=ref12.CLASS_ORDER[s])


def emit(qc, ops) -> None:
    for op in ops:
        if op[0] in ("rz", "p"):
            getattr(qc, op[0])(op[1], op[2])
        else:
            getattr(qc, op[0])(*op[1:])


def assemble(pre, core, post, wires=None, n_spare: int = 0, core_twice: bool = False) -> QuantumCircuit:
    """pre ops, the core (data qubit s on wires[s], default the reference SN_WIRE; its ancillas on the wires 28, 29, ...,
    shared with the scratch of the basis change), post ops, on registers d[24] + anc[n].  `n_spare` extra ancillas sit after
    everything else (first one: `spare_wire(core)`)."""
    wires = list(_progs.SN_WIRE if wires is None else wires)
    n_anc = 0 if core is None else core.num_qubits - 16
    n = SCRATCH0 + max(n_anc, _progs.N_SCRATCH) + n_spare
    qc = QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(n - 24, "anc"))
    emit(qc, pre)
    if core is not None:
        regs = {r.name: [core.find_bit(q).index for q in r] for r in core.qregs}
        data = regs["d"]
        rest = [i for i in range(core.num_qubits) if i not in set(data)]
        where = {i: wires[s] for s, i in enumerate(data)}
        where.update({i: SCRATCH0 + k for k, i in enumerate(rest)})
        for _ in range(2 if core_twice else 1):
            qc.compose(core, qubits=[where[i] for i in range(core.num_qubits)], inplace=True)
    emit(qc, post)
    return qc


def spare_wire(core) -> int:
    return SCRATCH0 + max(core.num_qubits - 16, _progs.N_SCRATCH)


def reference(core, **kw) -> QuantumCircuit:
    T = _progs.basis_change_ops()
    return assemble(T, core, _progs.inverse(T), **kw)


def good(v, method="composition") -> bool:
    """A valid verdict of the KS wrap evaluator with all its bookkeeping identities (prompts/505 §3.2)."""
    x = v.extra
    parts = v.block_error + x["leak_pre"] + x["leak_post"] + x["core_error"] + x["dropped_pre"] + x["dropped_post"]
    return (v.ok and v.reason == "ok" and v.certified and v.engine == "sparse" and v.method == method and v.n_inputs == N_CODES
            and v.total_error <= 1e-10 and abs(v.total_error - parts) <= 1e-18 and abs(v.block_error - min(x["frobenius"], x["schur"])) <= 1e-24
            and abs(v.gauss_residual - 4 * v.total_error) <= 1e-18 and v.gauss_residual <= 1e-10
            and abs(v.leak_amplitude - (x["leak_pre"] + x["leak_post"])) <= 1e-18
            and abs(v.dropped_total - (x["dropped_pre"] + x["dropped_post"])) <= 1e-18
            and x["n_core_inputs"] == (650 if method == "composition" else 0) and x["gauss"] == "bound_4x_total_error")
