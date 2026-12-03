"""SUMMARY: pinned core between a 23-CX-per-site transcoder and its inverse: per site 10 CX + 4 logical-AND gadgets (rccx with s/sdg, exact because the target is known to be 0 or 1 whenever both controls are 1), the N_p copy cleared by one CX from the neighbour's link bit, no ancilla, no ccx.
DISCOVERY: per site the thermometer map (X,Y,Z) -> (N_n, floor J, N_p) needs 4 two-input ANDs (GF(2) subspace bound on the 14 valid site codes: dim(S0 ∩ W) = 3 of 7), and 4 suffice when every AND targets a bit that is constant on the controls' 11-set: then rccx + s(t) before + sdg(t) after is an exact Toffoli on the valid codes (3 CX, 4 T).
DISCOVERY: a phase (-1)^{[N_n(c)=1][N_p(c)=1]} left by each site is harmless: summed over the plaquette cycle it is invariant under flipping all four [N_l = 1] bits, hence a function of the parities of 2J_c only (a corner-spin phase that the core conserves).
DISCOVERY: the n,p-first order (compute both link fluxes, then turn X into floor J) is not on any 4-AND path; the cheapest site circuits interleave the floor-J products (ey*ez, z2*not y2) with the link products.
"""
FAMILY = "F3-native"
PARENT = None

from su2plaq.j1.wrap.builder import Builder

# site wires 0..5 = (x1, x2, y1, y2, z1, z2): thermometer low/high bits of X = l_pn, Y = l_nv, Z = l_vp of the 'in' site of corner c
def site_wires(c):
    return [3 * c, 12 + 3 * c, 3 * c + 1, 13 + 3 * c, 3 * c + 2, 14 + 3 * c]


# ("cx", c, t) or ("and", a, pa, b, pb, t, pt, first): AND gadget, controls a, b with polarities pa, pb (1 = negated), target t (pt = 1: target is 1
# on the controls' 11-set, flipped around the gadget so that it is 0 there); first = which control is the first rccx control.
# Found by a beam Dijkstra over wire classes restricted to the 4-AND subspace skeletons (scratch/proposer/f3/real.c).
SITE_OPS = [("cx", 0, 1), ("cx", 2, 3), ("cx", 5, 4), ("and", 3, 0, 4, 1, 2, 1, "a"), ("cx", 2, 5), ("and", 1, 0, 4, 0, 0, 1, "a"),
            ("cx", 0, 2), ("and", 2, 1, 5, 1, 0, 0, "a"), ("cx", 3, 1), ("cx", 3, 4), ("cx", 2, 3), ("and", 1, 0, 4, 0, 2, 0, "a"),
            ("cx", 0, 5), ("cx", 2, 1)]
# after SITE_OPS: wire 0 = not f1, 1 = n2, 2 = n1, 3 = N_p low bit + (corner-spin function), 4 = parity of 2J (corner-spin function), 5 = not f2
ROLE = {"n1": (2, 0), "n2": (1, 0), "f1": (0, 1), "f2": (5, 1)}
CLEAR = [(3, "n1")]           # site wire 3 ^= neighbour (c - 1)'s n1 wire  (N_p(c) = N_n(c - 1), Gauss law)


def gadget(W, op):
    if op[0] == "cx":
        return [("cx", W[op[1]], W[op[2]])]
    _, a, pa, b, pb, t, pt, first = op
    flips = [("x", W[q]) for q, p in ((a, pa), (b, pb), (t, pt)) if p]
    u, v = (W[a], W[b]) if first == "a" else (W[b], W[a])
    return flips + [("s", W[t]), ("rccx", u, v, W[t]), ("sdg", W[t])] + flips


def pre_ops():
    ops = []
    for c in range(4):
        for op in SITE_OPS:
            ops += gadget(site_wires(c), op)
    for c in range(4):
        W, Wn = site_wires(c), site_wires((c - 1) % 4)
        for g, role in CLEAR:
            ops.append(("cx", Wn[ROLE[role][0]], W[g]))
    for c in range(4):
        W = site_wires(c)
        for role, (i, pol) in ROLE.items():
            if pol:
                ops.append(("x", W[i]))
    return ops


def sn_wires():
    sn = [None] * 16
    for c in range(4):
        W = site_wires(c)
        sn[c], sn[8 + c], sn[4 + c], sn[12 + c] = W[ROLE["n1"][0]], W[ROLE["n2"][0]], W[ROLE["f1"][0]], W[ROLE["f2"][0]]
    return sn


INV = {"s": "sdg", "sdg": "s"}


def build(spec):
    b = Builder(spec)
    ops = pre_ops()
    for name, *w in ops:
        getattr(b, name)(*w)
    b.core(sn_wires())
    for name, *w in reversed(ops):
        getattr(b, INV.get(name, name))(*w)
    return b
