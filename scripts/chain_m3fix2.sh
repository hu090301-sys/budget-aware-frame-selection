#!/usr/bin/env bash
# M3fix2: round-closing eval repairs (no training). Fixes the m3fix false-pass bug:
# a snapshot only counts if it was REGENERATED (mtime advanced) after the eval ran,
# AND its self-key exists with non-nan PSNR. Stale snapshots can no longer pass.
# Strictly serial: never two evals touching one run dir at once (dual-chain race lesson).
set -u
NFS=/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector
PYBIN=${HOME}/miniconda3/envs/endogs/bin/python
VAL=1,49,95,130,165,200
pick_gpu(){ nvidia-smi --query-gpu=index,memory.free --format=csv,noheader,nounits | sort -t, -k2 -rn | head -1 | cut -d, -f1; }

check_snap(){ # run it mode -> 0 if self-key exists and PSNR not nan
  ${PYBIN} - "$@" <<'PY'
import json, sys, math
run, it, mode = sys.argv[1], sys.argv[2], sys.argv[3]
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

do_eval(){ # mode run it   (mode: val|spatial)
  local MODE=$1 RUN=$2 IT=$3
  local SNAP=${NFS}/runs/${RUN}/results_${MODE}_it${IT}.json
  for ATT in $(seq 1 12); do
    local OLD=0 NEW=0
    [ -f "${SNAP}" ] && OLD=$(stat -c %Y "${SNAP}")
    rm -f ${NFS}/runs/${RUN}/results.json
    rm -rf ${NFS}/runs/${RUN}/test/ours_${IT}
    if [ "${MODE}" = "val" ]; then
      bash ${NFS}/scripts/eval_val.sh ${RUN} $(pick_gpu) ${IT} ${VAL} > /dev/null 2>&1
    else
      bash ${NFS}/scripts/eval_dual.sh ${RUN} $(pick_gpu) ${MODE} stereomis ${IT} > /dev/null 2>&1
    fi
    [ -f "${SNAP}" ] && NEW=$(stat -c %Y "${SNAP}")
    if [ "${NEW}" -gt "${OLD}" ] && check_snap ${RUN} ${IT} ${MODE}; then
      echo "[m3fix2] ${MODE} ${RUN} ${IT} OK (attempt ${ATT})"; return 0
    fi
    echo "[m3fix2] ${MODE} ${RUN} ${IT} stale-or-missing (attempt ${ATT}), sleep 240"; sleep 240
  done
  echo "[m3fix2] GIVEUP ${MODE} ${RUN} ${IT}"; return 1
}

# 1) M3B reset-ablation missing endpoint
do_eval val stereomis_v5_short9k_noreset 9000
# 2) M3C dual-chain race victims (21.844 cross-mode leak)
do_eval val stereomis_uniform_short9k 9000
do_eval spatial stereomis_uniform_short9k 9000
# 3) M2 curve gaps (V5 long config)
do_eval val stereomis_v5_long30k 10000
do_eval spatial stereomis_v5_long30k 25000
echo M3FIX2_DONE
