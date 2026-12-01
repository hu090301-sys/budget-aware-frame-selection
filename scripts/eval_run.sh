#!/usr/bin/env bash
# Render the FIXED test split and compute PSNR/SSIM/LPIPS for one run.
#
# Usage:
#   eval_run.sh <run_name> <gpu_id> [data_dir] [iteration]
#
# Pipeline (matches Deform3DGS README):
#   python render.py  --model_path <run> --skip_train --skip_video
#   python metrics.py --model_path <run> -p test

set -euo pipefail

RUN_NAME="${1:?run_name required}"
GPU_ID="${2:?gpu_id required}"
DATA_DIR="${3:-${NFS_ROOT:-/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector}/data/pulling}"
ITERATION="${4:-3000}"

NFS_ROOT="${NFS_ROOT:-/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector}"
CODE_DIR="${NFS_ROOT}/code/Deform3DGS"
RUN_DIR="${NFS_ROOT}/runs/${RUN_NAME}"
LOG_DIR="${NFS_ROOT}/logs"
LOG_FILE="${LOG_DIR}/${RUN_NAME}.eval.log"

mkdir -p "${LOG_DIR}"

if [[ ! -d "${RUN_DIR}" ]]; then
  echo "FATAL: run dir not found: ${RUN_DIR}" >&2
  exit 2
fi

# Keep the same selection file so Scene() rebuilds the identical test split
# (test split is independent of selection, but the loader is shared).
SEL_JSON="${NFS_ROOT}/selections/${RUN_NAME}.json"
if [[ -f "${SEL_JSON}" ]]; then
  export NFS_SELECTION_FILE="${SEL_JSON}"
  echo "[eval] NFS_SELECTION_FILE=${SEL_JSON}"
else
  echo "[eval] no selection json for ${RUN_NAME}; using full train pool"
fi

export CUDA_VISIBLE_DEVICES="${GPU_ID}"
export PYTHONUNBUFFERED=1

# pin the endogs interpreter
PYBIN="${HOME}/miniconda3/envs/endogs/bin/python"
if [[ ! -x "${PYBIN}" ]]; then
  PYBIN="$(command -v python)"
fi

cd "${CODE_DIR}"

echo "[eval] render test split for ${RUN_NAME} (iteration=${ITERATION})"
"${PYBIN}" render.py \
  -s "${DATA_DIR}" \
  --model_path "${RUN_DIR}" \
  --iteration "${ITERATION}" \
  --skip_train --skip_video \
  --configs arguments/endonerf/default.py \
  2>&1 | tee -a "${LOG_FILE}"

echo "[eval] metrics for ${RUN_NAME}"
"${PYBIN}" metrics.py \
  --model_paths "${RUN_DIR}" \
  -p test \
  2>&1 | tee -a "${LOG_FILE}"

echo "[eval] done: ${RUN_NAME}"
if [[ -f "${RUN_DIR}/results.json" ]]; then
  echo "[eval] results.json:"
  cat "${RUN_DIR}/results.json"
fi
