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

for tool in cslc cs_python python3 sha256sum find sort xargs singularity; do
  command -v "${tool}" >/dev/null 2>&1 || {
    echo "Required tool is unavailable: ${tool}" >&2
    exit 1
  }
done

required=(
  cases.tsv
  input_problem_contract.json
  experiment_contract.json
  common/run_spd_backend.py
  variants/sdk_allreduce/src/layout.csl
  variants/sdk_allreduce/src/kernel.csl
  variants/sdk_allreduce/src/sdk_helper.csl
  variants/collectives_2d/src/layout.csl
  variants/collectives_2d/src/kernel.csl
  variants/collectives_2d/src/collectives_helper.csl
  variants/collectives_2d/src/collectives_x_endpoint.csl
  variants/collectives_2d/src/collectives_xy_root.csl
  run_backend_case.sh
  run_pair.sh
  run_all.sh
  summarize_results.py
)
for relative in "${required[@]}"; do
  [[ -f "${script_dir}/${relative}" ]] || {
    echo "Required experiment file missing: ${relative}" >&2
    exit 1
  }
done

examples_root="${CEREBRAS_EXAMPLES_ROOT:-}"
if [[ -z "${examples_root}" ]]; then
  shopt -s nullglob
  candidates=(/home/ubuntu/software/cerebras/sdk/cs_sdk/csl-extras-*/examples)
  shopt -u nullglob
  (( ${#candidates[@]} == 1 )) || {
    echo "Expected exactly one SDK examples root; found ${#candidates[@]}." >&2
    exit 1
  }
  examples_root="${candidates[0]}"
fi

source_root="${examples_root}/benchmarks"
official_bicgstab="${source_root}/bicgstab"
official_libs="${source_root}/benchmark-libs"
for path in \
    "${official_bicgstab}/run.py" \
    "${official_bicgstab}/src/kernel.csl" \
    "${official_libs}/allreduce/pe.csl" \
    "${official_libs}/stencil_3d_7pts/pe.csl"; do
  [[ -f "${path}" ]] || {
    echo "Official SDK source missing: ${path}" >&2
    exit 1
  }
done

official_run_sha="$(sha256sum "${official_bicgstab}/run.py" | awk '{print $1}')"
case "${official_run_sha}" in
  9f98441e5e6201b599359212321d5e8399e4926a944e8fe151e763080a0d59a3|8eb3410ebb0be477b514a1a2b3c9cb170a1c9ac3aee7966807da01651d8d4557) ;;
  *)
    echo "Unsupported official BiCGStab run.py SHA-256: ${official_run_sha}" >&2
    exit 1
    ;;
esac

worktree="${script_dir}/worktree/benchmarks"
if [[ -e "${worktree}" ]]; then
  echo "Worktree already exists; refusing to overwrite: ${worktree}" >&2
  exit 1
fi

mkdir -p "${worktree}/benchmark-libs" "${script_dir}/results"
cp -a "${official_bicgstab}" "${worktree}/bicgstab-sdk_allreduce"
cp -a "${official_bicgstab}" "${worktree}/bicgstab-collectives_2d"
cp -a "${official_libs}/allreduce" "${worktree}/benchmark-libs/allreduce"
cp -a "${official_libs}/stencil_3d_7pts" \
  "${worktree}/benchmark-libs/stencil_3d_7pts"

cp -a "${script_dir}/variants/sdk_allreduce/src/." \
  "${worktree}/bicgstab-sdk_allreduce/src/"
cp -a "${script_dir}/variants/collectives_2d/src/." \
  "${worktree}/bicgstab-collectives_2d/src/"
cp "${script_dir}/common/run_spd_backend.py" \
  "${worktree}/bicgstab-sdk_allreduce/run_spd_backend.py"
cp "${script_dir}/common/run_spd_backend.py" \
  "${worktree}/bicgstab-collectives_2d/run_spd_backend.py"

export PYTHONDONTWRITEBYTECODE=1
python3 -m py_compile \
  "${worktree}/bicgstab-sdk_allreduce/run_spd_backend.py" \
  "${worktree}/bicgstab-collectives_2d/run_spd_backend.py" \
  "${script_dir}/summarize_results.py"

cmp -s \
  "${worktree}/bicgstab-sdk_allreduce/run_spd_backend.py" \
  "${worktree}/bicgstab-collectives_2d/run_spd_backend.py" || {
  echo "Backend host drivers are not byte-identical." >&2
  exit 1
}
cmp -s \
  "${worktree}/bicgstab-sdk_allreduce/src/blas.csl" \
  "${worktree}/bicgstab-collectives_2d/src/blas.csl" || {
  echo "Backend BLAS files are not byte-identical." >&2
  exit 1
}

