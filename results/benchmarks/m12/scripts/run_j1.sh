#!/bin/bash
# usage: run_j1.sh <wt> <outdir> ; one measurement at a time, taskset -c 2, via tools/run-capped
WT=$1; OUT=$2; S=/home/digimonk/Projects/su2qc-encoding/results/benchmarks/m12/scripts
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export BENCH_ROOT=$WT OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=20261104
mkdir -p $OUT; cd $WT
run() { # task nproc nrep
  for i in $(seq 1 $2); do
    L=$(cut -d' ' -f1-3 /proc/loadavg); echo "$1 proc $i load $L"
    LOAD_START="$L" /home/digimonk/Projects/su2qc-encoding/tools/run-capped taskset -c 2 python $S/w_j1.py $1 $3 | grep RESULT | cut -c8- > $OUT/$1_$i.json
  done; }
run build 3 5
run exact 3 3
run eval_UB 3 3
run eval_step 3 3
run eval_UE 3 3
run physical_step 3 2
echo DONE
