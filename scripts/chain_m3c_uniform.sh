#!/usr/bin/env bash
# M3c: retrain stereomis_uniform_short9k (OOM victim) with retry, then val+spatial evals.
set -u
NFS=/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector
VAL=1,49,95,130,165,200
pick_gpu(){ nvidia-smi --query-gpu=index,memory.free --format=csv,noheader,nounits | sort -t, -k2 -rn | head -1 | cut -d, -f1; }
for ATT in 1 2 3 4 5 6 7 8; do
  G=$(pick_gpu)
  bash ${NFS}/scripts/run_cfg_one.sh stereomis_uniform_short9k stereomis_p1_seg7241 ${NFS}/selections/stereomis/dual_uniform_b030.json ${G} default_9k.py "3000 6000 9000" > ${NFS}/logs/train_uni_s9k.log 2>&1
  grep -q "Training complete" ${NFS}/logs/stereomis_uniform_short9k.train.log 2>/dev/null && { echo "uniform trained (attempt ${ATT})"; break; }
  echo "attempt ${ATT} incomplete, sleep 300"; sleep 300
done
for IT in 3000 6000 9000; do
  [ -f ${NFS}/runs/stereomis_uniform_short9k/point_cloud/iteration_${IT}/point_cloud.ply ] || { echo "skip ${IT}"; continue; }
  bash ${NFS}/scripts/eval_val.sh stereomis_uniform_short9k $(pick_gpu) ${IT} ${VAL} || echo "EVAL_FAIL val uni ${IT}"
  bash ${NFS}/scripts/eval_dual.sh stereomis_uniform_short9k $(pick_gpu) spatial stereomis ${IT} || echo "EVAL_FAIL sp uni ${IT}"
done
echo M3C_DONE
