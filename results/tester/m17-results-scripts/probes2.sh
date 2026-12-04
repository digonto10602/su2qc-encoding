#!/bin/bash
R=/home/digimonk/Projects/su2qc-encoding; C=$R/scratch/tester-m17clone; cd $C
git status --short | head -3
cm() { git -c user.name=t -c user.email=t@t commit -qam "$1"; }
rm -f results/j1/kslink/compressed.json
echo "== P1 dirty, no flag"; echo " " >> docs/METHODS.md; python $R/scripts/m17_results.py --root $C --reuse-archive-verdicts 2>&1 | grep -E "Error" | head -2; git checkout -q docs/METHODS.md
f=compress/programs/kslink_j1/F1-transcoder/003-onetoffoli-slot-3x3-onehot-cg92.py
echo "== P8 tampered program (comment appended), reuse mode"; echo "# tamper" >> $f; cm p8; python $R/scripts/m17_results.py --root $C --reuse-archive-verdicts 2>&1 | grep -E "Error|^headline" | head -2; ls results/j1/kslink/compressed.json 2>&1 | tail -1; rm -f results/j1/kslink/compressed.json
echo "== P8b same, fresh mode"; python $R/scripts/m17_results.py --root $C 2>&1 | grep -E "Error|^headline|fresh" | head -3; ls results/j1/kslink/compressed.json 2>&1 | tail -1; git reset -q --hard HEAD~1
echo "== P9 stray entry file (untracked)"; cp compress/archive/kslink_j1/entries/r03-F2-relaxed-003.json compress/archive/kslink_j1/entries/r04-F2-fake-004.json; python $R/scripts/m17_results.py --root $C --reuse-archive-verdicts 2>&1 | grep -E "Error|^headline" | head -2; rm compress/archive/kslink_j1/entries/r04-F2-fake-004.json
echo "== P10 evaluator hash drift: archive entry stamped with wrong evaluator hash"; python - <<'P'
import json;p='compress/archive/kslink_j1/entries/r03-F2-relaxed-003.json';d=json.load(open(p));d['evaluator_sha256']='0'*64;open(p,'w').write(json.dumps(d,indent=1)+'\n')
P
cm p10; python $R/scripts/m17_results.py --root $C --reuse-archive-verdicts 2>&1 | grep -E "Error|^headline" | head -2; git reset -q --hard HEAD~1
git status --short | head -3
