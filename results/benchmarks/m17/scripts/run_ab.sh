#!/bin/bash
# M17 gate benchmark driver.  One timed job at a time, each `tools/run-capped taskset -c 2 python ...` in a fresh process.
# A/B: old = milestone-15 (63544be), new = HEAD 33ba620; 3 reps, order alternates with the repetition (odd: old first).
P=/home/digimonk/Projects/su2qc-encoding; D=$P/results/benchmarks/m17; S=$D/scripts; R=$P/tools/run-capped
OLD=$P/scratch/wt517-old; NEW=$P/scratch/wt517-new
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=20261104
run() { # label root worker task nrep outfile
  L=$(cut -d' ' -f1-3 /proc/loadavg); echo "$(date +%T) $1 load $L"
  ( cd $2; BENCH_ROOT=$2 LOAD_START="$L" $R taskset -c 2 python $S/$3 $4 $5 | grep RESULT | cut -c8- ) > $6
}
mkdir -p $D/raw/ab $D/raw/m13 $D/raw/m14 $D/raw/m16
PROG=compress/programs/spinnet_j1/F3-valueflags/007-c15-carries-forever-nodes-to-step-end.py
for i in 1 2 3; do
  if [ $((i%2)) = 1 ]; then ORD="old new"; else ORD="new old"; fi
  for spec in "J build 5" "J exact 3" "J eval_UB 3" "J eval_step 3" "J eval_UE 3" "J physical_step 2" "C full" "C trial" "L build 3" "L eval_UE 3" "L eval_UB 3" "L eval_step 3" "K build 3" "K basis_error 3" "K eval_UE 3" "K eval_UB 3" "K eval_step 3"; do
    set -- $spec; w=$1; t=$2; n=$3
    for v in $ORD; do r=$([ $v = old ] && echo $OLD || echo $NEW)
      case $w in
        J) run "AB $v j1 $t rep$i" $r w_j1.py $t $n $D/raw/ab/${v}_${t}_$i.json;;
        C) run "AB $v m13cli $t rep$i" $r w_cli.py $PROG $t $D/raw/m13/${v}_cli_${t}_$i.json;;
        L) run "AB $v m14 lsh $t rep$i" $r w_lsh.py $t $n $D/raw/m14/${v}_${t}_$i.json;;
        K) run "AB $v m16 ks $t rep$i" $r w_ks.py $t $n $D/raw/m16/${v}_${t}_$i.json;;
      esac
    done
  done
done
echo DONE $(date +%T)
