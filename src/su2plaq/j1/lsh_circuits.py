"""LSH circuits at j_max = 1 (prompts/502 §3.4-3.5, steps 14.4-14.7).  Stubs: filled in by steps 14.4-14.7."""
from __future__ import annotations

from qiskit import QuantumCircuit

SN_WIRE: tuple = ()      # step 14.4: spin-network bit s -> LSH data wire SN_WIRE[s]


def transcoder(inverse: bool = False, with_outer: bool = False) -> QuantumCircuit:
    raise NotImplementedError("step 14.4")


def wrap_spinnet(sn_qc: QuantumCircuit, with_outer: bool = False) -> QuantumCircuit:
    raise NotImplementedError("step 14.6")


def build_UE(alpha: float, with_outer: bool = False, include_outer_electric: bool = False) -> QuantumCircuit:
    raise NotImplementedError("step 14.5")


def build_class(sigma, beta: float, with_outer: bool = False) -> QuantumCircuit:
    raise NotImplementedError("step 14.6")


def build_UB(beta: float, with_outer: bool = False) -> QuantumCircuit:
    raise NotImplementedError("step 14.7")


def build_step(alpha: float, beta: float, with_outer: bool = False) -> QuantumCircuit:
    raise NotImplementedError("step 14.7")
