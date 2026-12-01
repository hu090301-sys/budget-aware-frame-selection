#!/usr/bin/env bash
# Usage: run_long_one.sh <name> <data_dir_basename> <sel_json|none> <gpu_id>
set -uo pipefail
NFS_ROOT="${NFS_ROOT:-/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector}"
PYBIN="${HOME}/miniconda3/envs/endogs/bin/python"
NAME="${1:?name}"; DATA="${2:?data}"; SEL="${3:?sel}"; GPU="${4:?gpu}"

NFS_TEST_INDICES="$(${PYBIN} ${NFS_ROOT}/scripts/get_test_idxs.py all ${DATA})" \
  || { echo "[run] FATAL: get_test_idxs.py failed for ${DATA}"; exit 1; }
export NFS_TEST_INDICES
[[ -n "${NFS_TEST_INDICES}" ]] || { echo "[run] FATAL: empty NFS_TEST_INDICES for ${DATA}"; exit 1; }
export CUDA_VISIBLE_DEVICES="${GPU}"
export PYTHONUNBUFFERED=1
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
if [[ "${SEL}" == "none" ]]; then unset NFS_SELECTION_FILE; else export NFS_SELECTION_FILE="${SEL}"; fi

RUN_DIR="${NFS_ROOT}/runs/${NAME}"
LOG_FILE="${NFS_ROOT}/logs/${NAME}.train.log"
mkdir -p "${RUN_DIR}" "${NFS_ROOT}/logs"
cd "${NFS_ROOT}/code/Deform3DGS"
echo "[run] name=${NAME} data=${DATA} gpu=${GPU} sel=${SEL} test=${NFS_TEST_INDICES}"
"${PYBIN}" train.py -s "${NFS_ROOT}/data/${DATA}" --model_path "${RUN_DIR}" --expname "${NAME}" \
  --configs arguments/endonerf/default_long.py \
  --save_iterations 3000 6000 10000 15000 20000 25000 30000 \
  --port "$((6200 + GPU))" 2>&1 | tee "${LOG_FILE}"
echo "[run] training finished: ${NAME}"
