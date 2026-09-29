#!/usr/bin/env bash

set -euo pipefail

usage() {
  echo "Usage: $0 BACKEND CASE_ID PAIR_ID HEIGHT WIDTH PE_LENGTH Z_DIM MAX_ITERATIONS CHANNELS EXECUTION_POSITION" >&2
}
(( $# == 10 )) || { usage; exit 2; }

backend="$1"
case_id="$2"
pair_id="$3"
height="$4"
width="$5"
pe_length="$6"
z_dim="$7"
max_iterations="$8"
channels="$9"
execution_position="${10}"

[[ "${backend}" == sdk_allreduce || "${backend}" == collectives_2d ]] || {
  echo "Unknown backend: ${backend}" >&2
  exit 2
}
for value in "${case_id}" "${pair_id}"; do
  [[ "${value}" =~ ^[A-Za-z0-9_.-]+$ ]] || {
    echo "Unsafe identifier: ${value}" >&2
    exit 2
  }
done
for value in "${height}" "${width}" "${pe_length}" "${z_dim}" \
    "${max_iterations}" "${channels}" "${execution_position}"; do
  [[ "${value}" =~ ^[1-9][0-9]*$ ]] || {
    echo "Expected positive integer; got ${value}." >&2
    exit 2
  }
done
if (( height != 4 || width != 6 || pe_length != z_dim || \
      max_iterations != 20 || channels != 1 || execution_position > 2 )); then
  echo "Parameters violate the pinned Experiment 010 contract." >&2
  exit 2
fi

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
[[ -f "${script_dir}/runtime.env" ]] || {
  echo "Run setup_remote.sh first." >&2
  exit 1
}
# shellcheck disable=SC1090
source "${script_dir}/runtime.env"
# shellcheck disable=SC1090
source "${CEREBRAS_ENV_FILE}"

if [[ "${backend}" == sdk_allreduce ]]; then
  example_name="bicgstab-sdk_allreduce"
  example_dir="${SDK_BACKEND_DIR}"
  expected_tree_sha="${SDK_TREE_SHA256}"
else
  example_name="bicgstab-collectives_2d"
  example_dir="${C2D_BACKEND_DIR}"
  expected_tree_sha="${C2D_TREE_SHA256}"
fi
driver="${example_dir}/run_spd_backend.py"

tree_hash() {
  local root="$1"
  (
    cd "${root}"
    find . -path './.experiment-runs-010' -prune -o \
      -type f \( -name '*.csl' -o -name '*.py' \) -print0 \
      | LC_ALL=C sort -z \
      | xargs -0 sha256sum
  ) | sha256sum | awk '{print $1}'
}

actual_tree_sha="$(tree_hash "${example_dir}")"
actual_driver_sha="$(sha256sum "${driver}" | awk '{print $1}')"
actual_contract_sha="$(sha256sum \
  "${script_dir}/input_problem_contract.json" | awk '{print $1}')"
if [[ "${actual_tree_sha}" != "${expected_tree_sha}" || \
      "${actual_driver_sha}" != "${DRIVER_SHA256}" || \
      "${actual_contract_sha}" != "${INPUT_CONTRACT_SHA256}" ]]; then
  echo "Staged backend, driver, or input contract changed; refusing to run." >&2
  exit 1
fi

expected_fingerprint="$(python3 - \
  "${script_dir}/input_problem_contract.json" "${case_id}" <<'PY'
import json
import sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
values = {row["case_id"]: row["problem_fingerprint_sha256"] for row in data["records"]}
print(values.get(sys.argv[2], ""))
PY
)"
[[ "${expected_fingerprint}" =~ ^[0-9a-f]{64}$ ]] || {
  echo "Case absent from pinned input contract: ${case_id}" >&2
  exit 2
}

run_dir="${script_dir}/results/${case_id}/${pair_id}/${backend}"
artifact_dir="${example_dir}/.experiment-runs-010/${case_id}/${pair_id}"
if [[ -e "${run_dir}" || -e "${artifact_dir}" ]]; then
  echo "Refusing to overwrite result or artifact for ${case_id}/${pair_id}/${backend}." >&2
  exit 1
fi
mkdir -p "$(dirname -- "${run_dir}")" "$(dirname -- "${artifact_dir}")"
mkdir "${run_dir}" "${artifact_dir}"

available_kb="$(df -Pk "${script_dir}" | awk 'NR==2 {print $4}')"
if [[ ! "${available_kb}" =~ ^[0-9]+$ ]] || (( available_kb < 10485760 )); then
  echo "At least 10 GiB free is required; available KiB=${available_kb}." >&2
  exit 1
fi

physical_width=$((width + 1))
physical_pe_count=$((physical_width * height))
fabric_width=$((physical_width + 7))
fabric_height=$((height + 2))

compile_command=(
  cslc "./${example_name}/src/layout.csl"
  "--arch=wse3"
  "--fabric-dims=${fabric_width},${fabric_height}"
  "--fabric-offsets=4,1"
  "--params=width:${width},height:${height},MAX_ZDIM:${pe_length}"
  "--params=BLOCK_SIZE:2"
  "--params=C0_ID:0" "--params=C1_ID:1" "--params=C2_ID:2"
  "--params=C3_ID:3" "--params=C4_ID:4" "--params=C5_ID:5"
  "--params=C6_ID:6" "--params=C7_ID:7" "--params=C8_ID:8"
  "-o=${artifact_dir}"
  "--memcpy" "--channels=${channels}"
  "--width-west-buf=0" "--width-east-buf=0"
)

run_command=(
  cs_python "./${example_name}/run_spd_backend.py"
  "-m=${height}" "-n=${width}" "-k=${pe_length}"
  "--zDim=${z_dim}" "--max-ite=${max_iterations}"
  "--channels=${channels}" "--blockSize=2"
  "--width-west-buf=0" "--width-east-buf=0"
  "--arch=wse3" "--latestlink=${artifact_dir}" "--run-only"
)

printf '%q ' "${compile_command[@]}" > "${run_dir}/compile_command.txt"
printf '\n' >> "${run_dir}/compile_command.txt"
printf '%q ' "${run_command[@]}" > "${run_dir}/run_command.txt"
printf '\n' >> "${run_dir}/run_command.txt"

total_start_ns="$(date +%s%N)"
compile_start_ns="${total_start_ns}"
set +e
(
  cd "${BACKEND_WORKTREE}"
  "${compile_command[@]}"
) 2>&1 | tee "${run_dir}/compile.log"
compile_pipeline=("${PIPESTATUS[@]}")
set -e
compile_end_ns="$(date +%s%N)"
compile_status="${compile_pipeline[0]}"
if (( compile_pipeline[1] != 0 && compile_status == 0 )); then
  compile_status="${compile_pipeline[1]}"
fi

run_status=0
run_start_ns="${compile_end_ns}"
run_end_ns="${compile_end_ns}"
if (( compile_status == 0 )); then
  if simulator_processes="$(pgrep -af '[c]s_python' || true)" && \
      [[ -n "${simulator_processes}" ]]; then
    printf 'Run refused because another cs_python process is active:\n%s\n' \
      "${simulator_processes}" | tee "${run_dir}/run.log" >&2
    run_status=75
  else
    run_start_ns="$(date +%s%N)"
    set +e
    (
      cd "${BACKEND_WORKTREE}"
      "${run_command[@]}"
    ) 2>&1 | tee "${run_dir}/run.log"
    run_pipeline=("${PIPESTATUS[@]}")
    set -e
    run_end_ns="$(date +%s%N)"
    run_status="${run_pipeline[0]}"
    if (( run_pipeline[1] != 0 && run_status == 0 )); then
      run_status="${run_pipeline[1]}"
    fi
  fi
else
  printf 'Run skipped because compilation failed with exit code %s.\n' \
    "${compile_status}" > "${run_dir}/run.log"
fi
total_end_ns="${run_end_ns}"

seconds_between() {
  awk -v start="$1" -v end="$2" \
    'BEGIN { printf "%.6f", (end-start)/1000000000 }'
}
compile_seconds="$(seconds_between "${compile_start_ns}" "${compile_end_ns}")"
run_wall_seconds="$(seconds_between "${run_start_ns}" "${run_end_ns}")"
total_wall_seconds="$(seconds_between "${total_start_ns}" "${total_end_ns}")"

record_status=0
observed_fingerprint="$(sed -nE \
  's/^problem_fingerprint_sha256 = ([0-9a-f]{64})$/\1/p' \
  "${run_dir}/run.log" | tail -n 1)"
success_count="$(grep -c '^SUCCESS!$' "${run_dir}/run.log" || true)"
probe_count="$(grep -c '^collective_probe_pass = True$' \
  "${run_dir}/run.log" || true)"
if (( compile_status == 0 && run_status == 0 )); then
  [[ "${observed_fingerprint}" == "${expected_fingerprint}" ]] || record_status=65
  [[ "${success_count}" == 1 ]] || record_status=65
  [[ "${probe_count}" == 1 ]] || record_status=65
fi

if (( compile_status != 0 )); then
  final_status="${compile_status}"
elif (( run_status != 0 )); then
  final_status="${run_status}"
else
  final_status="${record_status}"
fi

printf '%s\n' "${compile_seconds}" > "${run_dir}/compile_seconds.txt"
printf '%s\n' "${run_wall_seconds}" > "${run_dir}/run_wall_seconds.txt"
printf '%s\n' "${total_wall_seconds}" > "${run_dir}/total_wall_seconds.txt"
printf '%s\n' "${compile_status}" > "${run_dir}/compile_exit_code.txt"
printf '%s\n' "${run_status}" > "${run_dir}/run_exit_code.txt"
printf '%s\n' "${final_status}" > "${run_dir}/exit_code.txt"
printf '%s\n' "${artifact_dir}" > "${run_dir}/artifact_directory.txt"

for relative in out.json sim_stats.json simconfig.json solution.f32le bin/out_rpc.json \
    east/out.json west/out.json; do
  if [[ -f "${artifact_dir}/${relative}" ]]; then
    mkdir -p "${run_dir}/$(dirname -- "${relative}")"
    cp "${artifact_dir}/${relative}" "${run_dir}/${relative}"
  fi
done

python3 - "${run_dir}/metadata.json" \
  "${backend}" "${case_id}" "${pair_id}" "${execution_position}" \
  "${height}" "${width}" "${physical_width}" "${pe_length}" "${z_dim}" \
  "${max_iterations}" "${fabric_width}" "${fabric_height}" \
  "${expected_fingerprint}" "${observed_fingerprint}" \
  "${actual_tree_sha}" "${actual_driver_sha}" \
  "${compile_seconds}" "${run_wall_seconds}" "${total_wall_seconds}" \
  "${compile_status}" "${run_status}" "${final_status}" \
  "${COLLECTIVES_2D_LIBRARY_SHA256}" "${physical_pe_count}" <<'PY'
import json
import pathlib
import sys

(
    output, backend, case_id, pair_id, position, height, width,
    physical_width, pe_length, z_dim, max_iterations, fabric_width,
    fabric_height, expected_fp, observed_fp, tree_sha, driver_sha,
    compile_seconds, run_seconds, total_seconds, compile_status,
    run_status, final_status, c2d_library_sha, physical_pe_count,
) = sys.argv[1:]
payload = {
    "experiment_id": "010_bicgstab_collectives_2d",
    "backend": backend,
    "case_id": case_id,
    "pair_id": pair_id,
    "execution_position": int(position),
    "compute_height": int(height),
    "compute_width": int(width),
    "compute_pe_count": int(height) * int(width),
    "communication_height": int(height),
    "communication_width": int(physical_width),
    "communication_pe_count": int(physical_pe_count),
    "helper_pe_count": int(height),
    "helper_contribution": 0.0,
    "pe_length": int(pe_length),
    "z_dim": int(z_dim),
    "matrix_order": int(height) * int(width) * int(z_dim),
    "max_iterations": int(max_iterations),
    "fabric_width": int(fabric_width),
    "fabric_height": int(fabric_height),
    "architecture": "wse3",
    "expected_problem_fingerprint_sha256": expected_fp,
    "problem_fingerprint_sha256": observed_fp or None,
    "scope_probe_expected": 300.0,
    "scope_probe_timed": False,
    "timing_scope": "f_tic_before_initial_residual_through_f_toc_after_convergence_loop",
    "device_clock_mhz": 850,
    "backend_tree_sha256": tree_sha,
    "common_driver_sha256": driver_sha,
    "collectives_2d_library_sha256": c2d_library_sha,
    "compile_seconds": float(compile_seconds),
    "run_wall_seconds": float(run_seconds),
    "total_wall_seconds": float(total_seconds),
    "compile_exit_code": int(compile_status),
    "run_exit_code": int(run_status),
    "exit_code": int(final_status),
}
pathlib.Path(output).write_text(
    json.dumps(payload, indent=2) + "\n", encoding="utf-8"
)
PY

if (( final_status != 0 )); then
  echo "${backend} ${case_id}/${pair_id} failed: ${final_status}." >&2
  exit "${final_status}"
fi
echo "${backend} ${case_id}/${pair_id} completed: ${run_dir}"
