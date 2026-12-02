"""Exact reference at j_max = 1 (docs/METHODS.md §14.1-14.3; prompts/500 §3.1-3.2, step 12.1-12.3).

Counts, the 16-class split of the magnetic operator, the 650 x 650 inner targets and one-state-at-a-time electric-basis
physical states.  Nothing here forms a matrix of the size of the physical space (65 250^2) or stores all electric states."""
from __future__ import annotations
import functools
import itertools
import numpy as np
from scipy.linalg import expm
from su2plaq.exact import spinnet as sn
from su2plaq.exact.physical import corner_singlets
from su2plaq.geometry import plaquette_diagram
from su2plaq.su2.algebra import LinkSpace, m_values
from su2plaq.su2.wigner import triangle

CLASS_ORDER = tuple(sorted(itertools.product((0, 1), repeat=4), key=lambda s: s[0] + 2 * s[1] + 4 * s[2] + 8 * s[3]))


@functools.lru_cache(maxsize=None)
def counts(jmax: float) -> dict:
    labs = sn.labels(None, jmax)
    strings, per_outer = {}, {}
    for j, _ in labs:
        strings[j] = strings.get(j, 0) + 1
        per_outer[j[4:]] = per_outer.get(j[4:], 0) + 1
    return {"dim": len(labs), "closed": sum(1 for j, _ in labs if not any(j[4:])), "link_strings": len(strings),
            "ambiguous": sum(1 for v in strings.values() if v > 1),
            "far_end_weighted": int(sum(int(round(np.prod([2 * x + 1 for x in j[4:]]))) for j, _ in labs)),
            "inner_labels": len(sn.inner_labels(jmax)), "outer_patterns": len(per_outer),
            "max_states_per_outer_pattern": max(per_outer.values())}


def transfer_count(jmax: float) -> int:
    spins = [k / 2 for k in range(int(round(2 * jmax)) + 1)]
    Jv = [k / 2 for k in range(int(round(4 * jmax)) + 1)]
    M = [[sum(sum(1 for J in Jv if triangle(a, b, J) and triangle(x, y, J)) for x in spins for y in spins) for b in spins] for a in spins]
    n = len(spins)
    return sum(M[a][b] * M[b][c] * M[c][d] * M[d][a] for a in range(n) for b in range(n) for c in range(n) for d in range(n))


@functools.lru_cache(maxsize=None)
def _K(jmax):
    return sn.inner_labels(jmax), sn.K_inner(jmax)


@functools.lru_cache(maxsize=None)
def _classes(jmax):
    labels, K = _K(jmax)
    out = []
    for s in CLASS_ORDER:
        p = np.array([all(lab[0][l] in (s[l] / 2, s[l] / 2 + 0.5) for l in range(4)) for lab in labels], dtype=float)
        out.append(p[:, None] * K * p[None, :])
    return tuple(out)


def class_hamiltonians(jmax: float = 1.0) -> list:
    return [h.copy() for h in _classes(jmax)]


def inner_target(kind, alpha=None, beta=None, sigma=None, jmax: float = 1.0) -> np.ndarray:
    labels, K = _K(jmax)
    n = len(labels)
    def UE():
        if alpha is None: raise ValueError("alpha required")
        return np.diag(np.exp(-1j * alpha * np.array([sum(j * (j + 1) for j in lab[0]) for lab in labels])))
    def UB():
        if beta is None: raise ValueError("beta required")
        U = np.eye(n, dtype=complex)
        for H in _classes(jmax):
            U = expm(-1j * beta * H) @ U
        return U
    if kind == "UE": return UE()
    if kind == "UB": return UB()
    if kind == "UBexact":
        if beta is None: raise ValueError("beta required")
        return expm(-1j * beta * K)
    if kind == "class":
        if sigma is None or beta is None: raise ValueError("kind 'class' needs sigma and beta")
        return expm(-1j * beta * _classes(jmax)[CLASS_ORDER.index(tuple(sigma))])
    if kind == "step": return UB() @ UE()
    raise ValueError(f"unknown kind {kind!r}")


def physical_state(label, jmax: float = 1.0):
    jconf, Jl = label
    d = plaquette_diagram(); ls = LinkSpace(jmax); base = ls.dim
    keys, amps = np.zeros(1, dtype=np.int64), np.ones(1)
    for c, corner in enumerate(d.corners):
        js = tuple(float(jconf[i]) for i, _ in corner.ends); roles = tuple(r for _, r in corner.ends)
        vecs, Js = corner_singlets(js, roles)
        k = [abs(x - Jl[c]) < 1e-9 for x in Js].index(True)
        v = vecs[:, k]; dims = [int(round(2 * j + 1)) for j in js]
        nz = np.flatnonzero(np.abs(v) > 1e-14); idx = np.array(np.unravel_index(nz, dims)).T
        kc = np.zeros(len(nz), dtype=np.int64)
        for e, ((link, role), j) in enumerate(zip(corner.ends, js)):
            dj = dims[e]
            kc += (idx[:, e] * (dj if role == "out" else 1)) * base ** link      # role 'out': this end is m_L
        keys = (keys[:, None] + kc[None, :]).ravel(); amps = (amps[:, None] * v[nz][None, :]).ravel()
    off = sum(ls.offset[float(j)] * base ** i for i, j in enumerate(jconf))
    keys = keys + off
    o = np.argsort(keys)
    return keys[o], amps[o].astype(np.complex128)
