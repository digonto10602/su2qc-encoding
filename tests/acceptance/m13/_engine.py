"""A second, independent simulator for the M13 gate test G2 (LOCKED; numpy + qiskit's level-0 lowering, no project imports).

Why it exists: the compressed step circuit has 16 data qubits and some tens of ancillas (the general circuit: 29), far beyond
a statevector (Qiskit-Aer needs 2^45 amplitudes).  The project's verdicts come from ONE engine, `su2plaq.evaluate.sparse_sim`.
This file is a second implementation of the same idea, written by the planner for the acceptance tests and sharing no code
with it: a basis-state input is propagated as a short list of (basis state, amplitude) terms.  Every gate is first lowered by
Qiskit (optimization level 0, fixed seed) to {cx, h, x, z, s, sdg, t, tdg, rz, p}; only these ten gates are implemented:
x and cx permute basis states, the six phase gates and rz multiply amplitudes, h doubles the list and equal states are merged.
Amplitudes below 1e-14 after a merge are dropped and their weight is accumulated (returned as `dropped`, a certified bound
per input, as in docs/METHODS.md §6)."""
from __future__ import annotations

import functools

import numpy as np
from qiskit import QuantumCircuit, transpile

LOWER_BASIS = ["cx", "h", "x", "z", "s", "sdg", "t", "tdg", "rz", "p"]
LOWER_SEED = 20261104
DROP = 1e-14
_PHASE = {"z": np.pi, "s": np.pi / 2, "sdg": -np.pi / 2, "t": np.pi / 4, "tdg": -np.pi / 4}


@functools.lru_cache(maxsize=None)
def _lowered(name: str, params: tuple, n: int):
    """One gate lowered to the ten implemented gates: ([(name, local qubits, parameter)], global phase)."""
    from qiskit.circuit.library import get_standard_gate_name_mapping

    gate = get_standard_gate_name_mapping()[name]
    gate = gate.copy() if not params else type(gate)(*params)
    one = QuantumCircuit(n)
    one.append(gate, list(range(n)))
    low = transpile(one, basis_gates=LOWER_BASIS, optimization_level=0, seed_transpiler=LOWER_SEED)
    ops = [(i.operation.name, tuple(low.find_bit(q).index for q in i.qubits), float(i.operation.params[0]) if i.operation.params else 0.0)
           for i in low.data]
    if any(o[0] not in LOWER_BASIS for o in ops):
        raise ValueError(f"gate {name!r} does not lower to the implemented basis")
    return ops, float(low.global_phase)


def lower(qc: QuantumCircuit) -> tuple:
    """([(name, qubits, parameter, closes)], global phase): every gate of `qc` lowered ON ITS OWN, in program order, so that the two
    Hadamards of a Toffoli open and close before the next gate starts (`closes` marks the last lowered gate of an instruction that
    contains a Hadamard: equal basis states are merged there).  A whole-circuit transpilation would interleave them."""
    ops, phase = [], float(qc.global_phase)
    for inst in qc.data:
        name = inst.operation.name
        if name == "barrier":
            continue
        qs = [qc.find_bit(q).index for q in inst.qubits]
        loc, ph = _lowered(name, tuple(float(x) for x in inst.operation.params), len(qs))
        phase += ph
        has_h = any(o[0] == "h" for o in loc)
        for k, (nm, lq, par) in enumerate(loc):
            ops.append((nm, tuple(qs[j] for j in lq), par, has_h and k == len(loc) - 1))
    return ops, phase


def simulate(qc: QuantumCircuit, inputs) -> dict:
    """Run `qc` on the basis states `inputs` (python ints over all qubits of qc).
    -> {"cols", "keys", "amps": terms of the outputs (keys over ALL qubits of qc, uint64), "dropped": per-input L2 bound of the
        dropped amplitudes, "max_terms": peak number of terms}."""
    ops, phase = lower(qc)
    n = qc.num_qubits
    used = sorted({q for o in ops for q in o[1]})
    slot = {q: i for i, q in enumerate(used)}                  # compact bit positions of the qubits a gate touches
    m = len(used)
    n_in = len(inputs)
    if m + max(1, int(n_in).bit_length()) > 63:
        raise ValueError("too many active qubits for the 64-bit composite key")
    idle_mask = sum(1 << q for q in range(n) if q not in slot)
    idle = np.array([int(x) & idle_mask for x in inputs], dtype=np.uint64)       # idle qubits keep their input value
    comp = np.array([(c << m) | sum(((int(x) >> q) & 1) << i for q, i in slot.items()) for c, x in enumerate(inputs)], dtype=np.uint64)
    amps = np.full(n_in, np.exp(1j * phase), dtype=np.complex128)
    dropped2 = np.zeros(n_in)
    one = np.uint64(1)
    peak = len(comp)

    def merge(comp, amps):
        u, inv = np.unique(comp, return_inverse=True)
        a = np.zeros(len(u), dtype=np.complex128)
        np.add.at(a, inv, amps)
        keep = np.abs(a) > DROP
        if not keep.all():
            np.add.at(dropped2, (u[~keep] >> np.uint64(m)).astype(np.int64), np.abs(a[~keep]) ** 2)
        return u[keep], a[keep]

    for name, qubits, par, closes in ops:
        qs = [np.uint64(slot[q]) for q in qubits]
        if name == "x":
            comp = comp ^ (one << qs[0])
        elif name == "cx":
            comp = comp ^ (((comp >> qs[0]) & one) << qs[1])
        elif name == "h":
            bit = ((comp >> qs[0]) & one).astype(bool)
            comp = np.concatenate([comp, comp ^ (one << qs[0])])
            amps = np.concatenate([np.where(bit, -amps, amps), amps]) / np.sqrt(2.0)
            peak = max(peak, len(comp))
        elif name == "rz":
            bit = ((comp >> qs[0]) & one).astype(bool)
            amps = amps * np.where(bit, np.exp(0.5j * par), np.exp(-0.5j * par))
        else:
            lam = par if name == "p" else _PHASE[name]
            bit = ((comp >> qs[0]) & one).astype(bool)
            amps = np.where(bit, amps * np.exp(1j * lam), amps)
        if closes:
            comp, amps = merge(comp, amps)
    comp, amps = merge(comp, amps)
    cols = (comp >> np.uint64(m)).astype(np.int64)
    low_bits = comp & np.uint64((1 << m) - 1)
    keys = np.zeros(len(comp), dtype=np.uint64)
    for q, i in slot.items():
        keys |= ((low_bits >> np.uint64(i)) & one) << np.uint64(q)
    keys |= idle[cols]
    return {"cols": cols, "keys": keys, "amps": amps, "dropped": np.sqrt(dropped2), "max_terms": int(peak)}
