"""j_max = 1 registry (prompts/501 §2; METHODS §14.10): which encodings the j_max = 1 compression machinery knows.

A table of its own.  Nothing here (or anywhere under su2plaq/j1/compress/) registers an encoding in `su2plaq.encodings.registry`, adds a key
to `encodings.base.NOMINAL_ANGLES`, inserts into `compress.spec._ENCODINGS` or assigns into any shared module: the shared evaluator hash
`provenance.code_hash()` and every j_max = 1/2 archive stay untouched.  Pure data and lazy "module:attr" strings."""
from __future__ import annotations

import importlib
import pathlib
from dataclasses import dataclass

from su2plaq.compress import provenance as P

_SRC = pathlib.Path(P.__file__).resolve().parents[1]


@dataclass(frozen=True)
class J1Info:
    name: str
    factory: str                      # "module:attr"; attr() -> the encoding object (inner_codes, inner_labels, n_data, n_outer, ...)
    kinds: tuple = ("step", "UB", "UE", "class")
    loop_kind: str = "step"
    evaluator_files: tuple = ()       # files, relative to src/su2plaq, that decide a verdict or a metric of this encoding (beyond the shared list)
    registers: tuple = ()             # ((name, (data qubit indices...)), ...) named sub-registers of d for Builder.reg
    max_qubits: int = 62              # sparse-engine limit (64-bit keys): data + outer + ancillas
    nominal: tuple = (0.37, 0.61)
    structure_json: str | None = None


_COMPRESS = ("j1/compress/registry.py", "j1/compress/spec.py", "j1/compress/builder.py", "j1/compress/oracle.py", "j1/compress/evaluate.py")
_TABLE = {
    "spinnet_j1": J1Info(
        name="spinnet_j1", factory="su2plaq.j1.spinnet:SpinNetJ1",
        evaluator_files=("exact/spinnet.py", "j1/exact.py", "j1/spinnet.py", "j1/evaluate.py") + _COMPRESS,
        registers=(("link_lo", (0, 1, 2, 3)), ("corner_lo", (4, 5, 6, 7)), ("link_hi", (8, 9, 10, 11)), ("corner_hi", (12, 13, 14, 15))),
        structure_json="compress/specs/spinnet_j1-structure.json"),
}
_INSTANCES: dict = {}


def names() -> tuple:
    return tuple(_TABLE)


def info(name: str) -> J1Info:
    try:
        return _TABLE[name]
    except KeyError:
        raise ValueError(f"unknown j_max = 1 encoding {name!r}; known: {list(_TABLE)}") from None


def resolve(dotted: str):
    mod, _, attr = dotted.partition(":")
    obj = importlib.import_module(mod)
    for part in attr.split("."):
        obj = getattr(obj, part)
    return obj


def get(name: str):
    """The encoding object (built once per process)."""
    i = info(name)
    if name not in _INSTANCES:
        _INSTANCES[name] = resolve(i.factory)()
    return _INSTANCES[name]


def evaluator_files(name: str) -> list[pathlib.Path]:
    """The shared evaluator files (existing ones, `provenance.EVALUATOR_FILES` order) followed by the encoding's own files.  A listed own file
    that does not exist is an error (a typo must not silently shrink a hash)."""
    own = [_SRC / f for f in info(name).evaluator_files]
    missing = [str(f.relative_to(_SRC)) for f in own if not f.exists()]
    if missing:
        raise FileNotFoundError(f"evaluator files of {name!r} missing under src/su2plaq: {missing}")
    return [_SRC / f for f in P.EVALUATOR_FILES if (_SRC / f).exists()] + own


def code_hash(name: str) -> str:
    """What a j_max = 1 archive records as `evaluator_sha256` and `encoding_sha256`: sha256 over `evaluator_files(name)`."""
    return P.code_hash(files=evaluator_files(name))
