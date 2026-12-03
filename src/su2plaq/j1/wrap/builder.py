"""Builder of wrap programs (prompts/504 §3.2, §4): the shared gate-restricted Builder with the data register d of the wrapped encoding and its
site registers, no outer register (the target does not depend on the outer links and a wrapped core is outer-blind), ancillas from `alloc`,
and the macro `core(wires)` that appends the pinned core circuit.  Subclass only; the shared class and module are not modified."""
from __future__ import annotations

import numbers

from su2plaq.compress.builder import BASIS, MACRO_COST, MACROS, Builder as _Base, BuilderError  # noqa: F401  (re-exported for programs)
from su2plaq.j1.wrap import registry

N_CORE_DATA = 16
_CORES: dict = {}       # spec sha256 -> the stripped core circuit (d[16] + ancillas), installed by the build worker
_SEALED = False         # set by `seal()` in the build worker before the program is loaded


def set_core(spec, qc) -> None:
    """Install the stripped core circuit for `spec`.  Called by the evaluator (the build worker, before `build(spec)`) only: in the worker it
    is sealed afterwards, so a program cannot replace the pinned core; the static scan also refuses the names (evaluate.WRAP_FORBIDDEN).  The
    key is the spec hash, which contains the sha256 of the core program, kind, angles and class.  Independently of both, the evaluator counts
    the core calls of a circuit itself (`evaluate.count_core_calls`); nothing a program says about its core enters a record."""
    if _SEALED:
        raise BuilderError("the core is installed by the evaluator; a program may not install one")
    _CORES[spec.sha256()] = qc


def seal() -> None:
    """After this call `set_core` raises (build worker, once every core is installed and before the program is loaded)."""
    global _SEALED
    _SEALED = True


class Builder(_Base):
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
        """Append the pinned core (the spin-network circuit of this spec's kind, angles and class): its data qubit s on `wires[s]` (M12 layout:
        link low bits 0-3, corner low bits 4-7, link high bits 8-11, corner high bits 12-15), its ancillas on freshly allocated qubits that are
        free again afterwards.  BuilderError: no core installed, or `wires` is not 16 distinct data qubits."""
        qc = _CORES.get(self.spec.sha256())
        if qc is None:
            raise BuilderError("no core installed for this spec")
        wires = list(wires)
        if len(wires) != N_CORE_DATA or not all(isinstance(w, numbers.Integral) and not isinstance(w, bool) for w in wires):
            raise BuilderError(f"core(wires) needs {N_CORE_DATA} integer wires")
        wires = [int(w) for w in wires]
        if len(set(wires)) != N_CORE_DATA or not all(0 <= w < self.n_fixed for w in wires):
            raise BuilderError(f"core(wires) needs {N_CORE_DATA} distinct data qubits (0..{self.n_fixed - 1})")
        anc = self.alloc(qc.num_qubits - N_CORE_DATA, "core") if qc.num_qubits > N_CORE_DATA else []
        self.append_qiskit(qc, wires + anc)
        if anc:
            self.free(anc)
        self.core_calls += 1
