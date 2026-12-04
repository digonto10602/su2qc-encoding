"""Summarise raw/ab, raw/m13, raw/m14, raw/m16 of the M17 gate benchmark -> summary_ab.json + printed ratio table (new HEAD / old milestone-16)."""
import json, glob, os, statistics as st, subprocess
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(pat): return [json.load(open(f)) for f in sorted(glob.glob(D + "/raw/" + pat)) if os.path.getsize(f) > 0]
def stat(v):
    v = [x for x in v if x is not None]
    return None if not v else dict(median=st.median(v), min=min(v), max=max(v), n=len(v))
def fl(rs, key):
    f = [r["times"][key][0] for r in rs if key in r["times"]]; l = [x for r in rs for x in r["times"].get(key, [])[1:]]
    return stat(f), stat(l)
def mem(rs, k): return stat([r["out"].get(k) for r in rs])
S = dict(commit_new=subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=D).decode().strip(), old="milestone-15 63544be", rows=[])
spec = [("ab", "build", ["build_UE", "build_UB", "build_step", "build_step_outer", "SpinNetJ1()"]),
        ("ab", "exact", ["K_inner_cold(_K)", "class_hamiltonians", "inner_target_step", "inner_target_UB", "inner_target_UE", "counts"]),
        ("ab", "eval_UB", ["evaluate_j1_wall"]), ("ab", "eval_step", ["evaluate_j1_wall"]), ("ab", "eval_UE", ["evaluate_j1_wall"]), ("ab", "physical_step", ["evaluate_j1_wall"]),
        ("m13", "cli_full", ["candidate_wall"]), ("m13", "cli_trial", ["candidate_wall"]),
        ("m14", "build", ["build_UE", "build_UB", "build_step", "LSHJ1()"]), ("m14", "eval_UE", ["evaluate_j1_wall"]), ("m14", "eval_UB", ["evaluate_j1_wall"]), ("m14", "eval_step", ["evaluate_j1_wall"]),
        ("m16", "build", ["build_UE", "build_UB", "build_step", "basis_change()"]), ("m16", "basis_error", ["frame_table_cold", "basis_change_error_cold(excl. frame_table)"]),
        ("m16", "eval_UE", ["evaluate_kslink_wall"]), ("m16", "eval_UB", ["evaluate_kslink_wall"]), ("m16", "eval_step", ["evaluate_kslink_wall"])]
print(f"{'group:task:key':52s} {'which':5s} {'old med [min,max]':26s} {'new med [min,max]':26s} ratio  | rss old/new MB | verdict same")
for g, t, ks in spec:
    o = load(f"{g}/old_{t}_*.json"); n = load(f"{g}/new_{t}_*.json")
    if g == "ab": o = load(f"ab/old_{t}_*.json"); n = load(f"ab/new_{t}_*.json")
    if g == "m13": o = load(f"m13/old_{t}_*.json"); n = load(f"m13/new_{t}_*.json")
    for k in ks:
        fo, lo = fl(o, k); fn, ln = fl(n, k)
        if g == "m13" or t == "basis_error":
            fo = stat([r["times"][k][0] for r in o if k in r["times"]]); fn = stat([r["times"][k][0] for r in n if k in r["times"]]); lo = ln = None
        ro, rn = mem(o, "rss_mb"), mem(n, "rss_mb")
        vo = [r["out"].get("verdict") for r in o]; vn = [r["out"].get("verdict") for r in n]
        for w, a, b in (("first", fo, fn), ("later", lo, ln)):
            if a and b:
                row = dict(group=g, task=t, key=k, which=w, old=a, new=b, ratio=b["median"] / a["median"], rss_old=ro and ro["median"], rss_new=rn and rn["median"])
                S["rows"].append(row)
                print(f"{g+':'+t+':'+k:52s} {w:5s} {a['median']:.5g} [{a['min']:.4g},{a['max']:.4g}]".ljust(86) + f" {b['median']:.5g} [{b['min']:.4g},{b['max']:.4g}]".ljust(28) + f" {row['ratio']:.3f}  | {ro['median']:.0f}/{rn['median']:.0f}")
        if vo and vn and k == ks[-1]:
            keys = [x for x in (vo[0] or {}) if "error" in x]
            print("   verdict old:", vo[0], "\n   verdict new:", vn[0]) if False else None
json.dump(S, open(D + "/summary_ab.json", "w"), indent=1, default=float)
