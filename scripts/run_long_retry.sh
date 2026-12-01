#!/usr/bin/env bash
# Usage: run_long_retry.sh <name> <data> <sel> <gpu> [max_attempts]
NAME="${1:?}"; DATA="${2:?}"; SEL="${3:?}"; GPU="${4:?}"; MAX="${5:-40}"
NFS_ROOT=/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector
for i in $(seq 1 "${MAX}"); do
  echo "[retry] attempt ${i} at $(date)"
  bash "${NFS_ROOT}/scripts/run_long_one.sh" "${NAME}" "${DATA}" "${SEL}" "${GPU}"
  if grep -q "Training complete" "${NFS_ROOT}/logs/${NAME}.train.log" 2>/dev/null; then
    echo "[retry] training complete"; exit 0
  fi
  echo "[retry] attempt ${i} did not complete, sleeping 300s"
  sleep 300
done
echo "[retry] gave up after ${MAX} attempts"; exit 1
