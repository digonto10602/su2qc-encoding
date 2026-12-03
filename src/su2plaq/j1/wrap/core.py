"""The pinned core (prompts/504 §3.2): a spin-network program of the M13 loop, built by the M13 build worker (imported, not edited), with its idle
outer register removed.  The core of the wrap loop is that circuit as one macro, `builder.Builder.core(wires)`.

`pin` (step 15.6, after the tag milestone-13) is not implemented in this phase; `pinned` only reads the pin file."""
from __future__ import annotations

import hashlib

from qiskit import QuantumCircuit, QuantumRegister


def sha256(source: bytes) -> str:
    """sha256 of a core program file (the field `core_sha256` of the wrap spec)."""
    return hashlib.sha256(source).hexdigest()


def strip_outer(qc) -> QuantumCircuit:
    """The circuit on d[16] + a[n] without its idle outer register o.

    ValueError if the circuit has no register d of 16 qubits or if any gate touches an outer qubit, even as a control only: the outer register of
    the spin-network encoding is another register than the LSH loop numbers, so a core that reads it cannot be wrapped (prompts/504 §7.3)."""
    regs = {r.name: [qc.find_bit(q).index for q in r] for r in qc.qregs}
    if "d" not in regs or len(regs["d"]) != 16:
        raise ValueError("core: register d[16] required")
    outer = set(regs.get("o", []))
    data = set(regs["d"])
    rest = [i for i in range(qc.num_qubits) if i not in data and i not in outer]
    where = {i: k for k, i in enumerate(regs["d"])}
    where.update({i: 16 + k for k, i in enumerate(rest)})
    out = QuantumCircuit(QuantumRegister(16, "d"), *([QuantumRegister(len(rest), "a")] if rest else []), global_phase=qc.global_phase)
    for inst in qc.data:
        idx = [qc.find_bit(q).index for q in inst.qubits]
        if outer.intersection(idx):
            raise ValueError("core: a gate touches the spin-network outer register (the core is not outer-blind)")
        if inst.clbits:
            raise ValueError("core: classical bits are not allowed")
        out.append(inst.operation, [where[i] for i in idx])
    return out


def core_circuits(source: bytes, specs: list) -> list:
    """The stripped core circuits of the program `source` at the wrap specs (kind, angles, class of each), built in the M13 build worker."""
    from su2plaq.j1.compress import evaluate as m13_evaluate

    circuits, _ = m13_evaluate.build_circuits(source, [s.core_spec() for s in specs])
    return [strip_outer(c) for c in circuits]


def pin(root=None) -> dict:
    raise NotImplementedError("step 15.6: pinning the core waits for the tag milestone-13 (prompts/504 §0)")


PIN_FILE = "compress/specs/lsh_j1-core.json"


def pinned(root=None) -> dict:
    """The pin file `compress/specs/lsh_j1-core.json` under `root` (default: the project root); FileNotFoundError if the core is not pinned yet.
    The file is written once by `pin` (step 15.6)."""
    import json
    import pathlib

    from su2plaq.compress import provenance as P

    f = (pathlib.Path(root) if root is not None else P.ROOT) / PIN_FILE
    if not f.exists():
        raise FileNotFoundError(f"missing {f}: the core is not pinned (step 15.6, after tag milestone-13)")
    return json.loads(f.read_text())
