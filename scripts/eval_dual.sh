#!/usr/bin/env bash
# Usage: eval_dual.sh <run_name> <gpu_id> <interp|spatial|all> [dataset] [iteration]
set -euo pipefail
RUN_NAME="${1:?run_name}"
GPU_ID="${2:?gpu_id}"
TEST_SET="${3:?interp|spatial|all}"
DATASET="${4:-cutting}"
ITERATION="${5:-3000}"
NFS_ROOT=/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector
CODE_DIR=${NFS_ROOT}/code/Deform3DGS
RUN_DIR=${NFS_ROOT}/runs/${RUN_NAME}
LOG_DIR=${NFS_ROOT}/logs
SEL_DIR=${NFS_ROOT}/selections/${DATASET}
DATA_DIR=${NFS_ROOT}/data/${DATASET}
# Handle stereomis alias
if [ "${DATASET}" = "stereomis" ] && [ ! -d "${DATA_DIR}" ]; then
  DATA_DIR=${NFS_ROOT}/data/stereomis_p1_seg7241
fi
mkdir -p "${LOG_DIR}"
LOG_FILE="${LOG_DIR}/${RUN_NAME}.eval_${TEST_SET}_it${ITERATION}.log"
TEST_IDXS=$(python3 ${NFS_ROOT}/scripts/get_test_idxs.py "${TEST_SET}" "${DATASET}")
echo "[eval_dual] run=${RUN_NAME} test_set=${TEST_SET} dataset=${DATASET} gpu=${GPU_ID} iter=${ITERATION} idxs=${TEST_IDXS}"
export NFS_TEST_INDICES="${TEST_IDXS}"
export CUDA_VISIBLE_DEVICES="${GPU_ID}"
export PYTHONUNBUFFERED=1
for cand in "${RUN_NAME}.json" "${RUN_NAME#dual_}.json"; do
  if [[ -f "${SEL_DIR}/${cand}" ]]; then
    export NFS_SELECTION_FILE="${SEL_DIR}/${cand}"
    break
  fi
done
PYBIN="${HOME}/miniconda3/envs/endogs/bin/python"
cd "${CODE_DIR}"
echo "[eval_dual] render ${TEST_SET} for ${RUN_NAME} @${ITERATION}"
"${PYBIN}" render.py -s "${DATA_DIR}" --model_path "${RUN_DIR}" --iteration "${ITERATION}" \
  --skip_train --skip_video --configs arguments/endonerf/default.py 2>&1 | tee -a "${LOG_FILE}"
echo "[eval_dual] metrics ${TEST_SET} for ${RUN_NAME} @${ITERATION}"
"${PYBIN}" metrics.py --model_paths "${RUN_DIR}" -p test 2>&1 | tee -a "${LOG_FILE}"
if [[ -f "${RUN_DIR}/results.json" ]]; then
  cp "${RUN_DIR}/results.json" "${RUN_DIR}/results_${TEST_SET}_it${ITERATION}.json"
  echo "[eval_dual] saved results_${TEST_SET}_it${ITERATION}.json"
fi
