#!/usr/bin/env bash

set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cases_file="${script_dir}/cases.tsv"
results_dir="${script_dir}/results"

if [[ ! -f "${script_dir}/runtime.env" ]]; then
  echo "Experiment is not staged; run ${script_dir}/setup_remote.sh first." >&2
  exit 1
fi

python3 "${script_dir}/validate_setup.py" \
  --example-dir "${script_dir}/worktree/benchmarks/conjugate-gradient" \
  --cases "${cases_file}" \
  --driver run_spd_comparison.py \
  --minimum-cases 2 \
  --require-nonsquare

failures=0
while IFS=$'\t' read -r \
    case_id height width pe_length z_dim max_iterations channels extra; do
  if [[ "${case_id}" == "case_id" || -z "${case_id}" ]]; then
    continue
  fi
  if [[ -n "${extra:-}" ]]; then
    echo "Unexpected extra field in ${cases_file} for case ${case_id}." >&2
    failures=$((failures + 1))
    continue
  fi
  if ! "${script_dir}/run_case.sh" \
      "${case_id}" "${height}" "${width}" "${pe_length}" \
      "${z_dim}" "${max_iterations}" "${channels}"; then
    failures=$((failures + 1))
  fi
done < "${cases_file}"

python3 "${script_dir}/summarize_results.py" \
  --results-dir "${results_dir}" \
  --csv "${results_dir}/summary.csv" \
  --markdown "${results_dir}/summary.md"

validation_status=0
if python3 "${script_dir}/validate_results.py" \
    --results-dir "${results_dir}" \
    --cases "${cases_file}" \
    --summary "${results_dir}/summary.csv" \
    --minimum-cases 2 \
    --require-nonsquare; then
  :
else
  validation_status=$?
fi

if (( failures > 0 )); then
  echo "${failures} CG case(s) failed. See ${results_dir}/summary.md." >&2
  exit 1
fi
if (( validation_status != 0 )); then
  echo "CG result validation failed with exit code ${validation_status}." >&2
  exit "${validation_status}"
fi

echo "All CG cases completed and validated."
echo "Comparison summary: ${results_dir}/summary.md"
