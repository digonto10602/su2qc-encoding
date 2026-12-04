"""Exact-target oracle for KS-link wrap programs (prompts/505 section 4; docs/METHODS.md 14.14).  Programs may import this module and numpy.

The 650 inner labels ((j_b, j_r, j_t, j_l), (J_0..J_3)) are those of `exact.spinnet.inner_labels(1.0)`; the core expects the 16-bit
spin-network code of a label on the wires given to `Builder.core`.  The KS register has 38 416 code words (every |j, m_L, m_R> of the four
inner links); the target on them is T_ref^T (V (x) 1_M) T_ref with V = `target(spec)`."""
from __future__ import annotations

import functools

import numpy as np

from su2plaq.j1 import exact
from su2plaq.j1.compress import registry as m13_registry
from su2plaq.j1.kswrap import registry


def labels(spec) -> list:
    return registry.get(spec.encoding).inner_labels()


@functools.lru_cache(maxsize=4)
def _codes(encoding):
    c = np.asarray(registry.get(encoding).inner_codes(), dtype=np.int64)
    c.setflags(write=False)
    return c


def codes(spec) -> np.ndarray:
    """The 38 416 inner codes (24 bits), index = electric key sum_l s_l 14^l (read-only)."""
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
    return _core_codes(spec.encoding)


@functools.lru_cache(maxsize=4)
def _corner_spins(encoding):
    c = np.array([[int(round(2 * J)) for J in lab[1]] for lab in registry.get(encoding).inner_labels()], dtype=np.int64)
    c.setflags(write=False)
    return c


def corner_spins(spec) -> np.ndarray:
    return _corner_spins(spec.encoding)


@functools.lru_cache(maxsize=32)
def _target(encoding, kind, alpha, beta, sigma):
    sig = None if sigma is None else exact.CLASS_ORDER[sigma]
    V = np.asarray(registry.get(encoding).inner_target(kind, alpha=alpha, beta=beta, sigma=sig))
    V.setflags(write=False)
    return V


def target(spec) -> np.ndarray:
    return _target(spec.encoding, spec.kind, float(spec.alpha), float(spec.beta), spec.sigma)


def link_states() -> tuple:
    """((j, m_L, m_R, 6-bit code), ...) for the 14 link states in the order of `LinkSpace(1.0)`: bit f of the code = low bit of field f
    (0: 2j, 1: k_L = j + m_L, 2: k_R = j - m_R), bit 3 + f = high bit (thermometer code)."""
    from su2plaq.j1 import kslink as ks
    from su2plaq.su2.algebra import LinkSpace

    return tuple((float(j), float(mL), float(mR), int(ks.link_code(j, mL, mR))) for j, mL, mR in LinkSpace(1.0).states)


def corner_geometry() -> dict:
    """Wire tables of the register: corner c joins the inner ends `corner_inner[c]` = ((link p, end), (link n, end)); `corner_wires[c]` =
    ((P1, P2), (N1, N2)) the m fields of the two ends (low, high); `j_wires` the 2j fields (low bits 0, 3, 6, 9; high bits 12, 15, 18, 21);
    `sign_wires` the wires whose z gates give the left-end signs (-1)^(2j - k_L)."""
    from su2plaq.j1 import kslink as ks
    from su2plaq.j1 import kslink_circuits as kc

    return {"corner_inner": tuple(ks.CORNER_INNER), "corner_wires": tuple(kc.CORNER_WIRES),
            "j_wires": tuple([3 * l for l in range(4)] + [12 + 3 * l for l in range(4)]), "sign_wires": tuple(kc.SIGN_WIRES)}


@functools.lru_cache(maxsize=None)
def corner_cg(c: int) -> tuple:
    """Clebsch-Gordan table of corner c in register variables: rows (2 j_p, k_p, 2 j_n, k_n, 2 J, J - M, amplitude) with amplitude =
    <k_p k_n | (j_p j_n) J M> INCLUDING the left-end signs of the reference convention (METHODS 14.12(b)); k = the value of the end's m field."""
    from su2plaq.j1 import kslink as ks
    from su2plaq.su2.algebra import clebsch_gordan, m_values
    from su2plaq.su2.wigner import triangle

    (lp, ep), (ln, en) = ks.CORNER_INNER[c]
    rows = []
    for jp in (0.0, 0.5, 1.0):
        for jn in (0.0, 0.5, 1.0):
            for J in [x / 2 for x in range(5)]:
                if not triangle(jp, jn, J):
                    continue
                for M in m_values(J):
                    for mup in m_values(jp):
                        mun = M - mup
                        if abs(mun) > jn + 1e-9:
                            continue
                        a = float(clebsch_gordan(jp, mup, jn, mun, J, M))
                        if abs(a) < 1e-14:
                            continue
                        kp, kn = int(round(jp - mup)), int(round(jn - mun))
                        s = ((-1.0) ** int(round(2 * jp - kp)) if ep == "L" else 1.0) * ((-1.0) ** int(round(2 * jn - kn)) if en == "L" else 1.0)
                        rows.append((int(2 * jp), kp, int(2 * jn), kn, int(2 * J), int(round(J - M)), a * s))
    return tuple(rows)


def reference_basis_change() -> dict:
    """The M16 basis change T as a gate list on wires 0..23 (data), 24..27 (the four frame ancillas) and 28..40 (13 scratch ancillas):
    {"ops": [(name, wires...) | ("rz", angle, wire)], "sn_wire": the 16 wires that carry the spin-network code afterwards, "kappa_wire":
    per corner the 3 wires of kappa = J - M (binary, low first), "n_frame": 4, "n_scratch": 13, "phi": the Clebsch-Gordan angle}.  The inverse
    is the reversed list with rz angles negated and s <-> sdg."""
    from su2plaq.j1 import kslink_circuits as kc

    return {"ops": [tuple(op) for op in kc.basis_change_ops(False)], "sn_wire": tuple(kc.SN_WIRE), "kappa_wire": tuple(kc.KAPPA_WIRE),
            "n_frame": 4, "n_scratch": kc.N_ANC_T, "phi": kc.PHI}
