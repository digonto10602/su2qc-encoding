import json, glob, statistics as st, subprocess, platform, sys, re
R = "results/benchmarks/m12/raw"
def stat(x): return {"median": st.median(x), "min": min(x), "max": max(x), "n": len(x)}
S = {"commit_benchmarked": "ed260be", "control_commit": "5e9f808", "date": "2026-12-02", "params": {"alpha": 0.37, "beta": 0.61, "jmax": 1, "eps": 1e-6, "dtype": "float64/complex128"},
     "seeds": {"angle_set": 20261107, "tests": 20261104, "PYTHONHASHSEED": 20261104}, "pinning": "taskset -c 2, OMP/OPENBLAS/MKL_NUM_THREADS=1, tools/run-capped",
     "machine": {"host": platform.node(), "python": sys.version.split()[0], "cpu": "i7-12700KF, 20 logical CPUs, 31 GiB, no GPU, governor powersave"}, "j1": {}, "half": {}, "control": {}, "loads": {}}
for f in ("j1.log", "half.log", "control.log", "ab.log", "tbar.log"):
    S["loads"][f] = [l.strip() for l in open(f"{R}/{f}") if "load" in l]
# j1
J = {}
for f in sorted(glob.glob(f"{R}/j1/*.json")):
    d = json.load(open(f)); J.setdefault(d["task"], []).append(d)
for t, L in J.items():
    S["j1"][t] = {}
    for k in L[0]["times"]:
        first = [x["times"][k][0] for x in L]; later = [v for x in L for v in x["times"][k][1:]]
        S["j1"][t][k] = {"first": stat(first), "later": stat(later) if later else None}
    S["j1"][t]["rss_mb"] = stat([x["out"]["rss_mb"] for x in L])
    if "rss_before_eval_mb" in L[0]["out"]: S["j1"][t]["rss_before_eval_mb"] = stat([x["out"]["rss_before_eval_mb"] for x in L])
    if "verdict" in L[0]["out"]: S["j1"][t]["verdict"] = L[0]["out"]["verdict"]
tb = json.load(open(f"{R}/tbar_step_1.json")); S["j1"]["tbar_step"] = {"seconds": tb["times"]["t_bar_step"][0], "build20_seconds": tb["times"]["build_only_20"][0], "mean": tb["out"]["mean"], "sem": tb["out"]["sem"], "rss_mb": tb["out"]["rss_mb"], "n_runs": 1}
# half
H = {}
for f in sorted(glob.glob(f"{R}/half/w301_*.json")):
    d = json.load(open(f)); H.setdefault(d["task"], []).append(d)
for t, L in H.items():
    S["half"][t] = {k: {"first": stat([x["times"][k][0] for x in L]), "later": stat([v for x in L for v in x["times"][k][1:]]) or None} if any(len(x["times"][k]) > 1 for x in L) else {"first": stat([x["times"][k][0] for x in L])} for k in L[0]["times"]}
    S["half"][t]["rss_mb"] = stat([x["rss_mb"] for x in L])
C = [json.load(open(f)) for f in sorted(glob.glob(f"{R}/half/cross_*.json"))]
S["half"]["cross"] = [{"c": c["circuit"], "t": c["target"], "w": c["which"], "alpha": c["alpha"], "evaluate_s": stat([x["cross"][i]["evaluate_s"] for x in C])} for i, c in enumerate(C[0]["cross"])]
S["half"]["spectra_no_headline_s"] = stat([x["parts"]["spectra_no_headline_total"] for x in C])
E = [json.load(open(f)) for f in sorted(glob.glob(f"{R}/half/eval_lsh_headline_*.json"))]
S["half"]["lsh_headline"] = {"warm": stat([c for x in E for c in x["calls"][1:]]), "first": stat([x["calls"][0] for x in E]), "rss_mb": stat([x["rss_mb"] for x in E]), "key": [E[0]["cx"], E[0]["t_eps"], E[0]["depth_ct"], E[0]["qubits"]],
                              "build_s": stat([c for x in E for c in x["build_s"]]), "evaluate_circuit_s": stat([c for x in E for c in x["evaluate_circuit_s"]]), "verdict_evaluate_s": stat([c for x in E for c in x["verdict_evaluate_s"]])}
Rb = [json.load(open(f)) for f in sorted(glob.glob(f"{R}/half/robust_*.json"))]
S["half"]["lsh_robust"] = {"warm": stat([c for x in Rb for c in x["calls"][1:]]), "first": stat([x["calls"][0] for x in Rb]), "robust_key": Rb[0]["robust_key"]}
# control
def ab(t, k):
    out = {}
    for v in ("old", "new"):
        L = [json.load(open(f)) for f in sorted(glob.glob(f"{R}/control/{t}_{v}_*.json"))]
        out[v] = {"first": stat([x["times"][k][0] for x in L]), "later": stat([c for x in L for c in x["times"][k][1:]])}
    out["ratio_later"] = out["new"]["later"]["median"] / out["old"]["later"]["median"]; out["ratio_first"] = out["new"]["first"]["median"] / out["old"]["first"]["median"]
    return out
S["control"]["eval_step1"] = ab("eval_step1", "evaluate"); S["control"]["eval_twelve_UB"] = ab("eval_twelve_UB", "evaluate"); S["control"]["SpinNet()"] = ab("enc_build", "SpinNet()"); S["control"]["build_step"] = ab("eval_step1", "build_step")
o = {}
for v in ("old", "new"):
    L = [json.load(open(f)) for f in sorted(glob.glob(f"{R}/control/lsh_{v}_*.json"))]
    o[v] = {"warm": stat([c for x in L for c in x["calls"][1:]]), "first": stat([x["calls"][0] for x in L])}
o["ratio_warm"] = o["new"]["warm"]["median"] / o["old"]["warm"]["median"]; S["control"]["lsh_headline_evaluate_program"] = o
for v in ("old", "new"):
    L = [json.load(open(f)) for f in sorted(glob.glob(f"{R}/control/cross_{v}_*.json"))]
    S["control"].setdefault("cross", {})[v] = {"spectra_s": stat([x["parts"]["spectra_no_headline_total"] for x in L]), "evaluate_s": [stat([x["cross"][i]["evaluate_s"] for x in L]) for i in range(9)]}
for k in ("lsh_twelve_headline", "lsh_spinnet_general"):
    r = {}
    for v in ("old", "new"):
        L = [json.load(open(f)) for f in sorted(glob.glob(f"{R}/ab/{v}_*.json"))]
        r[v] = stat([t for x in L for t in x[k][1:]])
    r["ratio"] = r["new"]["median"] / r["old"]["median"]; S["control"]["ab_" + k] = r
json.dump(S, open("results/benchmarks/m12/summary.json", "w"), indent=1)
print(json.dumps(S["control"], indent=0)[:3000])
