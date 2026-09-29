#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd -- "${script_dir}/../.." && pwd)"
cd "${script_dir}"

WIDTH=15
HEIGHT=7
N=105
MAX_DEGREE=66
REPLACE_INTERVAL="${REPLACE_INTERVAL:-8}"
OUT_DIR="${OUT_DIR:-out-cho105-m1}"
DATASET_DIR="${DATASET_DIR:-../../data/generated/lammps-reaxff-cho105-exact-v1}"
MODE="${MODE:-one-update}"
MAX_ITERATIONS="${MAX_ITERATIONS:-128}"
RTOL="${RTOL:-1e-5}"
ATOL="${ATOL:-1e-7}"

if [[ -e "${OUT_DIR}" ]]; then
  echo "Refusing to overwrite ${OUT_DIR}; choose a new OUT_DIR or remove it explicitly." >&2
  exit 2
fi

cslc ./layout_m1.csl \
  --arch=wse3 \
  --fabric-dims=22,9 \
  --fabric-offsets=4,1 \
  --params="width:${WIDTH},height:${HEIGHT},N:${N},MAX_DEGREE:${MAX_DEGREE},REDUCE_COLOR_ID:8,REPLACE_INTERVAL:${REPLACE_INTERVAL}" \
  --memcpy \
  --channels=1 \
  --width-west-buf=0 \
  --width-east-buf=0 \
  -o "${OUT_DIR}" \
  --out-routes

out_path="$(cd -- "${OUT_DIR}" && pwd)"
dataset_path="$(cd -- "${DATASET_DIR}" && pwd)"

cd "${repo_root}"
cs_python experiments/006_cho105_sparse_wse/run_m1.py \
  --name "${out_path}" \
  --dataset-dir "${dataset_path}" \
  --timestep 0 \
  --mode "${MODE}" \
  --max-iterations "${MAX_ITERATIONS}" \
  --rtol "${RTOL}" \
  --atol "${ATOL}" \
  --replace-interval "${REPLACE_INTERVAL}"
