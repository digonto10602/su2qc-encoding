import sys, json, numpy as np
sys.argv = ["x", "/dev/null"]
src = open(sys.argv[0] if False else "/tmp/claude-1000/-home-digimonk-Projects-su2qc-encoding/c0852fe6-e8f0-4e38-bdd5-b42d861ef247/scratchpad/negctl.py").read().split("# baseline (must pass)")[0]
exec(src)
out2 = {}
print("SN_WIRE", kc.SN_WIRE)
for s in (0, 8, 12):
    w = kc.SN_WIRE[s]
    def flipped(inverse=False, w=w):
        ops = orig_ops(False) + [("z", w)]
        return ke.kc.inverse_ops(ops) if inverse else ops
    kc.basis_change_ops = flipped
    ke._default_basis_error.cache_clear()
    qc = kc.wrap_core(sc.build_class(sigma, BETA))
    verdict(f"N1d_z_on_SNwire{s}(frame wire {w}) consistent Tprime", qc, Vc)
    out2[f"N1d_{s}_sim"] = sim_error(qc, "class", keys)[0]
    print("direct sim phase error", out2[f"N1d_{s}_sim"], flush=True)
res.update(out2)
json.dump(res, open("/home/digimonk/Projects/su2qc-encoding/results/tester/466/negctl2.json", "w"), indent=1, default=str)
