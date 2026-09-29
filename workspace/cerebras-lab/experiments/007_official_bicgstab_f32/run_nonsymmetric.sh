#!/usr/bin/env bash

set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cases_file="${script_dir}/nonsymmetric_cases.tsv"
results_dir="${script_dir}/nonsymmetric-results"

if [[ ! -f "${script_dir}/runtime.env" ]]; then
  echo "Experiment is not staged; run ${script_dir}/setup_remote.sh first." >&2
  exit 1
fi

# shellcheck disable=SC1090
source "${script_dir}/runtime.env"

python3 "${script_dir}/validate_setup.py" \
  --example-dir "${BICGSTAB_EXAMPLE_DIR}" \
  --cases "${cases_file}" \
  --driver run_nonsymmetric.py \
  --minimum-cases 1 \
  --require-nonsquare \
  --require-nonsymmetric

export BICGSTAB_DRIVER_FILENAME="run_nonsymmetric.py"
export BICGSTAB_RESULTS_SUBDIR="nonsymmetric-results"
export BICGSTAB_ARTIFACT_NAMESPACE=".experiment-runs-nonsymmetric"
export BICGSTAB_MATRIX_CLASS="genuinely_nonsymmetric"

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
  --results-dir "${results_dir}" \
  --csv "${results_dir}/summary.csv" \
  --markdown "${results_dir}/summary.md"

if (( failures > 0 )); then
  echo "${failures} nonsymmetric BiCGStab case(s) failed." >&2
  exit 1
fi

python3 "${script_dir}/validate_results.py" \
  --results-dir "${results_dir}" \
  --cases "${cases_file}" \
  --summary "${results_dir}/summary.csv" \
  --minimum-cases 1 \
  --require-nonsquare \
  --require-nonsymmetric

echo "Nonsymmetric BiCGStab case completed and validated: ${results_dir}/summary.md"
