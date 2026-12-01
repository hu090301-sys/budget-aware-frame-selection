#!/usr/bin/env bash
# Usage: eval_val.sh <run_name> <gpu_id> <iteration> <val_indices_csv> [data_dir_basename]
# Renders checkpoint on in-pool validation frames (NFS_TEST_INDICES) and computes metrics.
set -uo pipefail
NFS_ROOT=/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector
PYBIN="${HOME}/miniconda3/envs/endogs/bin/python"
NAME="${1:?name}"; GPU="${2:?gpu}"; IT="${3:?iter}"; VAL="${4:?val_csv}"; DATA="${5:-stereomis_p1_seg7241}"
export NFS_TEST_INDICES="${VAL}"
export CUDA_VISIBLE_DEVICES="${GPU}"
export PYTHONUNBUFFERED=1
RUN_DIR="${NFS_ROOT}/runs/${NAME}"
LOG="${NFS_ROOT}/logs/${NAME}.val_it${IT}.log"
mkdir -p "${NFS_ROOT}/logs"
cd "${NFS_ROOT}/code/Deform3DGS"
echo "[eval_val] ${NAME} it=${IT} val=${VAL} gpu=${GPU}"
"${PYBIN}" render.py -s "${NFS_ROOT}/data/${DATA}" --model_path "${RUN_DIR}" --iteration "${IT}" \
  --skip_train --skip_video --configs arguments/endonerf/default.py 2>&1 | tee "${LOG}"
"${PYBIN}" metrics.py --model_paths "${RUN_DIR}" -p test 2>&1 | tee -a "${LOG}"
cp "${RUN_DIR}/results.json" "${RUN_DIR}/results_val_it${IT}.json"
echo "[eval_val] done ${NAME} it=${IT}"
