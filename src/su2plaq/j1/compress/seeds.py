"""Round-0 seeds of the j_max = 1 spin-network loop (prompts/501 §3).  Unhashed."""
from __future__ import annotations

GENERAL_PROGRAM = '''"""SUMMARY: general circuit G0 of the j_max = 1 spin-network step (METHODS 14.5): 8 electric phases, then the 16 class factors in the fixed order; per class a 3-CX frame, one condition flag, one 12-control ladder per pair into one flag per signed coupling value, a Walsh walk on the frame qubit, uncompute.

"""
FAMILY = "seed"
PARENT = None

from su2plaq.j1.compress import oracle
from su2plaq.j1.compress.builder import Builder

CORNER_BITS = (4, 5, 6, 7, 12, 13, 14, 15)
N_FLAG, N_LAD = 18, 10


def ladder(b, ctrls, pol, anc, tgt):
    """Multi-controlled X on tgt (control polarities pol): relative-phase Toffolis into clean ancillas, one true Toffoli on the target."""
    for c, p in zip(ctrls, pol):
        if not p:
            b.x(c)
    k = len(ctrls)
    if k == 1:
        b.cx(ctrls[0], tgt)
    elif k == 2:
        b.ccx(ctrls[0], ctrls[1], tgt)
    else:
        b.rccx(ctrls[0], ctrls[1], anc[0])
        for i in range(2, k - 1):
            b.rccx(anc[i - 2], ctrls[i], anc[i - 1])
        b.ccx(anc[k - 3], ctrls[k - 1], tgt)
        for i in range(k - 2, 1, -1):
            b.rccx(anc[i - 2], ctrls[i], anc[i - 1])
        b.rccx(ctrls[0], ctrls[1], anc[0])
    for c, p in zip(ctrls, pol):
        if not p:
            b.x(c)


def class_factor(b, spec, s, d, A, F, LAD):
    sigma = oracle.class_order()[s]
    groups = {}                                    # signed coupling value -> [(frame invariants, corner bits, value)]
    for ci, _cj, v in oracle.class_pairs(spec, s):
        t = [(ci >> (l if sigma[l] == 0 else 8 + l)) & 1 for l in range(4)]
        m = (t[0] ^ t[1], t[0] ^ t[2], t[1] ^ t[3])
        groups.setdefault(round(v, 10), []).append((m, tuple((ci >> q) & 1 for q in CORNER_BITS), v))
    vals = sorted(groups)
    tog = [d[l] if sigma[l] == 0 else d[8 + l] for l in range(4)]          # the bit of link l that this class flips
    cond = [d[8 + l] if sigma[l] == 0 else d[l] for l in range(4)]         # the other bit of link l, required value sigma[l]
    ctr = [A, tog[1], tog[2], tog[3]] + [d[q] for q in CORNER_BITS]

    def flags():
        for fi, v in enumerate(vals):
            for m, corner, _ in groups[v]:
                ladder(b, ctr, [1, m[0], m[1], m[2]] + list(corner), LAD, F[fi])

    b.cx(tog[1], tog[3]); b.cx(tog[0], tog[1]); b.cx(tog[0], tog[2])       # frame: the pair flip becomes X on tog[0]
    ladder(b, cond, list(sigma), LAD, A)
    flags()
    b.h(tog[0])
    phis = [sum(g[2] for g in groups[v]) / len(groups[v]) for v in vals]
    if abs(sum(phis)) > 1e-12:
        b.rz(spec.beta * sum(phis), tog[0])
    for fi, phi in enumerate(phis):
        b.cx(F[fi], tog[0]); b.rz(-spec.beta * phi, tog[0]); b.cx(F[fi], tog[0])
    b.h(tog[0])
    flags()
    ladder(b, cond, list(sigma), LAD, A)
    b.cx(tog[0], tog[2]); b.cx(tog[0], tog[1]); b.cx(tog[1], tog[3])


def build(spec):
    b = Builder(spec)
    d = b.reg("d")
    if spec.kind in ("step", "UE"):
        for l in range(4):
            b.p(-0.75 * spec.alpha, d[l]); b.p(-1.25 * spec.alpha, d[8 + l])
    if spec.kind == "UE":
        return b
    a = b.alloc(1 + N_FLAG + N_LAD, "work")
    A, F, LAD = a[0], a[1:1 + N_FLAG], a[1 + N_FLAG:]
    for s in ([spec.sigma] if spec.kind == "class" else range(16)):
        class_factor(b, spec, s, d, A, F, LAD)
    return b
'''
