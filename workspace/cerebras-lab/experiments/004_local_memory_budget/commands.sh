#!/usr/bin/env bash
set -euo pipefail

rm -rf out-* simfab_traces sim.log sim_stats.json simconfig.json results
mkdir -p results

printf "N,array_bytes,compiles,runs,notes\n" > results/memory_budget.csv

required_pass=(256 1024)
failed_required=0

for N in ${N_VALUES:-256 1024 2048 4096 8192}; do
  array_bytes=$((3 * N * 4))
  out_dir="out-${N}"
  log_path="results/N${N}.log"

  echo "== N=${N}, array bytes=${array_bytes} =="

  if cslc ./layout.csl \
      --arch=wse3 \
      --fabric-dims=8,3 \
      --fabric-offsets=4,1 \
      --params=N:${N} \
      --memcpy \
      --channels=1 \
      -o "${out_dir}" >"${log_path}" 2>&1; then
    compiles="yes"

    if cs_python run.py --name "${out_dir}" --n "${N}" >>"${log_path}" 2>&1; then
      runs="yes"
      notes="ok"
    else
      runs="no"
      notes="run_failed"
    fi
  else
    compiles="no"
    runs="no"
    notes="compile_failed"
  fi

  printf "%s,%s,%s,%s,%s\n" "${N}" "${array_bytes}" "${compiles}" "${runs}" "${notes}" \
    | tee -a results/memory_budget.csv

  for required in "${required_pass[@]}"; do
    if [ "${N}" = "${required}" ] && { [ "${compiles}" != "yes" ] || [ "${runs}" != "yes" ]; }; then
      failed_required=1
    fi
  done
done

if [ "${failed_required}" -ne 0 ]; then
  echo "One or more required small-N cases failed." >&2
  exit 1
fi

echo "Memory budget sweep completed."
