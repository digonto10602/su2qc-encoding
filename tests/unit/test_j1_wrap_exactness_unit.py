"""Unit tests for METHODS §14.13(c) (audit 316 N1, N3): the Gauss-law identity sum_c Y_c = sum_c J_c on the 650 inner codes of `lsh_j1`, and the
exactness rule of a wrap (pre phase / garbage constant on the support of the target) checked through the production evaluator with the
stand-in core (the general M13 spin-network program), class factor 0, nominal angles.  Small: each evaluation is one class factor."""
import hashlib
import pathlib

import numpy as np
import pytest

from su2plaq.j1 import lsh
from su2plaq.j1.compress.seeds import GENERAL_PROGRAM
from su2plaq.j1.wrap import evaluate as WE
from su2plaq.j1.wrap import oracle as WO
from su2plaq.j1.wrap import spec as WS
from tests.acceptance.m15 import _progs

ENC = "lsh_j1"


# ------------------------------------------------------------------------------------------------ N1: the Gauss-law identity
def _spec_ue():
    return WS.default_spec(ENC, "UE", None, core_sha256="0" * 64)


def test_sum_y_equals_sum_j_on_all_650_inner_codes():
    """With (X, Y, Z) = (l_pn, l_nv, l_vp) = (l12, l23, l31) of the in site of corner c: N_p = Z + X, N_n = X + Y, N_v = Y + Z = 2 J_c and the
    Abelian Gauss law N_n(c) = N_p(c+1).  Summing the law gives sum Y = sum Z, hence sum_c 2 J_c = sum_c (Y_c + Z_c) = 2 sum_c Y_c, i.e.
    sum_c Y_c = sum_c J_c exactly (an integer although single J_c are half-integers), and G = sum_c [Y_c = 1] = sum_c Y_c mod 2 = sum_c J_c mod 2."""
    spec = _spec_ue()
    codes = WO.codes(spec)
    two_j = WO.corner_spins(spec)                                       # (650, 4) array of 2 J_c from the labels (not from the register)
    assert len(codes) == 650 and two_j.shape == (650, 4)
    n_half = 0
    for k, code in enumerate(codes):
        sites = lsh._unpack_sites(int(code), 0)
        assert sites is not None
        X, Y, Z = (np.array([sites[c][i] for c in range(4)]) for i in range(3))
        n_p, n_n, n_v = Z + X, X + Y, Y + Z
        assert np.array_equal(n_n, np.roll(n_p, -1)), "AGL N_n(c) = N_p(c+1)"
        assert np.array_equal(n_v, two_j[k]), "register decodes to the label's corner spins: N_v(c) = 2 J_c"
        assert Y.sum() == Z.sum() and 2 * Y.sum() == two_j[k].sum()      # sum Y = sum Z;  sum 2J = 2 sum Y  (exact, not only mod 2)
        assert two_j[k].sum() % 2 == 0                                   # sum_c 2 J_c even, so sum_c J_c is an integer
        assert int((Y == 1).sum()) % 2 == int(two_j[k].sum() // 2) % 2   # G = sum_c [Y_c = 1] = sum_c J_c  (mod 2)
        n_half += int((two_j[k] % 2).any())
    assert n_half > 0                                                    # single J_c are half-integers on some codes: the statement is about the sum


def test_gauss_parity_g_is_a_function_of_the_corner_spins():
    """G is read off the register bits ([Y_c = 1] = d[3c+1] xor d[12+3c+1]) and equals sum_c J_c mod 2 (a function of the J_c only)."""
    spec = _spec_ue()
    codes = np.asarray(WO.codes(spec))
    two_j = WO.corner_spins(spec)
    g = np.zeros(len(codes), dtype=np.int64)
    for c in range(4):
        g ^= ((codes >> (3 * c + 1)) & 1) ^ ((codes >> (12 + 3 * c + 1)) & 1)
    assert np.array_equal(g, (two_j.sum(axis=1) // 2) % 2)
    seen = {}
    for key, val in zip(map(tuple, two_j), g):
        assert seen.setdefault(key, val) == val


# ------------------------------------------------------------------------------------------------ N3: phase / garbage variants
@pytest.fixture(scope="module")
def core_file(tmp_path_factory):
    f = tmp_path_factory.mktemp("core") / "core-general.py"
    f.write_text(GENERAL_PROGRAM)
    return f


def _run(tmp_path, core, before, after, spec_kw=None):
    """Reference wrap of tests/acceptance/m15/_progs.py with `before` gate text placed just before the core call and `after` just after it."""
    text = _progs.WRAP
    old = "    # BEFORE CORE\n    b.core(SN_WIRE)\n    # AFTER CORE\n"
    assert text.count(old) == 1
    text = text.replace(old, before + "    b.core(SN_WIRE)\n" + after)
    prog = tmp_path / "prog.py"
    prog.write_text(text)
    sp = WS.default_spec(ENC, "class", 0, core_sha256=hashlib.sha256(pathlib.Path(core).read_bytes()).hexdigest())
    return WE.evaluate_program(prog, sp, "trial", core=core)


LINK = "SN_WIRE[0]"            # link low bit 0: [j_b >= 1/2], changed by the core
CORNER = "SN_WIRE[4]"          # corner low bit 0: [floor J_0 >= 1], conserved by every class factor
SPARE = "SPARE[0]"


def test_reference_wrap_is_valid_with_the_stand_in_core(tmp_path, core_file):
    r = _run(tmp_path, core_file, "", "")
    assert r.valid and r.reason == "ok" and r.verdict.total_error <= 1e-10


def test_a_link_dependent_phase_undone_after_the_core_is_invalid(tmp_path, core_file):
    """S on a link wire before the core, S^dagger after: the phase depends on the link spin before the core, the undo on the link spin after
    it; the core changes link spins, so the two do not cancel."""
    r = _run(tmp_path, core_file, f"    b.s({LINK})\n", f"    b.sdg({LINK})\n")
    assert not r.valid and r.verdict is not None and r.verdict.total_error > 1e-3


def test_a_corner_dependent_phase_undone_after_the_core_is_valid(tmp_path, core_file):
    """The same on a corner wire: J_c is conserved by the class factor, so the phase cancels (one global phase fit is still fine)."""
    r = _run(tmp_path, core_file, f"    b.s({CORNER})\n", f"    b.sdg({CORNER})\n")
    assert r.valid and r.reason == "ok" and r.verdict.total_error <= 1e-10


def test_a_corner_dependent_phase_after_the_core_only_is_invalid(tmp_path, core_file):
    """S on a corner wire after the core with nothing before: the output has the phase i^[floor J_0 >= 1], not a global phase; the evaluator
    fits ONE phase for the whole 650 x 650 block (not one per J sector), so this is an error of order one (the stand-in target is the true class
    factor, which has no such phase)."""
    r = _run(tmp_path, core_file, "", f"    b.s({CORNER})\n")
    assert not r.valid and r.verdict is not None and r.verdict.total_error > 1e-3


def test_a_link_bit_copied_to_a_garbage_wire_across_the_core_is_invalid(tmp_path, core_file):
    """A link bit XOR-ed into a spare (garbage) wire before the core and again after it: the garbage is not restored."""
    r = _run(tmp_path, core_file, f"    b.cx({LINK}, {SPARE})\n", f"    b.cx({LINK}, {SPARE})\n")
    assert not r.valid and r.verdict is not None and r.verdict.total_error > 1e-3


def test_a_corner_bit_copied_to_a_garbage_wire_across_the_core_is_valid(tmp_path, core_file):
    r = _run(tmp_path, core_file, f"    b.cx({CORNER}, {SPARE})\n", f"    b.cx({CORNER}, {SPARE})\n")
    assert r.valid and r.reason == "ok" and r.verdict.total_error <= 1e-10
