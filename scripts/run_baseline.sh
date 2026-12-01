#!/usr/bin/env bash
# Run one Deform3DGS training job for a given frame-selection JSON.
#
# Usage:
#   run_baseline.sh <selection.json> <run_name> <gpu_id> [data_dir]
#
# Env contract:
#   NFS_ROOT      workspace root (default: /home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector)
#   NFS_SELECTION_FILE is set here from $1 so the patched loader picks it up.

set -euo pipefail

SEL_JSON="${1:?usage: run_baseline.sh <selection.json> <run_name> <gpu_id> [data_dir]}"
RUN_NAME="${2:?run_name required}"
GPU_ID="${3:?gpu_id required}"
DATA_DIR="${4:-${NFS_ROOT:-/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector}/data/pulling}"

NFS_ROOT="${NFS_ROOT:-/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector}"
CODE_DIR="${NFS_ROOT}/code/Deform3DGS"
OUT_ROOT="${NFS_ROOT}/runs"
LOG_DIR="${NFS_ROOT}/logs"

mkdir -p "${OUT_ROOT}" "${LOG_DIR}"

if [[ ! -f "${SEL_JSON}" ]]; then
  echo "FATAL: selection json not found: ${SEL_JSON}" >&2
  exit 2
fi
if [[ ! -d "${DATA_DIR}" ]]; then
  echo "FATAL: data dir not found: ${DATA_DIR}" >&2
  exit 2
fi

export NFS_SELECTION_FILE="${SEL_JSON}"
export CUDA_VISIBLE_DEVICES="${GPU_ID}"
export PYTHONUNBUFFERED=1

# pin the endogs interpreter (nohup/non-login shells pick up system python)
PYBIN="${HOME}/miniconda3/envs/endogs/bin/python"
if [[ ! -x "${PYBIN}" ]]; then
  PYBIN="$(command -v python)"
fi

RUN_DIR="${OUT_ROOT}/${RUN_NAME}"
mkdir -p "${RUN_DIR}"

LOG_FILE="${LOG_DIR}/${RUN_NAME}.log"

echo "[run] name        : ${RUN_NAME}"
echo "[run] selection   : ${SEL_JSON}"
echo "[run] data        : ${DATA_DIR}"
echo "[run] gpu         : ${GPU_ID}"
echo "[run] out         : ${RUN_DIR}"
echo "[run] log         : ${LOG_FILE}"

cd "${CODE_DIR}"

# Deform3DGS EndoNeRF entry. iterations=3000 comes from
# arguments/endonerf/default.py. expname controls the output subtree.
# --model_path points the run at our isolated workspace.
"${PYBIN}" train.py \
  -s "${DATA_DIR}" \
  --model_path "${RUN_DIR}" \
  --expname "${RUN_NAME}" \
  --configs arguments/endonerf/default.py \
  --port "$((6100 + GPU_ID))" \
  2>&1 | tee "${LOG_FILE}"

echo "[run] training finished: ${RUN_NAME}"
