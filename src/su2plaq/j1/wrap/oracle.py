"""Exact-target oracle for wrap programs (prompts/504 §4).  Programs may import this module and numpy.

States are the 650 inner labels ((j_b, j_r, j_t, j_l), (J_0..J_3)) in the order of `exact.spinnet.inner_labels(1.0)`; `codes(spec)[k]` is the
LSH register code (24 qubits) of label k and `core_codes(spec)[k]` the 16-bit spin-network code that the core expects on the wires given to
`Builder.core`.  The target is a 650 x 650 unitary on them; it is the same for every pattern of the outer links."""
from __future__ import annotations

import functools

import numpy as np

from su2plaq.j1 import exact
from su2plaq.j1.compress import registry as m13_registry
from su2plaq.j1.wrap import registry


def labels(spec) -> list:
    return registry.get(spec.encoding).inner_labels()


@functools.lru_cache(maxsize=4)
def _codes(encoding):
    c = np.asarray(registry.get(encoding).inner_codes(), dtype=np.int64)
    c.setflags(write=False)
    return c


def codes(spec) -> np.ndarray:
    """LSH code of every label (read-only)."""
    return _codes(spec.encoding)


@functools.lru_cache(maxsize=4)
def _core_codes(encoding):
    core = m13_registry.get(registry.info(encoding).core_encoding)
    if list(core.inner_labels()) != list(registry.get(encoding).inner_labels()):
        raise ValueError("the core encoding and the wrapped encoding do not share the label order")
    c = np.asarray(core.inner_codes(), dtype=np.int64)
    c.setflags(write=False)
    return c


def core_codes(spec) -> np.ndarray:
    """16-bit spin-network code of every label (METHODS §14.4): what the core expects on the wires given to `Builder.core` (read-only)."""
    return _core_codes(spec.encoding)


@functools.lru_cache(maxsize=4)
def _corner_spins(encoding):
    c = np.array([[int(round(2 * J)) for J in lab[1]] for lab in registry.get(encoding).inner_labels()], dtype=np.int64)
    c.setflags(write=False)
    return c


def corner_spins(spec) -> np.ndarray:
    """(650, 4) array of 2 J_c: conserved by every class factor, hence by the whole step (METHODS §14.2, prompts/504 §3.3; read-only)."""
    return _corner_spins(spec.encoding)


@functools.lru_cache(maxsize=32)
def _target(encoding, kind, alpha, beta, sigma):
    sig = None if sigma is None else exact.CLASS_ORDER[sigma]
    V = np.asarray(registry.get(encoding).inner_target(kind, alpha=alpha, beta=beta, sigma=sig))
    V.setflags(write=False)
    return V


def target(spec) -> np.ndarray:
    """650 x 650 target of the spec (read-only): step = U_B(beta) U_E(alpha), UB, UE, or the class factor exp(-i beta H_sigma)."""
    return _target(spec.encoding, spec.kind, float(spec.alpha), float(spec.beta), spec.sigma)


def reference_transcoder() -> dict:
    """The M14 transcoder as a gate list: {"ops": [(name, wires...)], "ancilla": the symbolic wire of its one ancilla, "sn_wire": the 16 data
    wires that carry the spin-network code afterwards, "spare": the 8 data wires that hold the duplicated link bits}.  Every gate (x, cx, ccx,
    rccx) is its own inverse, so the inverse transcoder is the reversed list."""
    from su2plaq.j1 import lsh_circuits as LC

    return {"ops": [tuple(op) for op in LC.transcoder_ops()], "ancilla": LC.G, "sn_wire": tuple(LC.SN_WIRE), "spare": tuple(LC.SPARE_WIRES)}
