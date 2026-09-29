#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd -- "${script_dir}/../.." && pwd)"
cd "${script_dir}"

WIDTH=15
HEIGHT=7
N=105
OUT_DIR="${OUT_DIR:-out-cho105-m3-allreduce-control}"
DATASET_DIR="${DATASET_DIR:-../../data/generated/lammps-reaxff-cho105-exact-v1}"
RESULTS_DIR="${RESULTS_DIR:-results/m3-allreduce-control-run}"

if [[ -e "${OUT_DIR}" ]]; then
  echo "Refusing to overwrite ${OUT_DIR}; choose a new OUT_DIR or remove it explicitly." >&2
  exit 2
fi

cslc ./layout_m3_allreduce_control.csl \
  --arch=wse3 \
  --fabric-dims=22,9 \
  --fabric-offsets=4,1 \
  --params="width:${WIDTH},height:${HEIGHT},N:${N},REDUCE_COLOR_ID:8" \
  --memcpy \
  --channels=1 \
  --width-west-buf=0 \
  --width-east-buf=0 \
  -o "${OUT_DIR}" \
  --out-routes

out_path="$(cd -- "${OUT_DIR}" && pwd)"
dataset_path="$(cd -- "${DATASET_DIR}" && pwd)"
if [[ "${RESULTS_DIR}" = /* ]]; then
  results_candidate="${RESULTS_DIR}"
else
  results_candidate="${script_dir}/${RESULTS_DIR}"
fi
if [[ -e "${results_candidate}" ]]; then
  echo "Refusing to reuse results directory ${results_candidate}." >&2
  exit 2
fi
mkdir -p -- "$(dirname -- "${results_candidate}")"
mkdir -- "${results_candidate}"
results_path="$(cd -- "${results_candidate}" && pwd)"

trace_args=()
if [[ "${KEEP_SIMFAB_TRACE:-0}" == "1" ]]; then
  trace_args=(--keep-simfab-trace)
fi

cd "${repo_root}"
cs_python "${script_dir}/run_m3_allreduce_control.py" \
  --name "${out_path}" \
  --dataset-dir "${dataset_path}" \
  --timestep 0 \
  --runtime-dir "${results_path}" \
  --output "${results_path}/result.json" \
  "${trace_args[@]}"
