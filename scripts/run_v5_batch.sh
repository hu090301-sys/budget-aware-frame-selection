#!/usr/bin/env bash
# V5 cross-dataset batch: evaluate pulling V5 + train stereomis V5/Uniform
set -uo pipefail

NFS_ROOT=/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector
LOGS=${NFS_ROOT}/logs
mkdir -p ${LOGS}

pick_gpu() {
  nvidia-smi --query-gpu=index,memory.used,memory.total --format=csv,noheader,nounits | \
    awk -F',' '{gsub(/ /,"",$2); gsub(/ /,"",$3); print $3-$2, $1}' | \
    sort -rn | head -1 | awk '{print $2}'
}

wait_for_gpu_min() {
  local min_mb=$1
  while true; do
    local best=$(nvidia-smi --query-gpu=index,memory.free --format=csv,noheader,nounits | \
      awk -F',' '{gsub(/ /,"",$2); if ($2 > max) {max=$2; idx=$1}} END {print idx, max}')
    local free_mb=$(echo $best | awk '{print $2}')
    if [ "$free_mb" -ge "$min_mb" ]; then
      echo "$best" | awk '{print $1}'
      return
    fi
    echo "[batch] waiting for GPU with ${min_mb}MB free (best: ${free_mb}MB)..." >&2
    sleep 30
  done
}

echo "[batch] ===== Starting V5 batch at $(date) ====="

# --- 1. Evaluate Pulling V5 (training done, just render+metrics) ---
echo "[batch] 1. Pulling V5 evaluation (interp + spatial)"
gpu=$(wait_for_gpu_min 1500)
echo "[batch] Using GPU ${gpu} for pulling V5 eval"

for test_set in interp spatial; do
  echo "[batch] Pulling V5 ${test_set}..."
  bash ${NFS_ROOT}/scripts/eval_dual.sh pulling_v5_full_b030 ${gpu} ${test_set} pulling \
    > ${LOGS}/pulling_v5_full_b030.eval_${test_set}.log 2>&1
  rc=$?
  if [ $rc -ne 0 ]; then
    echo "[batch] FAIL pulling_v5_full_b030 eval_${test_set} (rc=$rc)"
  else
    echo "[batch] OK pulling_v5_full_b030 eval_${test_set}"
  fi
done

# --- 2. Train + evaluate Pulling Uniform baseline ---
echo "[batch] 2. Pulling Uniform baseline (train + eval)"
gpu=$(wait_for_gpu_min 2000)
echo "[batch] Using GPU ${gpu} for pulling uniform"

export NFS_TEST_INDICES=$(python3 ${NFS_ROOT}/scripts/get_test_idxs.py all pulling)

if [ ! -f ${NFS_ROOT}/runs/pulling_uniform_b030/results_interp.json ]; then
  rm -rf ${NFS_ROOT}/runs/pulling_uniform_b030
  bash ${NFS_ROOT}/scripts/run_baseline.sh \
    ${NFS_ROOT}/selections/pulling/dual_uniform_b030.json \
    pulling_uniform_b030 ${gpu} ${NFS_ROOT}/data/pulling \
    > ${LOGS}/pulling_uniform_b030.train.log 2>&1
  rc=$?
  if [ $rc -ne 0 ]; then
    echo "[batch] FAIL pulling_uniform_b030 training (rc=$rc)"
  else
    echo "[batch] OK pulling_uniform_b030 training"
    for test_set in interp spatial; do
      bash ${NFS_ROOT}/scripts/eval_dual.sh pulling_uniform_b030 ${gpu} ${test_set} pulling \
        >> ${LOGS}/pulling_uniform_b030.eval_${test_set}.log 2>&1
    done
  fi
fi

# --- 3. Train + evaluate StereoMIS V5 ---
echo "[batch] 3. StereoMIS V5 (train + eval)"
gpu=$(wait_for_gpu_min 2500)
echo "[batch] Using GPU ${gpu} for stereomis V5"

TEST_IDXS=$(python3 ${NFS_ROOT}/scripts/get_test_idxs.py all stereomis)
export NFS_TEST_INDICES="${TEST_IDXS}"
echo "[batch] stereomis test idxs: ${TEST_IDXS}"

