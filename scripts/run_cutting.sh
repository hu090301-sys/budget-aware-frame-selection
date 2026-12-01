#!/usr/bin/env bash
# Run cutting dataset experiments (interp arm).
set -uo pipefail

NFS_ROOT="${NFS_ROOT:-/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector}"
SCRIPTS="${NFS_ROOT}/scripts"
SEL_DIR="${NFS_ROOT}/selections/cutting"
LOG_DIR="${NFS_ROOT}/logs"
RUNS_DIR="${NFS_ROOT}/runs"
DATA_DIR="${NFS_ROOT}/data/cutting"

mkdir -p "${LOG_DIR}"

pick_gpu() {
  nvidia-smi --query-gpu=index,memory.used,memory.total --format=csv,noheader,nounits | \
    awk -F',' '{gsub(/ /,"",$2); gsub(/ /,"",$3); print $3-$2, $1}' | \
    sort -rn | head -1 | awk '{print $2}'
}

# Job list: name -> selection file
JOBS=(
  "cutting_full_b100:cutting_full_b100.json"
  "cutting_uniform_b030:uniform_b030.json"
  "cutting_smart_b030:smart_seed0_b030.json"
  "cutting_uniform_b020:uniform_b020.json"
  "cutting_smart_b020:smart_seed0_b020.json"
  "cutting_uniform_b010:uniform_b010.json"
  "cutting_smart_b010:smart_seed0_b010.json"
)

echo "[cutting] jobs=${#JOBS[@]}"
fail=0
for entry in "${JOBS[@]}"; do
  name="${entry%%:*}"
  selfile="${entry##*:}"
  sel="${SEL_DIR}/${selfile}"

  if [[ ! -f "${sel}" ]]; then
    echo "FATAL: missing selection ${sel}" >&2
    fail=1
    continue
  fi

  if [[ -f "${RUNS_DIR}/${name}/results.json" ]]; then
    echo "[cutting] SKIP ${name} (results.json already present)"
    continue
  fi

  gpu="$(pick_gpu)"
  echo "=============================================================="
  echo "[cutting] START ${name} on GPU ${gpu}  $(date +%H:%M:%S)"
  echo "=============================================================="
  rm -rf "${RUNS_DIR:?}/${name}"

  bash "${SCRIPTS}/run_baseline.sh" "${sel}" "${name}" "${gpu}" "${DATA_DIR}" \
    > "${LOG_DIR}/${name}.cutting.log" 2>&1
  rc=$?
  if [[ ${rc} -ne 0 ]]; then
    echo "WARN: [cutting] FAIL ${name} train (rc=${rc})"
    fail=1
    continue
  fi

  bash "${SCRIPTS}/eval_run.sh" "${name}" "${gpu}" "${DATA_DIR}" \
    >> "${LOG_DIR}/${name}.cutting.log" 2>&1
  rc=$?
  if [[ ${rc} -ne 0 ]]; then
    echo "WARN: [cutting] FAIL ${name} eval (rc=${rc})"
    fail=1
    continue
  fi

  echo "[cutting] DONE  ${name}  $(date +%H:%M:%S)"
  if [[ -f "${RUNS_DIR}/${name}/results.json" ]]; then
    echo "[cutting] results:"
    cat "${RUNS_DIR}/${name}/results.json"
  fi
done

echo "[cutting] all finished (fail=${fail})"
exit "${fail}"
