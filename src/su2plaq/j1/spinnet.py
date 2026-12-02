"""Spin-network register at j_max = 1 (docs/METHODS.md §14.4; prompts/500 §3.3, step 12.4).

Thermometer code, two qubits per label.  Data d[0..15]: d[l] = [j_l >= 1/2], d[8+l] = [j_l = 1] (l = b, r, t, l);
d[4+c] = [floor(J_c) >= 1], d[12+c] = [floor(J_c) = 2].  Outer o[0..15]: o[k] = [j_ok >= 1/2], o[8+k] = [j_ok = 1].
A physical state is one 32-bit computational-basis code (data bits 0-15, outer bits 16-31)."""
from __future__ import annotations
import math
import numpy as np
from su2plaq.encodings.base import Layout
from su2plaq.exact import spinnet as sn
from su2plaq.j1 import exact


def _code(label) -> int:
    js, Js = label
    code = 0
    for l, j in enumerate(js[:4]):
        code |= int(j >= 0.5) << l | int(j == 1.0) << (8 + l)
    for c, J in enumerate(Js):
        f = int(math.floor(J + 1e-9)); code |= int(f >= 1) << (4 + c) | int(f == 2) << (12 + c)
    for k, j in enumerate(js[4:]):
        code |= int(j >= 0.5) << (16 + k) | int(j == 1.0) << (24 + k)
    return code


class SpinNetJ1:
    name, jmax, n_data, n_outer = "spinnet_j1", 1.0, 16, 16

    def __init__(self):
        self._labels = sn.inner_labels(1.0)
        self._codes = np.array([_code(l) for l in self._labels], dtype=np.int64)
        self._inv = {int(c): l for c, l in zip(self._codes, self._labels)}
        self._phys = None

    def inner_labels(self): return list(self._labels)
    def inner_codes(self): return self._codes.copy()
    def code_of_label(self, label): return _code(label)
    def label_of_code(self, code): return self._inv.get(int(code))
    def full_labels(self): return sn.labels(None, 1.0)
    def physical_codes(self):
        if self._phys is None:
            self._phys = np.array([_code(l) for l in self.full_labels()], dtype=np.int64)
        return self._phys.copy()
    def inner_target(self, kind, alpha=None, beta=None, sigma=None): return exact.inner_target(kind, alpha, beta, sigma)
    def layout_of(self, qc) -> Layout:
        regs = {r.name: [qc.find_bit(q).index for q in r] for r in qc.qregs}
        if "d" not in regs or len(regs["d"]) != 16: raise ValueError("register d[16] required")
        outer = regs.get("o", [])
        if outer and len(outer) != 16: raise ValueError("register o must have 16 qubits")
        used = set(regs["d"]) | set(outer)
        return Layout(regs["d"], outer, [q for q in range(qc.num_qubits) if q not in used])
