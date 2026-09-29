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

for tool in cslc cs_python sdk_debug_shell python3 sha256sum find sort xargs; do
  if ! command -v "${tool}" >/dev/null 2>&1; then
    echo "Required SDK or host tool is unavailable: ${tool}" >&2
    exit 1
  fi
done

required_scripts=(
  cases.tsv
  input_contract.json
  compute_input_contract.py
  make_scaling_drivers.py
  validate_setup.py
  summarize_results.py
  validate_results.py
  run_solver_case.sh
  run_pair.sh
  run_all.sh
)
for name in "${required_scripts[@]}"; do
  if [[ ! -f "${script_dir}/${name}" ]]; then
    echo "Required experiment file is missing: ${script_dir}/${name}" >&2
    exit 1
  fi
done

export PYTHONDONTWRITEBYTECODE=1
export PYTHONPYCACHEPREFIX="/tmp/cerebras-scaling-pycache"
python3 -m py_compile \
  "${script_dir}/compute_input_contract.py" \
  "${script_dir}/make_scaling_drivers.py" \
  "${script_dir}/validate_setup.py" \
  "${script_dir}/summarize_results.py" \
  "${script_dir}/validate_results.py"
python3 "${script_dir}/compute_input_contract.py" \
  --cases "${script_dir}/cases.tsv" \
  --verify "${script_dir}/input_contract.json"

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

source_root="${examples_root}/benchmarks"
source_cg="${source_root}/conjugate-gradient"
source_bicgstab="${source_root}/bicgstab"
source_libs="${source_root}/benchmark-libs"
required_sources=(
  "${source_cg}/run.py"
  "${source_cg}/src/layout.csl"
  "${source_cg}/src/kernel.csl"
  "${source_bicgstab}/run.py"
  "${source_bicgstab}/src/layout.csl"
  "${source_bicgstab}/src/kernel.csl"
  "${source_libs}/allreduce/layout.csl"
  "${source_libs}/allreduce/pe.csl"
  "${source_libs}/stencil_3d_7pts/layout.csl"
  "${source_libs}/stencil_3d_7pts/pe.csl"
)
for path in "${required_sources[@]}"; do
  if [[ ! -f "${path}" ]]; then
    echo "Required official SDK file not found: ${path}" >&2
    exit 1
  fi
done

worktree="${script_dir}/worktree/benchmarks"
mkdir -p \
  "${worktree}/conjugate-gradient" \
  "${worktree}/bicgstab" \
  "${worktree}/benchmark-libs/allreduce" \
  "${worktree}/benchmark-libs/stencil_3d_7pts" \
  "${script_dir}/results"

cp -a "${source_cg}/." "${worktree}/conjugate-gradient/"
cp -a "${source_bicgstab}/." "${worktree}/bicgstab/"
cp -a "${source_libs}/allreduce/." "${worktree}/benchmark-libs/allreduce/"
cp -a "${source_libs}/stencil_3d_7pts/." "${worktree}/benchmark-libs/stencil_3d_7pts/"

cg_driver="${worktree}/conjugate-gradient/run_spd_scaling.py"
bicgstab_driver="${worktree}/bicgstab/run_spd_scaling.py"
driver_manifest="${script_dir}/scaling-driver-manifest.json"
python3 "${script_dir}/make_scaling_drivers.py" \
  --cg-source "${worktree}/conjugate-gradient/run.py" \
  --cg-output "${cg_driver}" \
  --bicgstab-source "${worktree}/bicgstab/run.py" \
  --bicgstab-output "${bicgstab_driver}" \
  --manifest "${driver_manifest}"

tree_hash() {
  local root="$1"
  (
    cd "${root}"
    find . -path './.experiment-runs-scaling' -prune -o \
      -type f -name '*.csl' -print0 \
      | LC_ALL=C sort -z \
      | xargs -0 sha256sum
  ) | sha256sum | awk '{print $1}'
}

cg_source_driver_sha256="$(sha256sum "${worktree}/conjugate-gradient/run.py" | awk '{print $1}')"
bicgstab_source_driver_sha256="$(sha256sum "${worktree}/bicgstab/run.py" | awk '{print $1}')"
cg_generated_driver_sha256="$(sha256sum "${cg_driver}" | awk '{print $1}')"
bicgstab_generated_driver_sha256="$(sha256sum "${bicgstab_driver}" | awk '{print $1}')"
driver_manifest_sha256="$(sha256sum "${driver_manifest}" | awk '{print $1}')"
input_contract_sha256="$(sha256sum "${script_dir}/input_contract.json" | awk '{print $1}')"
cases_sha256="$(sha256sum "${script_dir}/cases.tsv" | awk '{print $1}')"
cg_csl_tree_sha256="$(tree_hash "${worktree}/conjugate-gradient")"
bicgstab_csl_tree_sha256="$(tree_hash "${worktree}/bicgstab")"
libs_csl_tree_sha256="$(tree_hash "${worktree}/benchmark-libs")"

