"""M15 gate benchmark: run a command (cwd = worktree) as a subprocess; print wall time, peak RSS of the child, cgroup peak of the scope, exit code and the tail of stdout.
usage: w_cmd.py <label> -- cmd args...   (env LOAD_START optional)"""
import sys, os, subprocess, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
label = sys.argv[1]; cmd = sys.argv[sys.argv.index("--") + 1:]
t = time.perf_counter()
p = subprocess.run(cmd, capture_output=True, text=True)
wall = time.perf_counter() - t
print("CMDRESULT " + json.dumps(dict(label=label, cmd=cmd, rc=p.returncode, wall_s=wall, rss_child_mb=rss_children(), cgroup_peak_mb=cgpeak(), load_start=os.environ.get("LOAD_START", ""),
      stdout=p.stdout[-3000:], stderr=p.stderr[-1500:])), flush=True)
