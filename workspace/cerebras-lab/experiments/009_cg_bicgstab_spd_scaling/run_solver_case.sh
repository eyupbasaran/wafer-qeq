#!/usr/bin/env bash

set -euo pipefail

usage() {
  echo "Usage: $0 SOLVER CASE_ID PAIR_ID HEIGHT WIDTH PE_LENGTH Z_DIM MAX_ITERATIONS CHANNELS EXECUTION_POSITION" >&2
}

if (( $# != 10 )); then
  usage
  exit 2
fi

solver="$1"
case_id="$2"
pair_id="$3"
height="$4"
width="$5"
pe_length="$6"
z_dim="$7"
max_iterations="$8"
channels="$9"
execution_position="${10}"

if [[ "${solver}" != "cg" && "${solver}" != "bicgstab" ]]; then
  echo "Solver must be cg or bicgstab; got ${solver}." >&2
  exit 2
fi
for value in "${case_id}" "${pair_id}"; do
  if [[ ! "${value}" =~ ^[A-Za-z0-9_.-]+$ ]]; then
    echo "Unsafe case or pair identifier: ${value}" >&2
    exit 2
  fi
done
for value in \
    "${height}" "${width}" "${pe_length}" "${z_dim}" \
    "${max_iterations}" "${channels}" "${execution_position}"; do
  if [[ ! "${value}" =~ ^[1-9][0-9]*$ ]]; then
    echo "All numeric parameters must be positive integers; got ${value}." >&2
    exit 2
  fi
done
if (( height != 4 || width != 6 || pe_length != z_dim || max_iterations != 20 || channels != 1 )); then
  echo "Parameters violate the pinned fixed-4x6 scaling contract." >&2
  exit 2
fi
if (( execution_position > 2 )); then
  echo "Execution position must be 1 or 2." >&2
  exit 2
fi

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ ! -f "${script_dir}/runtime.env" ]]; then
  echo "Experiment is not staged; run ${script_dir}/setup_remote.sh first." >&2
  exit 1
fi

# shellcheck disable=SC1090
source "${script_dir}/runtime.env"
# shellcheck disable=SC1090
source "${CEREBRAS_ENV_FILE}"

for tool in cslc cs_python python3 sha256sum pgrep find sort xargs; do
  if ! command -v "${tool}" >/dev/null 2>&1; then
    echo "Required SDK or host tool is unavailable: ${tool}" >&2
    exit 1
  fi
done

if [[ "${solver}" == "cg" ]]; then
  example_name="conjugate-gradient"
  example_dir="${CG_EXAMPLE_DIR}"
  generated_driver="${CG_SCALING_DRIVER}"
  expected_source_sha="${CG_SOURCE_DRIVER_SHA256}"
  expected_generated_sha="${CG_GENERATED_DRIVER_SHA256}"
  expected_csl_tree_sha="${CG_CSL_TREE_SHA256}"
else
  example_name="bicgstab"
  example_dir="${BICGSTAB_EXAMPLE_DIR}"
  generated_driver="${BICGSTAB_SCALING_DRIVER}"
  expected_source_sha="${BICGSTAB_SOURCE_DRIVER_SHA256}"
  expected_generated_sha="${BICGSTAB_GENERATED_DRIVER_SHA256}"
  expected_csl_tree_sha="${BICGSTAB_CSL_TREE_SHA256}"
fi
driver_filename="$(basename -- "${generated_driver}")"
if [[ "${driver_filename}" != "run_spd_scaling.py" ]]; then
  echo "Unexpected generated driver filename: ${driver_filename}" >&2
  exit 1
fi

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