runtime_env="${script_dir}/runtime.env"
{
  printf 'CEREBRAS_ENV_FILE=%q\n' "${env_file}"
  printf 'CEREBRAS_EXAMPLES_ROOT=%q\n' "${examples_root}"
  printf 'SCALING_SOURCE_ROOT=%q\n' "${source_root}"
  printf 'SCALING_WORKTREE=%q\n' "${worktree}"
  printf 'CG_EXAMPLE_DIR=%q\n' "${worktree}/conjugate-gradient"
  printf 'BICGSTAB_EXAMPLE_DIR=%q\n' "${worktree}/bicgstab"
  printf 'CG_SCALING_DRIVER=%q\n' "${cg_driver}"
  printf 'BICGSTAB_SCALING_DRIVER=%q\n' "${bicgstab_driver}"
  printf 'SCALING_DRIVER_MANIFEST=%q\n' "${driver_manifest}"
  printf 'SCALING_INPUT_CONTRACT=%q\n' "${script_dir}/input_contract.json"
  printf 'SCALING_CASES=%q\n' "${script_dir}/cases.tsv"
  printf 'CG_SOURCE_DRIVER_SHA256=%q\n' "${cg_source_driver_sha256}"
  printf 'BICGSTAB_SOURCE_DRIVER_SHA256=%q\n' "${bicgstab_source_driver_sha256}"
  printf 'CG_GENERATED_DRIVER_SHA256=%q\n' "${cg_generated_driver_sha256}"
  printf 'BICGSTAB_GENERATED_DRIVER_SHA256=%q\n' "${bicgstab_generated_driver_sha256}"
  printf 'SCALING_DRIVER_MANIFEST_SHA256=%q\n' "${driver_manifest_sha256}"
  printf 'SCALING_INPUT_CONTRACT_SHA256=%q\n' "${input_contract_sha256}"
  printf 'SCALING_CASES_SHA256=%q\n' "${cases_sha256}"
  printf 'CG_CSL_TREE_SHA256=%q\n' "${cg_csl_tree_sha256}"
  printf 'BICGSTAB_CSL_TREE_SHA256=%q\n' "${bicgstab_csl_tree_sha256}"
  printf 'LIBS_CSL_TREE_SHA256=%q\n' "${libs_csl_tree_sha256}"
} > "${runtime_env}"

cat > "${script_dir}/setup-manifest.json" <<EOF
{
  "prepared_at": "$(date --iso-8601=seconds)",
  "environment_file": "${env_file}",
  "examples_root": "${examples_root}",
  "sdk_worktree": "${worktree}",
  "cg_source_driver_sha256": "${cg_source_driver_sha256}",
  "bicgstab_source_driver_sha256": "${bicgstab_source_driver_sha256}",
  "cg_generated_driver_sha256": "${cg_generated_driver_sha256}",
  "bicgstab_generated_driver_sha256": "${bicgstab_generated_driver_sha256}",
  "driver_manifest_sha256": "${driver_manifest_sha256}",
  "input_contract_sha256": "${input_contract_sha256}",
  "cases_sha256": "${cases_sha256}",
  "cg_csl_tree_sha256": "${cg_csl_tree_sha256}",
  "bicgstab_csl_tree_sha256": "${bicgstab_csl_tree_sha256}",
  "shared_libraries_csl_tree_sha256": "${libs_csl_tree_sha256}",
  "compiler": "$(command -v cslc)",
  "runtime": "$(command -v cs_python)",
  "simulator_started": false
}
EOF

python3 "${script_dir}/validate_setup.py" \
  --worktree "${worktree}" \
  --source-root "${source_root}" \
  --cases "${script_dir}/cases.tsv" \
  --contract "${script_dir}/input_contract.json" \
  --driver-manifest "${driver_manifest}"

echo "CG/BiCGStab scaling experiment staged and statically validated."
echo "No compiler or simulator run was started."
echo "Run later with: ${script_dir}/run_all.sh"
