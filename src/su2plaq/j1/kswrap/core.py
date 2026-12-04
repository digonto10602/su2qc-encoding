"""The pinned core of the KS-link wrap loop (prompts/505 sections 2.6, 4; docs/METHODS.md 14.14): the same rule and the same M13 archive as the
LSH wrap loop (the functions of `su2plaq.j1.wrap.core` are imported, that module is not edited), a pin file of its own.

`pin` (step 17.7, after the tag milestone-13) writes the pin file once; `pinned` reads it; `core_verdict` is the M13 verdict of the stripped core
circuit on the 650 spin-network codes, the quantity eps_c of the composition verdict (section 3.2, step 6)."""
from __future__ import annotations

import json
import pathlib
import subprocess

from su2plaq.j1.wrap.core import choose as _choose, core_circuits, sha256, strip_outer  # noqa: F401  (re-exported, not re-implemented)

PIN_FILE = "compress/specs/kslink_j1-core.json"
CORE_ENCODING, WRAP_ENCODING, M13_TAG = "spinnet_j1", "kslink_j1", "milestone-13"
PIN_FIELDS = ("encoding", "core_encoding", "m13_tag", "entry_id", "robust_key", "m13_headline_id", "is_m13_headline", "outer_bits_read",
              "program_path", "program_sha256", "m13_evaluator_sha256")


def _root(root=None) -> pathlib.Path:
    from su2plaq.compress import provenance as P

    return pathlib.Path(root) if root is not None else P.ROOT


def choose(root=None) -> dict:
    """The pin record: the rule of the LSH wrap loop (smallest robust key among the outer-blind entries of the M13 archive of `root`) with
    `encoding = "kslink_j1"`.  Nothing is written."""
    rec = dict(_choose(root))
    rec["encoding"] = WRAP_ENCODING
    return rec


def pin(root=None, require_tag: bool = True) -> dict:
    """Step 17.7: write `compress/specs/kslink_j1-core.json` under `root` (the fields `PIN_FIELDS`, from `choose`) and return the record.
    FileExistsError if the pin exists (a pin is written once).  With `require_tag` (default) the git tag `milestone-13` must exist in `root`;
    only unit tests with synthetic roots pass False."""
    r = _root(root)
    f = r / PIN_FILE
    if f.exists():
        raise FileExistsError(f"{f} exists: the core is pinned once and never overwritten")
    if require_tag:
        t = subprocess.run(["git", "tag", "-l", M13_TAG], capture_output=True, text=True, cwd=str(r))
        if t.returncode != 0 or t.stdout.split() != [M13_TAG]:
            raise RuntimeError(f"pin: git tag {M13_TAG} not found in {r}; the core may only be pinned after the M13 gate")
    rec = choose(r)
    f.parent.mkdir(parents=True, exist_ok=True)
    with open(f, "x") as fh:                                           # "x": never overwrite, even in a race
        fh.write(json.dumps(rec, indent=1) + "\n")
    return rec


def pinned(root=None) -> dict:
    """The pin file under `root` (default: the project root); FileNotFoundError if the core is not pinned yet."""
    f = _root(root) / PIN_FILE
    if not f.exists():
        raise FileNotFoundError(f"missing {f}: the core is not pinned (step 17.7, after tag milestone-13)")
    return json.loads(f.read_text())


_VERDICTS: dict = {}


def core_verdict(qc, spec):
    """`evaluate_j1` verdict (method inner_span) of the stripped core circuit `qc` for the 650 x 650 target of `spec`.  Memoised per process by the
    gate list and the spec's kind, angles, class, tolerance and cap: it is the same for every candidate of a task."""
    from su2plaq.j1.evaluate import evaluate_j1
    from su2plaq.j1.kswrap import oracle
    from su2plaq.j1.spinnet import SpinNetJ1

    key = (tuple((i.operation.name, tuple(float(x) for x in i.operation.params), tuple(qc.find_bit(q).index for q in i.qubits)) for i in qc.data),
           float(qc.global_phase), spec.kind, float(spec.alpha), float(spec.beta), spec.sigma, float(spec.tol_err), int(spec.support_cap))
    if key not in _VERDICTS:
        _VERDICTS[key] = evaluate_j1(qc, SpinNetJ1(), oracle.target(spec), tol_err=spec.tol_err, method="inner_span", cap=spec.support_cap)
    return _VERDICTS[key]
