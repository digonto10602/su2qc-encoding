"""Benchmark 5xx (M15 gate): run a repo script (runpy, as __main__) and print wall time, RSS (self, children) and cgroup peak.  usage: w_script.py <script> [args...]"""
import sys, os, runpy, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
script = sys.argv[1]; sys.argv = sys.argv[1:]
t = time.perf_counter()
try:
    runpy.run_path(script, run_name="__main__")
except SystemExit as e:
    rc = e.code
else:
    rc = 0
wall = time.perf_counter() - t
print("SCRIPTRESULT " + json.dumps(dict(script=script, rc=rc, wall_s=wall, rss_mb=rss(), rss_children_mb=rss_children(), cgroup_peak_mb=cgpeak(), load_start=os.environ.get("LOAD_START", ""))), flush=True)
