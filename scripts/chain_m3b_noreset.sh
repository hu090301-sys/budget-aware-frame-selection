#!/usr/bin/env bash
# M3b: opacity-reset ablation — V5 subset, 9k short schedule WITHOUT opacity reset.
set -u
NFS=/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector
VAL=1,49,95,130,165,200
pick_gpu(){ nvidia-smi --query-gpu=index,memory.free --format=csv,noheader,nounits | sort -t, -k2 -rn | head -1 | cut -d, -f1; }

G=$(pick_gpu)
echo "train gpu: ${G}"
for ATT in 1 2 3 4 5 6; do
  G=$(pick_gpu)
  bash ${NFS}/scripts/run_cfg_one.sh stereomis_v5_short9k_noreset stereomis_p1_seg7241 ${NFS}/selections/stereomis/dual_v5_full_b030.json ${G} default_9k_noreset.py "3000 6000 9000" > ${NFS}/logs/train_v5_s9k_noreset.log 2>&1
  grep -q "Training complete" ${NFS}/logs/train_v5_s9k_noreset.log 2>/dev/null && { echo "noreset trained (attempt ${ATT})"; break; }
  echo "attempt ${ATT} incomplete, sleeping 300s"; sleep 300
done

for IT in 3000 6000 9000; do
  [ -f ${NFS}/runs/stereomis_v5_short9k_noreset/point_cloud/iteration_${IT}/point_cloud.ply ] || { echo "skip noreset it${IT}"; continue; }
  bash ${NFS}/scripts/eval_val.sh stereomis_v5_short9k_noreset $(pick_gpu) ${IT} ${VAL} || echo "EVAL_FAIL val noreset ${IT}"
  bash ${NFS}/scripts/eval_dual.sh stereomis_v5_short9k_noreset $(pick_gpu) spatial stereomis ${IT} || echo "EVAL_FAIL sp noreset ${IT}"
done

echo M3B_DONE
