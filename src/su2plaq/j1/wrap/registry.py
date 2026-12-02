"""Registry of the wrap loop (prompts/504 §4; METHODS §14.13): which encodings are compressed as  post . core . pre  around a pinned core.

A table of its own.  Nothing here touches `su2plaq.j1.compress.registry`, the shared encoding registry or any file hashed by M13: the M13
archive hash cannot depend on this package (locked: M15-R2).  Pure data and lazy "module:attr" strings."""
from __future__ import annotations

import importlib
import pathlib
from dataclasses import dataclass

from su2plaq.compress import provenance as P
from su2plaq.j1.compress import registry as _m13

_SRC = pathlib.Path(P.__file__).resolve().parents[1]
_HERE = pathlib.Path(__file__).resolve().parent
WRAP_FILES = ("registry.py", "spec.py", "core.py", "builder.py", "oracle.py", "evaluate.py")    # the wrap modules that decide a verdict or a metric


@dataclass(frozen=True)
class WrapInfo:
    name: str
    factory: str                       # "module:attr"; attr() -> the encoding object
    core_encoding: str = "spinnet_j1"  # the M13 encoding whose pinned step circuit is the core macro
    kinds: tuple = ("step", "UB", "UE", "class")
    loop_kind: str = "step"
    evaluator_files: tuple = ()        # files, relative to src/su2plaq, of the wrapped encoding (beyond the M13 files and the wrap modules)
    registers: tuple = ()              # ((name, (data qubit indices...)), ...) named sub-registers of d for Builder.reg
    max_qubits: int = 62               # sparse-engine limit (64-bit keys): data + ancillas (no outer register)
    nominal: tuple = (0.37, 0.61)


_TABLE = {
    "lsh_j1": WrapInfo(
        name="lsh_j1", factory="su2plaq.j1.lsh:LSHJ1", evaluator_files=("j1/lsh.py", "lsh/operators.py"),
        # site c = the six qubits of the 'in' site of corner c: x1 y1 z1 (3c..3c+2) and x2 y2 z2 (the same + 12)
        registers=tuple((f"site{c}", (3 * c, 3 * c + 1, 3 * c + 2, 12 + 3 * c, 12 + 3 * c + 1, 12 + 3 * c + 2)) for c in range(4))),
}
_INSTANCES: dict = {}


def names() -> tuple:
    return tuple(_TABLE)


def info(name: str) -> WrapInfo:
    try:
        return _TABLE[name]
    except KeyError:
        raise ValueError(f"unknown wrap encoding {name!r}; known: {list(_TABLE)}") from None


def get(name: str):
    """The encoding object (built once per process)."""
    i = info(name)
    if name not in _INSTANCES:
        mod, _, attr = i.factory.partition(":")
        _INSTANCES[name] = getattr(importlib.import_module(mod), attr)()
    return _INSTANCES[name]


def evaluator_files(name: str) -> list[pathlib.Path]:
    """Everything that decides a verdict or a metric of a wrap: the files of the M13 hash of the core encoding (the core is built and judged
    by that code), the wrapped encoding's own files and the wrap modules, without repeats.  A listed file that does not exist is an error (a typo
    must not silently shrink a hash)."""
    i = info(name)
    own = [_SRC / f for f in i.evaluator_files] + [_HERE / f for f in WRAP_FILES]
    missing = [str(f) for f in own if not f.exists()]
    if missing:
        raise FileNotFoundError(f"evaluator files of {name!r} missing: {missing}")
    out: list[pathlib.Path] = []
    for f in list(_m13.evaluator_files(i.core_encoding)) + own:
        f = pathlib.Path(f).resolve()
        if f not in out:
            out.append(f)
    return out


def code_hash(name: str) -> str:
    """What a wrap archive records as `evaluator_sha256` and `encoding_sha256`: sha256 over `evaluator_files(name)`."""
    return P.code_hash(files=evaluator_files(name))
