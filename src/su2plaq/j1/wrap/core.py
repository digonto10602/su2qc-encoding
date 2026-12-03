"""The pinned core (prompts/504 §3.2): a spin-network program of the M13 loop, built by the M13 build worker (imported, not edited), with its idle
outer register removed.  The core of the wrap loop is that circuit as one macro, `builder.Builder.core(wires)`.

`pin` (step 15.6, after the tag milestone-13) writes the pin file once from the M13 archive (rule of section 2.4); `pinned` reads it."""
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


PIN_FILE = "compress/specs/lsh_j1-core.json"
CORE_ENCODING, WRAP_ENCODING, M13_TAG = "spinnet_j1", "lsh_j1", "milestone-13"
PIN_FIELDS = ("encoding", "core_encoding", "m13_tag", "entry_id", "robust_key", "m13_headline_id", "is_m13_headline", "outer_bits_read",
              "program_path", "program_sha256", "m13_evaluator_sha256")


def _load_json(path):
    import json

    if not path.exists():
        raise FileNotFoundError(f"pin: missing {path}")
    return json.loads(path.read_text())


def choose(root=None) -> dict:
    """The pin record (rule of prompts/504 section 2.4) computed from the M13 archive and `results/compress/spinnet_j1/robust.json` of `root`.

    Candidates = every archive entry that has a robust key.  Core = the smallest (robust key, id) among those whose nominal verdict reads no outer
    bit (`outer_bits_read == 0`); `m13_headline_id` = the smallest (robust key, id) of all candidates, `is_m13_headline` says whether they coincide.
    Nothing is written.  ValueError if an entry is invalid, its program file does not hash to the recorded sha256, the robust record belongs to another
    program or evaluator hash, the entry's evaluator hash is not the current M13 hash, or no candidate is outer-blind."""
    import pathlib

    from su2plaq.compress import provenance as P
    from su2plaq.j1.compress import registry as m13

    r = pathlib.Path(root) if root is not None else P.ROOT
    cur = m13.code_hash(CORE_ENCODING)
    rob = _load_json(r / "results" / "compress" / CORE_ENCODING / "robust.json")
    if rob.get("evaluator_sha256") != cur:
        raise ValueError("pin: results/compress/spinnet_j1/robust.json does not carry the current M13 evaluator hash (stale)")
    rows = []
    for eid, rec in rob["entries"].items():
        if rec.get("robust_key") is None:
            continue
        e = _load_json(r / "compress" / "archive" / CORE_ENCODING / "entries" / f"{eid}.json")
        if not e.get("valid") or e["program_sha256"] != rec["program_sha256"]:
            raise ValueError(f"pin: entry {eid} is invalid or its program differs from the robust record")
        if e["evaluator_sha256"] != cur:
            raise ValueError(f"pin: entry {eid} was not evaluated with the current M13 evaluator hash")
        f = r / e["program_path"]
        if not f.exists() or sha256(f.read_bytes()) != e["program_sha256"]:
            raise ValueError(f"pin: program file of {eid} is missing or does not match its recorded sha256")
        rows.append((tuple(rec["robust_key"]), eid, e))
    if not rows:
        raise ValueError("pin: no ranked entry in the M13 archive")
    blind = sorted((k, eid, e) for k, eid, e in rows if e["verdict_nominal"]["outer_bits_read"] == 0)
    if not blind:
        raise ValueError("pin: no outer-blind entry (outer_bits_read == 0) in the M13 archive")
    key, eid, e = blind[0]
    head = min((k, i) for k, i, _ in rows)[1]
    return {"encoding": WRAP_ENCODING, "core_encoding": CORE_ENCODING, "m13_tag": M13_TAG, "entry_id": eid, "robust_key": list(key),
            "m13_headline_id": head, "is_m13_headline": eid == head, "outer_bits_read": 0, "program_path": e["program_path"],
            "program_sha256": e["program_sha256"], "m13_evaluator_sha256": cur}


def pin(root=None, require_tag: bool = True) -> dict:
    """Step 15.6: write `compress/specs/lsh_j1-core.json` (the fields `PIN_FIELDS`, from `choose`) and return the record.

    FileExistsError if the pin exists (a pin is written once; another core is another task).  With `require_tag` (default) the git tag
    `milestone-13` must exist in `root` (the core may only be pinned after the M13 gate); only unit tests with synthetic roots pass False."""
    import json
    import pathlib
    import subprocess

    from su2plaq.compress import provenance as P

    r = pathlib.Path(root) if root is not None else P.ROOT
    f = r / PIN_FILE
    if f.exists():
        raise FileExistsError(f"{f} exists: the core is pinned once and never overwritten")
    if require_tag:
        t = subprocess.run(["git", "tag", "-l", M13_TAG], capture_output=True, text=True, cwd=str(r))
        if t.returncode != 0 or t.stdout.split() != [M13_TAG]:
            raise RuntimeError(f"pin: git tag {M13_TAG} not found in {r}; the core may only be pinned after the M13 gate")
    rec = choose(r)
    f.parent.mkdir(parents=True, exist_ok=True)
    with open(f, "x") as fh:                                           # "x": never overwrite, even in a race
        fh.write(json.dumps(rec, indent=1) + "\n")
    return rec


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
