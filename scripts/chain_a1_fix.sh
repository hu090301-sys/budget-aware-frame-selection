#!/usr/bin/env bash
# Round A fix: retrain stereomis V5/Uniform @30k (correct data dir), then eval + it25000 retry.
NFS=/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector
bash ${NFS}/scripts/run_long_retry.sh stereomis_v5_long30k stereomis_p1_seg7241 ${NFS}/selections/stereomis/dual_v5_full_b030.json 0 > ${NFS}/logs/retry_v5_30k.log 2>&1 &
P1=$!
bash ${NFS}/scripts/run_long_retry.sh stereomis_uniform_long30k stereomis_p1_seg7241 ${NFS}/selections/stereomis/dual_uniform_b030.json 3 > ${NFS}/logs/retry_uni_30k.log 2>&1 &
P2=$!
wait $P1 $P2
for RUN in stereomis_v5_long30k stereomis_uniform_long30k; do
  if [ ! -f ${NFS}/runs/${RUN}/point_cloud/iteration_30000/point_cloud.ply ]; then echo "FATAL ${RUN} missing ply"; continue; fi
  for TS in interp spatial; do
    for ATT in 1 2 3; do bash ${NFS}/scripts/eval_dual.sh ${RUN} 5 ${TS} stereomis 30000 && break; sleep 180; done
  done
done
for ATT in 1 2 3; do bash ${NFS}/scripts/eval_dual.sh stereomis_full_long30k 5 spatial stereomis 25000 && break; sleep 180; done
echo ROUND_A_DONE
