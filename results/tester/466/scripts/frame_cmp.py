import sys, json, itertools, numpy as np, scipy.sparse as sp
from su2plaq.j1 import kslink_evaluate as ke
from su2plaq.su2.algebra import clebsch_gordan as pcg, m_values
from tests.acceptance.m12 import _ref as R12
from tests.acceptance.m16 import _util as U, _ref as R16
# 1. production CG vs sympy on every admissible entry
mx, n = 0.0, 0
for a, b in itertools.product(R12.SPINS, repeat=2):
    for J in [x/2 for x in range(5)]:
        if not R12.triangle(a, b, J): continue
        for M in m_values(J):
            for mu in m_values(a):
                mv = M - mu
                if abs(mv) > b + 1e-9: continue
                mx = max(mx, abs(pcg(a, mu, b, mv, J, M) - R12.cg(a, mu, b, mv, J, M))); n += 1
print("CG production vs sympy: entries", n, "max abs diff", mx)
# 2. production frame_table vs lock frame (sympy based)
fr = U.frame()
rr, rc, rv = ke.frame_table()
Tprod = sp.csr_matrix((rv, (rr, rc)), shape=(1 << 28, 38416))
Tlock = sp.csr_matrix((fr.T.tocoo().data, (fr.row_code[fr.T.tocoo().row], fr.T.tocoo().col)), shape=(1 << 28, 38416))
d = abs(Tprod - Tlock).max()
print("frame_table vs locked sympy frame: nnz", Tprod.nnz, Tlock.nnz, "max abs diff", d)
json.dump(dict(cg_entries=n, cg_maxdiff=mx, frame_nnz_prod=int(Tprod.nnz), frame_nnz_lock=int(Tlock.nnz), frame_maxdiff=float(d)), open(sys.argv[1], "w"))
