"""Builder for j_max = 1 proposer programs (prompts/501 §2): the shared gate-restricted Builder with the registers of a j_max = 1 encoding
(d, then o, then ancillas) taken from the j_max = 1 registry.  Subclass only; the shared class and module are not modified."""
from __future__ import annotations

from su2plaq.compress.builder import BASIS, MACRO_COST, MACROS, Builder as _Base, BuilderError  # noqa: F401  (re-exported for programs)
from su2plaq.j1.compress import registry


class Builder(_Base):
    def __init__(self, spec):
        info = registry.info(spec.encoding)
        enc = registry.get(spec.encoding)
        _Base.__init__(self, n_qubits=0)
        nd, no = enc.n_data, enc.n_outer
        self._registers = {"d": list(range(nd)), "o": list(range(nd, nd + no)), **{k: list(v) for k, v in info.registers}}
        self._fixed = [("d", nd), ("o", no)]
        self.n_fixed = nd + no
        self.peak_qubits = self.n_fixed
        self.spec = spec
