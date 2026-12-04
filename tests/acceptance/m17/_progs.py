"""Program texts and gate lists for the M17 tests (LOCKED).

`TRANSCODER_SRC` is the planner's own gate list of the Clebsch-Gordan basis change T of docs/METHODS.md §14.12 (the list of
prompts/503 Appendix A, typed here with literal wire tables; it imports nothing from the project).  It is executed below to give
the tests `basis_change_ops()` / `inverse()`, and it is the head of every program text, so the reference wrap `WRAP` shares no
code with `su2plaq.j1.kswrap.loop.SEED_PROGRAM` (which takes its gate list from the oracle).  The variants are made from `WRAP`
by exact text replacement (asserted)."""

TRANSCODER_SRC = '''
import math

PHI = 2.0 * math.atan2(math.sqrt(1.0 / 3.0), math.sqrt(2.0 / 3.0))      # cos(PHI / 2) = sqrt(2/3)
CORNER_LINKS = ((3, 0), (0, 1), (1, 2), (2, 3))                           # (p, n) inner links of corner c
CORNER_WIRES = (((10, 22), (1, 13)), ((2, 14), (4, 16)), ((5, 17), (8, 20)), ((7, 19), (11, 23)))   # ((P1, P2), (N1, N2))
SN_WIRE = (0, 3, 6, 9, 10, 2, 5, 7, 12, 15, 18, 21, 22, 14, 17, 19)       # spin-network bit s -> wire after T
KAPPA_WIRE = ((1, 13, 24), (4, 16, 25), (8, 20, 26), (11, 23, 27))        # kappa_c = J_c - M_c, binary, low bit first
SIGN_WIRES = (0, 12, 1, 13, 3, 15, 4, 16, 6, 18, 7, 19, 9, 21, 10, 22)    # z gates: (-1)^(2j - k_L) of every link
N_FRAME, N_SCRATCH = 4, 13                                                # wires 24..27 and 28..40


def _ry(th, q):
    return [("sdg", q), ("h", q), ("rz", th, q), ("h", q), ("s", q)]


def corner_ops(ap1, ap2, an1, an2, P1, P2, N1, N2, Z, s):
    L1, L2, w, t = s[0], s[1], s[2], s[3]
    ops = [("cx", N2, N1), ("ccx", P1, N1, N2), ("cx", P1, N1),
           ("rccx", P2, N1, t), ("ccx", t, N2, Z), ("cx", t, N2), ("rccx", P2, N1, t), ("cx", P2, N1)]
    pred = [("x", an2), ("rccx", an1, an2, w), ("x", an2), ("rccx", N1, N2, t), ("x", an1),
            ("rccx", an1, N1, L1), ("rccx", an1, N2, L1), ("rccx", an1, N2, L2), ("x", an1),
            ("rccx", w, N2, L1), ("rccx", w, t, L2), ("rccx", an2, t, L1), ("rccx", an2, Z, L1), ("rccx", an2, Z, L2)]
    ops += pred + [("x", P2), ("ccx", L1, P2, P1), ("x", P2), ("ccx", L1, P1, P2), ("cx", L2, P1)] + pred[::-1]
    q, t1, t2, fH, fT, m1, m2, fB, m3, m4, F3, tb, tg = s[0:13]
    flags = [("cx", ap2, an2), ("cx", N1, N2), ("rccx", ap1, an1, q),
             ("x", an2), ("rccx", q, an2, t2), ("x", an2), ("rccx", q, an2, t1),
             ("rccx", t2, N1, fH), ("rccx", t1, N2, fT),
             ("rccx", fT, ap2, m1), ("rccx", m1, N1, fB),
             ("x", ap2), ("x", N1), ("rccx", fT, ap2, m2), ("rccx", m2, N1, fB), ("x", N1), ("x", ap2),
             ("rccx", t2, ap2, m3), ("x", N1), ("rccx", m3, N1, m4), ("x", N1), ("rccx", m4, N2, F3)]
    ops += flags
    ops += [("x", P2), ("ccx", F3, P2, P1), ("x", P2), ("rccx", F3, P1, tb), ("ch", tb, P2), ("rccx", F3, P1, tb)]
    ops += [("ch", fH, P1), ("cx", fB, P1), ("x", P2), ("rccx", F3, P2, tg), ("x", P2)]
    ops += _ry(-PHI / 2, P1) + [("cz", fT, P1), ("cz", tg, P1)] + _ry(PHI / 2, P1) + [("cz", tg, P1), ("cz", fB, P1)]
    ops += [("x", P2), ("rccx", F3, P2, tg), ("x", P2), ("ccx", F3, P1, P2)]
    ops += flags[::-1]
    s11 = s[0]
    ops += [("cx", P1, N1), ("ccx", P1, N1, N2), ("cx", P2, N1), ("rccx", ap2, an2, s11),
            ("cx", P2, P1), ("ccx", s11, P1, P2), ("cx", P2, P1), ("cx", s11, P2), ("rccx", ap2, an2, s11),
            ("ccx", ap1, an1, P1), ("x", an1), ("ccx", ap2, an1, P1), ("x", an1), ("x", ap1), ("ccx", ap1, an2, P1), ("x", ap1)]
    return ops


def basis_change_ops():
    """T on wires 0..23 (data), 24..27 (frame ancillas), 28..40 (scratch ancillas); ("rz", angle, wire), else (name, wires...)."""
    ops = [("z", w) for w in SIGN_WIRES]
    scratch = [24 + N_FRAME + k for k in range(N_SCRATCH)]
    for c in range(4):
        p, n = CORNER_LINKS[c]
        (P1, P2), (N1, N2) = CORNER_WIRES[c]
        ops += corner_ops(3 * p, 12 + 3 * p, 3 * n, 12 + 3 * n, P1, P2, N1, N2, 24 + c, scratch)
    return ops


def inverse(ops):
    inv = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}
    return [("rz", -op[1], op[2]) if op[0] == "rz" else (inv.get(op[0], op[0]),) + tuple(op[1:]) for op in reversed(ops)]
'''

