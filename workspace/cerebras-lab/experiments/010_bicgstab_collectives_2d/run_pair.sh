#!/usr/bin/env bash

set -euo pipefail

usage() {
  echo "Usage: $0 CASE_ID HEIGHT WIDTH PE_LENGTH Z_DIM MAX_ITERATIONS CHANNELS" >&2
}
(( $# == 7 )) || { usage; exit 2; }

case_id="$1"
height="$2"
width="$3"
pe_length="$4"
z_dim="$5"
max_iterations="$6"
channels="$7"
script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

first="${BACKEND_FIRST:-sdk_allreduce}"
[[ "${first}" == sdk_allreduce || "${first}" == collectives_2d ]] || {
  echo "BACKEND_FIRST must be sdk_allreduce or collectives_2d." >&2
  exit 2
}
if [[ "${first}" == sdk_allreduce ]]; then
  second=collectives_2d
else
  second=sdk_allreduce
fi

pair_id="$(date -u +%Y%m%dT%H%M%SZ)-$(python3 - <<'PY'
import secrets
print(secrets.token_hex(4))
PY
)"
pair_dir="${script_dir}/results/${case_id}/${pair_id}"

status=0
if "${script_dir}/run_backend_case.sh" "${first}" "${case_id}" \
    "${pair_id}" "${height}" "${width}" "${pe_length}" "${z_dim}" \
    "${max_iterations}" "${channels}" 1; then
  :
else
  status=$?
fi

if (( status == 0 )); then
  if "${script_dir}/run_backend_case.sh" "${second}" "${case_id}" \
      "${pair_id}" "${height}" "${width}" "${pe_length}" "${z_dim}" \
      "${max_iterations}" "${channels}" 2; then
    :
  else
    status=$?
  fi
fi

if [[ -d "${pair_dir}" ]]; then
  python3 - "${pair_dir}" "${case_id}" "${pair_id}" \
    "${first}" "${second}" "${status}" <<'PY'
import json
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
payload = {
    "case_id": sys.argv[2],
    "pair_id": sys.argv[3],
    "execution_order": [sys.argv[4], sys.argv[5]],
    "exit_code": int(sys.argv[6]),
}
for backend in ("sdk_allreduce", "collectives_2d"):
    path = root / backend / "metadata.json"
    payload[backend] = json.loads(path.read_text()) if path.is_file() else None
(root / "pair.json").write_text(
    json.dumps(payload, indent=2) + "\n", encoding="utf-8"
)
PY
  printf '%s\n' "${status}" > "${pair_dir}/pair_exit_code.txt"
fi

(( status == 0 )) || exit "${status}"
echo "Completed pair ${case_id}/${pair_id}."
