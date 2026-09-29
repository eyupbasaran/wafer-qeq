#!/usr/bin/env bash
set -euo pipefail

export PYTHONDONTWRITEBYTECODE=1

die() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 2
}

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
repo_root="$(cd -- "${script_dir}/../.." && pwd -P)"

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
OUT_DIR="${OUT_DIR:-out-cho105-m3-dual-rhs-batching}"
DATASET_DIR="${DATASET_DIR:-../../data/generated/lammps-reaxff-cho105-exact-v1}"
RESULTS_DIR="${RESULTS_DIR:-results/m3-dual-rhs-batching-full-solve-run}"

candidate_path() {
  local requested="$1"
  local base="$2"
  if [[ "${requested}" = /* ]]; then
    printf '%s\n' "${requested}"
  else
    printf '%s/%s\n' "${base}" "${requested}"
  fi
}

canonical_new_path() {
  local requested="$1"
  local base="$2"
  local label="$3"
  local candidate canonical
  candidate="$(candidate_path "${requested}" "${base}")"
  if [[ -e "${candidate}" || -L "${candidate}" ]]; then
    die "Refusing to reuse ${label} path ${candidate}."
  fi
  canonical="$(realpath -m -- "${candidate}")"
  if [[ -e "${canonical}" || -L "${canonical}" ]]; then
    die "Refusing to reuse canonical ${label} path ${canonical}."
  fi
  printf '%s\n' "${canonical}"
}

path_is_at_or_below() {
  local child="$1"
  local parent="$2"
  [[ "${child}" == "${parent}" || "${child}" == "${parent}/"* ]]
}

reject_overlap() {
  local left_name="$1"
  local left="$2"
  local right_name="$3"
  local right="$4"
  if path_is_at_or_below "${left}" "${right}" \
    || path_is_at_or_below "${right}" "${left}"; then
    die "${left_name} (${left}) and ${right_name} (${right}) overlap."
  fi
}

dataset_candidate="$(candidate_path "${DATASET_DIR}" "${script_dir}")"
if [[ ! -e "${dataset_candidate}" && ! -L "${dataset_candidate}" ]]; then
  die "Dataset path does not exist: ${dataset_candidate}"
fi
if [[ -L "${dataset_candidate}" ]]; then
  die "Dataset root must not be a symlink: ${dataset_candidate}"
fi
dataset_path="$(realpath -e -- "${dataset_candidate}")"
[[ -d "${dataset_path}" ]] || die "Dataset path is not a directory: ${dataset_path}"

out_path="$(canonical_new_path "${OUT_DIR}" "${script_dir}" "compiled output")"
results_path="$(canonical_new_path "${RESULTS_DIR}" "${script_dir}" "results")"
[[ -d "$(dirname -- "${out_path}")" ]] \
  || die "Compiled-output parent does not exist: $(dirname -- "${out_path}")"

reject_overlap "dataset" "${dataset_path}" "compiled output" "${out_path}"
reject_overlap "dataset" "${dataset_path}" "results" "${results_path}"
reject_overlap "compiled output" "${out_path}" "results" "${results_path}"

readonly FROZEN_SDK_ARTIFACT_PATH="/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
readonly EXPECTED_SDK_ARTIFACT_SHA256="4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
[[ -f "${FROZEN_SDK_ARTIFACT_PATH}" ]] \
  || die "Frozen SDK artifact does not exist: ${FROZEN_SDK_ARTIFACT_PATH}"
[[ ! -L "${FROZEN_SDK_ARTIFACT_PATH}" ]] \
  || die "Frozen SDK artifact must not be a symlink: ${FROZEN_SDK_ARTIFACT_PATH}"
SDK_ARTIFACT_PATH="$(realpath -e -- "${FROZEN_SDK_ARTIFACT_PATH}")"
[[ "${SDK_ARTIFACT_PATH}" == "${FROZEN_SDK_ARTIFACT_PATH}" ]] \
  || die "Frozen SDK artifact does not resolve to its preregistered absolute path."
SDK_DIRECTORY="$(dirname -- "${SDK_ARTIFACT_PATH}")"
SDK_DIRECTORY="$(cd -- "${SDK_DIRECTORY}" && pwd -P)"

resolve_sdk_launcher() {
  local name="$1"
  local path="${SDK_DIRECTORY}/${name}"
  [[ -e "${path}" || -L "${path}" ]] \
    || die "Required SDK launcher is missing: ${path}"
  [[ -f "${path}" && -x "${path}" && ! -L "${path}" ]] \
    || die "Required SDK launcher must be a regular, executable, non-symlink file: ${path}"
  local resolved
  resolved="$(realpath -e -- "${path}")"
  [[ "$(dirname -- "${resolved}")" == "${SDK_DIRECTORY}" ]] \
    || die "SDK launcher resolves outside the frozen SDK directory: ${path}"
  printf '%s\n' "${resolved}"
}

CS_PYTHON="$(resolve_sdk_launcher cs_python)"
CSLC="$(resolve_sdk_launcher cslc)"
SDK_DEBUG_SHELL="$(resolve_sdk_launcher sdk_debug_shell)"
readonly SDK_ARTIFACT_PATH SDK_DIRECTORY CS_PYTHON CSLC SDK_DEBUG_SHELL

sdk_inventory_contents() {
  (
    cd -- "${SDK_DIRECTORY}"
    LC_ALL=C find . -mindepth 1 -maxdepth 1 \
      -printf '%P\t%y\t%s\t%l\n' | LC_ALL=C sort
  )
}

verify_single_frozen_sdk() {
  local candidates=()
  local candidate resolved current_inventory
  shopt -s nullglob
  candidates=("${SDK_DIRECTORY}"/*.sif)
  shopt -u nullglob
  [[ "${#candidates[@]}" -eq 1 ]] \
    || die "SDK directory must contain exactly one adjacent *.sif; found ${#candidates[@]}."
  candidate="${candidates[0]}"
  [[ -f "${candidate}" && ! -L "${candidate}" ]] \
    || die "Adjacent SDK SIF must be a regular non-symlink file: ${candidate}"
  resolved="$(realpath -e -- "${candidate}")"
  [[ "${resolved}" == "${SDK_ARTIFACT_PATH}" ]] \
    || die "The sole adjacent SDK SIF is not the frozen SDK artifact: ${resolved}"
  [[ "$(resolve_sdk_launcher cs_python)" == "${CS_PYTHON}" ]] \
    || die "cs_python launcher binding changed."
  [[ "$(resolve_sdk_launcher cslc)" == "${CSLC}" ]] \
    || die "cslc launcher binding changed."
  [[ "$(resolve_sdk_launcher sdk_debug_shell)" == "${SDK_DEBUG_SHELL}" ]] \
    || die "sdk_debug_shell launcher binding changed."
  if [[ -n "${SDK_DIRECTORY_INVENTORY_PATH:-}" ]]; then
    current_inventory="$(sdk_inventory_contents)"
    [[ "${current_inventory}" == "$(<"${SDK_DIRECTORY_INVENTORY_PATH}")" ]] \
      || die "Frozen SDK-directory inventory changed."
  fi
}

verify_sdk_artifact_digest() {
  local current_digest
  current_digest="$(sha256sum -- "${SDK_ARTIFACT_PATH}")"
  current_digest="${current_digest%% *}"
  [[ "${current_digest}" == "${EXPECTED_SDK_ARTIFACT_SHA256}" ]] \
    || die "SDK artifact SHA-256 does not match the frozen expected hash."
}

pre_run_sources=(
  "pyproject.toml"
  "experiments/006_cho105_sparse_wse/M3_DUAL_RHS_BATCHING_ABI.md"
  "experiments/006_cho105_sparse_wse/layout_m3_dual_rhs_batching.csl"
  "experiments/006_cho105_sparse_wse/pe_m3_dual_rhs_batching.csl"
  "experiments/006_cho105_sparse_wse/run_m3_dual_rhs_batching.py"
  "experiments/006_cho105_sparse_wse/commands_m3_dual_rhs_batching.sh"
  "experiments/006_cho105_sparse_wse/m1_reference.py"
  "experiments/006_cho105_sparse_wse/preprocess.py"
  "experiments/006_cho105_sparse_wse/run_m1.py"
  "experiments/006_cho105_sparse_wse/run_m3_allgather.py"
  "experiments/006_cho105_sparse_wse/run_m3_pcg_one_update.py"
  "experiments/006_cho105_sparse_wse/M1_FULL_RESULT.json"
)
frozen_source_trees=(
  "${repo_root}/experiments/006_cho105_sparse_wse/third_party"
  "${repo_root}/src/waferqeq"
  "${repo_root}/tests"
)

reject_tree_symlinks() {
  local label="$1"
  local tree="$2"
  local first_link
  [[ -d "${tree}" && ! -L "${tree}" ]] \
    || die "${label} root must be a non-symlink directory: ${tree}"
  if ! first_link="$(find "${tree}" -type l -print -quit)"; then
    die "Could not audit ${label} for symlinks: ${tree}"
  fi
  [[ -z "${first_link}" ]] || die "${label} contains a symlink: ${first_link}"
}

verify_source_and_input_symlinks() {
  local source relative
  for relative in "${pre_run_sources[@]}"; do
    source="${repo_root}/${relative}"
    [[ -f "${source}" && ! -L "${source}" ]] \
      || die "Frozen source must be a regular non-symlink file: ${source}"
  done
  for source in "${frozen_source_trees[@]}"; do
    reject_tree_symlinks "Frozen source tree" "${source}"
  done
  reject_tree_symlinks "Frozen dataset tree" "${dataset_path}"
}

verify_all_frozen_symlinks() {
  verify_source_and_input_symlinks
  reject_tree_symlinks "Frozen compiled tree" "${out_path}"
}

verify_no_bytecode() {
  local first_bytecode
  if ! first_bytecode="$(
    find \
      "${script_dir}" \
      "${repo_root}/src/waferqeq" \
      "${repo_root}/tests" \
      -type f \( -name '*.pyc' -o -name '*.pyo' \) -print -quit
  )"; then
    die "Could not audit frozen Python trees for bytecode."
  fi
  [[ -z "${first_bytecode}" ]] \
    || die "Pre-existing Python bytecode is forbidden: ${first_bytecode}"
}

verify_source_and_input_symlinks
verify_no_bytecode
verify_single_frozen_sdk

mkdir -p -- "$(dirname -- "${results_path}")"
mkdir -- "${results_path}"
for block in a b c; do
  mkdir -- "${results_path}/block-${block}"
  for arm in control split batched; do
    mkdir -- "${results_path}/block-${block}/${arm}"
  done
done
mkdir -- "${results_path}/captures"
mkdir -- "${results_path}/child-records"
mkdir -- "${results_path}/logs"
mkdir -- "${results_path}/pycache-prefixes"
mkdir -- "${results_path}/materialization-initial"
mkdir -- "${results_path}/materialization-verify"

SDK_DIRECTORY_INVENTORY_PATH="${results_path}/logs/sdk-directory.inventory"
readonly SDK_DIRECTORY_INVENTORY_PATH
sdk_inventory_contents > "${SDK_DIRECTORY_INVENTORY_PATH}"
verify_single_frozen_sdk

sdk_hash_line="$(sha256sum -- "${SDK_ARTIFACT_PATH}")"
printf '%s\n' "${sdk_hash_line}" | tee "${results_path}/logs/sdk-artifact.sha256"
SDK_ARTIFACT_SHA256="${sdk_hash_line%% *}"
[[ "${SDK_ARTIFACT_SHA256}" == "${EXPECTED_SDK_ARTIFACT_SHA256}" ]] \
  || die "SDK artifact SHA-256 does not match the frozen expected hash."
readonly SDK_ARTIFACT_SHA256
export SDK_ARTIFACT_PATH SDK_ARTIFACT_SHA256

run_logged_with_fresh_pycache() {
  local label="$1"
  local log_path="$2"
  shift 2
  local prefix="${results_path}/pycache-prefixes/${label}"
  local statuses=()
  local cache_entry
  if [[ -e "${prefix}" || -L "${prefix}" ]]; then
    printf 'ERROR: Refusing to reuse Python cache prefix: %s\n' \
      "${prefix}" >&2
    return 2
  fi
  if ! mkdir -- "${prefix}"; then
    printf 'ERROR: Could not create Python cache prefix: %s\n' \
      "${prefix}" >&2
    return 2
  fi
  PYTHONPYCACHEPREFIX="${prefix}" "$@" 2>&1 | tee "${log_path}"
  statuses=("${PIPESTATUS[@]}")
  if ! cache_entry="$(find "${prefix}" -mindepth 1 -print -quit)"; then
    printf 'ERROR: Could not audit isolated Python cache prefix: %s\n' \
      "${prefix}" >&2
    return 2
  fi
  if [[ -n "${cache_entry}" ]]; then
    printf 'ERROR: Isolated Python cache prefix is not empty after %s: %s\n' \
      "${label}" "${prefix}" >&2
    return 2
  fi
  if [[ "${statuses[0]}" -ne 0 ]]; then
    return "${statuses[0]}"
  fi
  if [[ "${statuses[1]}" -ne 0 ]]; then
    return "${statuses[1]}"
  fi
}

verify_single_frozen_sdk
cd -- "${repo_root}"
if ! run_logged_with_fresh_pycache \
  "preflight" \
  "${results_path}/logs/preflight-tests.log" \
  "${CS_PYTHON}" -B -m pytest -q -p no:cacheprovider \
  "${repo_root}/tests/test_experiment006_m3_dual_rhs_batching.py"; then
  die "Gate D preflight tests failed."
fi

verify_single_frozen_sdk
verify_sdk_artifact_digest
if [[ -e "${out_path}" || -L "${out_path}" ]]; then
  die "Refusing to overwrite compiled output created after preflight: ${out_path}"
fi
if ! (
  cd -- "${script_dir}"
  run_logged_with_fresh_pycache \
    "compile" \
    "${results_path}/logs/compile.log" \
    "${CSLC}" ./layout_m3_dual_rhs_batching.csl \
    --arch=wse3 \
    --fabric-dims=22,9 \
    --fabric-offsets=4,1 \
    --params="width:${WIDTH},height:${HEIGHT},N:${N},MAX_DEGREE:${MAX_DEGREE},REDUCE_COLOR_ID:8,REPLACE_INTERVAL:${REPLACE_INTERVAL},MAX_GATHER_RECORDS:${MAX_GATHER_RECORDS}" \
    --memcpy \
    --channels=1 \
    --width-west-buf=0 \
    --width-east-buf=0 \
    -o "${out_path}" \
    --out-routes
); then
  die "Gate D compilation failed."
fi
[[ -d "${out_path}" && ! -L "${out_path}" ]] \
  || die "Compiler did not create the expected non-symlink output directory: ${out_path}"
verify_all_frozen_symlinks
verify_no_bytecode
verify_single_frozen_sdk
verify_sdk_artifact_digest

# SDK 2.10 lazily creates three generic support executables on first
# SdkRuntime use. Materialize them with no symbol lookup, transfer, entry-point
# launch, timing, or capture, then repeat the lifecycle in a fresh process and
# require the complete compiled tree to remain content-identical. Both passes
# are non-retained setup and occur before the publication provenance freeze.
for materialization_pass in initial verify; do
  if ! run_logged_with_fresh_pycache \
    "materialize-${materialization_pass}" \
    "${results_path}/logs/materialize-${materialization_pass}.log" \
    "${CS_PYTHON}" -B "${script_dir}/run_m3_dual_rhs_batching.py" \
    --name "${out_path}" \
    --runtime-dir "${results_path}/materialization-${materialization_pass}" \
    --materialize-runtime-artifacts "${materialization_pass}" \
    --sdk-artifact-path-label "${SDK_ARTIFACT_PATH}" \
    --sdk-artifact-sha256 "${SDK_ARTIFACT_SHA256}" \
    --output "${results_path}/logs/materialize-${materialization_pass}.json"; then
    die "Gate D SDK support-artifact ${materialization_pass} pass failed."
  fi
  verify_all_frozen_symlinks
  verify_no_bytecode
  verify_single_frozen_sdk
  verify_sdk_artifact_digest
done

if ! run_logged_with_fresh_pycache \
  "materialization-audit" \
  "${results_path}/logs/materialization-audit.log" \
  "${CS_PYTHON}" -B "${script_dir}/run_m3_dual_rhs_batching.py" \
  --name "${out_path}" \
  --audit-materialization-evidence \
  --materialization-results-root "${results_path}" \
  --sdk-artifact-path-label "${SDK_ARTIFACT_PATH}" \
  --sdk-artifact-sha256 "${SDK_ARTIFACT_SHA256}" \
  --output "${results_path}/logs/materialization-audit.json"; then
  die "Gate D SDK materialization evidence audit failed."
fi
verify_all_frozen_symlinks
verify_no_bytecode
verify_single_frozen_sdk
verify_sdk_artifact_digest

# Freeze the complete publication-relevant source, input, test, SDK-launcher,
# SDK-directory inventory, materialization evidence, compiler-log, and
# compiled-output state before the first retained timing invocation.
PRE_RUN_MANIFEST_PATH="${results_path}/logs/PRE_RUN_ARTIFACTS.sha256"
PRE_RUN_ANCHOR_PATH="${results_path}/logs/PRE_RUN_ARTIFACTS.root.sha256"
readonly PRE_RUN_MANIFEST_PATH PRE_RUN_ANCHOR_PATH
(
  cd -- "${repo_root}"
  {
    printf '%s\0' "${pre_run_sources[@]}"
    find experiments/006_cho105_sparse_wse/third_party -type f -print0 \
      || exit 2
    find src/waferqeq -type f -print0 || exit 2
    find tests -type f -print0 || exit 2
    find "${dataset_path}" -type f -print0 || exit 2
    find "${out_path}" -type f -print0 || exit 2
    find "${results_path}/materialization-initial" -type f -print0 || exit 2
    find "${results_path}/materialization-verify" -type f -print0 || exit 2
    printf '%s\0' \
      "${SDK_ARTIFACT_PATH}" \
      "${CS_PYTHON}" \
      "${CSLC}" \
      "${SDK_DEBUG_SHELL}" \
      "${SDK_DIRECTORY_INVENTORY_PATH}" \
      "${results_path}/logs/sdk-artifact.sha256" \
      "${results_path}/logs/preflight-tests.log" \
      "${results_path}/logs/compile.log" \
      "${results_path}/logs/materialize-initial.log" \
      "${results_path}/logs/materialize-initial.json" \
      "${results_path}/logs/materialize-verify.log" \
      "${results_path}/logs/materialize-verify.json" \
      "${results_path}/logs/materialization-audit.log" \
      "${results_path}/logs/materialization-audit.json"
  } | LC_ALL=C sort -zu | xargs -0 sha256sum
) > "${PRE_RUN_MANIFEST_PATH}"

[[ "$(grep -Fxc -- "${EXPECTED_SDK_ARTIFACT_SHA256}  ${SDK_ARTIFACT_PATH}" "${PRE_RUN_MANIFEST_PATH}")" -eq 1 ]] \
  || die "Pre-run manifest does not bind the sole adjacent SIF to the frozen digest."
for sdk_dependency in \
  "${CS_PYTHON}" \
  "${CSLC}" \
  "${SDK_DEBUG_SHELL}" \
  "${SDK_DIRECTORY_INVENTORY_PATH}"; do
  sdk_dependency_line="$(sha256sum -- "${sdk_dependency}")"
  [[ "$(grep -Fxc -- "${sdk_dependency_line}" "${PRE_RUN_MANIFEST_PATH}")" -eq 1 ]] \
    || die "Pre-run manifest does not contain SDK dependency ${sdk_dependency}."
done

PRE_RUN_MANIFEST_SHA256="$(sha256sum -- "${PRE_RUN_MANIFEST_PATH}")"
PRE_RUN_MANIFEST_SHA256="${PRE_RUN_MANIFEST_SHA256%% *}"
readonly PRE_RUN_MANIFEST_SHA256
PRE_RUN_ANCHOR_LINE="${PRE_RUN_MANIFEST_SHA256}  PRE_RUN_ARTIFACTS.sha256"
readonly PRE_RUN_ANCHOR_LINE
printf '%s\n' "${PRE_RUN_ANCHOR_LINE}" > "${PRE_RUN_ANCHOR_PATH}"
chmod a-w -- "${PRE_RUN_MANIFEST_PATH}" "${PRE_RUN_ANCHOR_PATH}"

verify_pre_run() {
  local recorded_anchor
  recorded_anchor="$(<"${PRE_RUN_ANCHOR_PATH}")"
  [[ "${recorded_anchor}" == "${PRE_RUN_ANCHOR_LINE}" ]] \
    || die "Pre-run anchor file no longer equals the readonly shell anchor."
  (
    cd -- "${results_path}/logs"
    sha256sum --check --strict PRE_RUN_ARTIFACTS.root.sha256
  ) || die "Pre-run anchor does not validate the frozen pre-run manifest."
  verify_all_frozen_symlinks
  verify_no_bytecode
  verify_single_frozen_sdk
  (
    cd -- "${repo_root}"
    sha256sum --check --strict "${PRE_RUN_MANIFEST_PATH}"
  ) || die "Pre-run manifest content verification failed."
}

verify_pre_run_logged() {
  local phase="$1"
  verify_pre_run 2>&1 | tee "${results_path}/logs/pre-run-${phase}.log"
}

run_retained_python() {
  local label="$1"
  local log_path="$2"
  shift 2
  local process_status=0
  local post_status=0
  verify_pre_run_logged "before-${label}" || return $?
  if run_logged_with_fresh_pycache \
    "${label}" "${log_path}" "${CS_PYTHON}" -B "$@"; then
    process_status=0
  else
    process_status=$?
  fi
  if verify_pre_run_logged "after-${label}"; then
    post_status=0
  else
    post_status=$?
  fi
  if [[ "${post_status}" -ne 0 ]]; then
    return "${post_status}"
  fi
  if [[ "${process_status}" -ne 0 ]]; then
    return "${process_status}"
  fi
}

trace_args=()
if [[ "${KEEP_SIMFAB_TRACE:-0}" == "1" ]]; then
  trace_args=(--keep-simfab-trace)
fi

run_arm() {
  local block="$1"
  local arm="$2"
  run_retained_python \
    "block-${block}-${arm}" \
    "${results_path}/logs/block-${block}-${arm}.log" \
    "${script_dir}/run_m3_dual_rhs_batching.py" \
    --name "${out_path}" \
    --dataset-dir "${dataset_path}" \
    --timestep 0 \
    --max-iterations "${MAX_ITERATIONS}" \
    --rtol "${RTOL}" \
    --atol "${ATOL}" \
    --replace-interval "${REPLACE_INTERVAL}" \
    --total-charge "${TOTAL_CHARGE}" \
    --arm "${arm}" \
    --invocation-id "block-${block}-${arm}" \
    --sdk-artifact-path-label "${SDK_ARTIFACT_PATH}" \
    --sdk-artifact-sha256 "${SDK_ARTIFACT_SHA256}" \
    --pre-run-manifest-sha256 "${PRE_RUN_MANIFEST_SHA256}" \
    --runtime-dir "${results_path}/block-${block}/${arm}" \
    --capture "${results_path}/captures/block-${block}-${arm}.npz" \
    --output "${results_path}/child-records/block-${block}-${arm}.json" \
    "${trace_args[@]}"
}

verify_pre_run_logged "initial"

# Frozen balanced Latin order: C,S,B; S,B,C; B,C,S. Every call is a fresh
# cs_python process with an exclusive runtime directory, capture, and cache.
run_arm "a" "control"
run_arm "a" "split"
run_arm "a" "batched"
run_arm "b" "split"
run_arm "b" "batched"
run_arm "b" "control"
run_arm "c" "batched"
run_arm "c" "control"
run_arm "c" "split"

common_aggregate_args=(
  --name "${out_path}"
  --sdk-artifact-path-label "${SDK_ARTIFACT_PATH}"
  --sdk-artifact-sha256 "${SDK_ARTIFACT_SHA256}"
  --pre-run-manifest-sha256 "${PRE_RUN_MANIFEST_SHA256}"
  --dataset-dir "${dataset_path}"
  --timestep 0
  --max-iterations "${MAX_ITERATIONS}"
  --rtol "${RTOL}"
  --atol "${ATOL}"
  --replace-interval "${REPLACE_INTERVAL}"
  --total-charge "${TOTAL_CHARGE}"
)
cohort_args=(
  --block-a-control-capture "${results_path}/captures/block-a-control.npz"
  --block-a-control-runtime-dir "${results_path}/block-a/control"
  --block-a-split-capture "${results_path}/captures/block-a-split.npz"
  --block-a-split-runtime-dir "${results_path}/block-a/split"
  --block-a-batched-capture "${results_path}/captures/block-a-batched.npz"
  --block-a-batched-runtime-dir "${results_path}/block-a/batched"
  --block-b-control-capture "${results_path}/captures/block-b-control.npz"
  --block-b-control-runtime-dir "${results_path}/block-b/control"
  --block-b-split-capture "${results_path}/captures/block-b-split.npz"
  --block-b-split-runtime-dir "${results_path}/block-b/split"
  --block-b-batched-capture "${results_path}/captures/block-b-batched.npz"
  --block-b-batched-runtime-dir "${results_path}/block-b/batched"
  --block-c-control-capture "${results_path}/captures/block-c-control.npz"
  --block-c-control-runtime-dir "${results_path}/block-c/control"
  --block-c-split-capture "${results_path}/captures/block-c-split.npz"
  --block-c-split-runtime-dir "${results_path}/block-c/split"
  --block-c-batched-capture "${results_path}/captures/block-c-batched.npz"
  --block-c-batched-runtime-dir "${results_path}/block-c/batched"
)

run_retained_python \
  "aggregate" \
  "${results_path}/logs/aggregate.log" \
  "${script_dir}/run_m3_dual_rhs_batching.py" \
  --aggregate \
  "${common_aggregate_args[@]}" \
  "${cohort_args[@]}" \
  --output "${results_path}/result.json"

run_retained_python \
  "verify-result" \
  "${results_path}/logs/verify-result.log" \
  "${script_dir}/run_m3_dual_rhs_batching.py" \
  --verify-result "${results_path}/result.json" \
  "${common_aggregate_args[@]}" \
  "${cohort_args[@]}"

# Freeze every completed publication artifact after the verifier log and its
# post-process anchored-manifest audit have closed. Exclude only the one root
# manifest path, and reject symlinks instead of silently omitting them.
result_symlink="$(find "${results_path}" -type l -print -quit)"
[[ -z "${result_symlink}" ]] \
  || die "Results tree contains a symlink: ${result_symlink}"
(
  cd -- "${results_path}"
  find . -type f ! -path './ARTIFACTS.sha256' -print0 \
    | LC_ALL=C sort -z \
    | xargs -0 sha256sum
) > "${results_path}/ARTIFACTS.sha256"
(
  cd -- "${results_path}"
  sha256sum --check --strict ARTIFACTS.sha256
)
sha256sum -- "${results_path}/ARTIFACTS.sha256"
