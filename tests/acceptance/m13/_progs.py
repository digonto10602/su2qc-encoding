"""Small proposer-style programs used by the M13 acceptance tests (LOCKED; text only, no project imports here).

Each is a complete program for the j_max = 1 loop (prompts/501 §2.4, §6): docstring `SUMMARY:`, FAMILY, PARENT, `build(spec)`.
They implement the ELECTRIC layer (kind "UE": eight phase gates, two rotations per inner link,
j (j + 1) = 3/4 [j >= 1/2] + 5/4 [j = 1]) so that the machinery (worker, sandbox, archive, robust key, headline) is tested in
seconds; the step itself is tested with the general seed program (slow tests)."""

HEAD = '''"""SUMMARY: {summary}

"""
FAMILY = "{family}"
PARENT = None

import math

from su2plaq.j1.compress.builder import Builder


def build(spec):
    b = Builder(spec)
'''

# exact, angle-linear: 0 CX, 8 rotations
UE_LINEAR = HEAD.format(summary="electric layer, eight phases.", family="T1") + '''    for l in range(4):
        b.p(-0.75 * spec.alpha, l)
        b.p(-1.25 * spec.alpha, b.reg("link_hi")[l])
    return b
'''

# exact at every angle, but each angle carries the constant -pi/4 compensated by a T gate: rho = 1, T_fixed = 8
UE_OFFSET = HEAD.format(summary="electric layer with constant angle offsets compensated by T gates.", family="T2") + '''    for l in range(4):
        for q, c in ((l, -0.75), (8 + l, -1.25)):
            b.p(c * spec.alpha - math.pi / 4, q)
            b.t(q)
    return b
'''

# exact, angle-linear, two wasted CX
UE_CX = HEAD.format(summary="electric layer plus a cancelling CX pair.", family="T3") + '''    b.cx(0, 1)
    b.cx(0, 1)
    for l in range(4):
        b.p(-0.75 * spec.alpha, l)
        b.p(-1.25 * spec.alpha, 8 + l)
    return b
'''

# exact, but the gate skeleton depends on the angle (an extra identity pair when alpha > 1): invalid in full mode
UE_SKELETON = HEAD.format(summary="electric layer whose skeleton depends on alpha.", family="T4") + '''    for l in range(4):
        b.p(-0.75 * spec.alpha, l)
        b.p(-1.25 * spec.alpha, 8 + l)
    if spec.alpha > 1.0:
        b.x(0)
        b.x(0)
    return b
'''

# wrong sign of the phases
UE_WRONG = HEAD.format(summary="electric layer with the wrong sign.", family="T5") + '''    for l in range(4):
        b.p(+0.75 * spec.alpha, l)
        b.p(+1.25 * spec.alpha, 8 + l)
    return b
'''

# uses the oracle (an allowed import): the eight weights are fitted from the electric energies of the 650 codes
UE_ORACLE = '''"""SUMMARY: electric layer, weights fitted from the oracle.

DISCOVERY: j (j + 1) is linear in the two thermometer bits of a link.
"""
FAMILY = "T6"
PARENT = None

import numpy as np

from su2plaq.j1.compress import oracle
from su2plaq.j1.compress.builder import Builder

QUBITS = (0, 1, 2, 3, 8, 9, 10, 11)


def build(spec):
    b = Builder(spec)
    codes = np.asarray(oracle.codes(spec))
    X = np.array([[(int(c) >> q) & 1 for q in QUBITS] for c in codes], dtype=float)
    w = np.linalg.lstsq(X, oracle.electric_energies(spec), rcond=None)[0]
    for q, c in zip(QUBITS, w):
        b.p(-float(c) * spec.alpha, q)
    return b
'''

# valid circuit, but PARENT names no archive entry: rejected by the round without evaluation (lineage rule)
UE_ORPHAN = UE_LINEAR.replace('FAMILY = "T1"', 'FAMILY = "T7"').replace("PARENT = None", 'PARENT = "r00-nope-001"')

BAD = {
    "import_os": UE_LINEAR.replace("import math", "import os"),
    "import_production_circuits": UE_LINEAR.replace("import math", "from su2plaq.j1 import spinnet_circuits"),
    "import_shared_builder": UE_LINEAR.replace("from su2plaq.j1.compress.builder import Builder", "from su2plaq.compress.builder import Builder"),
    "import_exact": UE_LINEAR.replace("import math", "import su2plaq.j1.exact"),
    "relative_import": UE_LINEAR.replace("import math", "from . import x"),
    "open_call": UE_LINEAR.replace("    return b\n", "    open('x', 'w')\n    return b\n"),
    "no_summary": UE_LINEAR.replace("SUMMARY:", "NOTES:"),
    "no_family": UE_LINEAR.replace('FAMILY = "T1"\n', ""),
}
RUNTIME_BAD = {
    "returns_circuit": UE_LINEAR.replace("    return b\n", "    return b.circuit()\n"),
    "raises": UE_LINEAR.replace("    return b\n", "    raise RuntimeError('boom')\n"),
}
