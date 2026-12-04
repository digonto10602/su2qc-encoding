"""Evaluation of a KS-link wrap program (prompts/505 sections 3, 4).  STUB (step 17.0): implemented in step 17.5."""
from __future__ import annotations

ALLOWED_PROJECT_IMPORTS = {"su2plaq.j1.kswrap.oracle", "su2plaq.j1.kswrap.builder"}


def scan_source(source: str) -> dict:
    raise NotImplementedError("kswrap.evaluate.scan_source: step 17.5")


def evaluate_circuit(qc, spec, mode="full", alt_circuits=None, *, cores=None, core_calls=None, **kw):
    raise NotImplementedError("kswrap.evaluate.evaluate_circuit: step 17.5")


def build_circuits(source: bytes, specs, core_source: bytes, timeout=120.0):
    raise NotImplementedError("kswrap.evaluate.build_circuits: step 17.5")


def evaluate_program(path, spec, mode="full", *, core):
    raise NotImplementedError("kswrap.evaluate.evaluate_program: step 17.5")
