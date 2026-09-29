#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd -- "${script_dir}/../.." && pwd)"
experiment_rel="experiments/001_single_pe_dual_rhs"
cd "${script_dir}"

N="${N:-16}"
CASE="${CASE:-fixed}"
FRAME="${FRAME:-0}"
CONDITION="${CONDITION:-100}"
MAX_ITERS="${MAX_ITERS:-128}"
RTOL="${RTOL:-1e-5}"
ATOL="${ATOL:-1e-7}"
REPLACE_INTERVAL="${REPLACE_INTERVAL:-8}"
INITIAL="${INITIAL:-zero}"
ALLOW_MAX_ITERATIONS="${ALLOW_MAX_ITERATIONS:-0}"
MAX_CHARGE_ERROR="${MAX_CHARGE_ERROR:-1e-3}"
MAX_CONSTRAINT_ERROR="${MAX_CONSTRAINT_ERROR:-1e-4}"
MAX_SCALED_KKT_ERROR="${MAX_SCALED_KKT_ERROR:-1e-4}"
OUT_DIR="${OUT_DIR:-out-n${N}-${CASE}}"

if [[ "${OUT_DIR}" == /* || "${OUT_DIR}" == *"/"* ]]; then
  echo "OUT_DIR must be a simple directory name inside ${script_dir}." >&2
  exit 2
fi

python3 validate_setup.py

if [[ -e "${OUT_DIR}" ]]; then
  echo "Refusing to overwrite existing output directory: ${OUT_DIR}" >&2
  echo "Choose a new OUT_DIR or remove the old directory explicitly." >&2
  exit 2
fi

compile_command=(
  cslc ./layout.csl
  --arch=wse3
  --fabric-dims=8,3
  --fabric-offsets=4,1
  --params="N:${N},REPLACE_INTERVAL:${REPLACE_INTERVAL}"
  --memcpy
  --channels=1
  -o "${OUT_DIR}"
  --out-routes
)

run_command=(
  cs_python "${experiment_rel}/run.py"
  --name "${experiment_rel}/${OUT_DIR}"
  --case "${CASE}"
  --frame "${FRAME}"
  --condition "${CONDITION}"
  --max-iters "${MAX_ITERS}"
  --rtol "${RTOL}"
  --atol "${ATOL}"
  --initial "${INITIAL}"
  --max-charge-error "${MAX_CHARGE_ERROR}"
  --max-constraint-error "${MAX_CONSTRAINT_ERROR}"
  --max-scaled-kkt-error "${MAX_SCALED_KKT_ERROR}"
)

if [[ "${ALLOW_MAX_ITERATIONS}" == "1" ]]; then
  run_command+=(--allow-max-iterations)
fi

printf 'Compile command:'
printf ' %q' "${compile_command[@]}"
printf '\n'
"${compile_command[@]}"

printf 'Run command:'
printf ' %q' "${run_command[@]}"
printf '\n'
cd "${repo_root}"
"${run_command[@]}"
