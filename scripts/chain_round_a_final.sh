#!/usr/bin/env bash
# Round A final: retrain stereomis V5/Uniform/Full @30k with correct dual split,
# then interp/spatial evals @30000 + Full convergence trajectory (6k-25k, eval only).
set -u
NFS=/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector

bash ${NFS}/scripts/run_long_retry.sh stereomis_v5_long30k stereomis_p1_seg7241 ${NFS}/selections/stereomis/dual_v5_full_b030.json 3 > ${NFS}/logs/retry_v5_30k.log 2>&1 &
P1=$!
bash ${NFS}/scripts/run_long_retry.sh stereomis_uniform_long30k stereomis_p1_seg7241 ${NFS}/selections/stereomis/dual_uniform_b030.json 4 > ${NFS}/logs/retry_uni_30k.log 2>&1 &
P2=$!
bash ${NFS}/scripts/run_long_retry.sh stereomis_full_long30k stereomis_p1_seg7241 none 1 > ${NFS}/logs/retry_full_30k.log 2>&1 &
P3=$!
wait $P1 $P2 $P3

for RUN in stereomis_v5_long30k stereomis_uniform_long30k stereomis_full_long30k; do
  if [ ! -f ${NFS}/runs/${RUN}/point_cloud/iteration_30000/point_cloud.ply ]; then
    echo "FATAL ${RUN} missing ply30k"
    continue
  fi
  for TS in interp spatial; do
    OK=""
    for ATT in 1 2 3 4; do
      G=$(nvidia-smi --query-gpu=index,memory.free --format=csv,noheader,nounits | sort -t, -k2 -rn | head -1 | cut -d, -f1)
      bash ${NFS}/scripts/eval_dual.sh ${RUN} ${G} ${TS} stereomis 30000 && OK=1 && break
      sleep 180
    done
    [ -z "${OK}" ] && echo "EVAL_FAIL ${RUN} ${TS}"
  done
done

# Convergence trajectory from retrained Full checkpoints (spatial, eval only)
for IT in 6000 10000 15000 20000 25000; do
  for ATT in 1 2 3 4; do
    G=$(nvidia-smi --query-gpu=index,memory.free --format=csv,noheader,nounits | sort -t, -k2 -rn | head -1 | cut -d, -f1)
    bash ${NFS}/scripts/eval_dual.sh stereomis_full_long30k ${G} spatial stereomis ${IT} && break
    sleep 180
  done
done

echo ROUND_A_DONE
