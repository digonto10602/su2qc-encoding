"""Registry of the KS-link wrap loop (prompts/505 section 4).  STUB (step 17.0): implemented in step 17.3."""
from __future__ import annotations

from dataclasses import dataclass

KSWRAP_FILES = ("registry.py", "spec.py", "core.py", "builder.py", "oracle.py", "compose.py", "evaluate.py", "robust.py")


@dataclass(frozen=True)
class KSWrapInfo:
    name: str
    factory: str = "su2plaq.j1.kslink:KSLinkJ1"
    core_encoding: str = "spinnet_j1"
    kinds: tuple = ("step", "UB", "UE", "class")
    loop_kind: str = "step"
    evaluator_files: tuple = ()
    registers: tuple = ()
    max_qubits: int = 62
    nominal: tuple = (0.37, 0.61)


def names() -> tuple:
    raise NotImplementedError("kswrap.registry.names: step 17.3")


def info(name):
    raise NotImplementedError("kswrap.registry.info: step 17.3")


def get(name):
    raise NotImplementedError("kswrap.registry.get: step 17.3")


def evaluator_files(name) -> list:
    raise NotImplementedError("kswrap.registry.evaluator_files: step 17.3")


def code_hash(name) -> str:
    raise NotImplementedError("kswrap.registry.code_hash: step 17.3")
