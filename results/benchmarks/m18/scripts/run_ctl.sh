#!/bin/bash
P=/home/digimonk/Projects/su2qc-encoding; D=$P/results/benchmarks/m18; S=$D/scripts; R=$P/tools/run-capped
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=20261104
mkdir -p $D/raw/ctl; H=F1-transcoder/004-split-3x3-mux-parallel-walk-cg92.py
for i in 1 2 3; do for v in ctl new; do
  W=$P/scratch/wt18; [ $v = ctl ] && W=$P/scratch/wt18-ctl
  L=$(cut -d' ' -f1-3 /proc/loadavg); echo "$(date +%T) $v rep$i load $L"
  ( cd $W; PYTHONPATH=$W/src LOAD_START="$L" $R taskset -c 2 python $S/w_cmd.py ks_head_$v -- python -m su2plaq.j1.kswrap.loop candidate compress/programs/kslink_j1/$H --full | grep CMDRESULT | cut -c11- ) > $D/raw/ctl/${v}_$i.json
done; done; echo DONE
