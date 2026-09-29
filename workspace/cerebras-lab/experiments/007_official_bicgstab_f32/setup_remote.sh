#!/usr/bin/env bash

set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
env_file="${CEREBRAS_ENV_FILE:-/home/ubuntu/cerebras_env.sh}"

if [[ ! -f "${env_file}" ]]; then
  echo "Cerebras environment file not found: ${env_file}" >&2
  exit 1
fi

# shellcheck disable=SC1090
source "${env_file}"

for tool in cslc cs_python sdk_debug_shell python3; do
  if ! command -v "${tool}" >/dev/null 2>&1; then
    echo "Required SDK tool is unavailable after sourcing ${env_file}: ${tool}" >&2
    exit 1
  fi
done

for script in \
    validate_setup.py summarize_results.py validate_results.py \
    make_nonsymmetric_driver.py nonsymmetric_cases.tsv run_nonsymmetric.sh; do
  if [[ ! -f "${script_dir}/${script}" ]]; then
    echo "Required experiment script is missing: ${script_dir}/${script}" >&2
    exit 1
  fi
done
python3 -m py_compile \
  "${script_dir}/validate_setup.py" \
  "${script_dir}/summarize_results.py" \
  "${script_dir}/validate_results.py" \
  "${script_dir}/make_nonsymmetric_driver.py"

examples_root="${CEREBRAS_EXAMPLES_ROOT:-}"
if [[ -z "${examples_root}" ]]; then
  shopt -s nullglob
  candidates=(/home/ubuntu/software/cerebras/sdk/cs_sdk/csl-extras-*/examples)
  shopt -u nullglob
  if (( ${#candidates[@]} != 1 )); then
    echo "Expected one SDK examples directory, found ${#candidates[@]}." >&2
    echo "Set CEREBRAS_EXAMPLES_ROOT explicitly." >&2
    exit 1
  fi
  examples_root="${candidates[0]}"
fi

source_bicgstab="${examples_root}/benchmarks/bicgstab"
source_libs="${examples_root}/benchmarks/benchmark-libs"

required=(
  "${source_bicgstab}/run.py"
  "${source_bicgstab}/src/layout.csl"
  "${source_bicgstab}/src/kernel.csl"
  "${source_libs}/allreduce/layout.csl"
  "${source_libs}/allreduce/pe.csl"
  "${source_libs}/stencil_3d_7pts/layout.csl"
  "${source_libs}/stencil_3d_7pts/pe.csl"
)
for path in "${required[@]}"; do
  if [[ ! -f "${path}" ]]; then
    echo "Required SDK example file not found: ${path}" >&2
    exit 1
  fi
done

worktree="${script_dir}/worktree/benchmarks"
mkdir -p \
  "${worktree}/bicgstab" \
  "${worktree}/benchmark-libs/allreduce" \
  "${worktree}/benchmark-libs/stencil_3d_7pts" \
  "${script_dir}/results" \
  "${script_dir}/nonsymmetric-results"

cp -a "${source_bicgstab}/." "${worktree}/bicgstab/"
cp -a "${source_libs}/allreduce/." "${worktree}/benchmark-libs/allreduce/"
cp -a "${source_libs}/stencil_3d_7pts/." "${worktree}/benchmark-libs/stencil_3d_7pts/"

python3 "${script_dir}/make_nonsymmetric_driver.py" \
  --source "${worktree}/bicgstab/run.py" \
  --output "${worktree}/bicgstab/run_nonsymmetric.py" \
  --manifest "${script_dir}/nonsymmetric-driver-manifest.json"

runtime_env="${script_dir}/runtime.env"
{
  printf 'CEREBRAS_ENV_FILE=%q\n' "${env_file}"
  printf 'CEREBRAS_EXAMPLES_ROOT=%q\n' "${examples_root}"
  printf 'BICGSTAB_EXAMPLE_DIR=%q\n' "${worktree}/bicgstab"
  printf 'BICGSTAB_NONSYMMETRIC_DRIVER=%q\n' "${worktree}/bicgstab/run_nonsymmetric.py"
} > "${runtime_env}"

manifest="${script_dir}/setup-manifest.txt"
{
  printf 'prepared_at=%s\n' "$(date --iso-8601=seconds)"
  printf 'environment_file=%s\n' "${env_file}"
  printf 'examples_root=%s\n' "${examples_root}"
  printf 'staged_bicgstab=%s\n' "${worktree}/bicgstab"
  printf 'nonsymmetric_driver=%s\n' "${worktree}/bicgstab/run_nonsymmetric.py"
  printf 'nonsymmetric_driver_sha256=%s\n' \
    "$(sha256sum "${worktree}/bicgstab/run_nonsymmetric.py" | awk '{print $1}')"
  printf 'cslc=%s\n' "$(command -v cslc)"
  printf 'cs_python=%s\n' "$(command -v cs_python)"
  printf 'sdk_debug_shell=%s\n' "$(command -v sdk_debug_shell)"
} > "${manifest}"

python3 "${script_dir}/validate_setup.py" \
  --example-dir "${worktree}/bicgstab" \
  --cases "${script_dir}/cases.tsv" \
  --require-nonsquare

python3 "${script_dir}/validate_setup.py" \
  --example-dir "${worktree}/bicgstab" \
  --cases "${script_dir}/nonsymmetric_cases.tsv" \
  --driver run_nonsymmetric.py \
  --minimum-cases 1 \
  --require-nonsquare \
  --require-nonsymmetric

echo "BiCGStab experiment staged successfully."
echo "No compiler or simulator run was started."
echo "Run later with: ${script_dir}/run_all.sh"
echo "Run the nonsymmetric case with: ${script_dir}/run_nonsymmetric.sh"
