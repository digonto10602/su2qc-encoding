"""Builder of KS-link wrap programs (prompts/505 section 4; docs/METHODS.md 14.14): the shared gate-restricted Builder with the data register d
(24 qubits) of the KS-link encoding, its link and corner sub-registers, no outer register, ancillas from `alloc`, and the macro `core(wires)`
that appends the pinned core circuit (at most once).  Subclass only; the shared class and module are not modified."""
from __future__ import annotations

import numbers

from su2plaq.compress.builder import BASIS, MACRO_COST, MACROS, Builder as _Base, BuilderError  # noqa: F401  (re-exported for programs)
from su2plaq.j1.kswrap import registry

N_CORE_DATA = 16
_CORES: dict = {}       # spec sha256 -> the stripped core circuit (d[16] + ancillas), installed by the build worker
_SEALED = False         # set by `seal()` in the build worker before the program is loaded


def set_core(spec, qc) -> None:
    """Install the stripped core circuit for `spec` (key: the spec hash, which contains the sha256 of the core program, kind, angles and class).
    Called by the build worker only, before `build(spec)`; sealed afterwards, so a program cannot replace the pinned core (the static scan also
    refuses the names in `evaluate.FORBIDDEN`)."""
    if _SEALED:
        raise BuilderError("the core is installed by the evaluator; a program may not install one")
    _CORES[spec.sha256()] = qc


def seal() -> None:
    """After this call `set_core` raises (build worker, once every core is installed and before the program is loaded)."""
    global _SEALED
    _SEALED = True


class Builder(_Base):
    """`Builder(spec)`: registers `d` (24 data qubits), `link0..3`, `corner0..3` (`registry.info(...).registers`); no register `o`."""

    def __init__(self, spec):
        info = registry.info(spec.encoding)
        enc = registry.get(spec.encoding)
        _Base.__init__(self, n_qubits=0)
        self._registers = {"d": list(range(enc.n_data)), **{k: list(v) for k, v in info.registers}}
        self._fixed = [("d", enc.n_data)]
        self.n_fixed = enc.n_data
        self.peak_qubits = self.n_fixed
        self.spec = spec
        self.core_calls = 0

    def core(self, wires) -> None:
        """Append the pinned core (the spin-network circuit of this spec's kind, angles and class): its data qubit s on `wires[s]` (16 distinct wires,
        each a data qubit or a currently allocated ancilla), its own ancillas on freshly allocated qubits that are free again afterwards.
        BuilderError: no core installed, a second call, or `wires` is not 16 distinct valid wires."""
        qc = _CORES.get(self.spec.sha256())
        if qc is None:
            raise BuilderError("no core installed for this spec")
        if self.core_calls:
            raise BuilderError("a wrap program may call the core at most once")
        wires = list(wires)
        if len(wires) != N_CORE_DATA or not all(isinstance(w, numbers.Integral) and not isinstance(w, bool) for w in wires):
            raise BuilderError(f"core(wires) needs {N_CORE_DATA} integer wires")
        wires = [int(w) for w in wires]
        if len(set(wires)) != N_CORE_DATA or not all(0 <= w < self.n_fixed or w in self._in_use for w in wires):
            raise BuilderError(f"core(wires) needs {N_CORE_DATA} distinct wires, each a data qubit or an allocated ancilla")
        anc = self.alloc(qc.num_qubits - N_CORE_DATA, "core") if qc.num_qubits > N_CORE_DATA else []
        self.append_qiskit(qc, wires + anc)
        if anc:
            self.free(anc)
        self.core_calls += 1
