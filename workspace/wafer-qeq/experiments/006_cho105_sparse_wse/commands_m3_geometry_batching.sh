#!/usr/bin/env bash
set -euo pipefail

export PYTHONDONTWRITEBYTECODE=1

die() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 2
}

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
repo_root="$(cd -- "${script_dir}/../.." && pwd -P)"

readonly SIMULATOR_LOCK_PATH="${WAFERQEQ_SIMULATOR_LOCK:-/tmp/waferqeq-wse3-fabric-simulator.lock}"
command -v flock >/dev/null || die "flock is required for campaign isolation."
exec 9>"${SIMULATOR_LOCK_PATH}"
flock -n 9 || die "Another cooperative WSE-3 Fabric Simulator campaign is active."

readonly FROZEN_SDK_ARTIFACT_PATH="/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
readonly EXPECTED_SDK_ARTIFACT_SHA256="4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
readonly SDK_ARTIFACT_PATH="$(realpath -e -- "${FROZEN_SDK_ARTIFACT_PATH}")"
readonly SDK_DIRECTORY="$(dirname -- "${SDK_ARTIFACT_PATH}")"
readonly CS_PYTHON="${SDK_DIRECTORY}/cs_python"
readonly CSLC="${SDK_DIRECTORY}/cslc"
readonly SDK_DEBUG_SHELL="${SDK_DIRECTORY}/sdk_debug_shell"

for launcher in "${CS_PYTHON}" "${CSLC}" "${SDK_DEBUG_SHELL}"; do
  [[ -f "${launcher}" && -x "${launcher}" && ! -L "${launcher}" ]] \
    || die "SDK launcher is not a regular executable: ${launcher}"
done
[[ "${SDK_ARTIFACT_PATH}" == "${FROZEN_SDK_ARTIFACT_PATH}" ]] \
  || die "SDK artifact resolved away from its preregistered path."
[[ -f "${SDK_ARTIFACT_PATH}" && ! -L "${SDK_ARTIFACT_PATH}" ]] \
  || die "SDK artifact is not a regular non-symlink file."
