"""Program texts for the M15 tests (LOCKED).  `WRAP` is the reference wrap written by the planner from the description of the M14
transcoder in docs/METHODS.md §14.11 (it shares no code with `su2plaq.j1.wrap.loop.SEED_PROGRAM`); the variants are made from it
by exact text replacement (asserted)."""

HEAD = '''"""SUMMARY: {summary}

"""
FAMILY = "test"
PARENT = None

from su2plaq.j1.wrap.builder import Builder

SN_WIRE = tuple([3 * c for c in range(4)] + [3 * c + 1 for c in range(4)] + [12 + 3 * c for c in range(4)] + [12 + 3 * c + 1 for c in range(4)])
SPARE = tuple([3 * c + 2 for c in range(4)] + [12 + 3 * c + 2 for c in range(4)])


def transcoder(g):
    ops = []
    for c in range(4):
        x1, y1, z1, x2, y2, z2 = 3 * c, 3 * c + 1, 3 * c + 2, 12 + 3 * c, 12 + 3 * c + 1, 12 + 3 * c + 2
        ops += [("ccx", x1, z1, z2), ("cx", x1, z1), ("ccx", x1, z2, z1), ("cx", x2, z2),
                ("ccx", y1, x1, x2), ("cx", y1, x1), ("ccx", y1, x2, x1), ("cx", y2, x2),
                ("x", z1), ("x", z2), ("cx", x2, x1), ("rccx", x1, z1, g), ("rccx", x2, z2, g),
                ("ccx", g, y2, y1), ("cx", g, y1), ("ccx", g, y1, y2),
                ("rccx", x2, z2, g), ("rccx", x1, z1, g), ("cx", x2, x1), ("x", z2), ("x", z1),
                ("x", x1), ("ccx", x1, z2, y1), ("x", x1)]
    ops += [("cx", 3 * ((c - 1) % 4), 3 * c + 2) for c in range(4)] + [("cx", 12 + 3 * ((c - 1) % 4), 12 + 3 * c + 2) for c in range(4)]
    return ops

'''

BODY = '''
def build(spec):
    b = Builder(spec)
    g = b.alloc(1, "transcoder")[0]
    ops = transcoder(g)
    for name, *w in ops:
        getattr(b, name)(*w)
    # BEFORE CORE
    b.core(SN_WIRE)
    # AFTER CORE
    for name, *w in reversed(ops):
        getattr(b, name)(*w)
    b.free([g])
    return b
'''

WRAP = HEAD.format(summary="reference wrap: M14 transcoder, pinned core, inverse transcoder.") + BODY


def _variant(old: str, new: str, summary: str) -> str:
    assert BODY.count(old) == 1
    return HEAD.format(summary=summary) + BODY.replace(old, new)


NO_INVERSE = _variant("    for name, *w in reversed(ops):\n        getattr(b, name)(*w)\n", "", "transcoder and core without the inverse transcoder.")
WRONG_WIRES = _variant("b.core(SN_WIRE)", "b.core((SN_WIRE[4], SN_WIRE[0]) + SN_WIRE[1:4] + SN_WIRE[5:])", "core with a link wire and a corner wire exchanged.")
TWO_CORES = _variant("b.core(SN_WIRE)", "b.core(SN_WIRE)\n    b.core(SN_WIRE)", "the core applied twice.")
# garbage that is a function of a conserved corner spin may stay on a spare wire while the core runs ...
COPY_CORNER = _variant("    # BEFORE CORE\n    b.core(SN_WIRE)\n    # AFTER CORE\n",
                       "    b.cx(SN_WIRE[4], SPARE[0])\n    b.core(SN_WIRE)\n    b.cx(SN_WIRE[4], SPARE[0])\n", "copy of the corner bit [floor J_0 >= 1] kept on a spare wire during the core.")
# ... garbage that is a function of a link spin may not (the core changes the link spins)
COPY_LINK = _variant("    # BEFORE CORE\n    b.core(SN_WIRE)\n    # AFTER CORE\n",
                     "    b.cx(SN_WIRE[0], SPARE[0])\n    b.core(SN_WIRE)\n    b.cx(SN_WIRE[0], SPARE[0])\n", "copy of the link bit [j_b >= 1/2] kept on a spare wire during the core.")
BAD_IMPORT = WRAP.replace("from su2plaq.j1.wrap.builder import Builder", "import os\nfrom su2plaq.j1.wrap.builder import Builder")
FORBIDDEN_PROJECT_IMPORT = WRAP.replace("from su2plaq.j1.wrap.builder import Builder",
                                        "from su2plaq.j1 import lsh_circuits\nfrom su2plaq.j1.wrap.builder import Builder")

NATIVE_UE = '''"""SUMMARY: native electric layer in loop numbers, no core: link n(c) has j (j + 1) = 3/4 (a1 + b1) + 5/4 (a2 + b2) + 1/2 a1 b1 on the thermometer bits of l_pn and l_nv.

"""
FAMILY = "test"
PARENT = None

from su2plaq.j1.wrap.builder import Builder


def build(spec):
    b = Builder(spec)
    for c in range(4):
        a1, b1, a2, b2 = 3 * c, 3 * c + 1, 12 + 3 * c, 12 + 3 * c + 1
        b.p(-0.75 * spec.alpha, a1)
        b.p(-0.75 * spec.alpha, b1)
        b.p(-1.25 * spec.alpha, a2)
        b.p(-1.25 * spec.alpha, b2)
        b.cp(-0.5 * spec.alpha, a1, b1)
    return b
'''
