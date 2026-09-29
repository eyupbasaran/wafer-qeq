#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd -- "${script_dir}/../.." && pwd)"
cd "${script_dir}"

WIDTH=15
HEIGHT=7
N=105
MAX_DEGREE=66
REPLACE_INTERVAL=8
MAX_GATHER_RECORDS=128
MAX_ITERATIONS=128
RTOL=1e-5
ATOL=1e-7
TOTAL_CHARGE=0.0
OUT_DIR="${OUT_DIR:-out-cho105-m3-pcg-full-solve}"
DATASET_DIR="${DATASET_DIR:-../../data/generated/lammps-reaxff-cho105-exact-v1}"
RESULTS_DIR="${RESULTS_DIR:-results/m3-pcg-full-solve-run}"

if [[ -e "${OUT_DIR}" ]]; then
  echo "Refusing to overwrite ${OUT_DIR}; choose a new OUT_DIR or remove it explicitly." >&2
  exit 2
fi
if [[ "${RESULTS_DIR}" = /* ]]; then
  results_candidate="${RESULTS_DIR}"
else
  results_candidate="${script_dir}/${RESULTS_DIR}"
fi
if [[ -e "${results_candidate}" ]]; then
  echo "Refusing to reuse results directory ${results_candidate}." >&2
  exit 2
fi
mkdir -p -- "$(dirname -- "${results_candidate}")"
mkdir -- "${results_candidate}"
mkdir -- "${results_candidate}/pair-a"
mkdir -- "${results_candidate}/pair-a/control"
mkdir -- "${results_candidate}/pair-a/exact"
mkdir -- "${results_candidate}/pair-b"
mkdir -- "${results_candidate}/pair-b/control"
mkdir -- "${results_candidate}/pair-b/exact"
mkdir -- "${results_candidate}/captures"
mkdir -- "${results_candidate}/child-records"
mkdir -- "${results_candidate}/logs"
results_path="$(cd -- "${results_candidate}" && pwd)"

SDK_ARTIFACT_PATH="${SDK_ARTIFACT_PATH:-/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif}"
EXPECTED_SDK_ARTIFACT_SHA256="${EXPECTED_SDK_ARTIFACT_SHA256:-4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a}"
if [[ ! -f "${SDK_ARTIFACT_PATH}" ]]; then
  echo "SDK artifact does not exist: ${SDK_ARTIFACT_PATH}" >&2
  exit 2
fi
sdk_hash_line="$(sha256sum -- "${SDK_ARTIFACT_PATH}")"
printf '%s\n' "${sdk_hash_line}" | tee "${results_path}/logs/sdk-artifact.sha256"
SDK_ARTIFACT_SHA256="${sdk_hash_line%% *}"
if [[ "${SDK_ARTIFACT_SHA256}" != "${EXPECTED_SDK_ARTIFACT_SHA256}" ]]; then
  echo "SDK artifact SHA256 does not match the frozen expected hash." >&2
  exit 2
fi
export SDK_ARTIFACT_PATH
export SDK_ARTIFACT_SHA256

cslc ./layout_m3_pcg_full_solve.csl \
  --arch=wse3 \
  --fabric-dims=22,9 \
  --fabric-offsets=4,1 \
  --params="width:${WIDTH},height:${HEIGHT},N:${N},MAX_DEGREE:${MAX_DEGREE},REDUCE_COLOR_ID:8,REPLACE_INTERVAL:${REPLACE_INTERVAL},MAX_GATHER_RECORDS:${MAX_GATHER_RECORDS}" \
  --memcpy \
  --channels=1 \
  --width-west-buf=0 \
  --width-east-buf=0 \
  -o "${OUT_DIR}" \
  --out-routes \
  2>&1 | tee "${results_path}/logs/compile.log"

out_path="$(cd -- "${OUT_DIR}" && pwd)"
dataset_path="$(cd -- "${DATASET_DIR}" && pwd)"

trace_args=()
if [[ "${KEEP_SIMFAB_TRACE:-0}" == "1" ]]; then
  trace_args=(--keep-simfab-trace)
fi

cd "${repo_root}"

run_arm() {
  local pair="$1"
  local arm="$2"
  cs_python "${script_dir}/run_m3_pcg_full_solve.py" \
    --name "${out_path}" \
    --dataset-dir "${dataset_path}" \
    --timestep 0 \
    --max-iterations "${MAX_ITERATIONS}" \
    --rtol "${RTOL}" \
    --atol "${ATOL}" \
    --replace-interval "${REPLACE_INTERVAL}" \
    --total-charge "${TOTAL_CHARGE}" \
    --arm "${arm}" \
    --invocation-id "pair-${pair}-${arm}" \
    --sdk-artifact-path-label "${SDK_ARTIFACT_PATH}" \
    --sdk-artifact-sha256 "${SDK_ARTIFACT_SHA256}" \
    --runtime-dir "${results_path}/pair-${pair}/${arm}" \
    --capture "${results_path}/captures/pair-${pair}-${arm}.npz" \
    --output "${results_path}/child-records/pair-${pair}-${arm}.json" \
    "${trace_args[@]}" \
    2>&1 | tee "${results_path}/logs/pair-${pair}-${arm}.log"
}

run_arm "a" "control"
run_arm "a" "exact"
run_arm "b" "exact"
run_arm "b" "control"

cs_python "${script_dir}/run_m3_pcg_full_solve.py" \
  --aggregate \
  --name "${out_path}" \
  --sdk-artifact-path-label "${SDK_ARTIFACT_PATH}" \
  --sdk-artifact-sha256 "${SDK_ARTIFACT_SHA256}" \
  --dataset-dir "${dataset_path}" \
  --timestep 0 \
  --max-iterations "${MAX_ITERATIONS}" \
  --rtol "${RTOL}" \
  --atol "${ATOL}" \
  --replace-interval "${REPLACE_INTERVAL}" \
  --total-charge "${TOTAL_CHARGE}" \
  --pair-a-control-capture "${results_path}/captures/pair-a-control.npz" \
  --pair-a-exact-capture "${results_path}/captures/pair-a-exact.npz" \
  --pair-b-control-capture "${results_path}/captures/pair-b-control.npz" \
  --pair-b-exact-capture "${results_path}/captures/pair-b-exact.npz" \
  --output "${results_path}/result.json" \
  2>&1 | tee "${results_path}/logs/aggregate.log"

# Freeze every completed publication artifact after aggregate.log has closed.
# The manifest intentionally excludes itself; its SHA-256 is the bundle root.
(
  cd "${results_path}"
  find . -type f ! -name 'ARTIFACTS.sha256' -print0 \
    | LC_ALL=C sort -z \
    | xargs -0 sha256sum
) > "${results_path}/ARTIFACTS.sha256"
(
  cd "${results_path}"
  sha256sum --check --strict ARTIFACTS.sha256
)
sha256sum -- "${results_path}/ARTIFACTS.sha256"
