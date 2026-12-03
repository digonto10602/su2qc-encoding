import functools, hashlib, json, pathlib, tempfile, time, sys
from su2plaq.j1.compress.seeds import GENERAL_PROGRAM
from su2plaq.j1.wrap import loop as L, registry as WR
from su2plaq.compress import archive as A

tmp = pathlib.Path(tempfile.mkdtemp(prefix="t467-", dir="scratch/tester467")).resolve()
sha = hashlib.sha256(GENERAL_PROGRAM.encode()).hexdigest()
f = tmp / "compress/programs/spinnet_j1/seed/000-general.py"; f.parent.mkdir(parents=True); f.write_text(GENERAL_PROGRAM)
(tmp / "compress/specs").mkdir(parents=True)
(tmp / "compress/specs/lsh_j1-core.json").write_text(json.dumps({"encoding": "lsh_j1", "core_encoding": "spinnet_j1", "m13_tag": "milestone-13", "entry_id": "x",
   "robust_key": [1, 1, 0, 1, 1], "program_path": "compress/programs/spinnet_j1/seed/000-general.py", "program_sha256": sha}))
real_headline = L.headline
L.KIND = "UE"
L.headline = functools.partial(real_headline, kind="UE")
t = time.time()
info = L.seed_round(tmp, kind="UE")
print("seed_round", info, round(time.time() - t, 1), "s")
out = {"tmp": str(tmp), "info": info}
for rel in ["compress/programs/lsh_j1/seed/000-wrap-general.py", "results/compress/lsh_j1/round-000.json", "results/compress/lsh_j1/stop.json",
            "compress/attempts/lsh_j1.jsonl", "results/compress/lsh_j1/robust.json"]:
    out[rel] = (tmp / rel).exists()
print(json.dumps(out, indent=1))
print(sorted(str(p.relative_to(tmp)) for p in tmp.rglob("*") if p.is_file()))
st = json.loads((tmp / "results/compress/lsh_j1/stop.json").read_text()); print(json.dumps({k: v for k, v in st.items() if k != "rounds"}), st["rounds"])
arch = A.Archive.load("lsh_j1", root=tmp, n_alt=2, strict=True)
(e,) = arch.entries(); print(e.id, e.valid, e.key, e.lean, e.evaluator_sha256 == WR.code_hash("lsh_j1"), e.metrics_raw)
rec = json.loads((tmp / "results/compress/lsh_j1/round-000.json").read_text()); print("core_calls", rec["candidates"][0]["metrics"]["core_calls"], rec["candidates"][0]["verdict"])
# second identical program skipped as seen
d = tmp / "compress/programs/lsh_j1/F1"; d.mkdir(); (d / "001-copy.py").write_text((tmp / "compress/programs/lsh_j1/seed/000-wrap-general.py").read_text())
i1 = L.run_round(1, root=tmp, kind="UE"); print("round1 (copy of seed under F1; different family text? same bytes -> seen)", i1)
json.dump(out, open("results/tester/467/seedround.json", "w"), indent=1, default=str)
