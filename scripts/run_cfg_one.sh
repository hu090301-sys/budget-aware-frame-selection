#!/usr/bin/env bash
# Usage: run_cfg_one.sh <name> <data_dir_basename> <sel_json|none> <gpu> <config_file> <save_iters>
set -uo pipefail
NFS_ROOT="${NFS_ROOT:-/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector}"
PYBIN="${HOME}/miniconda3/envs/endogs/bin/python"
NAME="${1:?name}"; DATA="${2:?data}"; SEL="${3:?sel}"; GPU="${4:?gpu}"; CONFIG="${5:?config}"; SAVE="${6:?save_iters}"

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
echo "[run] name=${NAME} data=${DATA} gpu=${GPU} sel=${SEL} cfg=${CONFIG} save=${SAVE} test=${NFS_TEST_INDICES}"
"${PYBIN}" train.py -s "${NFS_ROOT}/data/${DATA}" --model_path "${RUN_DIR}" --expname "${NAME}" \
  --configs "arguments/endonerf/${CONFIG}" \
  --save_iterations ${SAVE} \
  --port "$((6200 + GPU))" 2>&1 | tee "${LOG_FILE}"
echo "[run] training finished: ${NAME}"
