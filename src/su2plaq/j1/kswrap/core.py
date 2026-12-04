"""The pinned core of the KS-link wrap loop (prompts/505 section 4).  STUB (step 17.0): implemented in step 17.4 (pin in step 17.7)."""
from __future__ import annotations

from su2plaq.j1.wrap.core import core_circuits, sha256, strip_outer  # noqa: F401  (re-exported, not re-implemented)

PIN_FILE = "compress/specs/kslink_j1-core.json"


def choose(root=None) -> dict:
    raise NotImplementedError("kswrap.core.choose: step 17.4")


def pin(root=None, require_tag=True) -> dict:
    raise NotImplementedError("kswrap.core.pin: step 17.4")


def pinned(root=None) -> dict:
    raise NotImplementedError("kswrap.core.pinned: step 17.4")


def core_verdict(qc, spec):
    raise NotImplementedError("kswrap.core.core_verdict: step 17.4")
