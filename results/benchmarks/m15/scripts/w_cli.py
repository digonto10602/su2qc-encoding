"""Benchmark 5xx (M15 gate) worker: the M13 candidate CLI, in-process equivalent of `python -m su2plaq.j1.compress.loop candidate <prog> --trial|--full`.
BENCH_ROOT = worktree.  usage: w_cli.py <program path> <trial|full> """
import sys, os, runpy
ROOT = os.environ["BENCH_ROOT"]; sys.path.insert(0, ROOT + "/src"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
prog, mode = sys.argv[1], sys.argv[2]
sys.argv = ["su2plaq.j1.compress.loop", "candidate", prog, "--" + mode]
import io, contextlib
buf = io.StringIO(); t = time.perf_counter()
from su2plaq.j1.compress import loop
t_imp = time.perf_counter() - t; t = time.perf_counter()
with contextlib.redirect_stdout(buf):
    rc = loop.main(sys.argv[1:])
wall = time.perf_counter() - t
out = buf.getvalue(); sys.stderr.write(out)
import re
m = re.search(r"\[(\w+), kind \w+, ([0-9.]+) s\]", out)
finish("cli_" + mode, {"import": [t_imp], "candidate_wall": [wall], "reported_wall_s": [float(m.group(2)) if m else None]}, {"rc": rc, "stdout": out})
