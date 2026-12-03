#!/bin/bash
# Benchmark 309 driver.  One timed job at a time, each `tools/run-capped taskset -c 2 python ...` in a fresh process.
# Part A: A/B of the j_max=1 spin-network quantities of report 308, old (05cb332) vs new (HEAD c421018), interleaved, order alternating with the repetition.
# Part B: new baselines on HEAD (M13 CLI, M14 LSH, M16 KS link).
P=/home/digimonk/Projects/su2qc-encoding; D=$P/results/benchmarks/m13-m16; S=$D/scripts; R=$P/tools/run-capped
OLD=$P/scratch/wt309-old; NEW=$P/scratch/wt309-new
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=20261104
run() { # label root worker task nrep outfile
  L=$(cut -d' ' -f1-3 /proc/loadavg); echo "$(date +%T) $1 load $L"
  ( cd $2; BENCH_ROOT=$2 LOAD_START="$L" $R taskset -c 2 python $S/$3 $4 $5 | grep RESULT | cut -c8- ) > $6
}
mkdir -p $D/raw/ab $D/raw/m13 $D/raw/m14 $D/raw/m16
PART=${1:-all}
if [ $PART = all ] || [ $PART = A ]; then
for i in 1 2 3; do
  for spec in "build 5" "exact 3" "eval_UB 3" "eval_step 3" "eval_UE 3" "physical_step 2"; do
    set -- $spec; t=$1; n=$2
    if [ $((i%2)) = 1 ]; then ORD="old new"; else ORD="new old"; fi
    for v in $ORD; do r=$([ $v = old ] && echo $OLD || echo $NEW)
      run "A $v $t rep$i" $r w_j1.py $t $n $D/raw/ab/${v}_${t}_$i.json
    done
  done
done
fi
if [ $PART = all ] || [ $PART = B ]; then
PROG=compress/programs/spinnet_j1/F3-valueflags/007-c15-carries-forever-nodes-to-step-end.py
for i in 1 2 3; do for m in full trial; do run "M13 cli $m rep$i" $NEW w_cli.py $PROG $m $D/raw/m13/cli_${m}_$i.json; done; done
for i in 1 2 3; do
  for t in build eval_UE eval_UB eval_step; do run "M14 lsh $t rep$i" $NEW w_lsh.py $t 3 $D/raw/m14/${t}_$i.json; done
  for t in build basis_error eval_UE eval_UB eval_step; do run "M16 ks $t rep$i" $NEW w_ks.py $t 3 $D/raw/m16/${t}_$i.json; done
done
fi
echo DONE $(date +%T)
