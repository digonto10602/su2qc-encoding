"""Registry of the KS-link wrap loop (prompts/505 sections 2.5, 4; docs/METHODS.md 14.14): which encoding is compressed as  post . core . pre
around the pinned spin-network core, and the files that decide a verdict or a metric of that loop (its hash).

A table of its own.  Nothing here touches `su2plaq.j1.wrap.registry`, `su2plaq.j1.compress.registry`, the shared encoding registry or any file
hashed by M13 or by the LSH wrap loop of M15 (locked: M17-R2): the archives of those loops cannot go stale because of this package."""
from __future__ import annotations

import importlib
import pathlib
from dataclasses import dataclass

from su2plaq.compress import provenance as P
from su2plaq.j1 import kslink_circuits as _kc
from su2plaq.j1.compress import registry as _m13

_SRC = pathlib.Path(P.__file__).resolve().parents[1]          # src/su2plaq
_HERE = pathlib.Path(__file__).resolve().parent
KSWRAP_FILES = ("registry.py", "spec.py", "core.py", "builder.py", "oracle.py", "compose.py", "evaluate.py", "robust.py")


@dataclass(frozen=True)
class KSWrapInfo:
    name: str
    factory: str = "su2plaq.j1.kslink:KSLinkJ1"      # "module:attr"; attr() -> the encoding object
    core_encoding: str = "spinnet_j1"                # the M13 encoding whose pinned step circuit is the core macro
    kinds: tuple = ("step", "UB", "UE", "class")
    loop_kind: str = "step"
    evaluator_files: tuple = ()                      # files relative to src/su2plaq, beyond the M13 files and the kswrap modules
    registers: tuple = ()                            # ((name, (data qubit indices...)), ...) named sub-registers of d for Builder.reg
    max_qubits: int = 62                             # sparse-engine limit (64-bit keys): data + ancillas (no outer register)
    nominal: tuple = (0.37, 0.61)


def _link_wires(l: int) -> tuple:
    """Link l: the low bits of the fields (2j, k_L, k_R) are the wires 3l, 3l+1, 3l+2, the high bits the same + 12."""
    return (3 * l, 3 * l + 1, 3 * l + 2, 12 + 3 * l, 12 + 3 * l + 1, 12 + 3 * l + 2)


_TABLE = {
    "kslink_j1": KSWrapInfo(
        name="kslink_j1",
        # the M16 register / reference basis change / frame table, and the pin rule and core build that `core.py` imports
        evaluator_files=("j1/kslink.py", "j1/kslink_circuits.py", "j1/kslink_evaluate.py", "j1/wrap/core.py"),
        # corner c = the four m-field wires (P1, P2, N1, N2) of its two inner link ends (kslink_circuits.CORNER_WIRES)
        registers=tuple((f"link{l}", _link_wires(l)) for l in range(4)) + tuple((f"corner{c}", tuple(_kc.CORNER_WIRES[c][0]) + tuple(_kc.CORNER_WIRES[c][1]))
                                                                                 for c in range(4))),
}
_INSTANCES: dict = {}


def names() -> tuple:
    return tuple(_TABLE)


def info(name: str) -> KSWrapInfo:
    """ValueError for an unknown name (also for "lsh_j1" and "spinnet_j1": those belong to other loops)."""
    try:
        return _TABLE[name]
    except KeyError:
        raise ValueError(f"unknown KS wrap encoding {name!r}; known: {list(_TABLE)}") from None


def get(name: str):
    """The encoding object (built once per process)."""
    i = info(name)
    if name not in _INSTANCES:
        mod, _, attr = i.factory.partition(":")
        _INSTANCES[name] = getattr(importlib.import_module(mod), attr)()
    return _INSTANCES[name]


def evaluator_files(name: str) -> list:
    """Everything that decides a verdict or a metric of a KS wrap: the files of the M13 hash of the core encoding (the core is built and judged by
    that code), the KS-link modules and `j1/wrap/core.py`, and the eight `kswrap` modules of `KSWRAP_FILES`, without repeats.  A listed file that
    does not exist is an error (a typo must not silently shrink a hash)."""
    i = info(name)
    own = [_SRC / f for f in i.evaluator_files] + [_HERE / f for f in KSWRAP_FILES]
    missing = [str(f) for f in own if not f.exists()]
    if missing:
        raise FileNotFoundError(f"evaluator files of {name!r} missing: {missing}")
    out = []
    for f in list(_m13.evaluator_files(i.core_encoding)) + own:
        f = pathlib.Path(f).resolve()
        if f not in out:
            out.append(f)
    return out


def code_hash(name: str) -> str:
    return P.code_hash(files=evaluator_files(name))
