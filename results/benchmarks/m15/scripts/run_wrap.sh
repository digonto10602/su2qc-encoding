#!/bin/bash
# M15 new baselines: wrap-loop candidate evaluator (HEAD worktree), 3 repeats per program, alternating; then m15_results.py in a clean clone (warm and cold synthesis cache).
P=/home/digimonk/Projects/su2qc-encoding; D=$P/results/benchmarks/m15; S=$D/scripts; R=$P/tools/run-capped
NEW=$P/scratch/wt510-new; CL=$P/scratch/clone510
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=20261104
mkdir -p $D/raw/wrap
for i in 1 2 3; do
  for prog in seed/000-wrap-general.py F2-relaxed/004-reordered-gauss-sites-depth.py; do
    n=$(echo $prog | cut -d/ -f1); L=$(cut -d' ' -f1-3 /proc/loadavg); echo "$(date +%T) wrap $n rep$i load $L"
    ( cd $NEW; PYTHONPATH=$NEW/src LOAD_START="$L" $R taskset -c 2 python $S/w_cmd.py wrap_$n -- python -m su2plaq.j1.wrap.loop candidate compress/programs/lsh_j1/$prog --full | grep CMDRESULT | cut -c11- ) > $D/raw/wrap/${n}_$i.json
  done
done
echo DONE $(date +%T)
