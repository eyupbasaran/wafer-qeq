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
first_solver="${SCALING_FIRST_SOLVER:-cg}"

if [[ "${first_solver}" != "cg" && "${first_solver}" != "bicgstab" ]]; then
  echo "SCALING_FIRST_SOLVER must be cg or bicgstab." >&2
  exit 2
fi
if simulator_processes="$(pgrep -af '[c]s_python')"; then
  echo "A cs_python process is already active; no scaling run will be started:" >&2
  printf '%s\n' "${simulator_processes}" >&2
  exit 75
fi

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ ! -f "${script_dir}/runtime.env" ]]; then
  echo "Experiment is not staged; run ${script_dir}/setup_remote.sh first." >&2
  exit 1
fi
# shellcheck disable=SC1090
source "${script_dir}/runtime.env"

pair_id="$(date -u +%Y%m%dT%H%M%SZ)-$(printf '%04x%04x' "${RANDOM}" "${RANDOM}")"
pair_dir="${script_dir}/results/${case_id}/${pair_id}"
if [[ -e "${pair_dir}" ]]; then
  echo "Pair path already exists; refusing to overwrite ${pair_dir}." >&2
  exit 1
fi
mkdir -p "${pair_dir}"

if [[ "${first_solver}" == "cg" ]]; then
  solvers=(cg bicgstab)
else
  solvers=(bicgstab cg)
fi

pair_start_ns="$(date +%s%N)"
declare -A statuses
position=0
for solver in "${solvers[@]}"; do
  position=$((position + 1))
  set +e
  "${script_dir}/run_solver_case.sh" \
    "${solver}" "${case_id}" "${pair_id}" \
    "${height}" "${width}" "${pe_length}" "${z_dim}" \
    "${max_iterations}" "${channels}" "${position}"
  statuses["${solver}"]=$?
  set -e
done
pair_end_ns="$(date +%s%N)"
pair_wall_seconds="$(awk -v start="${pair_start_ns}" -v end="${pair_end_ns}" 'BEGIN { printf "%.6f", (end-start)/1000000000 }')"

expected_fingerprint="$(
  python3 -c \
    'import json,sys; d=json.load(open(sys.argv[1], encoding="utf-8")); m={r["case_id"]:r["problem_fingerprint_sha256"] for r in d["records"]}; print(m.get(sys.argv[2], ""))' \
    "${SCALING_INPUT_CONTRACT}" "${case_id}"
)"

declare -A fingerprints
pair_status=0
for solver in cg bicgstab; do
  log="${pair_dir}/${solver}/run.log"
  if [[ -f "${log}" ]]; then
    mapfile -t found < <(
      sed -nE 's/^problem_fingerprint_sha256 = ([0-9a-f]{64})$/\1/p' "${log}"
    )
  else
    found=()
  fi
  if (( ${#found[@]} == 1 )); then
    fingerprints["${solver}"]="${found[0]}"
  else
    fingerprints["${solver}"]=""
    pair_status=1
  fi
  if (( statuses["${solver}"] != 0 )); then
    pair_status=1
  fi
done
if [[ "${fingerprints[cg]}" != "${expected_fingerprint}" || \
      "${fingerprints[bicgstab]}" != "${expected_fingerprint}" ]]; then
  pair_status=1
fi

cg_fingerprint_json="null"
bicgstab_fingerprint_json="null"
if [[ -n "${fingerprints[cg]}" ]]; then
  cg_fingerprint_json="\"${fingerprints[cg]}\""
fi
if [[ -n "${fingerprints[bicgstab]}" ]]; then
  bicgstab_fingerprint_json="\"${fingerprints[bicgstab]}\""
fi

cat > "${pair_dir}/pair.json" <<EOF
{
  "case_id": "${case_id}",
  "pair_id": "${pair_id}",
  "execution_order": ["${solvers[0]}", "${solvers[1]}"],
  "height": ${height},
  "width": ${width},
  "pe_length": ${pe_length},
  "z_dim": ${z_dim},
  "max_iterations": ${max_iterations},
  "channels": ${channels},
  "expected_problem_fingerprint_sha256": "${expected_fingerprint}",
  "cg_problem_fingerprint_sha256": ${cg_fingerprint_json},
  "bicgstab_problem_fingerprint_sha256": ${bicgstab_fingerprint_json},
  "cg_exit_code": ${statuses[cg]},
  "bicgstab_exit_code": ${statuses[bicgstab]},
  "pair_wall_seconds": ${pair_wall_seconds},
  "pair_exit_code": ${pair_status}
}
EOF
printf '%s\n' "${pair_status}" > "${pair_dir}/pair_exit_code.txt"

if (( pair_status != 0 )); then
  echo "Pair ${case_id}/${pair_id} is invalid; see ${pair_dir}." >&2
  exit "${pair_status}"
fi

echo "Matched pair completed: ${case_id}/${pair_id}"
