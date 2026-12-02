#!/bin/bash
# A/B control for benchmark 308: new = HEAD worktree, old = 5e9f808 (benchmarked commit of report 307), interleaved on the same core.
NEW=/home/digimonk/Projects/su2qc-wt/bench308; OLD=/home/digimonk/Projects/su2qc-wt/bench308-old; OUT=$1
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=20261104 BENCH_SCR=$OUT
mkdir -p $OUT
CAP=/home/digimonk/Projects/su2qc-encoding/tools/run-capped
S=$NEW/results/benchmarks
prog=compress/programs/lsh/F3/005-alpha-early-walk22.py
one() { # tag root cmd...
  tag=$1; root=$2; shift 2
  echo "$tag load $(cut -d' ' -f1-3 /proc/loadavg)"
  ( cd $root; BENCH_ROOT=$root PYTHONPATH=$root/src $CAP taskset -c 2 "$@" ) | grep RESULT | cut -c8- > $OUT/$tag.json
}
for i in 1 2 3; do
  for t in eval_step1 eval_twelve_UB enc_build; do
    for v in old new; do R=$([ $v = old ] && echo $OLD || echo $NEW); one ${t}_${v}_$i $R python $R/results/benchmarks/spinnet-m4-scripts/bench_worker_m4.py $t $OUT; done
  done
  for v in old new; do R=$([ $v = old ] && echo $OLD || echo $NEW); one lsh_${v}_$i $R python $S/m11/scripts/w_eval.py eval $prog 5; done
done
for i in 1 2; do for v in old new; do R=$([ $v = old ] && echo $OLD || echo $NEW); one cross_${v}_$i $R python $S/m11/scripts/w_cross.py; done; done
echo DONE
