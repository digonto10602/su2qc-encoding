"""STUB (step 15.0)."""
STOP_MAX_ROUNDS, STOP_NO_GAIN_ROUNDS, STOP_MAX_SESSIONS = 4, 2, 10
SEED_FAMILY, SEED_LABELS = "seed", ("wrap-general",)
SEED_PROGRAM = ""


def improves(new, old) -> bool: raise NotImplementedError("PENDING")
def summary_numbers(core_cx, wrapped_cx, headline_cx) -> dict: raise NotImplementedError("PENDING")
def seed_round(root=None, dry_run=False): raise NotImplementedError("PENDING")
def run_round(round, *args, **kw): raise NotImplementedError("PENDING")
def robust_metrics(program_path, root=None): raise NotImplementedError("PENDING")
def headline(root=None, refresh=False): raise NotImplementedError("PENDING")
def stop_state(root=None): raise NotImplementedError("PENDING")
def make_brief(round, family, root=None): raise NotImplementedError("PENDING")
