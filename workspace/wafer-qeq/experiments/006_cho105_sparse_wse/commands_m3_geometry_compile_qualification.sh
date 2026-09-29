#!/usr/bin/env bash
set -euo pipefail

export PYTHONDONTWRITEBYTECODE=1

die() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 2
}

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
repo_root="$(cd -- "${script_dir}/../.." && pwd -P)"

readonly FROZEN_SDK_ARTIFACT_PATH="/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
readonly EXPECTED_SDK_ARTIFACT_SHA256="4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
readonly SDK_ARTIFACT_PATH="$(realpath -e -- "${FROZEN_SDK_ARTIFACT_PATH}")"
readonly SDK_DIRECTORY="$(dirname -- "${SDK_ARTIFACT_PATH}")"
readonly CS_PYTHON="${SDK_DIRECTORY}/cs_python"
readonly CSLC="${SDK_DIRECTORY}/cslc"

[[ "${SDK_ARTIFACT_PATH}" == "${FROZEN_SDK_ARTIFACT_PATH}" ]] \
  || die "SDK artifact resolved away from its frozen path."
[[ -f "${SDK_ARTIFACT_PATH}" && ! -L "${SDK_ARTIFACT_PATH}" ]] \
  || die "Frozen SDK artifact must be a regular non-symlink file."
for launcher in "${CS_PYTHON}" "${CSLC}"; do
  [[ -f "${launcher}" && -x "${launcher}" && ! -L "${launcher}" ]] \
    || die "SDK launcher is not a regular executable: ${launcher}"
done

