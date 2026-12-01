#!/usr/bin/env bash
# M2-A/B: validation-frame checkpoint sweep (3 runs) + V5 spatial checkpoint sweep + Full spatial@3000.
# Purpose: post-hoc sequential stopping-rule validation for "necessary frames" v6.
set -u
NFS=/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector
VAL=1,49,95,130,165,200
pick_gpu(){ nvidia-smi --query-gpu=index,memory.free --format=csv,noheader,nounits | sort -t, -k2 -rn | head -1 | cut -d, -f1; }

for RUN in stereomis_v5_long30k stereomis_uniform_long30k stereomis_full_long30k; do
  for IT in 3000 6000 10000 15000 20000 25000 30000; do
    if [ -f ${NFS}/runs/${RUN}/results_val_it${IT}.json ]; then echo "skip val ${RUN} ${IT}"; continue; fi
    bash ${NFS}/scripts/eval_val.sh ${RUN} $(pick_gpu) ${IT} ${VAL} || echo "EVAL_FAIL val ${RUN} ${IT}"
  done
done

for IT in 3000 6000 10000 15000 20000 25000 30000; do
  if [ -f ${NFS}/runs/stereomis_v5_long30k/results_spatial_it${IT}.json ]; then echo "skip sp v5 ${IT}"; continue; fi
  bash ${NFS}/scripts/eval_dual.sh stereomis_v5_long30k $(pick_gpu) spatial stereomis ${IT} || echo "EVAL_FAIL sp v5 ${IT}"
done

if [ ! -f ${NFS}/runs/stereomis_full_long30k/results_spatial_it3000.json ]; then
  bash ${NFS}/scripts/eval_dual.sh stereomis_full_long30k $(pick_gpu) spatial stereomis 3000 || echo "EVAL_FAIL sp full 3000"
fi

echo M2_EVALS_DONE
