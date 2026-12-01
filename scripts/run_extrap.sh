#!/usr/bin/env bash
# Run extrap-arm experiments on remote server.
# Usage: bash run_extrap.sh
set -uo pipefail

NFS_ROOT="${NFS_ROOT:-/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector}"
SCRIPTS="${NFS_ROOT}/scripts"
SEL_DIR="${NFS_ROOT}/selections"
LOG_DIR="${NFS_ROOT}/logs"
RUNS_DIR="${NFS_ROOT}/runs"
DATA_DIR="${NFS_ROOT}/data/pulling"

# Extrap test indices (seed=42, start=4)
export NFS_TEST_INDICES="4,5,6,7,8,9,10,11"

mkdir -p "${LOG_DIR}"

pick_gpu() {
  nvidia-smi --query-gpu=index,memory.used,memory.total --format=csv,noheader,nounits | \
    awk -F',' '{gsub(/ /,"",$2); gsub(/ /,"",$3); print $3-$2, $1}' | \
    sort -rn | head -1 | awk '{print $2}'
}

JOBS=(
  "extrap_full_b100"
  "extrap_uniform_b030"
  "extrap_smart_seed0_b030"
)

echo "[extrap] test_indices=${NFS_TEST_INDICES}"
echo "[extrap] jobs=${#JOBS[@]}"
fail=0
for name in "${JOBS[@]}"; do
  sel="${SEL_DIR}/${name}.json"
  if [[ ! -f "${sel}" ]]; then
    echo "FATAL: missing selection ${sel}" >&2
    fail=1
    continue
  fi
  if [[ -f "${RUNS_DIR}/${name}/results.json" ]]; then
    echo "[extrap] SKIP ${name} (results.json already present)"
    continue
  fi

  gpu="$(pick_gpu)"
  echo "=============================================================="
  echo "[extrap] START ${name} on GPU ${gpu}  $(date +%H:%M:%S)"
  echo "=============================================================="
  rm -rf "${RUNS_DIR:?}/${name}"

  bash "${SCRIPTS}/run_baseline.sh" "${sel}" "${name}" "${gpu}" "${DATA_DIR}" \
    > "${LOG_DIR}/${name}.extrap.log" 2>&1
  rc=$?
  if [[ ${rc} -ne 0 ]]; then
    echo "WARN: [extrap] FAIL ${name} train (rc=${rc})"
    fail=1
    continue
  fi

  bash "${SCRIPTS}/eval_run.sh" "${name}" "${gpu}" "${DATA_DIR}" \
    >> "${LOG_DIR}/${name}.extrap.log" 2>&1
  rc=$?
  if [[ ${rc} -ne 0 ]]; then
    echo "WARN: [extrap] FAIL ${name} eval (rc=${rc})"
    fail=1
    continue
  fi

  echo "[extrap] DONE  ${name}  $(date +%H:%M:%S)"
  if [[ -f "${RUNS_DIR}/${name}/results.json" ]]; then
    echo "[extrap] results:"
    cat "${RUNS_DIR}/${name}/results.json"
  fi
done

echo "[extrap] all finished (fail=${fail})"
exit "${fail}"
