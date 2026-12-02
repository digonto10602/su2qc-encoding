"""STUB (step 13.0): constants of prompts/501 §9; functions replaced in steps 13.2 (split_error, HEADLINE_RULE_SECTION), 13.4-13.7."""
from __future__ import annotations

from pathlib import Path

ENC, KIND = "spinnet_j1", "step"
SEED_LABELS = ("general", "general+polish")
EXTERNAL_LABELS = ("qiskit_l3",)
L3_SEED, L3_WINDOW = 12345, 32
L3_EVAL_BUDGET_S = 3600.0
STOP_MAX_ROUNDS, STOP_NO_GAIN_ROUNDS, STOP_MAX_SESSIONS = 8, 3, 20
T_NOISE_PER_ROTATION, N_ANGLE_PAIRS = 1, 20
HEADLINE_RULE_SECTION = (
    "## Headline rule\n\n"
    "The archive key counts T at the nominal angle pair. The number reported for this loop (the headline) is the valid entry with the smallest "
    "robust key (CX, T summed over 20 fixed random angle pairs, angle-linear first, depth_CT summed over the same pairs, qubits). A rewrite "
    "that only shifts rotation angles by constants to shorten the synthesis words at the nominal pair does not improve the headline; an "
    "angle with a constant term is ranked behind an otherwise equal angle-linear program. Every headline is reported together with the "
    "split error of the target.\n")
BRIEF_NOTE: str = ""


def spec(kind=KIND, sigma=None, encoding=ENC):
    raise NotImplementedError


def split_error(beta: float) -> float:
    """||U_B(beta) - exp(-i beta H_B)||_2 on the inner labels: the distance of the class-product magnetic layer from the exact exponential
    (METHODS 14.10).  A property of the target, not of any circuit."""
    import numpy as np

    from su2plaq.j1 import exact

    return float(np.linalg.norm(exact.inner_target("UB", beta=beta) - exact.inner_target("UBexact", beta=beta), 2))


def general_program_path(root=None) -> Path:
    raise NotImplementedError


def external_l3(sp, verify=True) -> dict:
    raise NotImplementedError


def run_round(round, evaluate=True, dry_run=False, root=None, proposals=None, kind=KIND, external=False) -> dict:
    raise NotImplementedError


def seed_round(root=None, dry_run=False, external=True) -> dict:
    raise NotImplementedError


def robust_metrics(kind, program_path, root=None, encoding=ENC) -> dict:
    raise NotImplementedError


def headline(kind=KIND, root=None, refresh=False, encoding=ENC) -> dict:
    raise NotImplementedError


def stop_key(rec) -> tuple:
    raise NotImplementedError


def improves(new, old) -> bool:
    raise NotImplementedError


def stop_state(root=None) -> dict:
    raise NotImplementedError


def write_structure(root=None) -> Path:
    raise NotImplementedError


def make_ideation_brief(root=None) -> Path:
    raise NotImplementedError


def make_brief(round, family, root=None) -> Path:
    raise NotImplementedError


def main(argv=None) -> int:
    raise NotImplementedError
