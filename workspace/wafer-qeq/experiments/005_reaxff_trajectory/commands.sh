#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd -- "${script_dir}/../.." && pwd)"
kernel_dir="${repo_root}/experiments/001_single_pe_dual_rhs"
experiment_rel="experiments/005_reaxff_trajectory"

N="${N:-17}"
FRAMES="${FRAMES:-16}"
MAX_ITERS="${MAX_ITERS:-128}"
RTOL="${RTOL:-1e-5}"
ATOL="${ATOL:-1e-7}"
REPLACE_INTERVAL="${REPLACE_INTERVAL:-8}"
TRAJECTORY="${TRAJECTORY:-data/generated/lammps-reaxff-cho-pentane-17-v1}"
OUT_DIR="${OUT_DIR:-out-n${N}-reaxff}"
RESULT_DIR="${RESULT_DIR:-${experiment_rel}/results/$(date -u +%Y%m%dT%H%M%SZ)}"

if [[ "${OUT_DIR}" == /* || "${OUT_DIR}" == *"/"* ]]; then
  echo "OUT_DIR must be a simple directory name inside ${kernel_dir}." >&2
  exit 2
fi
for path in "${TRAJECTORY}" "${RESULT_DIR}"; do
  if [[ "${path}" == /* || "${path}" == *".."* ]]; then
    echo "Dataset and result paths must be repository-relative and contain no '..'." >&2
    exit 2
  fi
done
if [[ ! -f "${repo_root}/${TRAJECTORY}/manifest.json" ]]; then
  echo "Chemistry trajectory is missing: ${TRAJECTORY}" >&2
  exit 2
fi
if [[ -e "${kernel_dir}/${OUT_DIR}" ]]; then
  echo "Refusing to overwrite compiled output: ${OUT_DIR}" >&2
  exit 2
fi
if [[ -e "${repo_root}/${RESULT_DIR}" ]]; then
  echo "Refusing to overwrite result directory: ${RESULT_DIR}" >&2
  exit 2
fi

cd "${repo_root}"
cs_python tools/validate_chemistry_trajectory.py "${TRAJECTORY}" --tolerance 2e-9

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
  cs_python experiments/004_trajectory_coherence/run.py
  --name "experiments/001_single_pe_dual_rhs/${OUT_DIR}"
  --trajectory "${TRAJECTORY}"
  --result-dir "${RESULT_DIR}"
  --frames "${FRAMES}"
  --max-iters "${MAX_ITERS}"
  --rtol "${RTOL}"
  --atol "${ATOL}"
  --modes cold previous extrapolated
)

printf 'Compile command:'
printf ' %q' "${compile_command[@]}"
printf '\n'
cd "${kernel_dir}"
"${compile_command[@]}"

printf 'Run command:'
printf ' %q' "${run_command[@]}"
printf '\n'
cd "${repo_root}"
"${run_command[@]}"
