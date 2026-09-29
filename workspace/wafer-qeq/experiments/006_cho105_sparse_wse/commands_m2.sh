#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd -- "${script_dir}/../.." && pwd)"

OUT_DIR="${OUT_DIR:-out-cho105-m1-c}"
DATASET_DIR="${DATASET_DIR:-../../data/generated/lammps-reaxff-cho105-exact-v1}"
ARM="${ARM:-linear_extrapolated}"
LAST_FRAME="${LAST_FRAME:-15}"
MAX_ITERATIONS="${MAX_ITERATIONS:-128}"
REPLACE_INTERVAL="${REPLACE_INTERVAL:-8}"
RTOL="${RTOL:-2e-6}"
ATOL="${ATOL:-1e-7}"

out_path="$(cd -- "${script_dir}/${OUT_DIR}" && pwd)"
dataset_path="$(cd -- "${script_dir}/${DATASET_DIR}" && pwd)"
output_args=()
if [[ -n "${RESULT_JSON_PATH:-}" ]]; then
  output_args=(--output "${RESULT_JSON_PATH}")
fi
trace_args=()
if [[ "${KEEP_SIMFAB_TRACE:-0}" == "1" ]]; then
  trace_args=(--keep-simfab-trace)
fi

cd "${repo_root}"
cs_python experiments/006_cho105_sparse_wse/run_m2.py \
  --name "${out_path}" \
  --dataset-dir "${dataset_path}" \
  --arm "${ARM}" \
  --last-frame "${LAST_FRAME}" \
  --max-iterations "${MAX_ITERATIONS}" \
  --replace-interval "${REPLACE_INTERVAL}" \
  --rtol "${RTOL}" \
  --atol "${ATOL}" \
  "${output_args[@]}" \
  "${trace_args[@]}"
