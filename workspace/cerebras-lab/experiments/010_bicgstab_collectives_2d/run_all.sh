#!/usr/bin/env bash

set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
[[ -f "${script_dir}/runtime.env" ]] || {
  echo "Run setup_remote.sh first." >&2
  exit 1
}

failures=0
ordinal=0
while IFS=$'\t' read -r case_id height width pe_length z_dim max_iterations channels; do
  [[ "${case_id}" == case_id ]] && continue
  [[ -n "${case_id}" ]] || continue
  ordinal=$((ordinal + 1))
  if (( ordinal % 2 == 1 )); then
    first=sdk_allreduce
  else
    first=collectives_2d
  fi
  if BACKEND_FIRST="${first}" "${script_dir}/run_pair.sh" \
      "${case_id}" "${height}" "${width}" "${pe_length}" "${z_dim}" \
      "${max_iterations}" "${channels}"; then
    :
  else
    failures=$((failures + 1))
  fi
done < "${script_dir}/cases.tsv"

python3 "${script_dir}/summarize_results.py" \
  --experiment-dir "${script_dir}"

if (( failures > 0 )); then
  echo "${failures} pair(s) failed; evidence and summaries were retained." >&2
  exit 1
fi

echo "All four matched backend pairs completed."
echo "Summary: ${script_dir}/results/paired_summary.md"