if [ ! -f ${NFS_ROOT}/runs/stereomis_v5_full_b030/results_interp.json ]; then
  rm -rf ${NFS_ROOT}/runs/stereomis_v5_full_b030
  bash ${NFS_ROOT}/scripts/run_baseline.sh \
    ${NFS_ROOT}/selections/stereomis/dual_v5_full_b030.json \
    stereomis_v5_full_b030 ${gpu} ${NFS_ROOT}/data/stereomis_p1_seg7241 \
    > ${LOGS}/stereomis_v5_full_b030.train.log 2>&1
  rc=$?
  if [ $rc -ne 0 ]; then
    echo "[batch] FAIL stereomis_v5_full_b030 training (rc=$rc)"
  else
    echo "[batch] OK stereomis_v5_full_b030 training"
    for test_set in interp spatial; do
      bash ${NFS_ROOT}/scripts/eval_dual.sh stereomis_v5_full_b030 ${gpu} ${test_set} stereomis \
        >> ${LOGS}/stereomis_v5_full_b030.eval_${test_set}.log 2>&1
    done
  fi
fi

# --- 4. Train + evaluate StereoMIS Uniform ---
echo "[batch] 4. StereoMIS Uniform (train + eval)"
gpu=$(wait_for_gpu_min 2500)
echo "[batch] Using GPU ${gpu} for stereomis uniform"

if [ ! -f ${NFS_ROOT}/runs/stereomis_uniform_b030/results_interp.json ]; then
  rm -rf ${NFS_ROOT}/runs/stereomis_uniform_b030
  bash ${NFS_ROOT}/scripts/run_baseline.sh \
    ${NFS_ROOT}/selections/stereomis/dual_uniform_b030.json \
    stereomis_uniform_b030 ${gpu} ${NFS_ROOT}/data/stereomis_p1_seg7241 \
    > ${LOGS}/stereomis_uniform_b030.train.log 2>&1
  rc=$?
  if [ $rc -ne 0 ]; then
    echo "[batch] FAIL stereomis_uniform_b030 training (rc=$rc)"
  else
    echo "[batch] OK stereomis_uniform_b030 training"
    for test_set in interp spatial; do
      bash ${NFS_ROOT}/scripts/eval_dual.sh stereomis_uniform_b030 ${gpu} ${test_set} stereomis \
        >> ${LOGS}/stereomis_uniform_b030.eval_${test_set}.log 2>&1
    done
  fi
fi

# --- 5. Train + evaluate StereoMIS Full ---
echo "[batch] 5. StereoMIS Full (train + eval)"
gpu=$(wait_for_gpu_min 3000)
echo "[batch] Using GPU ${gpu} for stereomis full"

if [ ! -f ${NFS_ROOT}/runs/stereomis_full_b100/results_interp.json ]; then
  rm -rf ${NFS_ROOT}/runs/stereomis_full_b100
  # Full = all train frames, no selection restriction
  unset NFS_SELECTION_FILE
  export NFS_TEST_INDICES="${TEST_IDXS}"
  export CUDA_VISIBLE_DEVICES="${gpu}"
  PYBIN="${HOME}/miniconda3/envs/endogs/bin/python"
  cd ${NFS_ROOT}/code/Deform3DGS
  ${PYBIN} train.py \
    -s ${NFS_ROOT}/data/stereomis_p1_seg7241 \
    --model_path ${NFS_ROOT}/runs/stereomis_full_b100 \
    --expname stereomis_full_b100 \
    --configs arguments/endonerf/default.py \
    --port $((6200 + gpu)) \
    > ${LOGS}/stereomis_full_b100.train.log 2>&1
  rc=$?
  if [ $rc -ne 0 ]; then
    echo "[batch] FAIL stereomis_full_b100 training (rc=$rc)"
  else
    echo "[batch] OK stereomis_full_b100 training"
    for test_set in interp spatial; do
      bash ${NFS_ROOT}/scripts/eval_dual.sh stereomis_full_b100 ${gpu} ${test_set} stereomis \
        >> ${LOGS}/stereomis_full_b100.eval_${test_set}.log 2>&1
    done
  fi
fi

echo "[batch] ===== All done at $(date) ====="
echo "[batch] Results summary:"
for d in pulling_v5_full_b030 pulling_uniform_b030 stereomis_v5_full_b030 stereomis_uniform_b030 stereomis_full_b100; do
  for ts in interp spatial; do
    f="${NFS_ROOT}/runs/${d}/results_${ts}.json"
    if [ -f "$f" ]; then
      echo "  ${d} [${ts}]: $(cat $f)"
    fi
  done
done
