#!/bin/bash
# cold on-disk synthesis cache: the worktree's compress/cache is renamed away before each run
P=/home/digimonk/Projects/su2qc-encoding; D=$P/results/benchmarks/m13-m16; S=$D/scripts; NEW=$P/scratch/wt309-new
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=20261104
cd $NEW; export BENCH_ROOT=$NEW
PROG=compress/programs/spinnet_j1/F3-valueflags/007-c15-carries-forever-nodes-to-step-end.py
for i in 1 2; do
  mv compress/cache compress/cache.warm$i 2>/dev/null
  L=$(cut -d' ' -f1-3 /proc/loadavg); echo "cold rep$i load $L"
  LOAD_START="$L" $P/tools/run-capped taskset -c 2 python $S/w_cli.py $PROG full 2>/dev/null | grep RESULT | cut -c8- > $D/raw/m13/cli_fullcold_$i.json
done
du -sh compress/cache* 
