#!/bin/bash
NEW=/home/digimonk/Projects/su2qc-wt/bench308; OLD=/home/digimonk/Projects/su2qc-wt/bench308-old; OUT=/home/digimonk/Projects/su2qc-encoding/results/benchmarks/m12/raw/ab
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=20261104
mkdir -p $OUT; CAP=/home/digimonk/Projects/su2qc-encoding/tools/run-capped
S=/home/digimonk/Projects/su2qc-encoding/results/benchmarks/m12/scripts/w_ab.py
for i in 1 2 3 4 5 6; do
  if [ $((i%2)) = 1 ]; then ORD="old new"; else ORD="new old"; fi
  for v in $ORD; do R=$([ $v = old ] && echo $OLD || echo $NEW)
    echo "$v $i load $(cut -d' ' -f1-3 /proc/loadavg)"
    ( cd $R; BENCH_ROOT=$R PYTHONPATH=$R/src $CAP taskset -c 2 python $S ) | grep RESULT | cut -c8- > $OUT/${v}_$i.json
  done
done
echo DONE
