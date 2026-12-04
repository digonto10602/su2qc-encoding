"""Rounds, seed, headline and stop rule of the KS-link wrap loop (prompts/505 sections 4, 5).  STUB (step 17.0): implemented in step 17.6."""
from __future__ import annotations

STOP_MAX_ROUNDS, STOP_NO_GAIN_ROUNDS, STOP_MAX_SESSIONS = 4, 2, 10
SEED_FAMILY, SEED_LABELS = "seed", ("wrap-general",)
BASIS_CHANGE_CX = 972
SEED_PROGRAM: str = ""     # step 17.6: text of compress/programs/kslink_j1/seed/000-wrap-general.py


def improves(new, old) -> bool:
    raise NotImplementedError("kswrap.loop.improves: step 17.6")


def summary_numbers(core_cx, wrapped_cx, headline_cx) -> dict:
    raise NotImplementedError("kswrap.loop.summary_numbers: step 17.6")


def seed_round(root=None, dry_run=False):
    raise NotImplementedError("kswrap.loop.seed_round: step 17.6")


def run_round(round, *args, **kw):
    raise NotImplementedError("kswrap.loop.run_round: step 17.6")


def robust_metrics(program_path, root=None):
    raise NotImplementedError("kswrap.loop.robust_metrics: step 17.6")


def headline(root=None, refresh=False):
    raise NotImplementedError("kswrap.loop.headline: step 17.6")


def stop_state(root=None):
    raise NotImplementedError("kswrap.loop.stop_state: step 17.6")


def make_brief(round, family, root=None):
    raise NotImplementedError("kswrap.loop.make_brief: step 17.6")
