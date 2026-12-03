import sys, pathlib, json
sys.path.insert(0, "/home/digimonk/Projects/su2qc-encoding/src")
from su2plaq.lean import lemmas
d = pathlib.Path(sys.argv[1]); d.mkdir(parents=True, exist_ok=True)
(d/"001-x.py").write_text("# p\n")
(d/"001-x.lean").write_text("import Su2Plaq\n\ntheorem fact_a : (2 : Nat) + 2 = 4 := by decide\n\ntheorem fact_b (a b : Nat) : a + b = b + a := Nat.add_comm a b\n")
r = lemmas.check_program_lemmas(d/"001-x.py", timeout=float(sys.argv[2]))
print(sys.argv[1][-2:], r["status"], round(r["seconds"],1), repr(r["message"][:300]))