shopt -s nullglob
sdk_candidates=("${SDK_DIRECTORY}"/*.sif)
shopt -u nullglob
[[ "${#sdk_candidates[@]}" -eq 1 ]] \
  || die "SDK directory must contain exactly one SIF."
sdk_hash_line="$(sha256sum -- "${SDK_ARTIFACT_PATH}")"
SDK_ARTIFACT_SHA256="${sdk_hash_line%% *}"
readonly SDK_ARTIFACT_SHA256
[[ "${SDK_ARTIFACT_SHA256}" == "${EXPECTED_SDK_ARTIFACT_SHA256}" ]] \
  || die "SDK artifact digest differs from the preregistration."

dataset_request="${DATASET_DIR:-data/generated/lammps-reaxff-cho105-exact-v1}"
if [[ "${dataset_request}" = /* ]]; then
  dataset_candidate="${dataset_request}"
else
  dataset_candidate="${repo_root}/${dataset_request}"
fi
[[ -d "${dataset_candidate}" && ! -L "${dataset_candidate}" ]] \
  || die "Dataset must be a regular non-symlink directory: ${dataset_candidate}"
dataset_path="$(realpath -e -- "${dataset_candidate}")"

campaign_request="${RESULTS_DIR:-results/m3-geometry-batching-campaign-v1}"
if [[ "${campaign_request}" = /* ]]; then
  campaign_root="$(realpath -m -- "${campaign_request}")"
else
  campaign_root="$(realpath -m -- "${repo_root}/${campaign_request}")"
fi
[[ ! -e "${campaign_root}" && ! -L "${campaign_root}" ]] \
  || die "Refusing to reuse campaign root: ${campaign_root}"
results_root="$(realpath -m -- "${repo_root}/results")"
case "${campaign_root}" in
  "${results_root}/"*) ;;
  *) die "Campaign root must be a new child of ${results_root}." ;;
esac
case "${dataset_path}" in
  "${campaign_root}"|"${campaign_root}/"*) \
    die "Dataset and campaign paths overlap." ;;
esac
case "${campaign_root}" in
  "${dataset_path}"|"${dataset_path}/"*) \
    die "Campaign and dataset paths overlap." ;;
esac

ids=(r1 r2 r3 r4 r5 r6)
declare -A widths=(
  [r1]=3 [r2]=35 [r3]=5 [r4]=21 [r5]=7 [r6]=15
)
declare -A heights=(
  [r1]=35 [r2]=3 [r3]=21 [r4]=5 [r5]=15 [r6]=7
)
declare -A fabric_widths=(
  [r1]=10 [r2]=42 [r3]=12 [r4]=28 [r5]=14 [r6]=22
)
declare -A fabric_heights=(
  [r1]=37 [r2]=5 [r3]=23 [r4]=7 [r5]=17 [r6]=9
)

mkdir -p -- "$(dirname -- "${campaign_root}")"
mkdir -- "${campaign_root}"
mkdir -- "${campaign_root}/compiled"
mkdir -- "${campaign_root}/geometries"
mkdir -- "${campaign_root}/logs"
mkdir -- "${campaign_root}/pycache-prefixes"

for id in "${ids[@]}"; do
  geometry_root="${campaign_root}/geometries/${id}"
  mkdir -- "${geometry_root}"
  mkdir -- "${geometry_root}/logs"
  mkdir -- "${geometry_root}/captures"
  mkdir -- "${geometry_root}/child-records"
  mkdir -- "${geometry_root}/materialization-initial"
  mkdir -- "${geometry_root}/materialization-verify"
  mkdir -- "${geometry_root}/qualification"
  mkdir -- "${geometry_root}/qualification-runtime"
  for arm in control split batched; do
    mkdir -- "${geometry_root}/qualification-runtime/${arm}"
  done
  for block in a b c; do
    mkdir -- "${geometry_root}/block-${block}"
    for arm in control split batched; do
      mkdir -- "${geometry_root}/block-${block}/${arm}"
    done
  done
  printf '%s\n' "${sdk_hash_line}" > "${geometry_root}/logs/sdk-artifact.sha256"
done

verify_no_symlinks() {
  local label="$1"
  local root="$2"
  [[ -d "${root}" && ! -L "${root}" ]] \
    || die "${label} root is missing or a symlink: ${root}"
  local first
  first="$(find "${root}" -type l -print -quit)"
  [[ -z "${first}" ]] || die "${label} contains a symlink: ${first}"
}

verify_no_bytecode() {
  local first
  first="$(find \
    "${script_dir}" \
    "${repo_root}/src/waferqeq" \
    "${repo_root}/tests" \
    -type f \( -name '*.pyc' -o -name '*.pyo' \) -print -quit)"
  [[ -z "${first}" ]] || die "Python bytecode is forbidden: ${first}"
}

emit_sdk_inventory() {
  (
    cd -- "${SDK_DIRECTORY}"
    LC_ALL=C find . -mindepth 1 -maxdepth 1 -printf '%P\t%y\t%s\t%l\n' \
      | LC_ALL=C sort
  )
}

emit_frozen_namespace_inventory() {
  local id geometry_root
  {
    find "${script_dir}" -maxdepth 1 -mindepth 1 -printf '%p\t%y\t%s\t%l\0'
    find "${script_dir}/third_party" -mindepth 1 -printf '%p\t%y\t%s\t%l\0'
    find "${repo_root}/src/waferqeq" -mindepth 1 -printf '%p\t%y\t%s\t%l\0'
    find "${repo_root}/tests" -mindepth 1 -printf '%p\t%y\t%s\t%l\0'
    find "${dataset_path}" -mindepth 1 -printf '%p\t%y\t%s\t%l\0'
    find "${campaign_root}/compiled" -mindepth 1 -printf '%p\t%y\t%s\t%l\0'
    for id in "${ids[@]}"; do
      geometry_root="${campaign_root}/geometries/${id}"
      find "${geometry_root}/materialization-initial" -mindepth 1 \
        -printf '%p\t%y\t%s\t%l\0'
      find "${geometry_root}/materialization-verify" -mindepth 1 \
        -printf '%p\t%y\t%s\t%l\0'
      find "${geometry_root}/qualification" -mindepth 1 \
        -printf '%p\t%y\t%s\t%l\0'
      find "${geometry_root}/qualification-runtime" -mindepth 1 \
        -printf '%p\t%y\t%s\t%l\0'
    done
  } | LC_ALL=C sort -z
}

verify_no_symlinks "Dataset" "${dataset_path}"
verify_no_symlinks "Experiment source" "${script_dir}"
verify_no_symlinks "Third-party source" "${script_dir}/third_party"
verify_no_symlinks "WaferQEq source" "${repo_root}/src/waferqeq"
verify_no_symlinks "Tests" "${repo_root}/tests"
verify_no_bytecode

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
  printf '%s\n' "${expected_sources[@]}" | sha256sum --check --strict
) | tee "${campaign_root}/logs/frozen-source-check.log"

run_logged() {
  local label="$1"
  local log="$2"
  shift 2
  local prefix="${campaign_root}/pycache-prefixes/${label}"
  local statuses=()
  local cache_entry
  [[ ! -e "${prefix}" && ! -L "${prefix}" ]] \
    || die "Refusing to reuse Python cache prefix: ${prefix}"
  mkdir -- "${prefix}"
  PYTHONPYCACHEPREFIX="${prefix}" "$@" 2>&1 | tee "${log}"
  statuses=("${PIPESTATUS[@]}")
  cache_entry="$(find "${prefix}" -mindepth 1 -print -quit)"
  [[ -z "${cache_entry}" ]] \
    || die "Isolated Python cache is not empty after ${label}: ${cache_entry}"
  [[ "${statuses[0]}" -eq 0 ]] || return "${statuses[0]}"
  [[ "${statuses[1]}" -eq 0 ]] || return "${statuses[1]}"
}

if ! run_logged \
  "preflight" \
  "${campaign_root}/logs/preflight-tests.log" \
  "${CS_PYTHON}" -B -m pytest -q -p no:cacheprovider \
  "${repo_root}/tests/test_experiment006_m3_geometry_batching.py" \
  "${repo_root}/tests/test_experiment006_m3_dual_rhs_batching.py"; then
  die "Gate E-A preflight tests failed."
fi
for id in "${ids[@]}"; do
  cp -- "${campaign_root}/logs/preflight-tests.log" \
    "${campaign_root}/geometries/${id}/logs/preflight-tests.log"
done

for id in "${ids[@]}"; do
  width="${widths[${id}]}"
  height="${heights[${id}]}"
  fabric_width="${fabric_widths[${id}]}"
  fabric_height="${fabric_heights[${id}]}"
  out="${campaign_root}/compiled/${id}"
  log="${campaign_root}/geometries/${id}/logs/compile.log"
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
    # campaign output path are inside that single mounted tree.
    cd -- "${repo_root}"
    run_logged \
      "compile-${id}" \
      "${log}" \
      "${compile_argv[@]}"
  ); then
    die "Gate E-A compilation failed for ${id}."
  fi
  [[ -d "${out}" && ! -L "${out}" ]] \
    || die "Compiler did not create a regular tree for ${id}."
  printf '%s\0' "${compile_argv[@]}" > "${out}/compile-command.argv0"
done

geometry_args() {
  local id="$1"
  printf '%s\n' \
    --geometry-id "${id}" \
    --width "${widths[${id}]}" \
    --height "${heights[${id}]}"
}

for id in "${ids[@]}"; do
  geometry_root="${campaign_root}/geometries/${id}"
  out="${campaign_root}/compiled/${id}"
  mapfile -t geom_args < <(geometry_args "${id}")
  for pass in initial verify; do
    run_logged \
      "materialize-${id}-${pass}" \
      "${geometry_root}/logs/materialize-${pass}.log" \
      "${CS_PYTHON}" -B "${script_dir}/run_m3_geometry_batching.py" \
      "${geom_args[@]}" \
      --name "${out}" \
      --materialize-runtime-artifacts "${pass}" \
      --runtime-dir "${geometry_root}/materialization-${pass}" \
      --sdk-artifact-path-label "${SDK_ARTIFACT_PATH}" \
      --sdk-artifact-sha256 "${SDK_ARTIFACT_SHA256}" \
      --output "${geometry_root}/logs/materialize-${pass}.json"
  done
  run_logged \
    "materialization-audit-${id}" \
    "${geometry_root}/logs/materialization-audit.log" \
    "${CS_PYTHON}" -B "${script_dir}/run_m3_geometry_batching.py" \
    "${geom_args[@]}" \
    --name "${out}" \
    --audit-materialization-evidence \
    --materialization-results-root "${geometry_root}" \
    --sdk-artifact-path-label "${SDK_ARTIFACT_PATH}" \
    --sdk-artifact-sha256 "${SDK_ARTIFACT_SHA256}" \
    --output "${geometry_root}/logs/materialization-audit.json"
done

qualification_passed=0
for id in "${ids[@]}"; do
  geometry_root="${campaign_root}/geometries/${id}"
  out="${campaign_root}/compiled/${id}"
  mapfile -t geom_args < <(geometry_args "${id}")
  for arm in control split batched; do
    run_logged \
      "qualification-${id}-${arm}" \
      "${geometry_root}/logs/qualification-${arm}.log" \
      "${CS_PYTHON}" -B "${script_dir}/run_m3_geometry_batching.py" \
      "${geom_args[@]}" \
      --name "${out}" \
      --dataset-dir "${dataset_path}" \
      --timestep 0 --max-iterations 128 --rtol 2e-6 --atol 1e-7 \
      --replace-interval 8 --total-charge 0.0 \
      --qualification-arm "${arm}" \
      --qualification-capture \
        "${geometry_root}/qualification/${arm}.npz" \
      --invocation-id "qualification-${id}-${arm}" \
      --runtime-dir "${geometry_root}/qualification-runtime/${arm}" \
      --materialization-results-root "${geometry_root}" \
      --sdk-artifact-path-label "${SDK_ARTIFACT_PATH}" \
      --sdk-artifact-sha256 "${SDK_ARTIFACT_SHA256}" \
      --output "${geometry_root}/qualification/child-${arm}.json"
  done
  qualification_args=()
  for arm in control split batched; do
    qualification_args+=(
      "--qualification-${arm}-capture"
      "${geometry_root}/qualification/${arm}.npz"
      "--qualification-${arm}-runtime-dir"
      "${geometry_root}/qualification-runtime/${arm}"
    )
  done
  qualification_common_args=(
    "${geom_args[@]}"
    --name "${out}"
    --dataset-dir "${dataset_path}"
    --timestep 0 --max-iterations 128 --rtol 2e-6 --atol 1e-7
    --replace-interval 8 --total-charge 0.0
    --materialization-results-root "${geometry_root}"
    --sdk-artifact-path-label "${SDK_ARTIFACT_PATH}"
    --sdk-artifact-sha256 "${SDK_ARTIFACT_SHA256}"
  )
  run_logged \
    "aggregate-qualification-${id}" \
    "${geometry_root}/logs/aggregate-qualification.log" \
    "${CS_PYTHON}" -B "${script_dir}/run_m3_geometry_batching.py" \
    --aggregate-qualification \
    "${qualification_common_args[@]}" "${qualification_args[@]}" \
    --output "${geometry_root}/qualification/result.json"
  run_logged \
    "verify-qualification-${id}" \
    "${geometry_root}/logs/verify-qualification.log" \
    "${CS_PYTHON}" -B "${script_dir}/run_m3_geometry_batching.py" \
    --verify-qualification-result \
      "${geometry_root}/qualification/result.json" \
    "${qualification_common_args[@]}" "${qualification_args[@]}" \
    --output "${geometry_root}/qualification/verification.json"
done
qualification_passed=1

SDK_DIRECTORY_INVENTORY_PATH="${campaign_root}/logs/sdk-directory.inventory"
readonly SDK_DIRECTORY_INVENTORY_PATH
emit_sdk_inventory > "${SDK_DIRECTORY_INVENTORY_PATH}"
FROZEN_NAMESPACE_INVENTORY_PATH="${campaign_root}/logs/frozen-namespace.inventory0"
readonly FROZEN_NAMESPACE_INVENTORY_PATH
emit_frozen_namespace_inventory > "${FROZEN_NAMESPACE_INVENTORY_PATH}"
printf '%s\n' "${sdk_hash_line}" > "${campaign_root}/logs/sdk-artifact.sha256"

PRE_RUN_MANIFEST_PATH="${campaign_root}/logs/PRE_RUN_ARTIFACTS.sha256"
PRE_RUN_ANCHOR_PATH="${campaign_root}/logs/PRE_RUN_ARTIFACTS.root.sha256"
readonly PRE_RUN_MANIFEST_PATH PRE_RUN_ANCHOR_PATH
(
  cd -- "${repo_root}"
  {
    printf '%s\0' \
      pyproject.toml \
      experiments/006_cho105_sparse_wse/M3_GEOMETRY_BATCHING_ABI.md \
      experiments/006_cho105_sparse_wse/M3_GEOMETRY_BATCHING_HOST_QUALIFICATION.json \
      experiments/006_cho105_sparse_wse/layout_m3_geometry_batching.csl \
      experiments/006_cho105_sparse_wse/pe_m3_dual_rhs_batching.csl \
      experiments/006_cho105_sparse_wse/m3_geometry_batching_model.py \
      experiments/006_cho105_sparse_wse/m3_geometry_batching_schedule.json \
      experiments/006_cho105_sparse_wse/run_m3_geometry_batching.py \
      experiments/006_cho105_sparse_wse/m3_geometry_campaign.py \
      experiments/006_cho105_sparse_wse/commands_m3_geometry_batching.sh \
      experiments/006_cho105_sparse_wse/m1_reference.py \
      experiments/006_cho105_sparse_wse/preprocess.py \
      experiments/006_cho105_sparse_wse/run_m3_pcg_one_update.py \
      experiments/006_cho105_sparse_wse/run_m3_allgather.py
    find experiments/006_cho105_sparse_wse/third_party -type f -print0
    find src/waferqeq -type f -print0
    find tests -type f -print0
    find "${dataset_path}" -type f -print0
    find "${campaign_root}/compiled" -type f -print0
    for id in "${ids[@]}"; do
      geometry_root="${campaign_root}/geometries/${id}"
      find "${geometry_root}/materialization-initial" -type f -print0
      find "${geometry_root}/materialization-verify" -type f -print0
      find "${geometry_root}/qualification" -type f -print0
      find "${geometry_root}/qualification-runtime" -type f -print0
      find "${geometry_root}/logs" -type f \
        ! -name 'PRE_RUN_ARTIFACTS.sha256' \
        ! -name 'PRE_RUN_ARTIFACTS.root.sha256' -print0
    done
    printf '%s\0' \
      "${SDK_ARTIFACT_PATH}" \
      "${CS_PYTHON}" \
      "${CSLC}" \
      "${SDK_DEBUG_SHELL}" \
      "${SDK_DIRECTORY_INVENTORY_PATH}" \
      "${campaign_root}/logs/sdk-artifact.sha256" \
      "${campaign_root}/logs/preflight-tests.log" \
      "${campaign_root}/logs/frozen-source-check.log"
  } | LC_ALL=C sort -zu | xargs -0 sha256sum
) > "${PRE_RUN_MANIFEST_PATH}"
PRE_RUN_MANIFEST_SHA256="$(sha256sum -- "${PRE_RUN_MANIFEST_PATH}")"
PRE_RUN_MANIFEST_SHA256="${PRE_RUN_MANIFEST_SHA256%% *}"
readonly PRE_RUN_MANIFEST_SHA256
PRE_RUN_ANCHOR_LINE="${PRE_RUN_MANIFEST_SHA256}  PRE_RUN_ARTIFACTS.sha256"
readonly PRE_RUN_ANCHOR_LINE
printf '%s\n' "${PRE_RUN_ANCHOR_LINE}" > "${PRE_RUN_ANCHOR_PATH}"
for id in "${ids[@]}"; do
  geometry_logs="${campaign_root}/geometries/${id}/logs"
  cp -- "${PRE_RUN_MANIFEST_PATH}" "${geometry_logs}/PRE_RUN_ARTIFACTS.sha256"
  printf '%s\n' "${PRE_RUN_ANCHOR_LINE}" \
    > "${geometry_logs}/PRE_RUN_ARTIFACTS.root.sha256"
  chmod a-w -- \
    "${geometry_logs}/PRE_RUN_ARTIFACTS.sha256" \
    "${geometry_logs}/PRE_RUN_ARTIFACTS.root.sha256"
done
chmod a-w -- "${PRE_RUN_MANIFEST_PATH}" "${PRE_RUN_ANCHOR_PATH}"

verify_pre_run() {
  local current id geometry_logs launcher
  local sdk_candidates=()
  current="$(sha256sum -- "${PRE_RUN_MANIFEST_PATH}")"
  current="${current%% *}"
  [[ "${current}" == "${PRE_RUN_MANIFEST_SHA256}" ]] \
    || die "Master pre-run manifest digest changed."
  [[ "$(<"${PRE_RUN_ANCHOR_PATH}")" == "${PRE_RUN_ANCHOR_LINE}" ]] \
    || die "Master pre-run anchor changed."
  (
    cd -- "${campaign_root}/logs"
    sha256sum --check --strict "${PRE_RUN_ANCHOR_PATH}"
  ) >/dev/null
  (
    cd -- "${repo_root}"
    sha256sum --check --strict "${PRE_RUN_MANIFEST_PATH}"
  ) >/dev/null
  for id in "${ids[@]}"; do
    geometry_logs="${campaign_root}/geometries/${id}/logs"
    cmp -s -- "${PRE_RUN_MANIFEST_PATH}" \
      "${geometry_logs}/PRE_RUN_ARTIFACTS.sha256" \
      || die "${id} pre-run manifest copy changed."
    [[ "$(<"${geometry_logs}/PRE_RUN_ARTIFACTS.root.sha256")" \
      == "${PRE_RUN_ANCHOR_LINE}" ]] \
      || die "${id} pre-run anchor changed."
  done
  verify_no_bytecode
  verify_no_symlinks "Dataset" "${dataset_path}"
  verify_no_symlinks "Experiment source" "${script_dir}"
  verify_no_symlinks "Third-party source" "${script_dir}/third_party"
  verify_no_symlinks "WaferQEq source" "${repo_root}/src/waferqeq"
  verify_no_symlinks "Tests" "${repo_root}/tests"
  verify_no_symlinks "Campaign compiled trees" "${campaign_root}/compiled"
  cmp -s -- <(emit_frozen_namespace_inventory) \
    "${FROZEN_NAMESPACE_INVENTORY_PATH}" \
    || die "Frozen input namespace inventory changed."
  cmp -s -- <(emit_sdk_inventory) "${SDK_DIRECTORY_INVENTORY_PATH}" \
    || die "SDK directory inventory changed."
  shopt -s nullglob
  sdk_candidates=("${SDK_DIRECTORY}"/*.sif)
  shopt -u nullglob
  [[ "${#sdk_candidates[@]}" -eq 1 ]] \
    || die "SDK directory no longer contains exactly one SIF."
  for launcher in "${CS_PYTHON}" "${CSLC}" "${SDK_DEBUG_SHELL}"; do
    [[ -f "${launcher}" && -x "${launcher}" && ! -L "${launcher}" ]] \
      || die "SDK launcher changed: ${launcher}"
  done
  current="$(sha256sum -- "${SDK_ARTIFACT_PATH}")"
  current="${current%% *}"
  [[ "${current}" == "${EXPECTED_SDK_ARTIFACT_SHA256}" ]] \
    || die "SDK artifact changed."
}

run_retained() {
  local label="$1"
  local log="$2"
  shift 2
  local process_status=0
  local post_status=0
  verify_pre_run
  if run_logged "${label}" "${log}" "$@"; then
    process_status=0
  else
    process_status=$?
  fi
  if verify_pre_run; then
    post_status=0
  else
    post_status=$?
  fi
  [[ "${post_status}" -eq 0 ]] || return "${post_status}"
  [[ "${process_status}" -eq 0 ]] || return "${process_status}"
}

trace_args=()
if [[ "${KEEP_SIMFAB_TRACE:-0}" == "1" ]]; then
  trace_args=(--keep-simfab-trace)
fi

schedule_index=0
run_arm() {
  local block="$1"
  local id="$2"
  local arm="$3"
  local geometry_root="${campaign_root}/geometries/${id}"
  local invocation="block-${block}-${id}-${arm}"
  local geom_args=()
  schedule_index=$((schedule_index + 1))
  local invocation_index="${schedule_index}"
  [[ "${qualification_passed}" -eq 1 ]] \
    || die "Retained timing is forbidden before all qualification gates pass."
  mapfile -t geom_args < <(geometry_args "${id}")
  run_retained \
    "${invocation}" \
    "${geometry_root}/logs/${invocation}.log" \
    "${CS_PYTHON}" -B "${script_dir}/run_m3_geometry_batching.py" \
    "${geom_args[@]}" \
    --name "${campaign_root}/compiled/${id}" \
    --dataset-dir "${dataset_path}" \
    --timestep 0 \
    --max-iterations 128 \
    --rtol 2e-6 \
    --atol 1e-7 \
    --replace-interval 8 \
    --total-charge 0.0 \
    --arm "${arm}" \
    --invocation-id "${invocation}" \
    --schedule-index "${invocation_index}" \
    --sdk-artifact-path-label "${SDK_ARTIFACT_PATH}" \
    --sdk-artifact-sha256 "${SDK_ARTIFACT_SHA256}" \
    --pre-run-manifest-sha256 "${PRE_RUN_MANIFEST_SHA256}" \
    --qualification-result "${geometry_root}/qualification/result.json" \
    --runtime-dir "${geometry_root}/block-${block}/${arm}" \
    --capture "${geometry_root}/captures/block-${block}-${arm}.npz" \
    --output "${geometry_root}/child-records/block-${block}-${arm}.json" \
    "${trace_args[@]}"
}

# Exact expansion of m3_geometry_batching_schedule.json.
for id in r1 r2 r3 r4 r5 r6; do
  for arm in control split batched; do run_arm a "${id}" "${arm}"; done
done
for id in r4 r3 r6 r5 r2 r1; do
  for arm in split batched control; do run_arm b "${id}" "${arm}"; done
done
for id in r5 r6 r1 r2 r3 r4; do
  for arm in batched control split; do run_arm c "${id}" "${arm}"; done
done
[[ "${schedule_index}" -eq 54 ]] \
  || die "Retained schedule did not expand to exactly 54 invocations."

aggregate_geometry() {
  local id="$1"
  local geometry_root="${campaign_root}/geometries/${id}"
  local cohort_args=()
  local geom_args=()
  local common_args=()
  local block arm
  mapfile -t geom_args < <(geometry_args "${id}")
  for block in a b c; do
    for arm in control split batched; do
      cohort_args+=(
        "--block-${block}-${arm}-capture"
        "${geometry_root}/captures/block-${block}-${arm}.npz"
        "--block-${block}-${arm}-runtime-dir"
        "${geometry_root}/block-${block}/${arm}"
      )
    done
  done
  common_args=(
    "${geom_args[@]}"
    --name "${campaign_root}/compiled/${id}"
    --sdk-artifact-path-label "${SDK_ARTIFACT_PATH}"
    --sdk-artifact-sha256 "${SDK_ARTIFACT_SHA256}"
    --pre-run-manifest-sha256 "${PRE_RUN_MANIFEST_SHA256}"
    --qualification-result "${geometry_root}/qualification/result.json"
    --dataset-dir "${dataset_path}"
    --timestep 0 --max-iterations 128 --rtol 2e-6 --atol 1e-7
    --replace-interval 8 --total-charge 0.0
  )
  run_retained \
    "aggregate-${id}" \
    "${geometry_root}/logs/aggregate.log" \
    "${CS_PYTHON}" -B "${script_dir}/run_m3_geometry_batching.py" \
    --aggregate "${common_args[@]}" "${cohort_args[@]}" \
    --output "${geometry_root}/result.json"
  run_retained \
    "verify-${id}" \
    "${geometry_root}/logs/verify-result.log" \
    "${CS_PYTHON}" -B "${script_dir}/run_m3_geometry_batching.py" \
    --verify-result "${geometry_root}/result.json" \
    "${common_args[@]}" "${cohort_args[@]}" \
    --output "${geometry_root}/verification.json"
}

for id in "${ids[@]}"; do aggregate_geometry "${id}"; done

campaign_args=()
for id in "${ids[@]}"; do
  campaign_args+=(
    "--${id}-result" "${campaign_root}/geometries/${id}/result.json"
    "--${id}-verification" "${campaign_root}/geometries/${id}/verification.json"
  )
done
run_retained \
  "combine-campaign" \
  "${campaign_root}/logs/combine-campaign.log" \
  "${CS_PYTHON}" -B "${script_dir}/m3_geometry_campaign.py" \
  "${campaign_args[@]}" --output "${campaign_root}/result.json"
run_retained \
  "verify-campaign" \
  "${campaign_root}/logs/verify-campaign.log" \
  "${CS_PYTHON}" -B "${script_dir}/m3_geometry_campaign.py" \
  "${campaign_args[@]}" --verify-result "${campaign_root}/result.json"

result_symlink="$(find "${campaign_root}" -type l -print -quit)"
[[ -z "${result_symlink}" ]] \
  || die "Campaign results contain a symlink: ${result_symlink}"
(
  cd -- "${campaign_root}"
  find . -type f ! -path './ARTIFACTS.sha256' -print0 \
    | LC_ALL=C sort -z | xargs -0 sha256sum
) > "${campaign_root}/ARTIFACTS.sha256"
(
  cd -- "${campaign_root}"
  sha256sum --check --strict ARTIFACTS.sha256
)
sha256sum -- "${campaign_root}/ARTIFACTS.sha256"
