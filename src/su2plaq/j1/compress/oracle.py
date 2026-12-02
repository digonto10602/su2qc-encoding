"""Exact-target oracle for j_max = 1 proposer programs (prompts/501 §2).  Programs may import this module and numpy.

    python -m su2plaq.j1.compress.oracle [--encoding spinnet_j1] [--kind step|UB|UE|class] [--sigma s] [--pairs s] [--codec] [--column j]
                                          [--element i j] [--alpha a] [--beta b] [--top 20]

States are the 650 inner labels ((j_b, j_r, j_t, j_l), (J_0..J_3)) in the order of `exact.spinnet.inner_labels(1.0)`; `codes(spec)[k]` is the
data-register code of label k.  The target is a 650 x 650 unitary on them; it is the same for every pattern of the outer links."""
from __future__ import annotations

import argparse
import functools

import numpy as np

from su2plaq.j1 import exact
from su2plaq.j1.compress import registry

_ZERO = 1e-13


def class_order() -> tuple:
    """The 16 classes (s_b, s_r, s_t, s_l); index s = s_b + 2 s_r + 4 s_t + 8 s_l.  U_B = U_15 ... U_1 U_0: class 0 acts first."""
    return exact.CLASS_ORDER


def labels(spec) -> list:
    return registry.get(spec.encoding).inner_labels()


@functools.lru_cache(maxsize=4)
def _codes(encoding):
    c = np.asarray(registry.get(encoding).inner_codes(), dtype=np.int64)
    c.setflags(write=False)
    return c


def codes(spec) -> np.ndarray:
    return _codes(spec.encoding)


@functools.lru_cache(maxsize=32)
def _target(encoding, kind, alpha, beta, sigma):
    sig = None if sigma is None else exact.CLASS_ORDER[sigma]
    V = exact.inner_target(kind, alpha=alpha, beta=beta, sigma=sig)
    V.setflags(write=False)
    return V


def target(spec) -> np.ndarray:
    """650 x 650 target of the spec (read-only): step = U_B(beta) U_E(alpha), UB, UE, or the class factor exp(-i beta H_sigma)."""
    return _target(spec.encoding, spec.kind, float(spec.alpha), float(spec.beta), spec.sigma)


@functools.lru_cache(maxsize=1)
def _class_h():
    return tuple(exact.class_hamiltonians(1.0))


def class_hamiltonian(s: int) -> np.ndarray:
    return _class_h()[int(s)].copy()


def class_pairs(spec, s: int) -> list:
    """The matching of class s: [(code_i, code_j, coupling)] with label index i < j, row-major order; H_s = sum coupling (|i><j| + |j><i|)."""
    H = _class_h()[int(s)]
    c = codes(spec)
    return [(int(c[i]), int(c[j]), float(H[i, j])) for i, j in zip(*np.nonzero(np.triu(np.abs(H) > _ZERO)))]


def electric_energies(spec) -> np.ndarray:
    """sum over the four inner links of j (j + 1), per label."""
    return np.array([sum(j * (j + 1) for j in lab[0]) for lab in labels(spec)])


def column(spec, j: int, top: int = 20) -> list:
    col = target(spec)[:, int(j)]
    rows = [int(r) for r in np.argsort(-np.abs(col), kind="stable") if abs(col[r]) > 1e-14]
    return [(r, complex(col[r])) for r in rows[:top]]


def element(spec, i: int, j: int) -> complex:
    return complex(target(spec)[int(i), int(j)])


def codec(spec) -> str:
    from su2plaq.j1.compress import render

    return render.register_text(spec)


def main(argv=None) -> int:
    from su2plaq.j1.compress.spec import default_spec

    ap = argparse.ArgumentParser(prog="python -m su2plaq.j1.compress.oracle")
    ap.add_argument("--encoding", default="spinnet_j1")
    ap.add_argument("--kind", default="step")
    ap.add_argument("--sigma", type=int)
    ap.add_argument("--alpha", type=float)
    ap.add_argument("--beta", type=float)
    ap.add_argument("--pairs", type=int, metavar="S")
    ap.add_argument("--codec", action="store_true")
    ap.add_argument("--column", type=int)
    ap.add_argument("--element", type=int, nargs=2)
    ap.add_argument("--top", type=int, default=20)
    a = ap.parse_args(argv)
    spec = default_spec(a.encoding, a.kind, a.sigma)
    spec = spec.with_angles(spec.alpha if a.alpha is None else a.alpha, spec.beta if a.beta is None else a.beta)
    if a.codec:
        print(codec(spec))
    if a.pairs is not None:
        ps = class_pairs(spec, a.pairs)
        print(f"class {a.pairs} = {class_order()[a.pairs]}: {len(ps)} pairs")
        for ci, cj, v in ps:
            print(f"  {ci:016b} <-> {cj:016b}  {v:+.15f}")
    if a.column is not None:
        for r, v in column(spec, a.column, a.top):
            print(f"row {r:4d}  {v.real:+.12f}{v.imag:+.12f}j")
    if a.element is not None:
        print(f"{element(spec, *a.element):.15f}")
    if not (a.codec or a.pairs is not None or a.column is not None or a.element is not None):
        V = target(spec)
        print(f"target {spec.kind} sigma={spec.sigma} alpha={spec.alpha:g} beta={spec.beta:g}: {V.shape[0]}x{V.shape[1]}, "
              f"|U^dag U - 1| = {np.abs(V.conj().T @ V - np.eye(len(V))).max():.2e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
