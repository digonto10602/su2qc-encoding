"""SUMMARY: the pinned spin-network core between the M16 basis change (Clebsch-Gordan transform at the four corners: adder, slot index, controlled rotations, frame code; 243 CX per corner) and its gate-for-gate inverse (reference wrap).

"""
FAMILY = "seed"
PARENT = None

from su2plaq.j1.kswrap import oracle
from su2plaq.j1.kswrap.builder import Builder


def emit(b, ops, wire):
    for op in ops:
        if op[0] == "rz":
            b.rz(op[1], wire[op[2]])
        else:
            getattr(b, op[0])(*[wire[w] for w in op[1:]])


def inverse(ops):
    inv = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}
    return [("rz", -op[1], op[2]) if op[0] == "rz" else (inv.get(op[0], op[0]),) + tuple(op[1:]) for op in reversed(ops)]


def build(spec):
    b = Builder(spec)
    ref = oracle.reference_basis_change()          # gate list on wires 0..23 data, 24..27 frame ancillas, 28..40 scratch ancillas
    frame = b.alloc(ref["n_frame"], "frame")       # hold kappa_c = J_c - M_c (top bit) while the core runs
    scratch = b.alloc(ref["n_scratch"], "scratch")
    wire = list(range(24)) + frame + scratch
    emit(b, ref["ops"], wire)
    b.free(scratch)                                # clean again: the core may reuse them
    b.core(ref["sn_wire"])
    scratch = b.alloc(ref["n_scratch"], "scratch")
    emit(b, inverse(ref["ops"]), list(range(24)) + frame + scratch)
    b.free(scratch)
    b.free(frame)
    return b
