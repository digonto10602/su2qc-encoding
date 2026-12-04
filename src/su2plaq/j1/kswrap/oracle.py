"""Oracle for KS-link wrap programs (prompts/505 section 4).  STUB (step 17.0): implemented in step 17.4."""
from __future__ import annotations


def labels(spec):
    raise NotImplementedError("kswrap.oracle.labels: step 17.4")


def codes(spec):
    raise NotImplementedError("kswrap.oracle.codes: step 17.4")


def core_codes(spec):
    raise NotImplementedError("kswrap.oracle.core_codes: step 17.4")


def corner_spins(spec):
    raise NotImplementedError("kswrap.oracle.corner_spins: step 17.4")


def target(spec):
    raise NotImplementedError("kswrap.oracle.target: step 17.4")


def link_states() -> tuple:
    raise NotImplementedError("kswrap.oracle.link_states: step 17.4")


def corner_geometry() -> dict:
    raise NotImplementedError("kswrap.oracle.corner_geometry: step 17.4")


def corner_cg(c) -> tuple:
    raise NotImplementedError("kswrap.oracle.corner_cg: step 17.4")


def reference_basis_change() -> dict:
    raise NotImplementedError("kswrap.oracle.reference_basis_change: step 17.4")
