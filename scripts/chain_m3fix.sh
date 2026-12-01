#!/usr/bin/env bash
# M3fix: wait for M3/M3C chains, then repair missing/contaminated evals (OOM victims + race victims).
set -u
NFS=/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector
PYBIN=${HOME}/miniconda3/envs/endogs/bin/python
VAL=1,49,95,130,165,200
pick_gpu(){ nvidia-smi --query-gpu=index,memory.free --format=csv,noheader,nounits | sort -t, -k2 -rn | head -1 | cut -d, -f1; }

echo "[m3fix] waiting for M3_SHORT_DONE + M3C_DONE..."
for i in $(seq 1 150); do
  m3=$(grep -ac M3_SHORT_DONE ${NFS}/logs/chain_m3_short.log 2>/dev/null || echo 0)
  m3c=$(grep -ac M3C_DONE ${NFS}/logs/chain_m3c.log 2>/dev/null || echo 0)
  [ "${m3}" -ge 1 ] && [ "${m3c}" -ge 1 ] && { echo "[m3fix] both chains done"; break; }
  sleep 60
done

check_snap(){ # run it mode -> 0 if snapshot self-key exists and PSNR not nan
  ${PYBIN} - "$@" <<'PY'
import json, sys, math
run, it, mode = sys.argv[1], sys.argv[2], sys.argv[3]
import os
NFS="/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector"
p=f"{NFS}/runs/{run}/results_{mode}_it{it}.json"
try:
    v=json.load(open(p)).get(f"ours_{it}")
    psnr=v["PSNR"]
    ok = isinstance(psnr,(int,float)) and not math.isnan(psnr)
except Exception:
    ok=False
sys.exit(0 if ok else 1)
PY
}
do_sp(){ # run it
  local RUN=$1 IT=$2
  for ATT in 1 2 3 4 5 6 7 8 9 10; do
    rm -f ${NFS}/runs/${RUN}/results.json
    rm -rf ${NFS}/runs/${RUN}/test/ours_${IT}   # render.py never clears; stale frames would mix into metrics
    bash ${NFS}/scripts/eval_dual.sh ${RUN} $(pick_gpu) spatial stereomis ${IT} > /dev/null 2>&1
    if check_snap ${RUN} ${IT} spatial; then echo "[m3fix] sp ${RUN} ${IT} OK (attempt ${ATT})"; return 0; fi
    echo "[m3fix] sp ${RUN} ${IT} bad/missing snapshot, attempt ${ATT}, sleep 180"; sleep 180
  done
  echo "[m3fix] GIVEUP sp ${RUN} ${IT}"; return 1
}
do_val(){ # run it
  local RUN=$1 IT=$2
  for ATT in 1 2 3 4 5 6 7 8 9 10; do
    rm -f ${NFS}/runs/${RUN}/results.json
    rm -rf ${NFS}/runs/${RUN}/test/ours_${IT}   # same stale-render hazard
    bash ${NFS}/scripts/eval_val.sh ${RUN} $(pick_gpu) ${IT} ${VAL} > /dev/null 2>&1
    if check_snap ${RUN} ${IT} val; then echo "[m3fix] val ${RUN} ${IT} OK (attempt ${ATT})"; return 0; fi
    echo "[m3fix] val ${RUN} ${IT} bad/missing snapshot, attempt ${ATT}, sleep 180"; sleep 180
  done
  echo "[m3fix] GIVEUP val ${RUN} ${IT}"; return 1
}

# 1) OOM victims (spatial)
do_sp stereomis_v5_short9k 3000
do_sp stereomis_v5_short9k_noreset 6000
do_sp stereomis_v5_short9k_noreset 9000
# 2) nan victim (val)
do_val stereomis_v5_short9k 6000
# 3) race victim: clean full re-eval of uniform_short9k
for IT in 3000 6000 9000; do
  do_val stereomis_uniform_short9k ${IT}
  do_sp stereomis_uniform_short9k ${IT}
done
echo M3FIX_DONE
