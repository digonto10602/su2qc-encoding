"""SUMMARY: the pinned spin-network core between the M14 transcoder and its inverse (reference wrap): per site three in-place additions of thermometer-coded loop numbers, one comparison bit on one ancilla, then eight CX that clear the duplicated link bits.

"""
FAMILY = "seed"
PARENT = None

from su2plaq.j1.wrap.builder import Builder

# spin-network bit s of the core sits on data wire SN_WIRE[s] after the transcoder (link low, corner low, link high, corner high)
SN_WIRE = tuple([3 * c for c in range(4)] + [3 * c + 1 for c in range(4)] + [12 + 3 * c for c in range(4)] + [12 + 3 * c + 1 for c in range(4)])


def site(c, g):
    """In-place map of the 'in' site c: thermometer pairs (x1, x2) = l_pn, (y1, y2) = l_nv, (z1, z2) = l_vp; g = comparison ancilla."""
    x1, y1, z1, x2, y2, z2 = 3 * c, 3 * c + 1, 3 * c + 2, 12 + 3 * c, 12 + 3 * c + 1, 12 + 3 * c + 2
    add_xz = [("ccx", x1, z1, z2), ("cx", x1, z1), ("ccx", x1, z2, z1), ("cx", x2, z2)]               # Z <- X + Z  (= N_p)
    add_yx = [("ccx", y1, x1, x2), ("cx", y1, x1), ("ccx", y1, x2, x1), ("cx", y2, x2)]               # X <- X + Y  (= N_n)
    floor_j = [("x", z1), ("x", z2), ("cx", x2, x1), ("rccx", x1, z1, g), ("rccx", x2, z2, g),         # g = [N_n > N_p]
               ("ccx", g, y2, y1), ("cx", g, y1), ("ccx", g, y1, y2),                                    # Y <- Y - 1 if g
               ("rccx", x2, z2, g), ("rccx", x1, z1, g), ("cx", x2, x1), ("x", z2), ("x", z1),         # uncompute g
               ("x", x1), ("ccx", x1, z2, y1), ("x", x1)]                                                # Y <- Y + 1 if N_n = 0 and N_p = 2
    return add_xz + add_yx + floor_j


def transcoder(g):
    ops = [op for c in range(4) for op in site(c, g)]
    ops += [("cx", 3 * ((c - 1) % 4), 3 * c + 2) for c in range(4)]                                      # Z pair of site c = X pair of site c - 1
    ops += [("cx", 12 + 3 * ((c - 1) % 4), 12 + 3 * c + 2) for c in range(4)]
    return ops


def build(spec):
    b = Builder(spec)
    g = b.alloc(1, "transcoder")[0]
    ops = transcoder(g)
    for name, *w in ops:
        getattr(b, name)(*w)
    b.free([g])                                  # clean again: the core may reuse the qubit
    b.core(SN_WIRE)
    g = b.alloc(1, "transcoder")[0]
    for name, *w in reversed(ops):               # every gate of the list is its own inverse
        getattr(b, name)(*w)
    b.free([g])
    return b
