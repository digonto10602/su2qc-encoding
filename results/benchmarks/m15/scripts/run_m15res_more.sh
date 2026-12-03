#!/bin/bash
# scripts/m15_results.py in a throw-away clean clone (git clone of HEAD), cold then warm synthesis cache (run 1 fills clone/compress/cache).
P=/home/digimonk/Projects/su2qc-encoding; D=$P/results/benchmarks/m15; S=$D/scripts; R=$P/tools/run-capped; CL=$P/scratch/clone510
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=20261104
mkdir -p $D/raw/scripts; cd $CL
for i in warm2 warm3; do
  git checkout -q -- results; git status --short | head -3
  L=$(cut -d' ' -f1-3 /proc/loadavg); echo "$(date +%T) m15_results $i load $L"
  LOAD_START="$L" $R taskset -c 2 python $S/w_script.py scripts/m15_results.py --root $CL > $D/raw/scripts/m15_results_$i.out 2>&1
  echo rc $?; tail -n 5 $D/raw/scripts/m15_results_$i.out
done
echo DONE $(date +%T)