actual_source_sha="$(sha256sum "${example_dir}/run.py" | awk '{print $1}')"
actual_generated_sha="$(sha256sum "${generated_driver}" | awk '{print $1}')"
actual_manifest_sha="$(sha256sum "${SCALING_DRIVER_MANIFEST}" | awk '{print $1}')"
actual_contract_sha="$(sha256sum "${SCALING_INPUT_CONTRACT}" | awk '{print $1}')"
actual_cases_sha="$(sha256sum "${SCALING_CASES}" | awk '{print $1}')"
actual_csl_tree_sha="$(tree_hash "${example_dir}")"
actual_libs_tree_sha="$(tree_hash "${SCALING_WORKTREE}/benchmark-libs")"
if [[ "${actual_source_sha}" != "${expected_source_sha}" || \
      "${actual_generated_sha}" != "${expected_generated_sha}" || \
      "${actual_manifest_sha}" != "${SCALING_DRIVER_MANIFEST_SHA256}" || \
      "${actual_contract_sha}" != "${SCALING_INPUT_CONTRACT_SHA256}" || \
      "${actual_cases_sha}" != "${SCALING_CASES_SHA256}" || \
      "${actual_csl_tree_sha}" != "${expected_csl_tree_sha}" || \
      "${actual_libs_tree_sha}" != "${LIBS_CSL_TREE_SHA256}" ]]; then
  echo "A staged source, generated driver, contract, case table, or manifest changed; refusing to run." >&2
  exit 1
fi

expected_fingerprint="$(
  python3 -c \
    'import json,sys; d=json.load(open(sys.argv[1], encoding="utf-8")); m={r["case_id"]:r["problem_fingerprint_sha256"] for r in d["records"]}; print(m.get(sys.argv[2], ""))' \
    "${SCALING_INPUT_CONTRACT}" "${case_id}"
)"
if [[ ! "${expected_fingerprint}" =~ ^[0-9a-f]{64}$ ]]; then
  echo "Case ${case_id} is absent from the pinned input contract." >&2
  exit 2
fi

run_dir="${script_dir}/results/${case_id}/${pair_id}/${solver}"
artifact_dir="${example_dir}/.experiment-runs-scaling/${case_id}/${pair_id}"
if [[ -e "${run_dir}" || -e "${artifact_dir}" ]]; then
  echo "Result or artifact path already exists; refusing to overwrite ${case_id}/${pair_id}/${solver}." >&2
  exit 1
fi
mkdir -p "$(dirname -- "${run_dir}")" "$(dirname -- "${artifact_dir}")"
mkdir "${run_dir}" "${artifact_dir}"

available_kb="$(df -Pk "${script_dir}" | awk 'NR==2 {print $4}')"
if [[ ! "${available_kb}" =~ ^[0-9]+$ ]] || (( available_kb < 10485760 )); then
  echo "At least 10 GiB free is required before a simulator record; available KiB=${available_kb}." >&2
  exit 1
fi

sdk_worktree="${SCALING_WORKTREE}"
fabric_width=$((width + 7))
fabric_height=$((height + 2))

