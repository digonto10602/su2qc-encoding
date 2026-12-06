"""The measured rotation split of the KS-link headline (audit 318 N13(b); audit 317 N3).  Own file: the scratch fixture of
test_crosscheck_j1_report_unit.py patches the evaluator for its whole module."""
from __future__ import annotations

import pathlib

import pytest

from su2plaq.crosscheck import j1_report as R

REPO = pathlib.Path(__file__).resolve().parents[2]


@pytest.mark.slow
def test_measure_rotation_split_of_the_kslink_headline_reproduces_the_audit_317_n3_split():
    """433 synthesised rotations = 321 linear + 112 constant, plus 16 constants that are exact Clifford+T (449 parameters); about 14 s."""
    out = R.measure_rotation_split(REPO, "kslink_j1")
    assert {k: out[k] for k in ("n_params", "linear", "constant_synthesised", "constant_exact", "linear_exact", "idle")} == \
        {"n_params": 449, "linear": 321, "constant_synthesised": 112, "constant_exact": 16, "linear_exact": 0, "idle": 0}
    h = R._headline_cell(REPO, "kslink_j1")
    assert out["linear"] + out["constant_synthesised"] == h["n_rot"] == 433 and out["constant_synthesised"] + out["constant_exact"] == h["n_const"] == 128
