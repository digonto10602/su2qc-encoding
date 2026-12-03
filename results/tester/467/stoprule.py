import json, pathlib, tempfile
from su2plaq.j1.wrap import loop as L
ENC = "lsh_j1"
print("constants", L.STOP_MAX_ROUNDS, L.STOP_NO_GAIN_ROUNDS, L.STOP_MAX_SESSIONS)
def scen(cxs, sessions=(), extra=None):
    root = pathlib.Path(tempfile.mkdtemp(prefix="stop-", dir="scratch/tester467"))
    rd = root / "results/compress" / ENC; rd.mkdir(parents=True)
    for r in range(len(cxs)): (rd / f"round-{r:03d}.json").write_text("{}")
    if sessions:
        (root / "compress/attempts").mkdir(parents=True)
        (root / f"compress/attempts/{ENC}.jsonl").write_text("".join(json.dumps({"round": r, "family": f}) + "\n" for r, f in sessions))
    it = iter(cxs); cur = {}
    def hl(root=None, refresh=False, core=None, kind="step"):
        cur["n"] = cur.get("n", -1) + 1; cur["cx"] = next(it)
        k = (cur["cx"], 1000, 0, 0, 30)
        return {"id": f"e{cur['n']}", "robust_key": k, "ranking": [{"id": f"e{cur['n']}", "robust_key": k, "round": cur["n"]}]}
    L.headline = hl
    L.stop_record = lambda entry_id, root=None, core=None: {"id": entry_id, "cx": cur["cx"], "t_sum": 1000, "rho": 0, "qubits": 30, "n_rot": 10, "t_fixed": 100}
    st = L.stop_state(root)
    return (st["stop"], st["reason"], st["streak"], st["sessions"], [x["improved"] for x in st["rounds"]])
cases = {
 "gain every round to round 3 (running)": scen([100, 90, 80, 70]),
 "r0 seed, r1 no gain (running, streak1)": scen([100, 100]),
 "r0, r1 nogain, r2 nogain -> no_gain": scen([100, 100, 100]),
 "r0, r1 gain, r2 nogain, r3 gain (reset) running": scen([100, 90, 90, 80]),
 "gain through round 4 -> max_rounds": scen([100, 90, 80, 70, 60]),
 "round 4 and nogain streak 2 -> precedence max_rounds": scen([100, 90, 80, 80, 80]),
 "9 sessions running": scen([100, 90], sessions=[(1, "F1"), (1, "F2"), (1, "F3"), (2, "F1"), (2, "F2"), (2, "F3"), (3, "F1"), (3, "F2"), (3, "F3")]),
 "10 sessions -> max_sessions": scen([100, 90], sessions=[(1, "F1"), (1, "F2"), (1, "F3"), (2, "F1"), (2, "F2"), (2, "F3"), (3, "F1"), (3, "F2"), (3, "F3"), (4, "F1")]),
 "round-0 attempts do not count as session": scen([100, 90], sessions=[(0, "seed")] + [(1, "F1")]),
}
for k, v in cases.items(): print(f"{k:60s}", v)
json.dump({k: list(v) for k, v in cases.items()}, open("results/tester/467/stoprule.json", "w"), indent=1)
