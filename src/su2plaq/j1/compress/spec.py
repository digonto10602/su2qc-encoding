"""Task specification of the j_max = 1 compression loop (prompts/501 §2.3).  A dataclass of its own (kind "class" and `sigma` do not exist in
the shared TaskSpec); attribute names follow the shared one so that `compress.metrics.metrics(qc, spec)` works unchanged."""
from __future__ import annotations

import dataclasses
import hashlib
import json
from dataclasses import dataclass

from su2plaq.encodings.base import ALT_ANGLES
from su2plaq.j1.compress import registry

KINDS = ("step", "UB", "UE", "class")


@dataclass
class J1Spec:
    encoding: str
    kind: str
    alpha: float
    beta: float
    sigma: int | None = None         # class index s = s_b + 2 s_r + 4 s_t + 8 s_l (kind "class" only)
    alt_angles: tuple = ALT_ANGLES
    tol_err: float = 1e-10
    tol_gauss: float = 1e-10
    eps: float = 1e-6
    eval_budget_s: float = 300.0
    support_cap: int = 5_000_000
    max_qubits: int | None = None
    cell_k: int = 8
    trial_seed: int = 0

    def __post_init__(self):
        registry.info(self.encoding)
        if self.kind not in KINDS:
            raise ValueError(f"kind must be one of {KINDS}, got {self.kind!r}")
        if self.kind == "class":
            if isinstance(self.sigma, bool) or not isinstance(self.sigma, int) or not 0 <= self.sigma < 16:
                raise ValueError("kind 'class' needs sigma = 0..15")
        elif self.sigma is not None:
            raise ValueError("sigma is only allowed with kind 'class'")
        self.alt_angles = tuple(tuple(float(x) for x in p) for p in self.alt_angles)

    def to_dict(self) -> dict:
        return dataclasses.asdict(self)

    def sha256(self) -> str:
        return hashlib.sha256(json.dumps(self.to_dict(), sort_keys=True, default=repr).encode()).hexdigest()

    def with_angles(self, alpha: float, beta: float) -> "J1Spec":
        return dataclasses.replace(self, alpha=float(alpha), beta=float(beta))

    def peak_qubit_cap(self) -> int:
        return self.max_qubits if self.max_qubits is not None else registry.info(self.encoding).max_qubits

    def render(self) -> str:
        from su2plaq.j1.compress import render

        return render.spec_text(self)


def default_spec(encoding: str = "spinnet_j1", kind: str = "step", sigma: int | None = None) -> J1Spec:
    a, b = registry.info(encoding).nominal
    return J1Spec(encoding=encoding, kind=kind, alpha=a, beta=b, sigma=sigma)