sdk_solver_calls="$(grep -c 'reduce_mod\.allreduce' \
  "${worktree}/bicgstab-sdk_allreduce/src/kernel.csl")"
c2d_solver_calls="$(grep -c 'solver_reduce_mod\.allreduce' \
  "${worktree}/bicgstab-collectives_2d/src/kernel.csl")"
[[ "${sdk_solver_calls}" == 8 && "${c2d_solver_calls}" == 8 ]] || {
  echo "Unexpected reduction/probe call count: SDK=${sdk_solver_calls}, c2d=${c2d_solver_calls}." >&2
  exit 1
}

tree_hash() {
  local root="$1"
  (
    cd "${root}"
    find . -type f \( -name '*.csl' -o -name '*.py' \) -print0 \
      | LC_ALL=C sort -z \
      | xargs -0 sha256sum
  ) | sha256sum | awk '{print $1}'
}

sdk_tree_sha="$(tree_hash "${worktree}/bicgstab-sdk_allreduce")"
c2d_tree_sha="$(tree_hash "${worktree}/bicgstab-collectives_2d")"
libs_tree_sha="$(tree_hash "${worktree}/benchmark-libs")"
driver_sha="$(sha256sum "${script_dir}/common/run_spd_backend.py" | awk '{print $1}')"
contract_sha="$(sha256sum "${script_dir}/input_problem_contract.json" | awk '{print $1}')"

sdk_dir="$(dirname -- "$(command -v cslc)")"
shopt -s nullglob
sifs=("${sdk_dir}"/*.sif)
shopt -u nullglob
(( ${#sifs[@]} >= 1 )) || {
  echo "SDK SIF not found beside cslc." >&2
  exit 1
}
sif="${sifs[0]}"
c2d_root=/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/csl-libs/collectives_2d
c2d_library_sha="$({
  singularity exec -C "${sif}" sha256sum \
    "${c2d_root}/params.csl" "${c2d_root}/pe.csl" \
    "${c2d_root}/ctrl_wavelet.csl"
} | sha256sum | awk '{print $1}')"

runtime_env="${script_dir}/runtime.env"
{
  printf 'CEREBRAS_ENV_FILE=%q\n' "${env_file}"
  printf 'CEREBRAS_EXAMPLES_ROOT=%q\n' "${examples_root}"
  printf 'BACKEND_WORKTREE=%q\n' "${worktree}"
  printf 'SDK_BACKEND_DIR=%q\n' "${worktree}/bicgstab-sdk_allreduce"
  printf 'C2D_BACKEND_DIR=%q\n' "${worktree}/bicgstab-collectives_2d"
  printf 'SDK_TREE_SHA256=%q\n' "${sdk_tree_sha}"
  printf 'C2D_TREE_SHA256=%q\n' "${c2d_tree_sha}"
  printf 'LIBS_TREE_SHA256=%q\n' "${libs_tree_sha}"
  printf 'DRIVER_SHA256=%q\n' "${driver_sha}"
  printf 'INPUT_CONTRACT_SHA256=%q\n' "${contract_sha}"
  printf 'COLLECTIVES_2D_LIBRARY_SHA256=%q\n' "${c2d_library_sha}"
} > "${runtime_env}"

python3 - "${script_dir}" "${official_run_sha}" \
  "${sdk_tree_sha}" "${c2d_tree_sha}" "${libs_tree_sha}" \
  "${driver_sha}" "${contract_sha}" "${c2d_library_sha}" <<'PY'
import json
import pathlib
import sys
from datetime import datetime, timezone

root = pathlib.Path(sys.argv[1])
payload = {
    "prepared_at": datetime.now(timezone.utc).isoformat(),
    "official_bicgstab_run_sha256": sys.argv[2],
    "sdk_backend_tree_sha256": sys.argv[3],
    "collectives_2d_backend_tree_sha256": sys.argv[4],
    "shared_libraries_tree_sha256": sys.argv[5],
    "common_driver_sha256": sys.argv[6],
    "input_contract_sha256": sys.argv[7],
    "collectives_2d_library_sha256": sys.argv[8],
    "compute_grid": [6, 4],
    "communication_grid": [7, 4],
    "simulator_started": False,
}
(root / "setup-manifest.json").write_text(
    json.dumps(payload, indent=2) + "\n", encoding="utf-8"
)
PY

echo "Experiment 010 staged and statically validated."
echo "No compiler or simulator run was started."
