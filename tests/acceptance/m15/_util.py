"""Shared helpers of the M15 tests (LOCKED)."""
from __future__ import annotations

import hashlib
import pathlib

from tests.acceptance._api import api

ENC = "lsh_j1"
HASH_AT_PLAN = "99663fa6cd2550d91f7a52c7aad6097840177cb3b13bff2b06f92a70e02b3e37"   # provenance.code_hash(), the constant of M12-H1 / M14-H1
TRANSCODER_CX = 252                     # M14 transcoder (results/j1/lsh/step.json, extra.transcoder.cx); recounted in E2


def W(mod):
    return api("su2plaq.j1.wrap." + mod)


def lm(qc):
    return api("su2plaq.metrics.logical:logical_metrics")(qc)


def standin_core(tmp_path) -> pathlib.Path:
    """The stand-in core of the machinery tests: the general spin-network program of the M13 loop (`seeds.GENERAL_PROGRAM`, the text
    of compress/programs/spinnet_j1/seed/000-general.py), which handles the kinds step, UE and class and reads no outer qubit."""
    f = tmp_path / "core-general.py"
    f.write_text(api("su2plaq.j1.compress.seeds:GENERAL_PROGRAM"))
    return f


def sha(path) -> str:
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def spec(core, kind="class", sigma=0, **kw):
    sp = W("spec").default_spec(ENC, kind, sigma if kind == "class" else None, core_sha256=sha(core))
    for k, v in kw.items():
        setattr(sp, k, v)
    return sp


def write(tmp_path, name, text) -> pathlib.Path:
    f = tmp_path / name
    f.write_text(text)
    return f


def run(tmp_path, text, core, kind="class", sigma=0, mode="trial", **kw):
    return W("evaluate").evaluate_program(write(tmp_path, "prog.py", text), spec(core, kind, sigma, **kw), mode, core=core)
