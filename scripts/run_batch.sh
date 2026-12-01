#!/usr/bin/env bash
# Run the full Baseline batch: 100% upper bound + low-budget uniform/random.
#
# Budgets (AI-chosen, see BUDGET_RATIONALE):
#   total frames 63, fixed test 8, train pool 55
#   15% ->  8 train frames   (aggressive: stress regime)
#   30% -> 16 train frames   (target: near-parity is plausible)
#
# Each run: train (3000 iters) -> render test -> metrics.
# GPU assignment is explicit so jobs never share a device.

set -euo pipefail

NFS_ROOT="${NFS_ROOT:-/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector}"
SEL_DIR="${NFS_ROOT}/selections"
LOG_DIR="${NFS_ROOT}/logs"
SCRIPTS="${NFS_ROOT}/scripts"
DATA_DIR="${NFS_ROOT}/data/pulling"

mkdir -p "${LOG_DIR}"

# name:gpu_id — 6 least-loaded devices, one job each
JOBS=(
  "full_b100:3"
  "uniform_b015:7"
  "random_seed0_b015:1"
  "random_seed1_b015:4"
  "random_seed2_b015:5"
  "uniform_b030:0"
)
# second wave (runs after first wave finishes)
JOBS2=(
  "random_seed0_b030:3"
  "random_seed1_b030:7"
  "random_seed2_b030:1"
)

run_one() {
  local name="$1" gpu="$2"
  local sel="${SEL_DIR}/${name}.json"
  if [[ ! -f "${sel}" ]]; then
    echo "FATAL: missing selection ${sel}" >&2
    return 2
  fi
  echo "=============================================================="
  echo "[batch] START ${name} on GPU ${gpu}  $(date +%H:%M:%S)"
  echo "=============================================================="
  bash "${SCRIPTS}/run_baseline.sh" "${sel}" "${name}" "${gpu}" "${DATA_DIR}"
  bash "${SCRIPTS}/eval_run.sh" "${name}" "${gpu}" "${DATA_DIR}"
  echo "[batch] DONE  ${name}  $(date +%H:%M:%S)"
}

export -f run_one
export NFS_ROOT SEL_DIR LOG_DIR SCRIPTS DATA_DIR

echo "[batch] wave 1: ${#JOBS[@]} jobs"
pids=()
for spec in "${JOBS[@]}"; do
  name="${spec%%:*}"; gpu="${spec##*:}"
  run_one "${name}" "${gpu}" > "${LOG_DIR}/${name}.batch.log" 2>&1 &
  pids+=($!)
  echo "  launched ${name} (pid $!) gpu=${gpu}"
done
fail=0
for p in "${pids[@]}"; do
  wait "$p" || fail=1
done
echo "[batch] wave 1 finished (fail=${fail})"

echo "[batch] wave 2: ${#JOBS2[@]} jobs"
pids=()
for spec in "${JOBS2[@]}"; do
  name="${spec%%:*}"; gpu="${spec##*:}"
  run_one "${name}" "${gpu}" > "${LOG_DIR}/${name}.batch.log" 2>&1 &
  pids+=($!)
  echo "  launched ${name} (pid $!) gpu=${gpu}"
done
for p in "${pids[@]}"; do
  wait "$p" || fail=1
done

echo "[batch] all runs finished (fail=${fail})"
exit "${fail}"
