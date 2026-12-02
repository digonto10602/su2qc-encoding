#!/bin/bash
WT=/home/digimonk/Projects/su2qc-wt/bench308; OUT=/home/digimonk/Projects/su2qc-encoding/results/benchmarks/m12/raw
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export BENCH_ROOT=$WT OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=20261104
cd $WT; L=$(cut -d' ' -f1-3 /proc/loadavg); echo "tbar load $L"
LOAD_START="$L" /home/digimonk/Projects/su2qc-encoding/tools/run-capped taskset -c 2 python /home/digimonk/Projects/su2qc-encoding/results/benchmarks/m12/scripts/w_j1.py tbar_step 1 | grep RESULT | cut -c8- > $OUT/tbar_step_1.json
echo DONE
