"""Task specification of the KS-link wrap loop (prompts/505 section 4).  STUB (step 17.0): implemented in step 17.3."""
from __future__ import annotations

from dataclasses import dataclass

from su2plaq.encodings.base import ALT_ANGLES


@dataclass
class KSWrapSpec:
    encoding: str
    kind: str
    alpha: float
    beta: float
    sigma: int | None = None
    core_sha256: str = ""
    alt_angles: tuple = ALT_ANGLES
    tol_err: float = 1e-10
    tol_gauss: float = 1e-10
    eps: float = 1e-6
    eval_budget_s: float = 300.0
    support_cap: int = 5_000_000
    max_qubits: int | None = None
    cell_k: int = 8
    trial_seed: int = 0

    def to_dict(self):
        raise NotImplementedError("KSWrapSpec.to_dict: step 17.3")

    def sha256(self):
        raise NotImplementedError("KSWrapSpec.sha256: step 17.3")

    def with_angles(self, a, b):
        raise NotImplementedError("KSWrapSpec.with_angles: step 17.3")

    def peak_qubit_cap(self):
        raise NotImplementedError("KSWrapSpec.peak_qubit_cap: step 17.3")

    def core_spec(self):
        raise NotImplementedError("KSWrapSpec.core_spec: step 17.3")


def default_spec(encoding="kslink_j1", kind="step", sigma=None, core_sha256=""):
    raise NotImplementedError("kswrap.spec.default_spec: step 17.3")
