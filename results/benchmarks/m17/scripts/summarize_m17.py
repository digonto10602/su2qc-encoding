"""Summarise raw/wrap (kslink candidate --full, seed + headline) and raw/compose (evaluate_wrap) of the M17 gate benchmark -> summary_m17_new.json + print."""
import json, glob, os, statistics as st, re
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(p): return [json.load(open(f)) for f in sorted(glob.glob(D + "/raw/" + p)) if os.path.getsize(f) > 0]
def stat(v): return dict(median=st.median(v), min=min(v), max=max(v), n=len(v), values=v)
S = {}
for n in ("seed", "F1-transcoder"):
    rs = load(f"wrap/{n}_*.json")
    rep = []
    for r in rs:
        m = re.search(r"([0-9.]+) s", r["stdout"].split("\n")[0]) if r["stdout"] else None
        rep.append(r["stdout"][-1500:])
    S["wrap_" + n] = dict(wall_s=stat([r["wall_s"] for r in rs]), rss_child_mb=stat([r["rss_child_mb"] for r in rs]), cgroup_peak_mb=stat([r["cgroup_peak_mb"] for r in rs if r["cgroup_peak_mb"]]),
                          rc=[r["rc"] for r in rs], load_start=[r["load_start"] for r in rs], stdout_last=rs[-1]["stdout"] if rs else None)
rs = load("compose/compose_*.json")
if rs:
    keys = rs[0]["times"].keys()
    S["compose"] = {k: stat([r["times"][k][0] for r in rs]) for k in keys}
    S["compose"]["rss_mb"] = stat([r["out"]["rss_mb"] for r in rs]); S["compose"]["cgroup_peak_mb"] = stat([r["out"]["cgroup_peak_mb"] for r in rs])
    S["compose"]["verdicts"] = [r["out"]["verdict"]["total_error"] for r in rs]; S["compose"]["load_start"] = [r["out"]["load_start"] for r in rs]
    S["compose"]["verdict_seconds_given_cv"] = stat([r["out"]["verdict"]["seconds"] for r in rs])
json.dump(S, open(D + "/summary_m17_new.json", "w"), indent=1)
for k, v in S.items():
    print(k)
    for kk, vv in v.items():
        if isinstance(vv, dict) and "median" in vv: print(f"   {kk:40s} med {vv['median']:.4g} [{vv['min']:.4g}, {vv['max']:.4g}] n={vv['n']}")
        elif kk != "stdout_last": print("  ", kk, vv)
