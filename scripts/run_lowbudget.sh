#!/usr/bin/env bash
# Run low-budget experiments (10%, 20%) for uniform and smart.
set -uo pipefail

NFS_ROOT="${NFS_ROOT:-/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector}"
SCRIPTS="${NFS_ROOT}/scripts"
SEL_DIR="${NFS_ROOT}/selections"
LOG_DIR="${NFS_ROOT}/logs"
RUNS_DIR="${NFS_ROOT}/runs"
DATA_DIR="${NFS_ROOT}/data/pulling"

mkdir -p "${LOG_DIR}"

pick_gpu() {
  nvidia-smi --query-gpu=index,memory.used,memory.total --format=csv,noheader,nounits | \
    awk -F',' '{gsub(/ /,"",$2); gsub(/ /,"",$3); print $3-$2, $1}' | \
    sort -rn | head -1 | awk '{print $2}'
}

JOBS=(
  "uniform_b010"
  "smart_seed0_b010"
  "uniform_b020"
  "smart_seed0_b020"
)

echo "[lowbudget] jobs=${#JOBS[@]}"
fail=0
for name in "${JOBS[@]}"; do
  sel="${SEL_DIR}/${name}.json"
  if [[ ! -f "${sel}" ]]; then
    echo "FATAL: missing selection ${sel}" >&2
    fail=1
    continue
  fi
  if [[ -f "${RUNS_DIR}/${name}/results.json" ]]; then
    echo "[lowbudget] SKIP ${name} (results.json already present)"
    continue
  fi

  gpu="$(pick_gpu)"
  echo "=============================================================="
  echo "[lowbudget] START ${name} on GPU ${gpu}  $(date +%H:%M:%S)"
  echo "=============================================================="
  rm -rf "${RUNS_DIR:?}/${name}"

  bash "${SCRIPTS}/run_baseline.sh" "${sel}" "${name}" "${gpu}" "${DATA_DIR}" \
    > "${LOG_DIR}/${name}.lowbudget.log" 2>&1
  rc=$?
  if [[ ${rc} -ne 0 ]]; then
    echo "WARN: [lowbudget] FAIL ${name} train (rc=${rc})"
    fail=1
    continue
  fi

  bash "${SCRIPTS}/eval_run.sh" "${name}" "${gpu}" "${DATA_DIR}" \
    >> "${LOG_DIR}/${name}.lowbudget.log" 2>&1
  rc=$?
  if [[ ${rc} -ne 0 ]]; then
    echo "WARN: [lowbudget] FAIL ${name} eval (rc=${rc})"
    fail=1
    continue
  fi

  echo "[lowbudget] DONE  ${name}  $(date +%H:%M:%S)"
  if [[ -f "${RUNS_DIR}/${name}/results.json" ]]; then
    echo "[lowbudget] results:"
    cat "${RUNS_DIR}/${name}/results.json"
  fi
done

echo "[lowbudget] all finished (fail=${fail})"
exit "${fail}"
