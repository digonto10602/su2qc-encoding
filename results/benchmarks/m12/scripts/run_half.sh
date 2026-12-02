#!/bin/bash
# jmax=1/2 regression guard for benchmark 308.  usage: run_half.sh <wt> <abs outdir>
WT=$1; OUT=$2; S301=$WT/results/benchmarks/spinnet-m4-scripts; S307=$WT/results/benchmarks/m11/scripts
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export BENCH_ROOT=$WT PYTHONPATH=$WT/src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=20261104 BENCH_SCR=$OUT
mkdir -p $OUT; cd $WT
CAP=/home/digimonk/Projects/su2qc-encoding/tools/run-capped
for t in enc_build eval_UB_auto eval_UE eval_step1 eval_UB_outer_physical eval_headline eval_twelve_UB; do
  for i in 1 2 3; do
    echo "$t proc $i load $(cut -d' ' -f1-3 /proc/loadavg)"
    $CAP taskset -c 2 python $S301/bench_worker_m4.py $t $OUT | grep RESULT | cut -c8- > $OUT/w301_${t}_$i.json
  done
done
for i in 1 2 3; do
  echo "cross proc $i load $(cut -d' ' -f1-3 /proc/loadavg)"
  $CAP taskset -c 2 python $S307/w_cross.py | grep RESULT | cut -c8- > $OUT/cross_$i.json
done
prog=compress/programs/lsh/F3/005-alpha-early-walk22.py
for i in 1 2 3; do
  echo "lsh eval proc $i load $(cut -d' ' -f1-3 /proc/loadavg)"
  $CAP taskset -c 2 python $S307/w_eval.py eval $prog 5 | grep RESULT | cut -c8- > $OUT/eval_lsh_headline_$i.json
done
for i in 1 2 3; do
  echo "lsh robust proc $i load $(cut -d' ' -f1-3 /proc/loadavg)"
  $CAP taskset -c 2 python $S307/w_eval.py robust $prog 5 | grep RESULT | cut -c8- > $OUT/robust_$i.json
done
echo DONE
