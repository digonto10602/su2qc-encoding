"""Summarise raw/*.json of benchmark 309 -> summary.json and a printed table.  usage: python summarize.py"""
import json, glob, os, statistics as st, subprocess
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(pat): return [json.load(open(f)) for f in sorted(glob.glob(D + "/raw/" + pat))]
def stat(v):
    v = [x for x in v if x is not None]
    if not v: return None
    return dict(median=st.median(v), min=min(v), max=max(v), n=len(v), mean=st.mean(v), sd=(st.stdev(v) if len(v) > 1 else 0.0))
def first_later(rs, key):
    f = [r["times"][key][0] for r in rs if key in r["times"]]; l = [x for r in rs for x in r["times"].get(key, [])[1:]]
    return stat(f), stat(l)
def rssfields(rs): return {k: stat([r["out"].get(k) for r in rs]) for k in ("rss_mb", "rss_children_mb", "cgroup_peak_mb")}
S = dict(commit=subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=D).decode().strip(), params=dict(alpha=0.37, beta=0.61, eps=1e-6, PYTHONHASHSEED=20261104, cpu="taskset -c 2", threads=1))
# Part A
A = {}
keys = {"build": ["build_UE", "build_UB", "build_step", "build_step_outer", "SpinNetJ1()"], "exact": ["K_inner_cold(_K)", "class_hamiltonians", "inner_target_step", "inner_target_UB", "inner_target_UE", "counts"],
        "eval_UB": ["evaluate_j1_wall"], "eval_step": ["evaluate_j1_wall"], "eval_UE": ["evaluate_j1_wall"], "physical_step": ["evaluate_j1_wall"]}
for t, ks in keys.items():
    for v in ("old", "new"):
        rs = load(f"ab/{v}_{t}_*.json")
        for k in ks:
            f, l = first_later(rs, k)
            A.setdefault(f"{t}:{k}", {})[v] = dict(first=f, later=l, load=[r["out"]["load_start"] for r in rs], **rssfields(rs),
                                                    verdict=(rs[0]["out"].get("verdict") if rs else None))
S["A"] = A
# Part B
B = {}
for name, pat, ks in [("m13_full", "m13/cli_full_*.json", ["candidate_wall", "reported_wall_s"]), ("m13_trial", "m13/cli_trial_*.json", ["candidate_wall", "reported_wall_s"])]:
    rs = load(pat); B[name] = {k: stat([r["times"][k][0] for r in rs]) for k in ks}; B[name].update(rssfields(rs), loads=[r["out"]["load_start"] for r in rs])
for enc, ts, ks in [("m14", ["build", "eval_UE", "eval_UB", "eval_step"], {"build": ["build_UE", "build_UB", "build_step", "LSHJ1()"], "eval_UE": ["evaluate_j1_wall", "evaluate_j1_inner_seconds", "build", "target", "LSHJ1()"], "eval_UB": ["evaluate_j1_wall", "evaluate_j1_inner_seconds", "build", "target"], "eval_step": ["evaluate_j1_wall", "evaluate_j1_inner_seconds", "build", "target"]}),
                    ("m16", ["build", "basis_error", "eval_UE", "eval_UB", "eval_step"], {"build": ["build_UE", "build_UB", "build_step", "basis_change()"], "basis_error": ["frame_table_cold", "basis_change_error_cold(excl. frame_table)"], "eval_UE": ["evaluate_kslink_wall", "core_evaluate_j1_seconds", "build", "target"], "eval_UB": ["evaluate_kslink_wall", "core_evaluate_j1_seconds", "build", "target"], "eval_step": ["evaluate_kslink_wall", "core_evaluate_j1_seconds", "build", "target"]})]:
    for t in ts:
        rs = load(f"{enc}/{t}_*.json")
        for k in ks[t]:
            f, l = first_later(rs, k)
            B[f"{enc}:{t}:{k}"] = dict(first=f, later=l, **rssfields(rs), verdict=(rs[0]["out"].get("verdict") if rs else None), loads=[r["out"]["load_start"] for r in rs])
S["B"] = B
json.dump(S, open(D + "/summary.json", "w"), indent=1, default=float)
def f(x): return "-" if x is None else f"{x['median']:.4g} [{x['min']:.4g},{x['max']:.4g}] n={x['n']}"
print("== A: old(05cb332) vs new(HEAD)  first | later")
for k, v in A.items():
    o, n = v.get("old"), v.get("new")
    if not o or not n: continue
    for w in ("first", "later"):
        if o[w] and n[w]:
            print(f"{k:38s} {w:5s} old {o[w]['median']:.5g}  new {n[w]['median']:.5g}  ratio {n[w]['median']/o[w]['median']:.3f}   old[{o[w]['min']:.4g},{o[w]['max']:.4g}] new[{n[w]['min']:.4g},{n[w]['max']:.4g}]")
    print(f"{'':38s} rss old {o['rss_mb']['median']:.0f} new {n['rss_mb']['median']:.0f} MB; cgroup peak old {o['cgroup_peak_mb']['median']:.0f} new {n['cgroup_peak_mb']['median']:.0f}")
print("== B")
for k, v in B.items():
    if "first" in v: print(f"{k:50s} first {f(v['first'])} later {f(v['later'])} rss {v['rss_mb']['median']:.0f} cg {v['cgroup_peak_mb']['median']:.0f}")
    else: print(k, {a: f(b) for a, b in v.items() if isinstance(b, dict) and 'median' in b})
