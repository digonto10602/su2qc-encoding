#!/bin/bash
# M18 gate benchmark. Worktree scratch/wt18 = dbd4f21 (clean, compress/cache copied). One heavy job at a time, tools/run-capped, taskset -c 2 for single-thread jobs.
P=/home/digimonk/Projects/su2qc-encoding; D=$P/results/benchmarks/m18; S=$D/scripts; R=$P/tools/run-capped; W=$P/scratch/wt18
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=20261104
mkdir -p $D/raw/{wrap,compose,m18}
ld(){ cut -d' ' -f1-3 /proc/loadavg; }
HEAD=F1-transcoder/004-split-3x3-mux-parallel-walk-cg92.py; SEED=seed/000-wrap-general.py
# --- A: M17 quantities (same commands as report 311)
for i in 1 2 3; do
  for prog in $SEED $HEAD; do
    n=$(echo $prog | cut -d/ -f1); L=$(ld); echo "$(date +%T) wrap $n rep$i load $L"
    ( cd $W; PYTHONPATH=$W/src LOAD_START="$L" $R taskset -c 2 python $S/w_cmd.py ks_$n -- python -m su2plaq.j1.kswrap.loop candidate compress/programs/kslink_j1/$prog --full | grep CMDRESULT | cut -c11- ) > $D/raw/wrap/${n}_$i.json
  done
  L=$(ld); echo "$(date +%T) compose rep$i load $L"
  ( cd $W; BENCH_ROOT=$W LOAD_START="$L" $R taskset -c 2 python $S/w_cs.py compress/programs/kslink_j1/$HEAD | grep RESULT | cut -c8- ) > $D/raw/compose/compose_$i.json
done
# --- B: M18 modes (in the worktree, --root = worktree)
L=$(ld); echo "$(date +%T) embed rep1 load $L"
( cd $W; LOAD_START="$L" PYTHONPATH=$W/src $R taskset -c 2 python $S/w_cmd.py m18_embed -- python scripts/m18_results.py --root $W --embed docs/report-15-jmax1-cross-encoding.md --html docs/report-14-plaquette-explainer.html | grep CMDRESULT | cut -c11- ) > $D/raw/m18/embed_1.json
L=$(ld); echo "$(date +%T) m18 FULL load $L"
( cd $W; LOAD_START="$L" PYTHONPATH=$W/src $R taskset -c 2 python $S/w_cmd.py m18_full -- python scripts/m18_results.py --root $W | grep CMDRESULT | cut -c11- ) > $D/raw/m18/full_1.json
L=$(ld); echo "$(date +%T) m18 skip load $L"
( cd $W; LOAD_START="$L" PYTHONPATH=$W/src $R taskset -c 2 python $S/w_cmd.py m18_skip -- python scripts/m18_results.py --root $W --skip-robust-pairs | grep CMDRESULT | cut -c11- ) > $D/raw/m18/skip_1.json
for i in 2 3; do
L=$(ld); echo "$(date +%T) embed rep$i load $L"
( cd $W; LOAD_START="$L" PYTHONPATH=$W/src $R taskset -c 2 python $S/w_cmd.py m18_embed -- python scripts/m18_results.py --root $W --embed docs/report-15-jmax1-cross-encoding.md --html docs/report-14-plaquette-explainer.html | grep CMDRESULT | cut -c11- ) > $D/raw/m18/embed_$i.json
done
# --- C: acceptance m18 not-slow (main tree)
cd $P
L=$(ld); echo "$(date +%T) m18 acceptance not-slow load $L"
( LOAD_START="$L" python $S/w_cmd.py m18_accept -- tools/pytest-safe -n 4 -q -m "not slow" tests/acceptance/m18 | grep CMDRESULT | cut -c11- ) > $D/raw/m18/accept_1.json
echo DONE $(date +%T)
