#!/bin/bash
# M17 new baselines: (a)/(b) kslink wrap-loop `candidate --full` of the headline and the seed (HEAD worktree), (c) one composition verdict.  3 repeats each, alternating, fresh process, CPU 2.
P=/home/digimonk/Projects/su2qc-encoding; D=$P/results/benchmarks/m17; S=$D/scripts; R=$P/tools/run-capped
NEW=$P/scratch/wt517-new
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=20261104
mkdir -p $D/raw/wrap $D/raw/compose
HEAD=F1-transcoder/004-split-3x3-mux-parallel-walk-cg92.py; SEED=seed/000-wrap-general.py
for i in 1 2 3; do
  for prog in $SEED $HEAD; do
    n=$(echo $prog | cut -d/ -f1); L=$(cut -d' ' -f1-3 /proc/loadavg); echo "$(date +%T) wrap $n rep$i load $L"
    ( cd $NEW; PYTHONPATH=$NEW/src LOAD_START="$L" $R taskset -c 2 python $S/w_cmd.py ks_$n -- python -m su2plaq.j1.kswrap.loop candidate compress/programs/kslink_j1/$prog --full | grep CMDRESULT | cut -c11- ) > $D/raw/wrap/${n}_$i.json
  done
  L=$(cut -d' ' -f1-3 /proc/loadavg); echo "$(date +%T) compose rep$i load $L"
  ( cd $NEW; BENCH_ROOT=$NEW LOAD_START="$L" $R taskset -c 2 python $S/w_cs.py compress/programs/kslink_j1/$HEAD | grep RESULT | cut -c8- ) > $D/raw/compose/compose_$i.json
done
echo DONE $(date +%T)