sdk_candidates=("${SDK_DIRECTORY}"/*.sif)
[[ "${#sdk_candidates[@]}" -eq 1 ]] \
  || die "SDK directory must contain exactly one SIF."
sdk_sha256="$(sha256sum -- "${SDK_ARTIFACT_PATH}")"
sdk_sha256="${sdk_sha256%% *}"
[[ "${sdk_sha256}" == "${EXPECTED_SDK_ARTIFACT_SHA256}" ]] \
  || die "SDK artifact digest differs from the preregistration."

qualification_request="${QUALIFICATION_ROOT:-qualification/m3-geometry-batching-compile-v1}"
if [[ "${qualification_request}" = /* ]]; then
  qualification_root="$(realpath -m -- "${qualification_request}")"
else
  qualification_root="$(realpath -m -- "${repo_root}/${qualification_request}")"
fi
[[ ! -e "${qualification_root}" && ! -L "${qualification_root}" ]] \
  || die "Refusing to reuse qualification root: ${qualification_root}"
mkdir -p -- "$(dirname -- "${qualification_root}")"
mkdir -- "${qualification_root}"
mkdir -- "${qualification_root}/compiled"
mkdir -- "${qualification_root}/logs"
mkdir -- "${qualification_root}/pycache-prefixes"

expected_sources=(
  "cadd91275be55e97081eb487bb6c7e1d951218591ecaae8e37acad3a125e09cc  experiments/006_cho105_sparse_wse/M3_GEOMETRY_BATCHING_ABI.md"
  "a19571cc1e5970b58c6ad8c76d3593bf46dc87b6a3017fba93ade0e744947ea4  experiments/006_cho105_sparse_wse/M3_GEOMETRY_BATCHING_PREREGISTRATION_AMENDMENT_1.md"
  "407d0e1acf35da5e16c1920c9aab77c4f9b775c91d28d9b11173322d8a552ef6  experiments/006_cho105_sparse_wse/M3_GEOMETRY_BATCHING_PREREGISTRATION_AMENDMENT_2.md"
  "a3f9aae42f9165704773eaee0f4436e8188f65ee8d0f425a0750426b72761f2b  experiments/006_cho105_sparse_wse/M3_GEOMETRY_BATCHING_PREREGISTRATION_AMENDMENT_3.md"
  "7b8abe3ec7538a1f2c9e02a76f06e93155d6cb87370f534dc2bb937685148207  experiments/006_cho105_sparse_wse/M3_GEOMETRY_BATCHING_HOST_QUALIFICATION.json"
  "fe80227221b48834de01b39826a441c0ed5c00ae506f5d03f070d006e0a8af8c  experiments/006_cho105_sparse_wse/layout_m3_geometry_batching.csl"
  "22b100f20f973b72f5d5001b040becc65c7926fd49ec0c25b56109be8a7a0611  experiments/006_cho105_sparse_wse/m3_geometry_batching_model.py"
  "fbf2eccd519fbe9ce7b780db5607dcd11bf23dda76f6aa54c3af7c8f06433369  experiments/006_cho105_sparse_wse/m3_geometry_batching_schedule.json"
  "9b4340bcfec1b0a8721bdc814ca5153dc9528533d914c2e54e4579eef205a8d8  experiments/006_cho105_sparse_wse/pe_m3_dual_rhs_batching.csl"
)
(
  cd -- "${repo_root}"
  printf '%s\n' "${expected_sources[@]}" \
    | sha256sum --check --strict
) | tee "${qualification_root}/logs/frozen-source-check.log"

run_logged() {
  local label="$1"
  local log="$2"
  shift 2
  local prefix="${qualification_root}/pycache-prefixes/${label}"
  local statuses=()
  mkdir -- "${prefix}"
  PYTHONPYCACHEPREFIX="${prefix}" "$@" 2>&1 | tee "${log}"
  statuses=("${PIPESTATUS[@]}")
  [[ "${statuses[0]}" -eq 0 ]] || return "${statuses[0]}"
  [[ "${statuses[1]}" -eq 0 ]] || return "${statuses[1]}"
}

if ! run_logged \
  "preflight" \
  "${qualification_root}/logs/preflight-tests.log" \
  "${CS_PYTHON}" -B -m pytest -q -p no:cacheprovider \
  "${repo_root}/tests/test_experiment006_m3_geometry_batching.py" \
  "${repo_root}/tests/test_experiment006_m3_dual_rhs_batching.py"; then
  die "Host and frozen Gate D preflight tests failed."
fi

ids=(r1 r2 r3 r4 r5 r6)
widths=(3 35 5 21 7 15)
heights=(35 3 21 5 15 7)
fabric_widths=(10 42 12 28 14 22)
fabric_heights=(37 5 23 7 17 9)

for index in "${!ids[@]}"; do
  id="${ids[${index}]}"
  width="${widths[${index}]}"
  height="${heights[${index}]}"
  fabric_width="${fabric_widths[${index}]}"
  fabric_height="${fabric_heights[${index}]}"
  out="${qualification_root}/compiled/${id}"
  log="${qualification_root}/logs/compile-${id}.log"
  [[ ! -e "${out}" && ! -L "${out}" ]] \
    || die "Refusing to reuse compiled path: ${out}"
  compile_argv=(
    "${CSLC}" ./experiments/006_cho105_sparse_wse/layout_m3_geometry_batching.csl
    --arch=wse3
    --fabric-dims="${fabric_width},${fabric_height}"
    --fabric-offsets=4,1
    --params="width:${width},height:${height},N:105,MAX_DEGREE:66,REDUCE_COLOR_ID:8,REPLACE_INTERVAL:8,MAX_GATHER_RECORDS:128"
    --memcpy
    --channels=1
    --width-west-buf=0
    --width-east-buf=0
    -o "${out}"
    --out-routes
  )
  if ! (
    # The SDK launcher bind-mounts its working directory into the compiler
    # container.  Use the repository root so both the source and the final
    # qualification output path are inside that single mounted tree.
    cd -- "${repo_root}"
    run_logged \
      "compile-${id}" \
      "${log}" \
      "${compile_argv[@]}"
  ); then
    die "Compile-only qualification failed for ${id} (${width}x${height})."
  fi
  [[ -d "${out}" && ! -L "${out}" ]] \
    || die "Compiler did not create a regular output tree for ${id}."
  printf '%s\0' "${compile_argv[@]}" > "${out}/compile-command.argv0"
done

run_logged \
  "audit" \
  "${qualification_root}/logs/audit.log" \
  "${CS_PYTHON}" -B \
  "${script_dir}/m3_geometry_compile_audit.py" \
  --repo-root "${repo_root}" \
  --qualification-root "${qualification_root}" \
  --sdk-artifact-path-label "${SDK_ARTIFACT_PATH}" \
  --sdk-artifact-sha256 "${sdk_sha256}" \
  --output "${qualification_root}/result.json"

symlink="$(find "${qualification_root}" -type l -print -quit)"
[[ -z "${symlink}" ]] \
  || die "Qualification tree contains a forbidden symlink: ${symlink}"
(
  cd -- "${qualification_root}"
  find . -type f ! -path './ARTIFACTS.sha256' -print0 \
    | LC_ALL=C sort -z \
    | xargs -0 sha256sum
) > "${qualification_root}/ARTIFACTS.sha256"
(
  cd -- "${qualification_root}"
  sha256sum --check --strict ARTIFACTS.sha256
)
sha256sum -- "${qualification_root}/ARTIFACTS.sha256"
printf 'Gate E-A compile-only qualification passed: %s\n' \
  "${qualification_root}"
