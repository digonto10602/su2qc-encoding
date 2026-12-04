#!/usr/bin/env bash
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
cd /home/digimonk/Projects/su2qc-encoding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
O=results/tester/479
P=$O/progress.log
run(){ name=$1; shift; echo "$(date +%s) START $name head=$(git rev-parse --short HEAD)" >> $P; s=$(date +%s); "$@" > $O/$name.log 2>&1; rc=$?; e=$(date +%s); echo "$e END $name rc=$rc wall=$((e-s))s head=$(git rev-parse --short HEAD)" >> $P; }
run unit tools/pytest-safe -n 8 -q -rfE tests/unit
run m2 tools/pytest-safe -n 3 -q -rfEs tests/acceptance/m2
for m in m0 m1 m2c m3 m3x m4 m5 m5x m6 m7 m8 m9 m10 m11 m12 m13 m14 m15 m16; do
  run $m tools/pytest-safe -n 8 -q -rfEs tests/acceptance/$m
done
run m17 tools/pytest-safe -n 4 -q -rfEs tests/acceptance/m17
run collect python -m pytest --collect-only -q tests/acceptance
run lock bash -c 'python tools/check_lock.py && ~/.claude/bin/acceptance-check'
git status --short > $O/git-status-after.txt
echo "$(date +%s) ALLDONE" >> $P
