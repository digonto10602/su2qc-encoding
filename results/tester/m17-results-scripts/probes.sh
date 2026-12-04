#!/bin/bash
# refusal probes for scripts/m17_results.py in the clone (reuse mode where the evaluation is not the point)
R=/home/digimonk/Projects/su2qc-encoding; C=$R/scratch/tester-m17clone; cd $C
run() { python $R/scripts/m17_results.py --root $C "$@" 2>&1 | grep -E "RuntimeError|Error|WARNING|^headline " | head -3; echo "  -> exit ${PIPESTATUS[0]}; compressed.json mtime: $(stat -c %Y $C/results/j1/kslink/compressed.json)"; }
rm -f $C/results/j1/kslink/compressed.json
cm() { git -c user.name=t -c user.email=t@t commit -qam "$1"; }
echo "== P1 dirty tracked file, no flag"; echo " " >> docs/METHODS.md; run --reuse-archive-verdicts; ls results/j1/kslink/compressed.json 2>&1 | tail -1
echo "== P2 dirty + --allow-dirty (reuse)"; run --allow-dirty --reuse-archive-verdicts; python -c "import json;p=json.load(open('results/j1/kslink/compressed.json'))['provenance'];print(p['git_dirty'],p['gate_record'],p.get('dirty_allowed'),p.get('dry_run'))"; rm -f results/j1/kslink/compressed.json; git checkout -q docs/METHODS.md
echo "== P3 loop not stopped"; python - <<'P'
import json;p='results/compress/kslink_j1/stop.json';d=json.load(open(p));d['stop']=False;d['reason']=None;open(p,'w').write(json.dumps(d,indent=1)+'\n')
P
cm p3; run; run --allow-running --reuse-archive-verdicts; python -c "import json;p=json.load(open('results/j1/kslink/compressed.json'))['provenance'];print('allow-running:',p['gate_record'],p.get('dry_run'))"; rm -f results/j1/kslink/compressed.json; git reset -q --hard HEAD~1
echo "== P4 stale stop (last round file removed from stop list)"; python - <<'P'
import json;p='results/compress/kslink_j1/stop.json';d=json.load(open(p));d['rounds']=d['rounds'][:-1];open(p,'w').write(json.dumps(d,indent=1)+'\n')
P
cm p4; run; git reset -q --hard HEAD~1
echo "== P5 stale stop headline id"; python - <<'P'
import json;p='results/compress/kslink_j1/stop.json';d=json.load(open(p));d['rounds'][-1]['headline_id']='r02-F2-relaxed-002';open(p,'w').write(json.dumps(d,indent=1)+'\n')
P
cm p5; run; git reset -q --hard HEAD~1
echo "== P6 stale pin"; python - <<'P'
import json;p='compress/specs/kslink_j1-core.json';d=json.load(open(p));d['robust_key'][1]+=1;open(p,'w').write(json.dumps(d,indent=1)+'\n')
P
cm p6; run; git reset -q --hard HEAD~1
echo "== P7 late attempts line"; ls compress/attempts/ | head -3; echo '{"round": 4, "id": "x"}' >> compress/attempts/kslink_j1.jsonl; cm p7; run; git reset -q --hard HEAD~1
echo "== P8 tampered headline program, fresh mode"; f=$(python -c "import json;print(json.load(open('results/j1/kslink/compressed.json'))['headline']['program_path'])" 2>/dev/null || echo compress/programs/kslink_j1/F1-transcoder/003-*.py); echo $f
