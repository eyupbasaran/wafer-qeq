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

driver_filename="${BICGSTAB_DRIVER_FILENAME:-run.py}"
results_subdir="${BICGSTAB_RESULTS_SUBDIR:-results}"
artifact_namespace="${BICGSTAB_ARTIFACT_NAMESPACE:-.experiment-runs}"
matrix_class="${BICGSTAB_MATRIX_CLASS:-sdk_default}"

if [[ ! "${case_id}" =~ ^[A-Za-z0-9_.-]+$ ]]; then
  echo "Unsafe case id: ${case_id}" >&2
  exit 2
fi
for value in "${height}" "${width}" "${pe_length}" "${z_dim}" "${max_iterations}" "${channels}"; do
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
if [[ ! "${driver_filename}" =~ ^[A-Za-z0-9_.-]+\.py$ ]]; then
  echo "Unsafe driver filename: ${driver_filename}" >&2
  exit 2
fi
for value in "${results_subdir}" "${artifact_namespace}" "${matrix_class}"; do
  if [[ ! "${value}" =~ ^[A-Za-z0-9_.-]+$ ]]; then
    echo "Unsafe experiment selector: ${value}" >&2
    exit 2
  fi
done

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

if [[ ! -f "${BICGSTAB_EXAMPLE_DIR}/${driver_filename}" ]]; then
  echo "Staged SDK driver is missing: ${BICGSTAB_EXAMPLE_DIR}/${driver_filename}" >&2
  exit 1
fi
for tool in cslc cs_python; do
  if ! command -v "${tool}" >/dev/null 2>&1; then
    echo "Required SDK tool is unavailable: ${tool}" >&2
    exit 1
  fi
done

run_id="$(date -u +%Y%m%dT%H%M%SZ)"
run_dir="${script_dir}/${results_subdir}/${case_id}/${run_id}"
# cs_python only exposes its working tree inside the SDK container. Build and
# run there, then copy the completed record to the experiment results tree.
artifact_dir="${BICGSTAB_EXAMPLE_DIR}/${artifact_namespace}/${case_id}/${run_id}"
mkdir -p "${run_dir}" "${artifact_dir}"
sdk_worktree="$(cd -- "${BICGSTAB_EXAMPLE_DIR}/.." && pwd)"

fabric_width=$((width + 7))
fabric_height=$((height + 2))

compile_command=(
  cslc ./bicgstab/src/layout.csl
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
  cs_python "./bicgstab/${driver_filename}"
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

printf '%q ' "${compile_command[@]}" > "${artifact_dir}/command.txt"
printf '\n' >> "${artifact_dir}/command.txt"
printf '%q ' "${run_command[@]}" >> "${artifact_dir}/command.txt"
printf '\n' >> "${artifact_dir}/command.txt"

cat > "${artifact_dir}/metadata.json" <<EOF
{
  "case_id": "${case_id}",
  "run_id": "${run_id}",
  "height": ${height},
  "width": ${width},
  "pe_count": $((height * width)),
  "pe_length": ${pe_length},
  "z_dim": ${z_dim},
  "matrix_order": $((height * width * z_dim)),
  "max_iterations": ${max_iterations},
  "channels": ${channels},
  "architecture": "wse3",
  "driver": "${driver_filename}",
  "matrix_class": "${matrix_class}"
}
EOF

start_ns="$(date +%s%N)"
set +e
(
  cd "${sdk_worktree}"
  "${compile_command[@]}" && "${run_command[@]}"
) 2>&1 | tee "${run_dir}/run.log"
status=${PIPESTATUS[0]}
set -e
end_ns="$(date +%s%N)"

printf '%s\n' "${status}" > "${artifact_dir}/exit_code.txt"
awk -v start="${start_ns}" -v end="${end_ns}" \
  'BEGIN { printf "%.6f\n", (end-start)/1000000000 }' \
  > "${artifact_dir}/wall_seconds.txt"

cp -a "${artifact_dir}/." "${run_dir}/"

python3 "${script_dir}/summarize_results.py" \
  --results-dir "${script_dir}/${results_subdir}" \
  --csv "${script_dir}/${results_subdir}/summary.csv" \
  --markdown "${script_dir}/${results_subdir}/summary.md"

if (( status != 0 )); then
  echo "Case ${case_id} failed with exit code ${status}. See ${run_dir}/run.log" >&2
  exit "${status}"
fi

echo "Case ${case_id} completed: ${run_dir}"
