"""Layered verification of KS-link circuits at j_max = 1 (prompts/503 §3.4, §5; docs/METHODS.md §14.12).  STUB (step 16.0)."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class LayeredVerdict:
    ok: bool
    reason: str
    method: str
    total_error: float
    basis_error: float
    core_error: float
    core: object
    n_inputs: int = 38416
    n_core_inputs: int = 650
    gauss_bound: float = 0.0
    certified: bool = True
    engine: str = "sparse"
    tolerances: dict = field(default_factory=dict)
    extra: dict = field(default_factory=dict)


def basis_change_error(qc=None, chunk=4096) -> dict:
    raise NotImplementedError


def split_layers(qc):
    raise NotImplementedError


def evaluate_kslink(qc, target, *, tol_err=1e-10, tol_gauss=None, prune_fraction=None, cap=5_000_000):
    raise NotImplementedError
