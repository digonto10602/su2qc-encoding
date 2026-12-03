"""Refusal-path checks of scripts/m13_results.py on scratch copies of the real archive (no repo files modified)."""
import json, os, pathlib, shutil, subprocess, sys

REPO = pathlib.Path("/home/digimonk/Projects/su2qc-encoding")
WT = REPO / "scratch" / "wt13"
S = pathlib.Path("/tmp/claude-1000/-home-digimonk-Projects-su2qc-encoding/c0852fe6-e8f0-4e38-bdd5-b42d861ef247/scratchpad")
ENC = "spinnet_j1"


def mk(name):
    d = S / name
    shutil.rmtree(d, ignore_errors=True)
    for sub, what in (("compress/archive", ENC), ("compress/programs", ENC), ("results/compress", ENC)):
        (d / sub).mkdir(parents=True, exist_ok=True)
        shutil.copytree(REPO / sub / what, d / sub / what)
    for sub, f in (("compress/attempts", f"{ENC}.jsonl"), ("compress/ideation", f"{ENC}.md")):
        (d / sub).mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / sub / f, d / sub / f)
    return d


def edit(path, fn):
    d = json.loads(path.read_text())
    fn(d)
    path.write_text(json.dumps(d))


def run(d, *extra):
    env = dict(os.environ, PYTHONPATH="src")
    r = subprocess.run([sys.executable, "scripts/m13_results.py", "--root", str(d), *extra], cwd=WT, env=env, capture_output=True, text=True)
    return r.returncode, (r.stderr.strip().splitlines() or r.stdout.strip().splitlines() or [""])[-1][:260], (d / "results/j1/spinnet/m13-compressed.json").exists()


res = {}
rd = lambda d: d / "results/compress" / ENC
d = mk("rootA"); edit(rd(d) / "stop.json", lambda x: x.update(stop=False, reason=None)); res["A stop=false"] = run(d)
d = mk("rootA2"); edit(rd(d) / "stop.json", lambda x: x.update(stop=False, reason=None)); res["A2 stop=false + --allow-running (dry run, reuse verdicts)"] = run(d, "--allow-running", "--reuse-archive-verdicts")
d = mk("rootB"); edit(rd(d) / "stop.json", lambda x: x["rounds"].pop()); res["B stale stop.json (last round missing)"] = run(d)
d = mk("rootC"); edit(rd(d) / "stop.json", lambda x: x["rounds"][-1].update(headline_id="r06-F2-expreg-006")); res["C headline mismatch"] = run(d)
d = mk("rootD"); edit(rd(d) / "round-000.json", lambda x: x.update(external=[])); res["D no external row"] = run(d, "--reuse-archive-verdicts")
d = mk("rootE")
e = json.loads((REPO / "compress/archive" / ENC / "entries" / "r07-F3-valueflags-007.json").read_text())
with open(d / e["program_path"], "a") as f:
    f.write("# tamper\n")
res["E tampered headline program (fresh evaluation)"] = run(d)
for k, v in res.items():
    print(k, "->", v)