compile_command=(
  cslc "./${example_name}/src/layout.csl"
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
  cs_python "./${example_name}/${driver_filename}"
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
  if simulator_processes="$(pgrep -af '[c]s_python')"; then
    printf 'Simulator launch refused because another cs_python process is active:\n%s\n' \
      "${simulator_processes}" | tee "${run_dir}/run.log" >&2
    run_status=75
    run_status_json="75"
  else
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
  fi
else
  printf 'Run skipped because compilation failed with exit code %s.\n' \
    "${compile_status}" > "${run_dir}/run.log"
fi
total_end_ns="${run_end_ns}"

compile_seconds="$(awk -v start="${compile_start_ns}" -v end="${compile_end_ns}" 'BEGIN { printf "%.6f", (end-start)/1000000000 }')"
run_wall_seconds="$(awk -v start="${run_start_ns}" -v end="${run_end_ns}" 'BEGIN { printf "%.6f", (end-start)/1000000000 }')"
total_wall_seconds="$(awk -v start="${total_start_ns}" -v end="${total_end_ns}" 'BEGIN { printf "%.6f", (end-start)/1000000000 }')"

mapfile -t fingerprint_lines < <(
  sed -nE 's/^problem_fingerprint_sha256 = ([0-9a-f]{64})$/\1/p' \
    "${run_dir}/run.log"
)
observed_fingerprint=""
record_status=0
if (( compile_status == 0 && run_status == 0 )); then
  if (( ${#fingerprint_lines[@]} != 1 )); then
    echo "Expected exactly one problem fingerprint; found ${#fingerprint_lines[@]}." \
      | tee -a "${run_dir}/run.log" >&2
    record_status=65
  elif [[ "${fingerprint_lines[0]}" != "${expected_fingerprint}" ]]; then
    echo "Problem fingerprint does not match the pinned input contract." \
      | tee -a "${run_dir}/run.log" >&2
    observed_fingerprint="${fingerprint_lines[0]}"
    record_status=65
  else
    observed_fingerprint="${fingerprint_lines[0]}"
  fi
elif (( ${#fingerprint_lines[@]} == 1 )); then
  observed_fingerprint="${fingerprint_lines[0]}"
fi

if (( compile_status != 0 )); then
  final_status="${compile_status}"
elif (( run_status != 0 )); then
  final_status="${run_status}"
else
  final_status="${record_status}"
fi

if [[ -d "${artifact_dir}" ]]; then
  cp -a "${artifact_dir}/." "${run_dir}/"
fi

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
printf '%s\n' "${compile_seconds}" > "${run_dir}/compile_seconds.txt"
printf '%s\n' "${run_wall_seconds}" > "${run_dir}/run_wall_seconds.txt"
printf '%s\n' "${total_wall_seconds}" > "${run_dir}/total_wall_seconds.txt"
printf '%s\n' "${compile_status}" > "${run_dir}/compile_exit_code.txt"
printf '%s\n' "${run_status_json}" > "${run_dir}/run_exit_code.txt"
printf '%s\n' "${final_status}" > "${run_dir}/exit_code.txt"

fingerprint_json="null"
if [[ -n "${observed_fingerprint}" ]]; then
  fingerprint_json="\"${observed_fingerprint}\""
fi
cat > "${run_dir}/metadata.json" <<EOF
{
  "case_id": "${case_id}",
  "pair_id": "${pair_id}",
  "solver": "${solver}",
  "execution_position": ${execution_position},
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
  "matrix_class": "symmetric_positive_definite",
  "problem_profile": "bicgstab_sdk_baseline_fixed_4x6_scaling",
  "problem_fingerprint_schema": "cg-spd-problem-v1",
  "expected_problem_fingerprint_sha256": "${expected_fingerprint}",
  "problem_fingerprint_sha256": ${fingerprint_json},
  "timing_scope": "device_tic_before_initial_residual_through_toc_after_convergence_loop_with_per_iteration_scalar_d2h",
  "device_clock_mhz": 850,
  "source_driver_sha256": "${actual_source_sha}",
  "generated_driver_sha256": "${actual_generated_sha}",
  "driver_manifest_sha256": "${actual_manifest_sha}",
  "input_contract_sha256": "${actual_contract_sha}",
  "cases_sha256": "${actual_cases_sha}",
  "csl_tree_sha256": "${actual_csl_tree_sha}",
  "shared_libraries_csl_tree_sha256": "${actual_libs_tree_sha}",
  "compile_seconds": ${compile_seconds},
  "run_wall_seconds": ${run_wall_seconds},
  "total_wall_seconds": ${total_wall_seconds},
  "compile_exit_code": ${compile_status},
  "run_exit_code": ${run_status_json},
  "exit_code": ${final_status}
}
EOF

if (( final_status != 0 )); then
  echo "${solver} ${case_id}/${pair_id} failed with exit code ${final_status}." >&2
  exit "${final_status}"
fi

echo "${solver} ${case_id}/${pair_id} completed: ${run_dir}"
