import json, glob, statistics as st, os, subprocess, sys
D = "/home/digimonk/Projects/su2qc-encoding/results/benchmarks/m18"
def L(p): return [json.load(open(f)) for f in sorted(glob.glob(f"{D}/raw/{p}"))]
def s(x): return dict(n=len(x), median=st.median(x), min=min(x), max=max(x), values=x)
S = {"commit": "dbd4f21", "baseline_report": "reports/benchmarks/311-m17-kslink-j1.md (commit 33ba620)", "machine": "omnicommander i7-12700KF 20 logical CPUs 31 GiB no GPU kernel 7.2.15, python 3.12, OMP/OPENBLAS/MKL=1, PYTHONHASHSEED=20261104, taskset -c 2 for timed single-thread jobs"}
for n in ("seed", "F1-transcoder"):
    r = L(f"wrap/{n}_*.json")
    S[f"candidate_full_{n}"] = dict(wall_s=s([x["wall_s"] for x in r]), rss_child_mb=s([x["rss_child_mb"] for x in r]), cgroup_peak_mb=s([x["cgroup_peak_mb"] for x in r]), rc=[x["rc"] for x in r], load_start=[x["load_start"] for x in r])
r = L("compose/compose_*.json")
S["compose"] = {k: s([x["times"][k][0] for x in r]) for k in r[0]["times"]}
S["compose"]["rss_mb"] = s([x["out"]["rss_mb"] for x in r]); S["compose"]["cgroup_peak_mb"] = s([x["out"]["cgroup_peak_mb"] for x in r])
S["compose"]["verdict"] = [x["out"]["verdict"] for x in r][0]; S["compose"]["load_start"] = [x["out"]["load_start"] for x in r]
for k in ("full", "skip"):
    r = L(f"m18/{k}_*.json")
    if r: S[f"m18_{k}"] = dict(wall_s=[x["wall_s"] for x in r], rss_child_mb=[x["rss_child_mb"] for x in r], cgroup_peak_mb=[x["cgroup_peak_mb"] for x in r], rc=[x["rc"] for x in r], load_start=[x["load_start"] for x in r], stdout_tail=r[0]["stdout"][-1500:], stderr=r[0]["stderr"])
for k in ("embed", "accept"):
    r = L(f"m18/{k}_*.json")
    if r: S[f"m18_{k}"] = dict(wall_s=[x["wall_s"] for x in r], rss_child_mb=[x["rss_child_mb"] for x in r], cgroup_peak_mb=[x["cgroup_peak_mb"] for x in r], rc=[x["rc"] for x in r], load_start=[x["load_start"] for x in r], stdout_tail=r[0]["stdout"][-800:], stderr=r[0]["stderr"][-500:])
json.dump(S, open("/home/digimonk/Projects/su2qc-encoding/results/benchmarks/m18/summary.json", "w"), indent=1, default=str)
for k, v in S.items():
    if isinstance(v, dict):
        print(k, {kk: (round(vv["median"], 3) if isinstance(vv, dict) and "median" in vv else vv) for kk, vv in v.items() if kk not in ("stdout_tail", "stderr", "verdict")})
