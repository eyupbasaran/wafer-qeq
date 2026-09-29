#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "${script_dir}"

timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
results_dir="${RESULTS_DIR:-results/${timestamp}}"
mkdir -p "${results_dir}"

cp cases.tsv "${results_dir}/cases.tsv"
python3 validate_setup.py | tee "${results_dir}/validation.log"

failures=0
while IFS=$'\t' read -r name n case frame condition max_iters rtol atol replace_interval initial allow_max_iterations; do
  if [[ "${name}" == "name" ]]; then
    continue
  fi
  echo "=== ${name} ==="
  out_dir="out-${name}-${timestamp}"
  if ! N="${n}" \
       CASE="${case}" \
       FRAME="${frame}" \
       CONDITION="${condition}" \
       MAX_ITERS="${max_iters}" \
       RTOL="${rtol}" \
       ATOL="${atol}" \
       REPLACE_INTERVAL="${replace_interval}" \
       INITIAL="${initial}" \
       ALLOW_MAX_ITERATIONS="${allow_max_iterations}" \
       OUT_DIR="${out_dir}" \
       ./commands.sh 2>&1 | tee "${results_dir}/${name}.log"; then
    failures=$((failures + 1))
  fi
done < cases.tsv

python3 summarize_results.py "${results_dir}"
if [[ "${failures}" -ne 0 ]]; then
  echo "${failures} case(s) failed" >&2
  exit 1
fi
