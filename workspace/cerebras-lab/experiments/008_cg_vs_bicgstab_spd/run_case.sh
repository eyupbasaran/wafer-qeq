#!/usr/bin/env bash

set -euo pipefail

usage() {
  echo "Usage: $0 CASE_ID HEIGHT WIDTH PE_LENGTH Z_DIM MAX_ITERATIONS CHANNELS" >&2
}

if (( $# != 7 )); then
  usage
  exit 2
fi

case_id="$1"
height="$2"
width="$3"
pe_length="$4"
z_dim="$5"
max_iterations="$6"
channels="$7"

if [[ ! "${case_id}" =~ ^[A-Za-z0-9_.-]+$ ]]; then
  echo "Unsafe case id: ${case_id}" >&2
  exit 2
fi
for value in \
    "${height}" "${width}" "${pe_length}" "${z_dim}" \
    "${max_iterations}" "${channels}"; do
  if [[ ! "${value}" =~ ^[1-9][0-9]*$ ]]; then
    echo "All numeric parameters must be positive integers; got: ${value}" >&2
    exit 2
  fi
done
if (( z_dim > pe_length )); then
  echo "z_dim (${z_dim}) cannot exceed pe_length (${pe_length})." >&2
  exit 2
fi
if (( channels > 16 )); then
  echo "channels cannot exceed 16." >&2
  exit 2
fi

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
runtime_env="${script_dir}/runtime.env"
if [[ ! -f "${runtime_env}" ]]; then
  echo "Missing ${runtime_env}; run ./setup_remote.sh first." >&2
  exit 1
fi

# shellcheck disable=SC1090
source "${runtime_env}"
# shellcheck disable=SC1090
source "${CEREBRAS_ENV_FILE}"

driver_filename="$(basename -- "${CG_COMPARISON_DRIVER}")"
if [[ "${driver_filename}" != "run_spd_comparison.py" ]]; then
  echo "Unexpected comparison driver: ${CG_COMPARISON_DRIVER}" >&2
  exit 1
fi
if [[ ! -f "${CG_EXAMPLE_DIR}/run.py" ]]; then
  echo "Staged official CG driver is missing: ${CG_EXAMPLE_DIR}/run.py" >&2
  exit 1
fi
if [[ ! -f "${CG_COMPARISON_DRIVER}" ]]; then
  echo "Generated comparison driver is missing: ${CG_COMPARISON_DRIVER}" >&2
  exit 1
fi
driver_manifest="${script_dir}/cg-driver-manifest.json"
if [[ ! -f "${driver_manifest}" ]]; then
  echo "CG driver manifest is missing: ${driver_manifest}" >&2
  exit 1
fi
for tool in cslc cs_python python3 sha256sum; do
  if ! command -v "${tool}" >/dev/null 2>&1; then
    echo "Required SDK or host tool is unavailable: ${tool}" >&2
    exit 1
  fi
done

source_driver_sha256="$(sha256sum "${CG_EXAMPLE_DIR}/run.py" | awk '{print $1}')"
generated_driver_sha256="$(sha256sum "${CG_COMPARISON_DRIVER}" | awk '{print $1}')"
driver_manifest_sha256="$(sha256sum "${driver_manifest}" | awk '{print $1}')"
if [[ "${source_driver_sha256}" != "${CG_SOURCE_DRIVER_SHA256}" ]]; then
  echo "The staged official CG driver changed after setup; refusing to run." >&2
  exit 1
fi
if [[ "${generated_driver_sha256}" != "${CG_GENERATED_DRIVER_SHA256}" ]]; then
  echo "The generated CG comparison driver changed after setup; refusing to run." >&2
  exit 1
fi
if [[ "${driver_manifest_sha256}" != "${CG_DRIVER_MANIFEST_SHA256}" ]]; then
  echo "The CG driver manifest changed after setup; refusing to run." >&2
  exit 1
fi

run_id="$(date -u +%Y%m%dT%H%M%SZ)"
results_root="${script_dir}/results"
run_dir="${results_root}/${case_id}/${run_id}"
artifact_dir="${CG_EXAMPLE_DIR}/.experiment-runs-cg/${case_id}/${run_id}"
if [[ -e "${run_dir}" || -e "${artifact_dir}" ]]; then
  echo "Run-id collision; refusing to reuse an existing path: ${run_id}" >&2
  exit 1
fi
mkdir -p "$(dirname -- "${run_dir}")" "$(dirname -- "${artifact_dir}")"
mkdir "${run_dir}" "${artifact_dir}"

sdk_worktree="$(cd -- "${CG_EXAMPLE_DIR}/.." && pwd)"
fabric_width=$((width + 7))
fabric_height=$((height + 2))

compile_command=(
  cslc ./conjugate-gradient/src/layout.csl
  "--arch=wse3"
  "--fabric-dims=${fabric_width},${fabric_height}"
  "--fabric-offsets=4,1"
  "--params=width:${width},height:${height},MAX_ZDIM:${pe_length}"
  "--params=BLOCK_SIZE:2"
  "--params=C0_ID:0"
  "--params=C1_ID:1"
  "--params=C2_ID:2"
  "--params=C3_ID:3"
  "--params=C4_ID:4"
  "--params=C5_ID:5"
  "--params=C6_ID:6"
  "--params=C7_ID:7"
  "--params=C8_ID:8"
  "-o=${artifact_dir}"
  "--memcpy"
  "--channels=${channels}"
  "--width-west-buf=0"
  "--width-east-buf=0"
)

run_command=(
  cs_python "./conjugate-gradient/${driver_filename}"
  "-m=${height}"
  "-n=${width}"
  "-k=${pe_length}"
  "--zDim=${z_dim}"
  "--max-ite=${max_iterations}"
  "--channels=${channels}"
  "--blockSize=2"
  "--width-west-buf=0"
  "--width-east-buf=0"
  "--arch=wse3"
  "--latestlink=${artifact_dir}"
  "--run-only"
)

printf '%q ' "${compile_command[@]}" > "${run_dir}/compile_command.txt"
printf '\n' >> "${run_dir}/compile_command.txt"
printf '%q ' "${run_command[@]}" > "${run_dir}/run_command.txt"
printf '\n' >> "${run_dir}/run_command.txt"
{
  printf '%q ' "${compile_command[@]}"
  printf '\n'
  printf '%q ' "${run_command[@]}"
  printf '\n'
} > "${run_dir}/command.txt"

total_start_ns="$(date +%s%N)"
compile_start_ns="${total_start_ns}"
set +e
(
  cd "${sdk_worktree}"
  "${compile_command[@]}"
) 2>&1 | tee "${run_dir}/compile.log"
compile_pipeline_status=("${PIPESTATUS[@]}")
set -e
compile_end_ns="$(date +%s%N)"
compile_status="${compile_pipeline_status[0]}"
if (( compile_pipeline_status[1] != 0 && compile_status == 0 )); then
  compile_status="${compile_pipeline_status[1]}"
fi

run_status_json="null"
run_status=0
run_start_ns="${compile_end_ns}"
run_end_ns="${compile_end_ns}"
if (( compile_status == 0 )); then
  run_start_ns="$(date +%s%N)"
  set +e
  (
    cd "${sdk_worktree}"
    "${run_command[@]}"
  ) 2>&1 | tee "${run_dir}/run.log"
  run_pipeline_status=("${PIPESTATUS[@]}")
  set -e
  run_end_ns="$(date +%s%N)"
  run_status="${run_pipeline_status[0]}"
  if (( run_pipeline_status[1] != 0 && run_status == 0 )); then
    run_status="${run_pipeline_status[1]}"
  fi
  run_status_json="${run_status}"
else
  printf 'Run skipped because compilation failed with exit code %s.\n' \
    "${compile_status}" > "${run_dir}/run.log"
fi
total_end_ns="${run_end_ns}"

awk -v start="${compile_start_ns}" -v end="${compile_end_ns}" \
  'BEGIN { printf "%.6f\n", (end-start)/1000000000 }' \
  > "${run_dir}/compile_seconds.txt"
awk -v start="${run_start_ns}" -v end="${run_end_ns}" \
  'BEGIN { printf "%.6f\n", (end-start)/1000000000 }' \
  > "${run_dir}/run_wall_seconds.txt"
awk -v start="${total_start_ns}" -v end="${total_end_ns}" \
  'BEGIN { printf "%.6f\n", (end-start)/1000000000 }' \
  > "${run_dir}/total_wall_seconds.txt"

compile_seconds="$(<"${run_dir}/compile_seconds.txt")"
run_wall_seconds="$(<"${run_dir}/run_wall_seconds.txt")"
total_wall_seconds="$(<"${run_dir}/total_wall_seconds.txt")"

fingerprint=""
mapfile -t fingerprint_lines < <(
  sed -nE 's/^problem_fingerprint_sha256 = ([0-9a-f]{64})$/\1/p' \
    "${run_dir}/run.log"
)
record_status=0
if (( compile_status == 0 && run_status == 0 )); then
  if (( ${#fingerprint_lines[@]} != 1 )); then
    echo "Expected exactly one problem fingerprint in run.log; found ${#fingerprint_lines[@]}." \
      | tee -a "${run_dir}/run.log" >&2
    record_status=65
  else
    fingerprint="${fingerprint_lines[0]}"
  fi
elif (( ${#fingerprint_lines[@]} == 1 )); then
  fingerprint="${fingerprint_lines[0]}"
fi

if (( compile_status != 0 )); then
  final_status="${compile_status}"
elif (( run_status != 0 )); then
  final_status="${run_status}"
else
  final_status="${record_status}"
fi

fingerprint_json="null"
if [[ -n "${fingerprint}" ]]; then
  fingerprint_json="\"${fingerprint}\""
fi

# Preserve compiler and simulator output first, then write the experiment's
# canonical record files so an SDK artifact can never overwrite them.
if [[ -d "${artifact_dir}" ]]; then
  cp -a "${artifact_dir}/." "${run_dir}/"
fi

cat > "${run_dir}/metadata.json" <<EOF
{
  "case_id": "${case_id}",
  "run_id": "${run_id}",
  "solver": "cg",
  "driver": "${driver_filename}",
  "driver_kind": "host_driven",
  "height": ${height},
  "width": ${width},
  "pe_count": $((height * width)),
  "pe_length": ${pe_length},
  "z_dim": ${z_dim},
  "matrix_order": $((height * width * z_dim)),
  "max_iterations": ${max_iterations},
  "channels": ${channels},
  "block_size": 2,
  "fabric_width": ${fabric_width},
  "fabric_height": ${fabric_height},
  "fabric_offset_x": 4,
  "fabric_offset_y": 1,
  "width_west_buf": 0,
  "width_east_buf": 0,
  "architecture": "wse3",
  "matrix_class": "spd",
  "problem_profile": "bicgstab_sdk_baseline",
  "problem_fingerprint_sha256": ${fingerprint_json},
  "source_driver_sha256": "${source_driver_sha256}",
  "generated_driver_sha256": "${generated_driver_sha256}",
  "driver_manifest_sha256": "${driver_manifest_sha256}",
  "compile_seconds": ${compile_seconds},
  "run_wall_seconds": ${run_wall_seconds},
  "total_wall_seconds": ${total_wall_seconds},
  "compile_exit_code": ${compile_status},
  "run_exit_code": ${run_status_json},
  "exit_code": ${final_status}
}
EOF

printf '%s\n' "${compile_status}" > "${run_dir}/compile_exit_code.txt"
printf '%s\n' "${run_status_json}" > "${run_dir}/run_exit_code.txt"
printf '%s\n' "${final_status}" > "${run_dir}/exit_code.txt"

if (( final_status != 0 )); then
  echo "CG case ${case_id} failed with exit code ${final_status}." >&2
  echo "Compile log: ${run_dir}/compile.log" >&2
  echo "Run log: ${run_dir}/run.log" >&2
  exit "${final_status}"
fi

echo "CG case ${case_id} completed: ${run_dir}"
