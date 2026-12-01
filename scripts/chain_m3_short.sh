#!/usr/bin/env bash
# M3: subset-aware schedule experiment — short-schedule runs on 53-frame subsets,
# then val + spatial evals per checkpoint. Tests (subset x schedule) co-design for v6.
set -u
NFS=/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector
VAL=1,49,95,130,165,200
pick_gpu(){ nvidia-smi --query-gpu=index,memory.free --format=csv,noheader,nounits | sort -t, -k2 -rn | head -1 | cut -d, -f1; }
GPUS=($(nvidia-smi --query-gpu=index,memory.free --format=csv,noheader,nounits | sort -t, -k2 -rn | head -3 | cut -d, -f1))
echo "train gpus: ${GPUS[0]} ${GPUS[1]} ${GPUS[2]}"

bash ${NFS}/scripts/run_cfg_one.sh stereomis_v5_short6k stereomis_p1_seg7241 ${NFS}/selections/stereomis/dual_v5_full_b030.json ${GPUS[0]} default_6k.py "3000 6000" > ${NFS}/logs/train_v5_s6k.log 2>&1 &
P1=$!
bash ${NFS}/scripts/run_cfg_one.sh stereomis_v5_short9k stereomis_p1_seg7241 ${NFS}/selections/stereomis/dual_v5_full_b030.json ${GPUS[1]} default_9k.py "3000 6000 9000" > ${NFS}/logs/train_v5_s9k.log 2>&1 &
P2=$!
bash ${NFS}/scripts/run_cfg_one.sh stereomis_uniform_short9k stereomis_p1_seg7241 ${NFS}/selections/stereomis/dual_uniform_b030.json ${GPUS[2]} default_9k.py "3000 6000 9000" > ${NFS}/logs/train_uni_s9k.log 2>&1 &
P3=$!
wait $P1 $P2 $P3

for RUN in stereomis_v5_short6k stereomis_v5_short9k stereomis_uniform_short9k; do
  for IT in 3000 6000 9000; do
    [ -f ${NFS}/runs/${RUN}/point_cloud/iteration_${IT}/point_cloud.ply ] || { echo "skip ${RUN} it${IT} (no ply)"; continue; }
    bash ${NFS}/scripts/eval_val.sh ${RUN} $(pick_gpu) ${IT} ${VAL} || echo "EVAL_FAIL val ${RUN} ${IT}"
    bash ${NFS}/scripts/eval_dual.sh ${RUN} $(pick_gpu) spatial stereomis ${IT} || echo "EVAL_FAIL sp ${RUN} ${IT}"
  done
done

if [ -f ${NFS}/runs/stereomis_v5_full_b030/point_cloud/iteration_3000/point_cloud.ply ]; then
  bash ${NFS}/scripts/eval_val.sh stereomis_v5_full_b030 $(pick_gpu) 3000 ${VAL} || echo "EVAL_FAIL val b030"
fi

echo M3_SHORT_DONE
