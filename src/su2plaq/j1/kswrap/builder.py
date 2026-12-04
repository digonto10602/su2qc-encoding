"""Builder of KS-link wrap programs (prompts/505 section 4).  STUB (step 17.0): implemented in step 17.4."""
from __future__ import annotations

from su2plaq.compress.builder import BASIS, MACRO_COST, MACROS, Builder as _Base, BuilderError  # noqa: F401  (re-exported)


def set_core(spec, qc) -> None:
    raise NotImplementedError("kswrap.builder.set_core: step 17.4")


def seal() -> None:
    raise NotImplementedError("kswrap.builder.seal: step 17.4")


class Builder(_Base):
    core_calls: int = 0

    def __init__(self, spec):
        raise NotImplementedError("kswrap.builder.Builder: step 17.4")

    def core(self, wires) -> None:
        raise NotImplementedError("kswrap.builder.Builder.core: step 17.4")
