#!/usr/bin/env bash

set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cases_file="${script_dir}/cases.tsv"

if [[ ! -f "${script_dir}/runtime.env" ]]; then
  echo "Experiment is not staged; run ${script_dir}/setup_remote.sh first." >&2
  exit 1
fi

python3 "${script_dir}/validate_setup.py" \
  --example-dir "${script_dir}/worktree/benchmarks/bicgstab" \
  --cases "${cases_file}" \
  --require-nonsquare

failures=0
while IFS=$'\t' read -r case_id height width pe_length z_dim max_iterations channels; do
  if [[ "${case_id}" == "case_id" || -z "${case_id}" ]]; then
    continue
  fi
  if ! "${script_dir}/run_case.sh" \
      "${case_id}" "${height}" "${width}" "${pe_length}" \
      "${z_dim}" "${max_iterations}" "${channels}"; then
    failures=$((failures + 1))
  fi
done < "${cases_file}"

python3 "${script_dir}/summarize_results.py" \
  --results-dir "${script_dir}/results" \
  --csv "${script_dir}/results/summary.csv" \
  --markdown "${script_dir}/results/summary.md"

if (( failures > 0 )); then
  echo "${failures} BiCGStab case(s) failed. See results/summary.md." >&2
  exit 1
fi

python3 "${script_dir}/validate_results.py" \
  --results-dir "${script_dir}/results" \
  --cases "${cases_file}" \
  --summary "${script_dir}/results/summary.csv" \
  --minimum-cases 2 \
  --require-nonsquare

echo "All BiCGStab cases completed. Summary: ${script_dir}/results/summary.md"