_ns: dict = {}
exec(TRANSCODER_SRC, _ns)                      # the planner's own text above; nothing from the project is imported
PHI, CORNER_LINKS, CORNER_WIRES, SN_WIRE, KAPPA_WIRE, SIGN_WIRES = (_ns[k] for k in ("PHI", "CORNER_LINKS", "CORNER_WIRES", "SN_WIRE", "KAPPA_WIRE", "SIGN_WIRES"))
N_FRAME, N_SCRATCH = _ns["N_FRAME"], _ns["N_SCRATCH"]
basis_change_ops, inverse = _ns["basis_change_ops"], _ns["inverse"]

_TOP = '''"""SUMMARY: {summary}

"""
FAMILY = "test"
PARENT = None

from su2plaq.j1.kswrap.builder import Builder
'''

_EMIT = '''

def emit(b, ops, wire):
    for op in ops:
        if op[0] == "rz":
            b.rz(op[1], wire[op[2]])
        else:
            getattr(b, op[0])(*[wire[w] for w in op[1:]])

'''


def _head(summary: str) -> str:
    return _TOP.format(summary=summary) + TRANSCODER_SRC + _EMIT


BODY = '''
def build(spec):
    b = Builder(spec)
    frame = b.alloc(N_FRAME, "frame")
    scratch = b.alloc(N_SCRATCH, "scratch")
    wire = list(range(24)) + frame + scratch
    ops = basis_change_ops()
    emit(b, ops, wire)
    b.free(scratch)
    spare = b.alloc(1, "spare")[0]
    # BEFORE CORE
    b.core(SN_WIRE)
    # AFTER CORE
    b.free([spare])
    scratch = b.alloc(N_SCRATCH, "scratch")
    emit(b, inverse(ops), list(range(24)) + frame + scratch)
    b.free(scratch)
    b.free(frame)
    return b
'''

WRAP = _head("reference wrap: Clebsch-Gordan basis change, pinned core, inverse basis change.") + BODY


def _variant(old: str, new: str, summary: str) -> str:
    assert BODY.count(old) == 1
    return _head(summary) + BODY.replace(old, new)


_MID = "    # BEFORE CORE\n    b.core(SN_WIRE)\n    # AFTER CORE\n"
NO_INVERSE = _variant("    emit(b, inverse(ops), list(range(24)) + frame + scratch)\n", "", "basis change and core without the inverse basis change.")
WRONG_WIRES = _variant("b.core(SN_WIRE)", "b.core((SN_WIRE[4], SN_WIRE[0]) + SN_WIRE[1:4] + SN_WIRE[5:])", "core with a link wire and a corner wire exchanged.")
TWO_CORES = _variant("b.core(SN_WIRE)", "b.core(SN_WIRE)\n    b.core(SN_WIRE)", "the core called twice.")
# garbage that is a function of a conserved corner spin may stay on a spare wire while the core runs ...
COPY_CORNER = _variant(_MID, "    b.cx(SN_WIRE[4], spare)\n    b.core(SN_WIRE)\n    b.cx(SN_WIRE[4], spare)\n",
                       "copy of the corner bit [floor J_0 >= 1] kept on a spare wire during the core.")
# ... garbage that is a function of a link spin may not (the core changes the link spins)
COPY_LINK = _variant(_MID, "    b.cx(SN_WIRE[0], spare)\n    b.core(SN_WIRE)\n    b.cx(SN_WIRE[0], spare)\n",
                     "copy of the link bit [j_b >= 1/2] kept on a spare wire during the core.")
BAD_IMPORT = WRAP.replace("from su2plaq.j1.kswrap.builder import Builder", "import os\nfrom su2plaq.j1.kswrap.builder import Builder")
FORBIDDEN_PROJECT_IMPORT = WRAP.replace("from su2plaq.j1.kswrap.builder import Builder",
                                        "from su2plaq.j1 import kslink_circuits\nfrom su2plaq.j1.kswrap.builder import Builder")
assert BAD_IMPORT != WRAP and FORBIDDEN_PROJECT_IMPORT != WRAP

NATIVE_UE = '''"""SUMMARY: native electric layer on the 2j fields, no core and no basis change: j (j + 1) = 3/4 on the low and 5/4 on the high thermometer bit.

"""
FAMILY = "test"
PARENT = None

from su2plaq.j1.kswrap.builder import Builder


def build(spec):
    b = Builder(spec)
    for l in range(4):
        b.p(-0.75 * spec.alpha, 3 * l)
        b.p(-1.25 * spec.alpha, 12 + 3 * l)
    return b
'''
