"""SUMMARY: relaxed wrap, 25 CX per site (100 pre + 100 post, no clearing pass): loop numbers to one-hot, link code [N=1],[N=2] with one Toffoli per site, corner code from the neighbour site's one-hot link bits (= [N_p=1],[N_p=2]) with three relative-phase Toffolis; the two spare wires per site end as 0 and 2J mod 2 (corner-spin garbage).
DISCOVERY: In one-hot loop-number bits ([L=1],[L=2]) the link flux of a corner is linear in its low bit, [N=1] = [X=1]+[Y=1], and [N=2] = [X=2]+[Y=2]+[X=1][Y=1] needs one Toffoli; the neighbour's one-hot link bits give [N_p=1] = [X=1]+[Z=1] for free, so every Z wire is erased against site c-1 without a clearing pass.
DISCOVERY: Corner code per site with ext links: [floor J=2] = [Y=2][Z=2] is ([X=2]+[Z=2])*not[N=2] added to [Z=2]; [floor J=1] = [X=1]+[N=2]+[N_p=2]+[N=1][N_p=1]. Every rccx here is exact with S/Sdg on the target except one sign on (X,Y,Z)=(0,1,2), fixed by CZ([Y=1],[Z=2]); a 2J mod 2 wire is legal spare garbage and saves a CX.
DISCOVERY: Lower bounds (GF(2) span of functions on the 14 site states): 12 new nonlinear directions for the whole transcoder (3 per site); exhaustive IDA* finds no per-site circuit <= 16 CX-equivalent with 3 Toffolis given the neighbour's thermometer link bits; this program uses 4 Toffolis + 13 CX per site.
"""
FAMILY = "F2-relaxed"
PARENT = None

from su2plaq.j1.wrap.builder import Builder


def site_w(c):
    """Data wires of the 'in' site of corner c (thermometer pairs of X = l_pn, Y = l_nv, Z = l_vp)."""
    return dict(x1=3 * c, y1=3 * c + 1, z1=3 * c + 2, x2=12 + 3 * c, y2=13 + 3 * c, z2=14 + 3 * c)


def tof(c0, c1, t, neg0=False):
    """Toffoli as rccx with S / Sdg on the target: exact on every input on which (c0, c1, t) = (1, 0, 1) does not occur."""
    ops = [("x", c0)] if neg0 else []
    ops += [("s", t), ("rccx", c0, c1, t), ("sdg", t)]
    if neg0:
        ops.append(("x", c0))
    return ops


def stage_a(c):
    """One-hot bits and the high link bit [N=2] of site c (N = X + Y = 2 j of link c)."""
    w = site_w(c)
    ops = [("cx", w["x2"], w["x1"]), ("cx", w["y2"], w["y1"]), ("cx", w["z2"], w["z1"])]   # x1, y1, z1 = [X=1], [Y=1], [Z=1]
    ops += [("cz", w["y1"], w["z2"])]                    # -1 on (X,Y,Z) = (0,1,2): cancels the one rccx sign of stage_c
    ops += tof(w["x1"], w["y1"], w["y2"])                # y2 = [Y=2] + [X=1][Y=1]
    ops += [("cx", w["x2"], w["y2"])]                    # y2 = [N=2]
    return ops


def stage_b(c):
    """[floor J_c = 2] on z2, erase X2 / Z2 with [N_p=2] of site c-1, keep 2 J mod 2 on z1, low link bit [N=1] on y1."""
    w = site_w(c)
    P2 = site_w((c - 1) % 4)["y2"]                       # [N_n(c-1) = 2] = [N_p(c) = 2]
    ops = [("cx", w["z2"], w["x2"])]                     # x2 = [X=2] + [Z=2]
    ops += tof(w["y2"], w["x2"], w["z2"], neg0=True)     # z2 = [Y=2][Z=2]
    ops += [("cx", P2, w["x2"])]                         # x2 = [X=1][Z=1]
    ops += tof(w["x1"], w["z1"], w["x2"])                # x2 = 0
    ops += [("cx", w["y1"], w["z1"])]                    # z1 = [Y=1] + [Z=1] = 2 J_c mod 2
    ops += [("cx", w["x1"], w["y1"])]                    # y1 = [N=1]
    return ops


def stage_c(c):
    """[floor J_c >= 1] on x1 from [X=1] and the one-hot link bits of sites c and c-1."""
    w = site_w(c)
    pv = site_w((c - 1) % 4)
    P1, P2 = pv["y1"], pv["y2"]
    ops = [("cx", P2, w["x1"])]                          # x1 = [X=1] + [N_p=2]
    ops += tof(w["y1"], P1, w["x1"])                     # + [N=1][N_p=1]   (sign on (0,1,2) only)
    ops += [("cx", w["y2"], w["x1"])]                    # x1 = [floor J = 1]
    ops += [("cx", w["z2"], w["x1"])]                    # x1 = [floor J >= 1]
    return ops


def pre_ops():
    ops = []
    for stage in (stage_a, stage_b, stage_c):
        for c in range(4):
            ops += stage(c)
    for c in range(4):
        w = site_w(c)
        ops.append(("cx", w["y2"], w["y1"]))             # link code to thermometer: y1 = [N >= 1]
    return ops


# core bit s: link low (b, r, t, l = links 0..3), corner low, link high, corner high
SN_WIRE = ([site_w(c)["y1"] for c in range(4)] + [site_w(c)["x1"] for c in range(4)]
           + [site_w(c)["y2"] for c in range(4)] + [site_w(c)["z2"] for c in range(4)])
INV = {"s": "sdg", "sdg": "s"}


def build(spec):
    b = Builder(spec)
    ops = pre_ops()
    for name, *q in ops:
        getattr(b, name)(*q)
    b.core(SN_WIRE)
    for name, *q in reversed(ops):                       # x, cx, cz, rccx are self-inverse; s <-> sdg
        getattr(b, INV.get(name, name))(*q)
    return b
