#!/bin/bash
P=/home/digimonk/Projects/su2qc-encoding; D=$P/results/benchmarks/m13-m16; S=$D/scripts; R=$P/tools/run-capped; NEW=$P/scratch/wt309-new; O=$P/scratch/309-out
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=20261104
mkdir -p $O $D/raw/scripts; cd $NEW
for spec in "m14_results.py" "m16_results.py" "m16_direct_check.py --jobs 1 --chunks 0,6 --cache $O/cache --out $O/direct_check_2chunks.json"; do
  set -- $spec; n=${1%.py}; echo "$(date +%T) $n load $(cut -d' ' -f1-3 /proc/loadavg)"
  LOAD_START="$(cut -d' ' -f1-3 /proc/loadavg)" $R taskset -c 2 python $S/w_script.py scripts/$spec --root $O 2>&1 | tail -n 15 > $D/raw/scripts/$n.log
done
echo DONE $(date +%T)
