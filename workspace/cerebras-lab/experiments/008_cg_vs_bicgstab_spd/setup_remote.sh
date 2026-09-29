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

for tool in cslc cs_python sdk_debug_shell python3 sha256sum; do
  if ! command -v "${tool}" >/dev/null 2>&1; then
    echo "Required SDK or host tool is unavailable after sourcing ${env_file}: ${tool}" >&2
    exit 1
  fi
done

required_experiment_files=(
  cases.tsv
  make_cg_comparison_driver.py
  run_case.sh
  run_all.sh
  summarize_results.py
  validate_setup.py
  validate_results.py
)
for name in "${required_experiment_files[@]}"; do
  if [[ ! -f "${script_dir}/${name}" ]]; then
    echo "Required experiment file is missing: ${script_dir}/${name}" >&2
    exit 1
  fi
done

python3 -m py_compile \
  "${script_dir}/make_cg_comparison_driver.py" \
  "${script_dir}/summarize_results.py" \
  "${script_dir}/validate_setup.py" \
  "${script_dir}/validate_results.py"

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

source_cg="${examples_root}/benchmarks/conjugate-gradient"
source_libs="${examples_root}/benchmarks/benchmark-libs"
required_sdk_files=(
  "${source_cg}/run.py"
  "${source_cg}/src/layout.csl"
  "${source_cg}/src/kernel.csl"
  "${source_libs}/allreduce/layout.csl"
  "${source_libs}/allreduce/pe.csl"
  "${source_libs}/stencil_3d_7pts/layout.csl"
  "${source_libs}/stencil_3d_7pts/pe.csl"
)
for path in "${required_sdk_files[@]}"; do
  if [[ ! -f "${path}" ]]; then
    echo "Required SDK example file not found: ${path}" >&2
    exit 1
  fi
done

worktree="${script_dir}/worktree/benchmarks"
staged_cg="${worktree}/conjugate-gradient"
mkdir -p \
  "${staged_cg}" \
  "${worktree}/benchmark-libs/allreduce" \
  "${worktree}/benchmark-libs/stencil_3d_7pts" \
  "${script_dir}/results"

cp -a "${source_cg}/." "${staged_cg}/"
cp -a "${source_libs}/allreduce/." "${worktree}/benchmark-libs/allreduce/"
cp -a "${source_libs}/stencil_3d_7pts/." \
  "${worktree}/benchmark-libs/stencil_3d_7pts/"

generated_driver="${staged_cg}/run_spd_comparison.py"
driver_manifest="${script_dir}/cg-driver-manifest.json"
python3 "${script_dir}/make_cg_comparison_driver.py" \
  --source "${staged_cg}/run.py" \
  --output "${generated_driver}" \
  --manifest "${driver_manifest}"

source_driver_sha256="$(sha256sum "${staged_cg}/run.py" | awk '{print $1}')"
generated_driver_sha256="$(sha256sum "${generated_driver}" | awk '{print $1}')"
driver_manifest_sha256="$(sha256sum "${driver_manifest}" | awk '{print $1}')"
cases_sha256="$(sha256sum "${script_dir}/cases.tsv" | awk '{print $1}')"

runtime_env="${script_dir}/runtime.env"
{
  printf 'CEREBRAS_ENV_FILE=%q\n' "${env_file}"
  printf 'CEREBRAS_EXAMPLES_ROOT=%q\n' "${examples_root}"
  printf 'CG_EXAMPLE_DIR=%q\n' "${staged_cg}"
  printf 'CG_COMPARISON_DRIVER=%q\n' "${generated_driver}"
  printf 'CG_SOURCE_DRIVER_SHA256=%q\n' "${source_driver_sha256}"
  printf 'CG_GENERATED_DRIVER_SHA256=%q\n' "${generated_driver_sha256}"
  printf 'CG_DRIVER_MANIFEST_SHA256=%q\n' "${driver_manifest_sha256}"
} > "${runtime_env}"

setup_manifest="${script_dir}/setup-manifest.txt"
{
  printf 'prepared_at=%s\n' "$(date --iso-8601=seconds)"
  printf 'environment_file=%s\n' "${env_file}"
  printf 'examples_root=%s\n' "${examples_root}"
  printf 'source_conjugate_gradient=%s\n' "${source_cg}"
  printf 'staged_conjugate_gradient=%s\n' "${staged_cg}"
  printf 'source_driver_sha256=%s\n' "${source_driver_sha256}"
  printf 'generated_driver=%s\n' "${generated_driver}"
  printf 'generated_driver_sha256=%s\n' "${generated_driver_sha256}"
  printf 'driver_manifest_sha256=%s\n' "${driver_manifest_sha256}"
  printf 'cases_sha256=%s\n' "${cases_sha256}"
  printf 'matrix_class=spd\n'
  printf 'problem_profile=bicgstab_sdk_baseline\n'
  printf 'architecture=wse3\n'
  printf 'cslc=%s\n' "$(command -v cslc)"
  printf 'cs_python=%s\n' "$(command -v cs_python)"
  printf 'sdk_debug_shell=%s\n' "$(command -v sdk_debug_shell)"
} > "${setup_manifest}"

chmod +x "${script_dir}/run_case.sh" "${script_dir}/run_all.sh"

python3 "${script_dir}/validate_setup.py" \
  --example-dir "${staged_cg}" \
  --cases "${script_dir}/cases.tsv" \
  --driver run_spd_comparison.py \
  --minimum-cases 2 \
  --require-nonsquare

echo "CG-versus-BiCGStab SPD comparison experiment staged successfully."
echo "The SDK conjugate-gradient source was copied into an isolated worktree."
echo "No compiler or simulator run was started."
echo "Run later with: ${script_dir}/run_all.sh"
