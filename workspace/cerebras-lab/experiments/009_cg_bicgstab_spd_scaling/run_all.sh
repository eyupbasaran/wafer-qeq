#!/usr/bin/env bash

set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
results_dir="${script_dir}/results"

if [[ ! -f "${script_dir}/runtime.env" ]]; then
  echo "Experiment is not staged; run ${script_dir}/setup_remote.sh first." >&2
  exit 1
fi
# shellcheck disable=SC1090
source "${script_dir}/runtime.env"

python3 "${script_dir}/validate_setup.py" \
  --worktree "${SCALING_WORKTREE}" \
  --source-root "${SCALING_SOURCE_ROOT}" \
  --cases "${script_dir}/cases.tsv" \
  --contract "${script_dir}/input_contract.json" \
  --driver-manifest "${script_dir}/scaling-driver-manifest.json"

if simulator_processes="$(pgrep -af '[c]s_python')"; then
  echo "A cs_python process is already active; no scaling run will be started:" >&2
  printf '%s\n' "${simulator_processes}" >&2
  exit 75
fi

mkdir -p "${results_dir}"
if [[ -n "$(find "${results_dir}" -type f -name run.log -print -quit)" ]]; then
  echo "Existing simulator records found under ${results_dir}." >&2
  echo "Refusing to mix a new batch with the immutable one-pair-per-case study." >&2
  exit 1
fi

failures=0
ordinal=0
while IFS=$'\t' read -r \
    case_id height width pe_length z_dim max_iterations channels extra; do
  if [[ "${case_id}" == "case_id" || -z "${case_id}" ]]; then
    continue
  fi
  if [[ -n "${extra:-}" ]]; then
    echo "Unexpected extra field in cases.tsv for ${case_id}." >&2
    failures=$((failures + 1))
    continue
  fi
  ordinal=$((ordinal + 1))
  if (( ordinal % 2 == 1 )); then
    first_solver="cg"
  else
    first_solver="bicgstab"
  fi
  if SCALING_FIRST_SOLVER="${first_solver}" "${script_dir}/run_pair.sh" \
      "${case_id}" "${height}" "${width}" "${pe_length}" \
      "${z_dim}" "${max_iterations}" "${channels}"; then
    :
  else
    failures=$((failures + 1))
  fi
done < "${script_dir}/cases.tsv"

python3 "${script_dir}/summarize_results.py" \
  --results-dir "${results_dir}" \
  --solver-csv "${results_dir}/solver_summary.csv" \
  --solver-markdown "${results_dir}/solver_summary.md" \
  --paired-csv "${results_dir}/paired_summary.csv" \
  --paired-markdown "${results_dir}/paired_summary.md"

validation_status=0
if python3 "${script_dir}/validate_results.py" \
    --results-dir "${results_dir}" \
    --cases "${script_dir}/cases.tsv" \
    --input-contract "${script_dir}/input_contract.json" \
    --solver-summary "${results_dir}/solver_summary.csv" \
    --solver-markdown "${results_dir}/solver_summary.md" \
    --paired-summary "${results_dir}/paired_summary.csv" \
    --paired-markdown "${results_dir}/paired_summary.md"; then
  :
else
  validation_status=$?
fi

if (( failures > 0 )); then
  echo "${failures} paired case(s) failed; raw evidence and summaries were retained." >&2
  exit 1
fi
if (( validation_status != 0 )); then
  echo "Scaling result validation failed with exit code ${validation_status}." >&2
  exit "${validation_status}"
fi

echo "All four matched CG/BiCGStab scaling pairs completed and validated."
echo "Solver summary: ${results_dir}/solver_summary.md"
echo "Paired summary: ${results_dir}/paired_summary.md"
