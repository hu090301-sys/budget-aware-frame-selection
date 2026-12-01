#!/usr/bin/env bash
# Complete pipeline: wait for lowbudget -> launch cutting -> collect results.
set -uo pipefail

NFS_ROOT="${NFS_ROOT:-/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector}"
LOGS="${NFS_ROOT}/logs"
RUNS="${NFS_ROOT}/runs"

echo "[pipeline] Starting at $(date)"
echo "[pipeline] Waiting for lowbudget to finish..."

# Wait for lowbudget_all.log to show "all finished"
while true; do
  if grep -q "all finished" "${LOGS}/lowbudget_all.log" 2>/dev/null; then
    echo "[pipeline] lowbudget finished. Checking results..."
    break
  fi
  sleep 60
done

# Collect pulling lowbudget results
echo "[pipeline] Pulling lowbudget results:"
for d in uniform_b010 smart_seed0_b010 uniform_b020 smart_seed0_b020; do
  if [ -f "${RUNS}/${d}/results.json" ]; then
    echo -n "  ${d}: "
    cat "${RUNS}/${d}/results.json"
    echo
  fi
done

# Launch cutting experiments
echo "[pipeline] Launching cutting experiments at $(date)"
bash "${NFS_ROOT}/scripts/run_cutting.sh" > "${LOGS}/cutting_all.log" 2>&1
rc=$?

echo "[pipeline] cutting finished (rc=${rc}) at $(date)"
echo "[pipeline] Cutting results:"
for d in cutting_full_b100 cutting_uniform_b030 cutting_smart_b030 cutting_uniform_b020 cutting_smart_b020 cutting_uniform_b010 cutting_smart_b010; do
  if [ -f "${RUNS}/${d}/results.json" ]; then
    echo -n "  ${d}: "
    cat "${RUNS}/${d}/results.json"
    echo
  fi
done

echo "[pipeline] ALL DONE at $(date)"
