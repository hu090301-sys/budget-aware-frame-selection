#!/usr/bin/env bash
# Run NFS-Smart at a fixed budget (default 30%) for 3 seeds, sequentially.
#
# Same execution path as run_baseline.sh + eval_run.sh so results are
# directly comparable to the full / uniform / random baselines.
#
# Usage:
#   bash run_smart.sh [budget_pct] [data_dir]
#   e.g. bash run_smart.sh 30

set -uo pipefail

# make sure the endogs conda env is active (nohup/non-login shells miss it)
if ! python -c "import torch" 2>/dev/null; then
  for p in "${HOME}/miniconda3/envs/endogs/bin" "${HOME}/anaconda3/envs/endogs/bin"; do
    if [[ -x "${p}/python" ]]; then
      export PATH="${p}:${PATH}"
      break
    fi
  done
fi

BUDGET_PCT="${1:-30}"
# selection files use zero-padded budget tags: smart_seed0_b030.json
BUDGET_TAG="$(printf '%03d' "${BUDGET_PCT}")"
NFS_ROOT="${NFS_ROOT:-/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector}"
SEL_DIR="${NFS_ROOT}/selections"
LOG_DIR="${NFS_ROOT}/logs"
SCRIPTS="${NFS_ROOT}/scripts"
DATA_DIR="${2:-${NFS_ROOT}/data/pulling}"
RUNS_DIR="${NFS_ROOT}/runs"

mkdir -p "${LOG_DIR}"

pick_gpu() {
  nvidia-smi --query-gpu=index,memory.used,memory.total --format=csv,noheader,nounits | \
    awk -F',' '{gsub(/ /,"",$2); gsub(/ /,"",$3); print $3-$2, $1}' | \
    sort -rn | head -1 | awk '{print $2}'
}

JOBS=(
  "smart_seed0_b${BUDGET_TAG}"
  "smart_seed1_b${BUDGET_TAG}"
  "smart_seed2_b${BUDGET_TAG}"
)

export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

echo "[smart] budget=${BUDGET_PCT}%  jobs=${#JOBS[@]}  data=${DATA_DIR}"
fail=0
for name in "${JOBS[@]}"; do
  sel="${SEL_DIR}/${name}.json"
  if [[ ! -f "${sel}" ]]; then
    echo "FATAL: missing selection ${sel}" >&2
    fail=1
    continue
  fi
  if [[ -f "${RUNS_DIR}/${name}/results.json" ]]; then
    echo "[smart] SKIP ${name} (results.json already present)"
    continue
  fi

  gpu="$(pick_gpu)"
  echo "=============================================================="
  echo "[smart] START ${name} on GPU ${gpu}  $(date +%H:%M:%S)"
  echo "=============================================================="
  rm -rf "${RUNS_DIR:?}/${name}"

  bash "${SCRIPTS}/run_baseline.sh" "${sel}" "${name}" "${gpu}" "${DATA_DIR}" \
    > "${LOG_DIR}/${name}.smart.log" 2>&1
  rc=$?
  if [[ ${rc} -ne 0 ]]; then
    echo "WARN: [smart] FAIL ${name} train (rc=${rc})"
    fail=1
    continue
  fi

  bash "${SCRIPTS}/eval_run.sh" "${name}" "${gpu}" "${DATA_DIR}" \
    >> "${LOG_DIR}/${name}.smart.log" 2>&1
  rc=$?
  if [[ ${rc} -ne 0 ]]; then
    echo "WARN: [smart] FAIL ${name} eval (rc=${rc})"
    fail=1
    continue
  fi

  echo "[smart] DONE  ${name}  $(date +%H:%M:%S)"
  if [[ -f "${RUNS_DIR}/${name}/results.json" ]]; then
    echo "[smart] results:"
    cat "${RUNS_DIR}/${name}/results.json"
  else
    echo "WARN: [smart] no results.json for ${name}"
    fail=1
  fi
done

echo "[smart] all finished (fail=${fail})"
exit "${fail}"
