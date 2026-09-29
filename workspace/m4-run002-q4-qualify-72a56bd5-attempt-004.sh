#!/bin/bash

# Compiler-free Q4 attempt-004 qualification for the exact G6 governance commit.
# This script must never invoke the run-002 wrapper, cslc, sdk_debug_shell,
# a Cerebras simulator/runtime, timing, or physical WSE-3 execution.
# REQUIRED LAUNCH PREFIX (no substitutions):
# /usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin /usr/bin/bash --noprofile --norc

set -Eeuo pipefail
set -o noclobber
umask 077

if [[ -n "$(declare -F)" ]]; then
  builtin printf '%s\n' 'QUALIFICATION_ERROR: Imported shell functions are forbidden.' >&2
  exit 2
fi

die() {
  printf 'QUALIFICATION_ERROR: %s\n' "$*" >&2
  exit 1
}

usage() {
  printf 'usage: %s <absolute-builder-path> <expected-builder-sha256> <expected-builder-bytes>\n' "$0" >&2
  printf 'required prefix: /usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin /usr/bin/bash --noprofile --norc\n' >&2
  exit 64
}

[[ "$#" -eq 3 ]] || usage
[[ "${IFS}" == $' \t\n' ]] || die 'Initial IFS differs from the frozen shell contract.'
[[ "${HOME-}" == '/home/ubuntu' ]] || die 'Initial HOME differs from the frozen env-i contract.'
[[ "${USER-}" == 'ubuntu' ]] || die 'Initial USER differs from the frozen env-i contract.'
[[ "${LOGNAME-}" == 'ubuntu' ]] || die 'Initial LOGNAME differs from the frozen env-i contract.'
[[ "${PATH-}" == '/usr/bin:/bin' ]] || die 'Initial PATH differs from the frozen env-i contract.'

for inherited_name in \
  BASH_ENV ENV CDPATH GLOBIGNORE \
  PYTHONPATH PYTHONHOME PYTHONSTARTUP PYTHONINSPECT PYTHONUSERBASE \
  PYTHONOPTIMIZE PYTEST_ADDOPTS PYTEST_PLUGINS \
  PYTEST_DISABLE_PLUGIN_AUTOLOAD \
  GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY \
  GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_CONFIG_SYSTEM GIT_CONFIG_GLOBAL \
  GIT_CONFIG_NOSYSTEM GIT_CONFIG_COUNT GIT_CONFIG_PARAMETERS \
  GIT_EXEC_PATH GIT_COMMON_DIR GIT_TEMPLATE_DIR GIT_GRAFT_FILE \
  GIT_SHALLOW_FILE GIT_ALLOW_PROTOCOL GIT_TERMINAL_PROMPT \
  LD_PRELOAD LD_LIBRARY_PATH LD_AUDIT; do
  [[ ! -v "${inherited_name}" ]] \
    || die "Refusing inherited environment variable: ${inherited_name}"
done
while IFS= read -r inherited_name; do
  case "${inherited_name}" in
    APPTAINER*|SINGULARITY*|BASH_FUNC_*|GIT_*|PYTHON*|PYTEST*|LD_*|SHELLOPTS|BASHOPTS|BASH_XTRACEFD|PS4|PROMPT_COMMAND)
      die "Refusing inherited environment variable: ${inherited_name}" ;;
  esac
done < <(compgen -e)

readonly PATH='/usr/bin:/bin'
readonly LC_ALL='C'
readonly LANG='C'
export PATH LC_ALL LANG
export PYTHONDONTWRITEBYTECODE=1
export PYTHONNOUSERSITE=1
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
export GIT_CONFIG_NOSYSTEM=1
export GIT_CONFIG_GLOBAL=/dev/null
export GIT_ALLOW_PROTOCOL=file
export GIT_TERMINAL_PROMPT=0
export GIT_OPTIONAL_LOCKS=0

readonly F='c24ec9955f330a81c912a9005d00d938fe83898a'
readonly R='aac03152703fc91c3d9af7e5cb2ff291289f10a6'
readonly G3='33deff448d313e99e7e443aa8ea8cdb60d823c2a'
readonly G4='508d5e5b5cc7264e90717f93d4123779162a56e9'
readonly G4R='3d3a78f4c6442e4e9c3479360d0d942b81941041'
readonly G5='98b8805bd69ecd588287b9cb98d563383a1f245a'
readonly G6='72a56bd5a3769204818ae01c756d0da516e59c04'
readonly RUN001_ACTIVATION='478a8079a58af174afd9df70656c5badb7a4f3de'
readonly BRANCH='agent/m4-sparse-multicast-v2'
readonly REMOTE='https://github.com/eyupbasaran/wafer-qeq.git'

readonly PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-72a56bd5-attempt-004'
readonly QUALIFIER_NAME='m4-run002-q4-qualify-72a56bd5-attempt-004.sh'
readonly BUILDER_NAME='m4-run002-q4-build-72a56bd5-v5.py'
readonly BUNDLE='/home/ubuntu/wafer-qeq-m4-g6-72a56bd5a376.bundle'
readonly EXPECTED_BUNDLE_SHA256='601bd36371510355920214681945cc3816bcf4743a91ba1219d3773469212cac'
readonly EXPECTED_BUNDLE_BYTES='3561224'
readonly ATTEMPT002_PACKAGE_CLOSURE='/home/ubuntu/wafer-qeq-m4-q4-package-72a56bd5-attempt-004/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json'
readonly ATTEMPT002_PACKAGE_VERIFIER_V2='/home/ubuntu/wafer-qeq-m4-q4-package-72a56bd5-attempt-004/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py'
readonly ATTEMPT003_PACKAGE_CLOSURE='/home/ubuntu/wafer-qeq-m4-q4-package-72a56bd5-attempt-004/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json'
readonly ATTEMPT003_PACKAGE_VERIFIER='/home/ubuntu/wafer-qeq-m4-q4-package-72a56bd5-attempt-004/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py'
readonly PRIOR_ATTEMPT002_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-3d3a78f4-attempt-002'
readonly PRIOR_ATTEMPT002_QUALIFIER='/home/ubuntu/wafer-qeq-m4-q4-package-3d3a78f4-attempt-002/m4-run002-q4-qualify-3d3a78f4-attempt-002-v2.sh'
readonly ATTEMPT001_FAILURE_CLOSURE='/home/ubuntu/wafer-qeq-m4-q4-package-3d3a78f4-attempt-002/wafer-qeq-m4-q4-attempt001-failure-closure-v1.json'
readonly ATTEMPT001_FAILURE_VERIFIER='/home/ubuntu/wafer-qeq-m4-q4-package-3d3a78f4-attempt-002/verify-wafer-qeq-m4-q4-attempt001-failure-closure-v1.py'
readonly PRIOR_ATTEMPT001_ROOT='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4'
readonly PRIOR_ATTEMPT001_SCRATCH='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-scratch'
readonly PRIOR_ATTEMPT002_ROOT='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-attempt-002'
readonly PRIOR_ATTEMPT002_SCRATCH='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-attempt-002-scratch'
readonly PRIOR_UNBOUND_CONTROL='/home/ubuntu/waferqeq-q4-unbound-control-3d3a78f4.txt'
readonly PRIOR_ATTEMPT003_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-98b8805b-attempt-003'
readonly PRIOR_ATTEMPT003_QUALIFIER='/home/ubuntu/wafer-qeq-m4-q4-package-98b8805b-attempt-003/m4-run002-q4-qualify-98b8805b-attempt-003.sh'
readonly PRIOR_ATTEMPT003_BUILDER='/home/ubuntu/wafer-qeq-m4-q4-package-98b8805b-attempt-003/m4-run002-q4-build-98b8805b-v4.py'
readonly PRIOR_ATTEMPT003_PACKAGE_CLOSURE='/home/ubuntu/wafer-qeq-m4-q4-package-98b8805b-attempt-003/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json'
readonly PRIOR_ATTEMPT003_PACKAGE_VERIFIER='/home/ubuntu/wafer-qeq-m4-q4-package-98b8805b-attempt-003/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py'
readonly PRIOR_ATTEMPT003_ROOT='/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003'
readonly PRIOR_ATTEMPT003_EVIDENCE='/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003/results/m4-run002-q4-preactivation-98b8805b-attempt-003'
readonly PRIOR_ATTEMPT003_SCRATCH='/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003-scratch'
readonly PRIOR_ATTEMPT003_UNBOUND_CONTROL='/home/ubuntu/waferqeq-q4-unbound-control-98b8805b-attempt-003.txt'
readonly CANONICAL_SOURCE_ROOT='/home/ubuntu/wafer-qeq'
readonly ROOT='/home/ubuntu/wafer-qeq-m4-g6-72a56bd5-q4-attempt-004'
readonly EVIDENCE='/home/ubuntu/wafer-qeq-m4-g6-72a56bd5-q4-attempt-004/results/m4-run002-q4-preactivation-72a56bd5-attempt-004'
readonly SCRATCH='/home/ubuntu/wafer-qeq-m4-g6-72a56bd5-q4-attempt-004-scratch'
readonly UNBOUND_CONTROL='/home/ubuntu/waferqeq-q4-unbound-control-72a56bd5-attempt-004.txt'
readonly EXTERNAL_ARCHIVE='/home/ubuntu/wafer-qeq-m4-run-001-compile-failure-478a8079.tar'
readonly RUN001_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-001.claim'
readonly RUN002_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-002.claim'
readonly LOCK='/tmp/waferqeq-wse3-fabric-simulator.lock'

readonly SDK_DIR='/home/ubuntu/software/cerebras/sdk/cs_sdk'
readonly SIF="${SDK_DIR}/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
readonly CS_PYTHON="${SDK_DIR}/cs_python"
readonly CSLC="${SDK_DIR}/cslc"
readonly SDK_DEBUG_SHELL="${SDK_DIR}/sdk_debug_shell"
readonly CS_PYTHON_BINDPATH="${EXTERNAL_ARCHIVE}:${EXTERNAL_ARCHIVE}:ro,${RUN001_CLAIM}:${RUN001_CLAIM}:ro,${SDK_DIR}:${SDK_DIR}:ro"
readonly CS_PYTHON_LAUNCHER_STDERR_PREFIX=$'\033[34m[INFO]\033[0m === Calling container-hosted python ===\n\033[34m[INFO]\033[0m Using SIF: /home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif\n'
readonly CS_PYTHON_LAUNCHER_STDERR_BYTES='175'
readonly CS_PYTHON_LAUNCHER_STDERR_SHA256='e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e'

readonly BUILDER_INPUT="$1"
readonly BUILDER_SHA256="$2"
readonly BUILDER_BYTES="$3"
readonly EXPECTED_BUILDER_SHA256='41d2f830c8e7653959c7465430f0391e61d65711e324677782d7cef925e74f97'
readonly EXPECTED_BUILDER_BYTES='77740'

readonly SCRIPT_DIR_REL='experiments/006_cho105_sparse_wse'
readonly AMENDMENT_REL="${SCRIPT_DIR_REL}/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_3.md"
readonly ADDENDUM_REL="${SCRIPT_DIR_REL}/M4_RUN002_CONTAINER_BIND_REPAIR_ADDENDUM_2026-08-17.md"
readonly ERRATUM_REL='experiments/006_cho105_sparse_wse/M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_2026-08-17.md'
readonly PYTHON_ISOLATION_ERRATUM_REL='experiments/006_cho105_sparse_wse/M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_2026-08-17.md'
readonly WRAPPER_REL="${SCRIPT_DIR_REL}/commands_m4_sparse_multicast_run002.sh"
readonly HISTORICAL_WRAPPER_REL="${SCRIPT_DIR_REL}/commands_m4_sparse_multicast.sh"
readonly GATE_REL="${SCRIPT_DIR_REL}/m4_run002_activation_gate.py"
readonly PE_REL="${SCRIPT_DIR_REL}/pe_m4_sparse_multicast_v2.csl"
readonly LAYOUT_REL="${SCRIPT_DIR_REL}/layout_m4_sparse_multicast_v2.csl"
readonly SCHEDULE_REL="${SCRIPT_DIR_REL}/m4_sparse_schedule.py"
readonly DEVICE_REL="${SCRIPT_DIR_REL}/m4_device_contract.py"
readonly AUDIT_REL="${SCRIPT_DIR_REL}/m4_compiled_v2_audit.py"
readonly RUNNER_REL="${SCRIPT_DIR_REL}/run_m4_sparse_multicast.py"
readonly RECEIPT_REL='provenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json'
readonly A2_RECEIPT_REL='provenance/protocol_freezes/m4_sparse_multicast_amendment_2_freeze_v1.json'
readonly CLOSURE_REL='provenance/m4/m4_v2_run001_failure_closure_v1.json'
readonly Q3_CLOSURE_REL='provenance/m4/m4_run002_q3_attempt001_failure_closure_v1.json'
readonly Q4_ATTEMPT002_CLOSURE_REL='provenance/m4/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json'
readonly Q4_ATTEMPT003_CLOSURE_REL='provenance/m4/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json'
readonly ARCHIVE_MANIFEST_REL='provenance/m4/run001-evidence/m4_v2_run001_failure_archive_manifest_v1.json'
readonly FAILURE_VERIFIER_REL='tools/verify_m4_v2_run001_failure_closure.py'
readonly Q4_ATTEMPT002_VERIFIER_V1_REL='tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py'
readonly Q4_ATTEMPT002_VERIFIER_V2_REL='tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py'
readonly Q4_ATTEMPT003_VERIFIER_REL='tools/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py'
readonly Q4_V2_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v2.json'
readonly Q4_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v3.json'
readonly DATASET_REL='data/generated/lammps-reaxff-cho105-exact-v1'
readonly GATE_E_REL='evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz'

readonly Q4_OUTPUT="${ROOT}/${Q4_REL}"
readonly DATASET_SOURCE='/home/ubuntu/wafer-qeq/data/generated/lammps-reaxff-cho105-exact-v1'
readonly DATASET_DEST="${ROOT}/${DATASET_REL}"
readonly GATE_E_SOURCE='/home/ubuntu/wafer-qeq/results/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz'
readonly GATE_E_DEST="${ROOT}/${GATE_E_REL}"
readonly RUN002_RESULTS="${ROOT}/results/m4-v2-run-002"
readonly STAGED_BUILDER='/home/ubuntu/wafer-qeq-m4-g6-72a56bd5-q4-attempt-004/results/m4-run002-q4-preactivation-72a56bd5-attempt-004/launch/m4-run002-q4-build-72a56bd5-v5.py'
readonly JUNIT="${EVIDENCE}/records/focused-tests.junit.xml"
readonly HOST_ONLY_RECORD="${EVIDENCE}/records/host-only.json"
readonly MOUNT_RECORD="${EVIDENCE}/records/mount-probe.json"
readonly QUALIFIED_OUTPUT="${EVIDENCE}/records/qualified-output-probe.json"
readonly HOST_PARITY="${EVIDENCE}/records/host-parity.json"
readonly ONE_SHOT_RECORD="${EVIDENCE}/records/one-shot-state-host.json"

sha256_file() {
  /usr/bin/sha256sum -- "$1" | /usr/bin/awk '{print $1}'
}

size_file() {
  /usr/bin/stat -c '%s' -- "$1"
}

mode_file() {
  /usr/bin/stat -c '%a' -- "$1"
}

verify_directory_mode() {
  local path="$1"
  local expected_mode="$2"
  [[ -d "${path}" && ! -L "${path}" ]] || die "Expected real directory: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] || die "Directory path is not canonical: ${path}"
  [[ "$(mode_file "${path}")" == "${expected_mode}" ]] || die "Directory mode mismatch: ${path}"
}

assert_absent() {
  [[ ! -e "$1" && ! -L "$1" ]] || die "Path must be absent: $1"
}

assert_regular_nonsymlink() {
  [[ -f "$1" && ! -L "$1" ]] || die "Expected regular non-symlink file: $1"
}

verify_file() {
  local path="$1"
  local expected_bytes="$2"
  local expected_sha="$3"
  assert_regular_nonsymlink "${path}"
  [[ "$(size_file "${path}")" == "${expected_bytes}" ]] \
    || die "Byte-size mismatch: ${path}"
  [[ "$(sha256_file "${path}")" == "${expected_sha}" ]] \
    || die "SHA-256 mismatch: ${path}"
}

verify_sha_only() {
  local path="$1"
  local expected_sha="$2"
  assert_regular_nonsymlink "${path}"
  [[ "$(sha256_file "${path}")" == "${expected_sha}" ]] \
    || die "SHA-256 mismatch: ${path}"
}

utc_now() {
  local observed
  observed="$(/usr/bin/date -u '+%Y-%m-%dT%H:%M:%SZ')"
  [[ "${observed}" =~ ^2026-08-(1[7-9]|2[0-9]|3[01])T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$ ]] \
    || die "Actual UTC is outside the frozen Q4 acceptance window: ${observed}"
  printf '%s\n' "${observed}"
}

run_scratch_logged() {
  local label="$1"
  local expected_status="$2"
  shift 2
  local stdout_path="${SCRATCH}/logs/${label}.stdout"
  local stderr_path="${SCRATCH}/logs/${label}.stderr"
  local status_path="${SCRATCH}/logs/${label}.exit-status"
  local status
  assert_absent "${stdout_path}"
  assert_absent "${stderr_path}"
  assert_absent "${status_path}"
  if "$@" >"${stdout_path}" 2>"${stderr_path}"; then status=0; else status=$?; fi
  printf '%s\n' "${status}" >"${status_path}"
  [[ "${status}" -eq "${expected_status}" ]] \
    || die "${label} exited ${status}; expected ${expected_status}"
}

run_logged() {
  local label="$1"
  local expected_status="$2"
  shift 2
  local stdout_path="${EVIDENCE}/logs/${label}.stdout"
  local stderr_path="${EVIDENCE}/logs/${label}.stderr"
  local status_path="${EVIDENCE}/logs/${label}.exit-status"
  local status
  assert_absent "${stdout_path}"
  assert_absent "${stderr_path}"
  assert_absent "${status_path}"
  if "$@" >"${stdout_path}" 2>"${stderr_path}"; then status=0; else status=$?; fi
  printf '%s\n' "${status}" >"${status_path}"
  [[ "${status}" -eq "${expected_status}" ]] \
    || die "${label} exited ${status}; expected ${expected_status}"
}

run_cs_python() {
  (
    cd -- "${ROOT}"
    /usr/bin/env -i \
      HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin \
      LC_ALL=C LANG=C TMPDIR=/tmp \
      PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 \
      PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
      APPTAINER_BINDPATH="${CS_PYTHON_BINDPATH}" \
      APPTAINERENV_PYTHONDONTWRITEBYTECODE=1 \
      APPTAINERENV_PYTHONNOUSERSITE=1 \
      APPTAINERENV_PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
      "${CS_PYTHON}" "$@"
  )
}

run_cs_logged() {
  local label="$1"
  local expected_status="$2"
  shift 2
  local stdout_path="${EVIDENCE}/logs/${label}.stdout"
  local launcher_stderr_path="${EVIDENCE}/logs/${label}.launcher-stderr"
  local stderr_path="${EVIDENCE}/logs/${label}.stderr"
  local status_path="${EVIDENCE}/logs/${label}.exit-status"
  local stdout_fd launcher_stderr_fd stderr_fd
  local stdout_identity launcher_stderr_identity stderr_identity
  local observed_prefix_sha status

  assert_absent "${stdout_path}"
  assert_absent "${launcher_stderr_path}"
  assert_absent "${stderr_path}"
  assert_absent "${status_path}"
  exec {stdout_fd}>"${stdout_path}"
  exec {launcher_stderr_fd}>"${launcher_stderr_path}"
  exec {stderr_fd}>"${stderr_path}"
  stdout_identity="$(/usr/bin/stat -Lc '%d:%i' "/proc/$$/fd/${stdout_fd}")" \
    || die "Could not identify ${label} stdout descriptor."
  launcher_stderr_identity="$(/usr/bin/stat -Lc '%d:%i' "/proc/$$/fd/${launcher_stderr_fd}")" \
    || die "Could not identify ${label} launcher-stderr descriptor."
  stderr_identity="$(/usr/bin/stat -Lc '%d:%i' "/proc/$$/fd/${stderr_fd}")" \
    || die "Could not identify ${label} stderr descriptor."
  [[ "${stdout_identity}" == "$(/usr/bin/stat -Lc '%d:%i' -- "${stdout_path}")" \
      && "${launcher_stderr_identity}" == "$(/usr/bin/stat -Lc '%d:%i' -- "${launcher_stderr_path}")" \
      && "${stderr_identity}" == "$(/usr/bin/stat -Lc '%d:%i' -- "${stderr_path}")" ]] \
    || die "${label} log descriptor/path identity differs before launch."

  if run_cs_python "$@" >&${stdout_fd} 2>&${launcher_stderr_fd}; then status=0; else status=$?; fi
  exec {stdout_fd}>&-
  exec {launcher_stderr_fd}>&-
  printf '%s\n' "${status}" >"${status_path}"
  assert_regular_nonsymlink "${stdout_path}"
  assert_regular_nonsymlink "${launcher_stderr_path}"
  assert_regular_nonsymlink "${stderr_path}"
  [[ "${stdout_identity}" == "$(/usr/bin/stat -Lc '%d:%i' -- "${stdout_path}")" \
      && "${launcher_stderr_identity}" == "$(/usr/bin/stat -Lc '%d:%i' -- "${launcher_stderr_path}")" \
      && "${stderr_identity}" == "$(/usr/bin/stat -Lc '%d:%i' -- "${stderr_path}")" ]] \
    || die "${label} log descriptor/path identity differs after launch."
  [[ "$(size_file "${launcher_stderr_path}")" -ge "${CS_PYTHON_LAUNCHER_STDERR_BYTES}" ]] \
    || die "${label} raw launcher stderr is shorter than the frozen banner."
  observed_prefix_sha="$(/usr/bin/head -c "${CS_PYTHON_LAUNCHER_STDERR_BYTES}" -- "${launcher_stderr_path}" | /usr/bin/sha256sum | /usr/bin/awk '{print $1}')" \
    || die "Could not authenticate ${label} launcher stderr prefix."
  [[ "${observed_prefix_sha}" == "${CS_PYTHON_LAUNCHER_STDERR_SHA256}" ]] \
    || die "${label} launcher stderr prefix differs from frozen cs_python."
  /usr/bin/tail -c "+$((CS_PYTHON_LAUNCHER_STDERR_BYTES + 1))" -- "${launcher_stderr_path}" >&${stderr_fd}
  exec {stderr_fd}>&-
  [[ "${status}" -eq "${expected_status}" ]] \
    || die "${label} exited ${status}; expected ${expected_status}"
}

verify_claim_state() {
  [[ -d "${RUN001_CLAIM}" && ! -L "${RUN001_CLAIM}" ]] \
    || die 'Consumed run-001 claim is missing or is a symlink.'
  [[ "$(mode_file "${RUN001_CLAIM}")" == '500' ]] \
    || die 'Run-001 claim directory mode differs.'
  local claim_entries=()
  mapfile -t claim_entries < <(/usr/bin/find "${RUN001_CLAIM}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)
  [[ "${#claim_entries[@]}" -eq 2 \
      && "${claim_entries[0]}" == 'activation-gate-initial.json' \
      && "${claim_entries[1]}" == 'claim.txt' ]] \
    || die 'Run-001 claim member set differs.'
  verify_file "${RUN001_CLAIM}/activation-gate-initial.json" 2653 \
    '3e658c34489750a19863b3ab23cb954361eaad04b230f99f24e8e2f20a727992'
  [[ "$(mode_file "${RUN001_CLAIM}/activation-gate-initial.json")" == '400' ]] \
    || die 'Run-001 activation claim member mode differs.'
  verify_file "${RUN001_CLAIM}/claim.txt" 196 \
    '6e05d336f8408dded17182d38b6287953a559347db5893e0accdbc4cd3e45346'
  [[ "$(mode_file "${RUN001_CLAIM}/claim.txt")" == '400' ]] \
    || die 'Run-001 claim.txt mode differs.'
  assert_absent "${RUN002_CLAIM}"
  assert_absent "${RUN002_RESULTS}"
}

assert_git_clean() {
  local status_text
  status_text="$(/usr/bin/git -C "${ROOT}" status --porcelain=v1 --untracked-files=all)" \
    || die 'Could not inspect Git worktree status.'
  [[ -z "${status_text}" ]] || die 'G6 worktree has a visible change.'
  /usr/bin/git -C "${ROOT}" diff --quiet -- || die 'G6 worktree has an unstaged tracked change.'
  /usr/bin/git -C "${ROOT}" diff --cached --quiet -- || die 'G6 worktree has a staged tracked change.'
}

readonly PROCESS_SCOPE='Read-only point-in-time process-list observation on the authorized host; not a global or future-state proof.'
readonly -a PROCESS_CLASSES=(
  run002-wrapper legacy-m4-wrapper run002-activation-gate m4-runner cslc
  cs-python sdk-debug-shell cerebras-sdk-sif cerebras-simulator apptainer
)
readonly -a PROCESS_PATTERNS=(
  'commands_m4_sparse_multicast_run002[.]sh'
  'commands_m4_sparse_multicast[.]sh'
  'm4_run002_activation_gate[.]py'
  'run_m4_sparse_multicast[.]py'
  '(^|[[:space:]/])cslc([[:space:]]|$)'
  '(^|[[:space:]/])cs_python([[:space:]]|$)'
  '(^|[[:space:]/])sdk_debug_shell([[:space:]]|$)'
  'sdk-cbcore-[^[:space:]]*[.]sif'
  '(^|[[:space:]/])(cs_sim|simfab|fabric_simulator)([[:space:]]|$)'
  '(^|[[:space:]/])apptainer([[:space:]]|$)'
)
[[ "${#PROCESS_CLASSES[@]}" -eq "${#PROCESS_PATTERNS[@]}" ]] \
  || die 'Process class/pattern ledger lengths differ.'

process_census() {
  local phase="$1" record observed process_snapshot line index args
  local valid_rows=0
  local -a relevant=()
  record="${EVIDENCE}/records/process-census-${phase}.json"
  assert_absent "${record}"
  process_snapshot="$(/usr/bin/ps -ww -eo pid=,ppid=,args=)" \
    || die "Could not obtain ${phase} process census."
  while IFS= read -r line; do
    [[ -n "${line}" ]] || continue
    [[ "${line}" =~ ^[[:space:]]*([0-9]+)[[:space:]]+([0-9]+)[[:space:]]+(.+[^[:space:]])[[:space:]]*$ ]] \
      || die "Malformed process-census row at ${phase}."
    args="${BASH_REMATCH[3]}"
    [[ -n "${args//[[:space:]]/}" ]] || die "Empty process argv at ${phase}."
    valid_rows=$((valid_rows + 1))
    for index in "${!PROCESS_PATTERNS[@]}"; do
      if [[ "${args}" =~ ${PROCESS_PATTERNS[index]} ]]; then
        relevant+=("${PROCESS_CLASSES[index]}|${line}")
        break
      fi
    done
  done <<<"${process_snapshot}"
  [[ "${valid_rows}" -gt 0 ]] || die "Process census is empty at ${phase}."
  if [[ "${#relevant[@]}" -ne 0 ]]; then
    printf '%s\n' "${relevant[@]}" >"${EVIDENCE}/tmp/process-census-${phase}.relevant"
    die "Relevant process census is nonzero at ${phase}; evidence retained."
  fi
  observed="$(utc_now)" || die "Could not timestamp ${phase} process census."
  printf '{"observed_date_utc":"%s","observation_scope":"%s","command":"ps -ww -eo pid=,ppid=,args=","relevant_process_count":0,"relevant_processes":[]}\n' \
    "${observed}" "${PROCESS_SCOPE}" >"${record}"
}

readonly -a FOCUSED_TESTS=(
  'tests/test_experiment016_compiler_facts_v2.py'
  'tests/test_experiment006_m4_sparse_multicast.py'
  'tests/test_experiment006_m4_device_contract.py'
  'tests/test_experiment006_m4_csl_source.py'
  'tests/test_experiment006_m4_runner.py'
  'tests/test_experiment006_m4_wrapper.py'
  'tests/test_experiment006_m4_compile_audit.py'
  'tests/test_experiment006_m4_preregistration_amendment_1.py'
  'tests/test_experiment006_m4_preregistration_amendment_2.py'
  'tests/test_experiment006_m4_activation_gate.py'
  'tests/test_experiment006_m4_run001_failure_closure.py'
  'tests/test_experiment006_m4_preregistration_amendment_3.py'
  'tests/test_experiment006_m4_run002_activation_gate.py'
  'tests/test_experiment006_m4_run002_container_bind_repair_addendum.py'
  'tests/test_experiment006_m4_run002_q4_attempt002_failure_closure.py'
  'tests/test_experiment006_m4_run002_mount_denial_semantics_erratum.py'
  'tests/test_experiment006_m4_run002_q4_attempt003_failure_closure.py'
  'tests/test_experiment006_m4_run002_python_isolation_semantics_erratum.py'
  'tests/test_experiment006_m4_run002_wrapper.py'
)
[[ "${#FOCUSED_TESTS[@]}" -eq 19 ]] || die 'Focused test-module inventory is not exactly 19.'

# Refuse backdating before creating any qualification state.
STARTED_UTC="$(utc_now)" || die 'Could not observe an accepted UTC timestamp.'
readonly STARTED_UTC

[[ "$(/usr/bin/id -un)" == 'ubuntu' ]] || die 'Qualifier must run as ubuntu.'
[[ "$(/usr/bin/hostname)" == 'ip-172-31-47-234' ]] || die 'Authorized hostname differs.'
verify_file '/etc/machine-id' 33 \
  'b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968'
[[ "${#CS_PYTHON_LAUNCHER_STDERR_PREFIX}" -eq "${CS_PYTHON_LAUNCHER_STDERR_BYTES}" ]] \
  || die 'Frozen cs_python launcher stderr prefix byte count differs.'
[[ "$(printf '%s' "${CS_PYTHON_LAUNCHER_STDERR_PREFIX}" | /usr/bin/sha256sum | /usr/bin/awk '{print $1}')" == \
    "${CS_PYTHON_LAUNCHER_STDERR_SHA256}" ]] \
  || die 'Frozen cs_python launcher stderr prefix SHA-256 differs.'

verify_directory_mode "${PACKAGE}" 700
PACKAGE_MEMBER_LIST="$(/usr/bin/find "${PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate the attempt-004 package.'
readonly PACKAGE_MEMBER_LIST
[[ "${PACKAGE_MEMBER_LIST}" == $'m4-run002-q4-build-72a56bd5-v5.py\nm4-run002-q4-qualify-72a56bd5-attempt-004.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nm4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py\nverify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py' ]] || die 'Attempt-004 package inventory differs from the exact six-file contract.'
assert_regular_nonsymlink "${PACKAGE}/${QUALIFIER_NAME}"
SELF_CANON="$(/usr/bin/readlink -f -- "$0")" || die 'Could not resolve qualifier path.'
readonly SELF_CANON
[[ "${SELF_CANON}" == "${PACKAGE}/${QUALIFIER_NAME}" ]] || die 'Qualifier path is not the canonical attempt-004 package member.'
[[ "$(mode_file "${SELF_CANON}")" == '400' ]] || die 'Qualifier mode differs from 0400.'

[[ "${BUILDER_INPUT}" == /* ]] || die 'Builder path must be absolute.'
[[ "${BUILDER_SHA256}" =~ ^[0-9a-f]{64}$ ]] || die 'Builder SHA-256 argument is malformed.'
[[ "${BUILDER_BYTES}" =~ ^[1-9][0-9]*$ ]] || die 'Builder byte-size argument is malformed.'
[[ "${BUILDER_SHA256}" == "${EXPECTED_BUILDER_SHA256}" \
    && "${BUILDER_BYTES}" == "${EXPECTED_BUILDER_BYTES}" ]] \
  || die 'Builder argv identity is not the qualifier-frozen builder identity.'
assert_regular_nonsymlink "${BUILDER_INPUT}"
BUILDER_CANON="$(/usr/bin/readlink -f -- "${BUILDER_INPUT}")" \
  || die 'Could not resolve builder path.'
readonly BUILDER_CANON
[[ "${BUILDER_CANON}" == "${BUILDER_INPUT}" ]] \
  || die 'Builder path must already be canonical and contain no symlink.'
[[ "${BUILDER_CANON}" == "${PACKAGE}/${BUILDER_NAME}" ]] || die 'Builder is not the canonical attempt-004 package member.'
verify_file "${BUILDER_CANON}" "${EXPECTED_BUILDER_BYTES}" "${EXPECTED_BUILDER_SHA256}"
[[ "$(mode_file "${BUILDER_CANON}")" == '400' ]] || die 'Builder mode differs from 0400.'

verify_file "${ATTEMPT002_PACKAGE_CLOSURE}" 26816 '133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48'
[[ "$(mode_file "${ATTEMPT002_PACKAGE_CLOSURE}")" == '400' ]] || die 'Standalone attempt-002 failure closure mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT002_PACKAGE_CLOSURE}")" == "${ATTEMPT002_PACKAGE_CLOSURE}" ]] || die 'Standalone attempt-002 failure closure path is not canonical.'
verify_file "${ATTEMPT002_PACKAGE_VERIFIER_V2}" 6400 '086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e'
[[ "$(mode_file "${ATTEMPT002_PACKAGE_VERIFIER_V2}")" == '400' ]] || die 'Standalone attempt-002 failure verifier-v2 mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT002_PACKAGE_VERIFIER_V2}")" == "${ATTEMPT002_PACKAGE_VERIFIER_V2}" ]] || die 'Standalone attempt-002 failure verifier-v2 path is not canonical.'
verify_file "${ATTEMPT003_PACKAGE_CLOSURE}" 17802 '68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1'
[[ "$(mode_file "${ATTEMPT003_PACKAGE_CLOSURE}")" == '400' ]] || die 'Standalone attempt-003 failure closure mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT003_PACKAGE_CLOSURE}")" == "${ATTEMPT003_PACKAGE_CLOSURE}" ]] || die 'Standalone attempt-003 failure closure path is not canonical.'
verify_file "${ATTEMPT003_PACKAGE_VERIFIER}" 16408 '095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0'
[[ "$(mode_file "${ATTEMPT003_PACKAGE_VERIFIER}")" == '400' ]] || die 'Standalone attempt-003 failure verifier mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT003_PACKAGE_VERIFIER}")" == "${ATTEMPT003_PACKAGE_VERIFIER}" ]] || die 'Standalone attempt-003 failure verifier path is not canonical.'

assert_absent "${ROOT}"
assert_absent "${SCRATCH}"
assert_absent "${UNBOUND_CONTROL}"
assert_absent "${Q4_OUTPUT}"
assert_absent "${RUN002_CLAIM}"
assert_absent "${RUN002_RESULTS}"

# Authenticate and preserve all prior Q4 attempt state before creating any
# attempt-004 namespace.
verify_directory_mode "${PRIOR_ATTEMPT002_PACKAGE}" 700
PRIOR_PACKAGE_MEMBER_LIST="$(/usr/bin/find "${PRIOR_ATTEMPT002_PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-002 package.'
readonly PRIOR_PACKAGE_MEMBER_LIST
[[ "${PRIOR_PACKAGE_MEMBER_LIST}" == $'m4-run002-q4-qualify-3d3a78f4-attempt-002-v2.sh\nverify-wafer-qeq-m4-q4-attempt001-failure-closure-v1.py\nwafer-qeq-m4-q4-attempt001-failure-closure-v1.json' ]] || die 'Preserved attempt-002 package inventory differs.'
verify_file "${PRIOR_ATTEMPT002_QUALIFIER}" 48012 '1eb3666d8d0468901abea9aa0595e3bc7a832665847256b4df92cf08c4c19756'
[[ "$(mode_file "${PRIOR_ATTEMPT002_QUALIFIER}")" == '400' ]] || die 'Preserved attempt-002 qualifier mode differs from 0400.'
verify_file "${ATTEMPT001_FAILURE_CLOSURE}" 10395 \
  '25c2a08daad3052a1874b8e96ff3b73ff38c825b040c97154894b1a36780671a'
[[ "$(mode_file "${ATTEMPT001_FAILURE_CLOSURE}")" == '400' ]] \
  || die 'Attempt-001 failure closure mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT001_FAILURE_CLOSURE}")" == "${ATTEMPT001_FAILURE_CLOSURE}" ]] \
  || die 'Attempt-001 failure closure path is not canonical.'

verify_file "${ATTEMPT001_FAILURE_VERIFIER}" 4208 \
  '6baedbaa351a583a2e93b6e4c779a58d262720b0ed0af3a252b1e3a10754bb5e'
[[ "$(mode_file "${ATTEMPT001_FAILURE_VERIFIER}")" == '400' ]] \
  || die 'Attempt-001 failure-closure verifier mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT001_FAILURE_VERIFIER}")" == "${ATTEMPT001_FAILURE_VERIFIER}" ]] \
  || die 'Attempt-001 failure-closure verifier path is not canonical.'
verify_directory_mode "${PRIOR_ATTEMPT003_PACKAGE}" 700
PRIOR_ATTEMPT003_PACKAGE_MEMBER_LIST="$(/usr/bin/find "${PRIOR_ATTEMPT003_PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-003 package.'
readonly PRIOR_ATTEMPT003_PACKAGE_MEMBER_LIST
[[ "${PRIOR_ATTEMPT003_PACKAGE_MEMBER_LIST}" == $'m4-run002-q4-build-98b8805b-v4.py\nm4-run002-q4-qualify-98b8805b-attempt-003.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure.py' ]] || die 'Preserved attempt-003 package inventory differs.'
verify_file "${PRIOR_ATTEMPT003_QUALIFIER}" 57876 '863b3a4efb5c0cfa151f2f7276e19d94be02b61bd4097d7f907afcae84c9163b'
verify_file "${PRIOR_ATTEMPT003_BUILDER}" 70408 '512f3fefd5d52947f62f60282c5fc7abf37aa516c73d18acf830cdace762aefd'
verify_file "${PRIOR_ATTEMPT003_PACKAGE_CLOSURE}" 26816 '133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48'
verify_file "${PRIOR_ATTEMPT003_PACKAGE_VERIFIER}" 33541 'a17b9c28e8b7d92ab1d34994d5374b28d2d444485f219a59ef76f9a9acd55e2e'
for preserved_attempt003_member in \
  "${PRIOR_ATTEMPT003_QUALIFIER}" "${PRIOR_ATTEMPT003_BUILDER}" \
  "${PRIOR_ATTEMPT003_PACKAGE_CLOSURE}" "${PRIOR_ATTEMPT003_PACKAGE_VERIFIER}"; do
  [[ "$(mode_file "${preserved_attempt003_member}")" == '400' ]] \
    || die "Preserved attempt-003 package member mode differs from 0400: ${preserved_attempt003_member}"
done
verify_directory_mode "${PRIOR_ATTEMPT001_ROOT}" 700
verify_directory_mode "${PRIOR_ATTEMPT001_SCRATCH}" 700
verify_directory_mode "${PRIOR_ATTEMPT002_ROOT}" 700
verify_directory_mode "${PRIOR_ATTEMPT002_SCRATCH}" 700
verify_directory_mode "${PRIOR_ATTEMPT003_ROOT}" 700
verify_directory_mode "${PRIOR_ATTEMPT003_SCRATCH}" 700
verify_directory_mode "${PRIOR_ATTEMPT003_EVIDENCE}" 700
assert_absent "${PRIOR_ATTEMPT001_ROOT}/${Q4_V2_REL}"
assert_absent "${PRIOR_ATTEMPT002_ROOT}/${Q4_V2_REL}"
assert_absent "${PRIOR_ATTEMPT003_ROOT}/${Q4_V2_REL}"
assert_absent "${PRIOR_ATTEMPT001_ROOT}/${Q4_REL}"
assert_absent "${PRIOR_ATTEMPT002_ROOT}/${Q4_REL}"
assert_absent "${PRIOR_ATTEMPT003_ROOT}/${Q4_REL}"
assert_absent "${PRIOR_ATTEMPT001_ROOT}/results/m4-v2-run-002"
assert_absent "${PRIOR_ATTEMPT002_ROOT}/results/m4-v2-run-002"
assert_absent "${PRIOR_ATTEMPT003_ROOT}/results/m4-v2-run-002"
assert_absent "${CANONICAL_SOURCE_ROOT}/${Q4_V2_REL}"
assert_absent "${CANONICAL_SOURCE_ROOT}/${Q4_REL}"
assert_absent "${CANONICAL_SOURCE_ROOT}/results/m4-v2-run-002"
assert_absent "${PRIOR_ATTEMPT003_UNBOUND_CONTROL}"
verify_file "${PRIOR_UNBOUND_CONTROL}" 37 'fc5caf87f2672458ec28f452cee8247ab52abd1235dc365ad22267836ddf646f'
[[ "$(mode_file "${PRIOR_UNBOUND_CONTROL}")" == '600' ]] || die 'Preserved prior unbound-control mode differs from 0600.'

[[ ! -L "${LOCK}" ]] || die 'Simulator lock path is a symlink.'
if [[ ! -e "${LOCK}" ]]; then : >"${LOCK}" || die 'Could not exclusively create simulator lock file.'; fi
[[ -f "${LOCK}" && ! -L "${LOCK}" ]] || die 'Simulator lock is not a regular non-symlink file.'
exec 9>>"${LOCK}"
[[ "$(/usr/bin/stat -Lc '%d:%i' /proc/$$/fd/9)" == "$(/usr/bin/stat -Lc '%d:%i' -- "${LOCK}")" ]] \
  || die 'Simulator lock descriptor/path identity differs.'
/usr/bin/flock -n 9 || die 'Simulator lock is already held.'

verify_sha_only "${SIF}" '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
verify_sha_only "${CS_PYTHON}" '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
verify_sha_only "${CSLC}" 'e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3'
verify_sha_only "${SDK_DEBUG_SHELL}" 'd6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9'
[[ -x "${CS_PYTHON}" ]] || die 'Authenticated cs_python is not executable.'

verify_file "${BUNDLE}" "${EXPECTED_BUNDLE_BYTES}" "${EXPECTED_BUNDLE_SHA256}"
[[ "$(/usr/bin/readlink -f -- "${BUNDLE}")" == "${BUNDLE}" ]] || die 'Bundle path is not canonical.'
[[ "$(mode_file "${BUNDLE}")" == '400' ]] || die 'G6 bundle mode differs from 0400.'
verify_file "${EXTERNAL_ARCHIVE}" 133120 \
  'e2ca2fe06d25cd78f8f3a507749c82eed14a72b4bdb7b6c34ba478dcbcc813c3'
verify_claim_state

verify_file "${DATASET_SOURCE}/manifest.json" 7098 \
  '2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b'
verify_file "${DATASET_SOURCE}/arrays.npz" 1485578 \
  '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83'
verify_file "${DATASET_SOURCE}/source-evidence.npz" 1746382 \
  '9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74'
DATASET_MEMBER_LIST="$(/usr/bin/find "${DATASET_SOURCE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
  || die 'Could not enumerate canonical dataset.'
readonly DATASET_MEMBER_LIST
[[ "${DATASET_MEMBER_LIST}" == $'arrays.npz\nmanifest.json\nsource-evidence.npz' ]] \
  || die 'Canonical dataset member set differs.'
verify_file "${GATE_E_SOURCE}" 30082067 \
  'd0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f'

/usr/bin/mkdir -m 700 -- "${SCRATCH}"
/usr/bin/mkdir -m 700 -- "${SCRATCH}/logs"
verify_directory_mode "${SCRATCH}" 700
verify_directory_mode "${SCRATCH}/logs" 700
readonly TMPDIR="${SCRATCH}"
export TMPDIR
run_scratch_logged clone 0 \
  /usr/bin/git clone --no-checkout --no-local --branch "${BRANCH}" -- "${BUNDLE}" "${ROOT}"
[[ -d "${ROOT}" && ! -L "${ROOT}" && "$(/usr/bin/readlink -f -- "${ROOT}")" == "${ROOT}" ]] \
  || die 'Fresh clone root identity differs.'
verify_directory_mode "${ROOT}" 700
run_scratch_logged bundle-verify 0 /usr/bin/git -C "${ROOT}" bundle verify "${BUNDLE}"
verify_file "${BUNDLE}" "${EXPECTED_BUNDLE_BYTES}" "${EXPECTED_BUNDLE_SHA256}"

/usr/bin/git -C "${ROOT}" config --local core.hooksPath /dev/null
/usr/bin/git -C "${ROOT}" config --local core.fsmonitor false
/usr/bin/git -C "${ROOT}" remote set-url origin "${REMOTE}"
/usr/bin/git -C "${ROOT}" checkout "${BRANCH}"
[[ "$(/usr/bin/git -C "${ROOT}" symbolic-ref -q HEAD)" == "refs/heads/${BRANCH}" ]] \
  || die 'Local branch symbolic HEAD differs.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD)" == "${G6}" ]] || die 'Local branch HEAD is not G6.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^{tree}')" == 'e7ac3eb1d16a63fbc6500f384fa2e69435459da1' ]] || die 'G6 source tree differs.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD^)" == "${G5}" ]] || die 'G6 parent is not G5.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD^^)" == "${G4R}" ]] || die 'G6 lineage does not contain G4R at depth two.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD^^^)" == "${G4}" ]] || die 'G6 lineage does not contain G4 at depth three.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD^^^^)" == "${G3}" ]] || die 'G6 lineage does not contain G3 at depth four.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD^^^^^)" == "${R}" ]] || die 'G6 lineage does not contain R at depth five.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD^^^^^^)" == "${F}" ]] || die 'G6 lineage does not contain F at depth six.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse "refs/remotes/origin/${BRANCH}")" == "${G6}" ]] \
  || die 'Bundle branch ref is not G6.'
[[ "$(/usr/bin/git -C "${ROOT}" config --get remote.origin.url)" == "${REMOTE}" ]] \
  || die 'Repository remote identity differs.'
assert_absent "${ROOT}/${Q4_V2_REL}"
assert_absent "${ROOT}/${Q4_REL}"

verify_file "${ROOT}/${Q4_ATTEMPT002_CLOSURE_REL}" 26816 '133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48'
verify_file "${ROOT}/${Q4_ATTEMPT002_VERIFIER_V2_REL}" 6400 '086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e'
verify_file "${ROOT}/${Q4_ATTEMPT003_CLOSURE_REL}" 17802 '68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1'
verify_file "${ROOT}/${Q4_ATTEMPT003_VERIFIER_REL}" 16408 '095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0'
/usr/bin/cmp -s -- "${ATTEMPT002_PACKAGE_CLOSURE}" "${ROOT}/${Q4_ATTEMPT002_CLOSURE_REL}" || die 'Standalone and tracked attempt-002 closures differ.'
/usr/bin/cmp -s -- "${ATTEMPT002_PACKAGE_VERIFIER_V2}" "${ROOT}/${Q4_ATTEMPT002_VERIFIER_V2_REL}" || die 'Standalone and tracked attempt-002 verifier-v2 files differ.'
/usr/bin/cmp -s -- "${ATTEMPT003_PACKAGE_CLOSURE}" "${ROOT}/${Q4_ATTEMPT003_CLOSURE_REL}" || die 'Standalone and tracked attempt-003 closures differ.'
/usr/bin/cmp -s -- "${ATTEMPT003_PACKAGE_VERIFIER}" "${ROOT}/${Q4_ATTEMPT003_VERIFIER_REL}" || die 'Standalone and tracked attempt-003 verifiers differ.'

assert_absent "${ROOT}/results"
assert_absent "${EVIDENCE}"
/usr/bin/mkdir -m 700 -- "${ROOT}/results"
[[ -d "${ROOT}/results" && ! -L "${ROOT}/results" \
    && "$(/usr/bin/readlink -f -- "${ROOT}/results")" == "${ROOT}/results" ]] \
  || die 'Fresh results parent identity differs.'
[[ "$(mode_file "${ROOT}/results")" == '700' ]] \
  || die 'Fresh results parent mode differs from 0700.'
/usr/bin/mkdir -m 700 -- "${EVIDENCE}"
/usr/bin/mkdir -m 700 -- "${EVIDENCE}/logs" "${EVIDENCE}/records" "${EVIDENCE}/tmp" "${EVIDENCE}/launch"

# Consume both tracked terminal closures exactly once, in order, before the
# mount probe or any other substantive qualification stage. The package copies
# were authenticated before namespace creation and compared byte-for-byte with
# these tracked G6 members above.
run_cs_logged q4-attempt002-failure-replay 0 \
  -I -B "${ROOT}/${Q4_ATTEMPT002_VERIFIER_V2_REL}" \
  --closure "${ROOT}/${Q4_ATTEMPT002_CLOSURE_REL}"
verify_file "${EVIDENCE}/logs/q4-attempt002-failure-replay.stdout" 506 '567bda62874d488ec63e649bff3d1983788bd5dd3f2df04f020a8b4d750c8ad3'
verify_file "${EVIDENCE}/logs/q4-attempt002-failure-replay.stderr" 0 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
verify_file "${EVIDENCE}/logs/q4-attempt002-failure-replay.launcher-stderr" 175 'e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e'
verify_file "${EVIDENCE}/logs/q4-attempt002-failure-replay.exit-status" 2 '9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa'
run_cs_logged q4-attempt003-failure-replay 0 \
  -I -B "${ROOT}/${Q4_ATTEMPT003_VERIFIER_REL}" \
  --closure "${ROOT}/${Q4_ATTEMPT003_CLOSURE_REL}"
verify_file "${EVIDENCE}/logs/q4-attempt003-failure-replay.stdout" 586 '39499b22352d1ef77fd89d3e64f416cb1df830b729afdd02695368580c8aa0c1'
verify_file "${EVIDENCE}/logs/q4-attempt003-failure-replay.stderr" 0 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
verify_file "${EVIDENCE}/logs/q4-attempt003-failure-replay.launcher-stderr" 175 'e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e'
verify_file "${EVIDENCE}/logs/q4-attempt003-failure-replay.exit-status" 2 '9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa'

printf '%s\n' 'waferqeq-q4-unbound-control-72a56bd5' >"${UNBOUND_CONTROL}"
verify_file "${UNBOUND_CONTROL}" 37 \
  'c42773c34277209279f94264d7517e9f3ba1dec815732e8f32faacbcef6cb112'
[[ "$(mode_file "${UNBOUND_CONTROL}")" == '600' ]] || die 'Unbound control mode differs.'

assert_absent "${STAGED_BUILDER}"
/usr/bin/cp --no-clobber -- "${BUILDER_CANON}" "${STAGED_BUILDER}"
/usr/bin/chmod 400 -- "${STAGED_BUILDER}"
verify_file "${STAGED_BUILDER}" "${EXPECTED_BUILDER_BYTES}" "${EXPECTED_BUILDER_SHA256}"
[[ "$(mode_file "${STAGED_BUILDER}")" == '400' ]] || die 'Staged builder mode differs.'

/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status --no-renames -r "${G5}" "${G6}" \
  >"${EVIDENCE}/tmp/g6-changes.actual"
printf '%s\n' \
  $'A\texperiments/006_cho105_sparse_wse/M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_2026-08-17.md' \
  $'M\texperiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh' \
  $'M\texperiments/006_cho105_sparse_wse/m4_run002_activation_gate.py' \
  $'A\tprovenance/m4/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json' \
  $'M\ttests/test_experiment006_m4_run002_activation_gate.py' \
  $'A\ttests/test_experiment006_m4_run002_python_isolation_semantics_erratum.py' \
  $'M\ttests/test_experiment006_m4_run002_q4_attempt002_failure_closure.py' \
  $'A\ttests/test_experiment006_m4_run002_q4_attempt003_failure_closure.py' \
  $'M\ttests/test_experiment006_m4_run002_wrapper.py' \
  $'A\ttools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py' \
  $'A\ttools/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py' \
  >"${EVIDENCE}/tmp/g6-changes.expected"
/usr/bin/cmp -s -- "${EVIDENCE}/tmp/g6-changes.expected" "${EVIDENCE}/tmp/g6-changes.actual" || die 'G6 diff is not the exact eleven-file governance allowlist.'

/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status --no-renames -r "${G4R}" "${G5}" \
  >"${EVIDENCE}/tmp/g5-changes.actual"
printf '%s\n' \
  $'A\texperiments/006_cho105_sparse_wse/M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_2026-08-17.md' \
  $'M\texperiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh' \
  $'M\texperiments/006_cho105_sparse_wse/m4_run002_activation_gate.py' \
  $'A\tprovenance/m4/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json' \
  $'M\ttests/test_experiment006_m4_run002_activation_gate.py' \
  $'A\ttests/test_experiment006_m4_run002_mount_denial_semantics_erratum.py' \
  $'A\ttests/test_experiment006_m4_run002_q4_attempt002_failure_closure.py' \
  $'M\ttests/test_experiment006_m4_run002_wrapper.py' \
  $'A\ttools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py' \
  >"${EVIDENCE}/tmp/g5-changes.expected"
/usr/bin/cmp -s -- "${EVIDENCE}/tmp/g5-changes.expected" "${EVIDENCE}/tmp/g5-changes.actual" || die 'G5 diff is not the exact nine-file governance allowlist.'

/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status --no-renames -r "${G4}" "${G4R}" \
  >"${EVIDENCE}/tmp/g4r-changes.actual"
printf '%s\n' \
  $'M\texperiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh' \
  $'M\texperiments/006_cho105_sparse_wse/m4_run002_activation_gate.py' \
  $'M\ttests/test_experiment006_m4_run002_activation_gate.py' \
  $'M\ttests/test_experiment006_m4_run002_wrapper.py' \
  >"${EVIDENCE}/tmp/g4r-changes.expected"
/usr/bin/cmp -s -- "${EVIDENCE}/tmp/g4r-changes.expected" "${EVIDENCE}/tmp/g4r-changes.actual" \
  || die 'G4R diff is not the exact four-file modification allowlist.'

/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status --no-renames -r "${G3}" "${G4}" \
  >"${EVIDENCE}/tmp/g4-changes.actual"
printf '%s\n' \
  $'A\texperiments/006_cho105_sparse_wse/M4_RUN002_CONTAINER_BIND_REPAIR_ADDENDUM_2026-08-17.md' \
  $'M\texperiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh' \
  $'M\texperiments/006_cho105_sparse_wse/m4_run002_activation_gate.py' \
  $'A\tprovenance/m4/m4_run002_q3_attempt001_failure_closure_v1.json' \
  $'M\ttests/test_experiment006_m4_run002_activation_gate.py' \
  $'A\ttests/test_experiment006_m4_run002_container_bind_repair_addendum.py' \
  $'M\ttests/test_experiment006_m4_run002_wrapper.py' \
  >"${EVIDENCE}/tmp/g4-changes.expected"
/usr/bin/cmp -s -- "${EVIDENCE}/tmp/g4-changes.expected" "${EVIDENCE}/tmp/g4-changes.actual" \
  || die 'G4 diff is not the exact seven-file repair allowlist.'

verify_file "${ROOT}/${AMENDMENT_REL}" 8468 \
  '29b8daccb1bc9ea9883016402b51aaa0362c36a0ae909bab5bbbed79b3a3f327'
verify_file "${ROOT}/${RECEIPT_REL}" 5986 \
  'e01a2e59b828294a5ffd72eef956bc2831d8a171a347775df48e358f7c27eb08'
verify_file "${ROOT}/${A2_RECEIPT_REL}" 3393 \
  '93e579793a39d7fb49d89ade73caf9b6029db49c75c2e48273d25c0116d2be5b'
verify_file "${ROOT}/${CLOSURE_REL}" 11482 \
  '881587d63b9992c04e4d7f8c51e12d78a595c1cb110cd56462556fc5eddc60c2'
verify_file "${ROOT}/${ARCHIVE_MANIFEST_REL}" 9179 \
  'fc18d9ac472bd15c23d020f5780aa1e3c91e793dd912627dc93e56e511930c9f'
verify_file "${ROOT}/${FAILURE_VERIFIER_REL}" 37580 \
  '974f9e6d096bf70f54ec023a1bc528d9bd27fbfaeb0fce788aad7c50f69976e2'
verify_file "${ROOT}/${ADDENDUM_REL}" 9912 \
  '9b4d04e98791089009b71361709f9ee55e0a463b9e885acc5f100c05e5e5eac9'
verify_file "${ROOT}/${ERRATUM_REL}" 7581 \
  'e4f5c4a33668b297fc9e6b593408b78ef159a2ce92f43380342afc148e689570'
verify_file "${ROOT}/${PYTHON_ISOLATION_ERRATUM_REL}" 7197 \
  '1ef81accbdb6dfd5d3f6fc0c41b10f8fd8064583697c34edefedf7412c977b15'
verify_file "${ROOT}/${Q3_CLOSURE_REL}" 9609 \
  'a23a399a7a5a57428455c0ea466e6d4c0e5a023cd010d0a057c797a44837d247'
verify_file "${ROOT}/${Q4_ATTEMPT002_CLOSURE_REL}" 26816 \
  '133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48'
verify_file "${ROOT}/${Q4_ATTEMPT002_VERIFIER_V1_REL}" 33541 \
  'a17b9c28e8b7d92ab1d34994d5374b28d2d444485f219a59ef76f9a9acd55e2e'
verify_file "${ROOT}/${Q4_ATTEMPT002_VERIFIER_V2_REL}" 6400 \
  '086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e'
verify_file "${ROOT}/${Q4_ATTEMPT003_CLOSURE_REL}" 17802 \
  '68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1'
verify_file "${ROOT}/${Q4_ATTEMPT003_VERIFIER_REL}" 16408 \
  '095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0'
verify_file "${ROOT}/${WRAPPER_REL}" 80912 \
  'd126d606ca6cce450004de20cd9a27f0af04d1cdff9eab53c3dbfc844443fb20'
verify_file "${ROOT}/${GATE_REL}" 74966 \
  'b2796a1a5c5808013932b13076ddc9ebdf13ab79a1139fe37581291dd4631a6c'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_activation_gate.py" 39889 \
  '490487ec70eeaeebd2ef651cc4225ab0ce5d74c42ff3259541a974699a8ed0f7'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_wrapper.py" 27521 \
  '4b5be6d6d33635566f21494d7d60c68c9085daecab54fb7bf30fc5dce4523189'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_container_bind_repair_addendum.py" 10295 \
  '80855e1bedc37e97638636b16da9a0bfbb9d19c07991b8d06db55845b20efab6'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_mount_denial_semantics_erratum.py" 7561 \
  '27234a740d4cd1b3702fdd23ed9526b30345f4397d61dea90c03c839d0d5368d'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_q4_attempt002_failure_closure.py" 17082 \
  'cd6800b53ca208b2ac1e3db13b1b998b28e171a74272cdcac3e337b215f57c05'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_q4_attempt003_failure_closure.py" 19014 \
  '392138b9baf4b2e30f1c3e792fd25fd20cd390070ad526a62d3b60e09cc2145e'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_python_isolation_semantics_erratum.py" 9463 \
  '2dda18a916be567abd68684786ca4e207e9831b5b1d8966a43c6a8052f237081'
verify_file "${ROOT}/tests/test_experiment006_m4_preregistration_amendment_3.py" 12790 \
  'e701b52b175532885b5285bc27369ec63faf6103be0c7a44ed4188fcff59ac5e'

verify_file "${ROOT}/${PE_REL}" 30800 \
  'c1b3459769d9c957c50512870174596e82235eb233b93c0bc5c4468d4541a2b2'
verify_file "${ROOT}/${LAYOUT_REL}" 4514 \
  'a825887cf87d51b223c9d55121822b899eeebfe4921d173c12e5e0996307e701'
verify_file "${ROOT}/${SCHEDULE_REL}" 32411 \
  '4134b11320440d42d345d795a17a2c145cf6e81930ac50633d7ef6c8c4851ac3'
verify_file "${ROOT}/${DEVICE_REL}" 14545 \
  '815f8872c1c3d26fe43e35ff665e4d861c30c8f03967e4439a87d3d5ff708d40'
verify_file "${ROOT}/${AUDIT_REL}" 32289 \
  'a5bc0f1c027c2bada987f1456240ce505854e8e0fe287edd43130811385f05a6'
verify_file "${ROOT}/${RUNNER_REL}" 54771 \
  'bd40980d4da2e767c9344878ef2b4b04bb96847b6325e11b389c3bd9d1b4878f'
verify_sha_only "${ROOT}/${HISTORICAL_WRAPPER_REL}" \
  'cbb4ea1ff148faa4c6733253137fb3655d89db325b0ecfb8e81a8dccaa4f15e5'

for revision in "${G3}" "${G4}" "${G4R}" "${G5}" "${G6}"; do
  [[ "$(/usr/bin/git -C "${ROOT}" show "${revision}:${RECEIPT_REL}" | /usr/bin/sha256sum | /usr/bin/awk '{print $1}')" == \
      'e01a2e59b828294a5ffd72eef956bc2831d8a171a347775df48e358f7c27eb08' ]] \
    || die "Inactive receipt changed at ${revision}."
  [[ "$(/usr/bin/git -C "${ROOT}" show "${revision}:${AMENDMENT_REL}" | /usr/bin/sha256sum | /usr/bin/awk '{print $1}')" == \
      '29b8daccb1bc9ea9883016402b51aaa0362c36a0ae909bab5bbbed79b3a3f327' ]] \
    || die "Amendment 3 changed at ${revision}."
done
for revision in "${G4}" "${G4R}" "${G5}" "${G6}"; do
  [[ "$(/usr/bin/git -C "${ROOT}" show "${revision}:${ADDENDUM_REL}" | /usr/bin/sha256sum | /usr/bin/awk '{print $1}')" == \
      '9b4d04e98791089009b71361709f9ee55e0a463b9e885acc5f100c05e5e5eac9' ]] \
    || die "Container-bind repair addendum changed at ${revision}."
done

/usr/bin/git -C "${ROOT}" show "${F}:${PE_REL}" >"${EVIDENCE}/tmp/pe-before.csl"
verify_file "${EVIDENCE}/tmp/pe-before.csl" 30728 \
  '5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012'
PACKED_INDEX_COUNT="$(/usr/bin/awk '{ count += gsub(/packed_index/, "&") } END { print count + 0 }' "${ROOT}/${PE_REL}")" \
  || die 'Could not count repaired identifiers.'
readonly PACKED_INDEX_COUNT
[[ "${PACKED_INDEX_COUNT}" == '12' ]] || die 'Repaired identifier count is not exactly 12.'
/usr/bin/sed 's/packed_index/packed/g' "${ROOT}/${PE_REL}" >"${EVIDENCE}/tmp/pe-reverse-normalized.csl"
verify_file "${EVIDENCE}/tmp/pe-reverse-normalized.csl" 30728 \
  '5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012'
/usr/bin/cmp -s -- "${EVIDENCE}/tmp/pe-before.csl" "${EVIDENCE}/tmp/pe-reverse-normalized.csl" \
  || die 'Reverse normalization does not reconstruct frozen pre-repair bytes.'

assert_git_clean

assert_absent "${DATASET_DEST}"
assert_absent "${GATE_E_DEST}"
/usr/bin/git -C "${ROOT}" check-ignore -q -- "${DATASET_REL}/manifest.json" \
  || die 'Dataset destination is not ignored by frozen G6.'
/usr/bin/git -C "${ROOT}" check-ignore -q -- "${GATE_E_REL}" \
  || die 'Gate-E destination is not ignored by frozen G6.'
/usr/bin/git -C "${ROOT}" check-ignore -q -- "results/m4-run002-q4-preactivation-72a56bd5-attempt-004/records/mount-probe.json" \
  || die 'Attempt-004 Q4 evidence destination is not ignored by frozen G6.'
/usr/bin/mkdir -p -- "${DATASET_DEST}" "$(/usr/bin/dirname -- "${GATE_E_DEST}")"
assert_absent "${DATASET_DEST}/manifest.json"
assert_absent "${DATASET_DEST}/arrays.npz"
assert_absent "${DATASET_DEST}/source-evidence.npz"
/usr/bin/cp --no-clobber -- "${DATASET_SOURCE}/manifest.json" "${DATASET_DEST}/manifest.json"
/usr/bin/cp --no-clobber -- "${DATASET_SOURCE}/arrays.npz" "${DATASET_DEST}/arrays.npz"
/usr/bin/cp --no-clobber -- "${DATASET_SOURCE}/source-evidence.npz" "${DATASET_DEST}/source-evidence.npz"
/usr/bin/cp --no-clobber -- "${GATE_E_SOURCE}" "${GATE_E_DEST}"
verify_file "${DATASET_DEST}/manifest.json" 7098 \
  '2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b'
verify_file "${DATASET_DEST}/arrays.npz" 1485578 \
  '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83'
verify_file "${DATASET_DEST}/source-evidence.npz" 1746382 \
  '9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74'
verify_file "${GATE_E_DEST}" 30082067 \
  'd0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f'
assert_git_clean

one_shot_observation() {
  local observed
  verify_claim_state
  observed="$(utc_now)" || die 'Could not timestamp one-shot state.'
  printf '{"observed_date_utc":"%s","observation_scope":"Read-only point-in-time filesystem observation on the authorized host; not a global or future-state proof.","run001_claim":{"members":[{"bytes":2653,"mode":"0400","name":"activation-gate-initial.json","sha256":"3e658c34489750a19863b3ab23cb954361eaad04b230f99f24e8e2f20a727992","symlink":false,"type":"regular"},{"bytes":196,"mode":"0400","name":"claim.txt","sha256":"6e05d336f8408dded17182d38b6287953a559347db5893e0accdbc4cd3e45346","symlink":false,"type":"regular"}],"mode":"0500","path":"/home/ubuntu/.waferqeq-m4-v2-run-001.claim","present":true,"symlink":false},"run002_claim":{"exists":false,"path":"/home/ubuntu/.waferqeq-m4-v2-run-002.claim","symlink":false},"run002_results_root":{"exists":false,"path":"results/m4-v2-run-002","symlink":false}}' "${observed}"
}

PRE_ONE_SHOT="$(one_shot_observation)" || die 'Could not capture pre-qualification one-shot state.'
readonly PRE_ONE_SHOT
process_census pre

cd -- "${ROOT}"
run_logged bash-syntax 0 /usr/bin/bash -n "${ROOT}/${WRAPPER_REL}"
[[ ! -s "${EVIDENCE}/logs/bash-syntax.stdout" && ! -s "${EVIDENCE}/logs/bash-syntax.stderr" ]] \
  || die 'Bash syntax qualification produced unexpected output.'

# Run the least-privilege bind probe before focused pytest, run-001 replay, or
# host-oracle work. Both required terminal-closure replays already passed once.
run_cs_logged mount-probe 0 \
  -I -B "${STAGED_BUILDER}" probe \
  --repo-root "${ROOT}" \
  --evidence-root "${EVIDENCE}" \
  --external-archive "${EXTERNAL_ARCHIVE}" \
  --run001-claim "${RUN001_CLAIM}" \
  --sdk-directory "${SDK_DIR}" \
  --unbound-control "${UNBOUND_CONTROL}" \
  --governance-commit "${G6}"
assert_regular_nonsymlink "${MOUNT_RECORD}"
assert_regular_nonsymlink "${QUALIFIED_OUTPUT}"
[[ "$(mode_file "${MOUNT_RECORD}")" == '600' \
    && "$(mode_file "${QUALIFIED_OUTPUT}")" == '600' ]] \
  || die 'Probe output modes differ from 0600.'
[[ ! -s "${EVIDENCE}/logs/mount-probe.stderr" ]] || die 'Mount probe wrote program stderr.'
MOUNT_BYTES="$(size_file "${MOUNT_RECORD}")" || die 'Could not size mount record.'
MOUNT_SHA="$(sha256_file "${MOUNT_RECORD}")" || die 'Could not hash mount record.'
PROBE_Q_BYTES="$(size_file "${QUALIFIED_OUTPUT}")" || die 'Could not size probe output.'
PROBE_Q_SHA="$(sha256_file "${QUALIFIED_OUTPUT}")" || die 'Could not hash probe output.'
readonly MOUNT_BYTES MOUNT_SHA PROBE_Q_BYTES PROBE_Q_SHA
printf -v EXPECTED_MOUNT_RESULT \
  'RESULT_JSON={"governance_commit":"%s","mount_record_bytes":%s,"mount_record_sha256":"%s","qualified_output_bytes":%s,"qualified_output_sha256":"%s","status":"mount-probe-created"}' \
  "${G6}" "${MOUNT_BYTES}" "${MOUNT_SHA}" "${PROBE_Q_BYTES}" "${PROBE_Q_SHA}"
readonly EXPECTED_MOUNT_RESULT
[[ "$(<"${EVIDENCE}/logs/mount-probe.stdout")" == "${EXPECTED_MOUNT_RESULT}" ]] \
  || die 'Mount probe RESULT_JSON differs from its exact frozen summary.'
/usr/bin/grep -Fq -- '"status":"container-bind-contract-passed"' "${MOUNT_RECORD}" \
  || die 'Mount record did not report the exact contract pass status.'
/usr/bin/grep -Fq -- '"schema":"waferqeq.m4-run002-q4-mount-evidence-v2"' "${MOUNT_RECORD}" || die 'Mount record schema is not ledger v2.'
/usr/bin/grep -Fq -- '"version":2' "${MOUNT_RECORD}" || die 'Mount record version is not 2.'
/usr/bin/grep -Fq -- '"container_bind_contract":{' "${MOUNT_RECORD}" || die 'Mount record lacks the exact container-bind ledger.'

pytest_argv=(-B -m pytest -q -p no:cacheprovider)
for test_relative in "${FOCUSED_TESTS[@]}"; do
  pytest_argv+=("${ROOT}/${test_relative}")
done
pytest_argv+=("--junitxml=${JUNIT}")
run_cs_logged pytest 0 "${pytest_argv[@]}"
assert_regular_nonsymlink "${JUNIT}"
[[ "$(mode_file "${JUNIT}")" == '600' ]] || die 'Focused JUnit mode differs from 0600.'

run_cs_logged junit-verify 0 \
  -B "${ROOT}/${AUDIT_REL}" --verify-junit "${JUNIT}"
[[ "$(<"${EVIDENCE}/logs/junit-verify.stdout")" == \
   'RESULT_JSON={"errors":0,"failures":0,"skipped":0,"tests":389}' ]] \
  || die 'Focused JUnit is not exactly 389/389 all-pass with zero skips.'
[[ ! -s "${EVIDENCE}/logs/junit-verify.stderr" ]] || die 'JUnit verifier wrote program stderr.'

run_cs_logged failure-replay 0 \
  -I -B "${ROOT}/${FAILURE_VERIFIER_REL}" \
  --closure "${ROOT}/${CLOSURE_REL}" \
  --manifest "${ROOT}/${ARCHIVE_MANIFEST_REL}" \
  --archive "${EXTERNAL_ARCHIVE}"
verify_file "${EVIDENCE}/logs/failure-replay.stdout" 613 \
  '60e1b613dfee17842c7de4acabd76fe36a7950de4098d5c968016c1a6bef6692'
verify_file "${EVIDENCE}/logs/failure-replay.stderr" 0 \
  'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'

run_cs_logged host-only 0 \
  -B "${ROOT}/${RUNNER_REL}" \
  --host-only --dataset-dir "${DATASET_DEST}" --timestep 0 \
  --output "${HOST_ONLY_RECORD}"
verify_file "${HOST_ONLY_RECORD}" 5994 \
  'aebba852a6abfe66feda7d845a207da0a217186cae2e7d3795481ddec3dabfce'
[[ ! -s "${EVIDENCE}/logs/host-only.stderr" ]] || die 'Host-only oracle wrote program stderr.'

run_cs_logged inactive-gate 1 \
  -I -B "${ROOT}/${GATE_REL}" \
  --receipt "${ROOT}/${RECEIPT_REL}" \
  --amendment "${ROOT}/${AMENDMENT_REL}" \
  --amendment-2-receipt "${ROOT}/${A2_RECEIPT_REL}" \
  --failure-closure "${ROOT}/${CLOSURE_REL}" \
  --archive-manifest "${ROOT}/${ARCHIVE_MANIFEST_REL}" \
  --preactivation-qualification "${Q4_OUTPUT}" \
  --repaired-pe "${ROOT}/${PE_REL}" \
  --container-bind-repair-addendum "${ROOT}/${ADDENDUM_REL}" \
  --q3-attempt001-failure-closure "${ROOT}/${Q3_CLOSURE_REL}" \
  --q4-attempt002-failure-closure "${ROOT}/${Q4_ATTEMPT002_CLOSURE_REL}" \
  --q4-attempt002-failure-verifier-v1 "${ROOT}/${Q4_ATTEMPT002_VERIFIER_V1_REL}" \
  --q4-attempt002-failure-verifier-v2 "${ROOT}/${Q4_ATTEMPT002_VERIFIER_V2_REL}" \
  --q4-attempt003-failure-closure "${ROOT}/${Q4_ATTEMPT003_CLOSURE_REL}" \
  --q4-attempt003-failure-verifier "${ROOT}/${Q4_ATTEMPT003_VERIFIER_REL}" \
  --mount-denial-semantics-erratum "${ROOT}/${ERRATUM_REL}" \
  --python-isolation-semantics-erratum "${ROOT}/${PYTHON_ISOLATION_ERRATUM_REL}"
[[ ! -s "${EVIDENCE}/logs/inactive-gate.stdout" ]] \
  || die 'Inactive activation gate unexpectedly wrote stdout.'
[[ "$(/usr/bin/grep -Fc -- 'ValueError: activation receipt is inactive' "${EVIDENCE}/logs/inactive-gate.stderr")" == '1' ]] \
  || die 'Inactive gate did not reject exactly once for the canonical reason.'

Q_BYTES="$(size_file "${QUALIFIED_OUTPUT}")" || die 'Could not size qualified-output probe.'
Q_SHA="$(sha256_file "${QUALIFIED_OUTPUT}")" || die 'Could not hash qualified-output probe.'
J_BYTES="$(size_file "${JUNIT}")" || die 'Could not size focused JUnit.'
J_SHA="$(sha256_file "${JUNIT}")" || die 'Could not hash focused JUnit.'
readonly Q_BYTES Q_SHA J_BYTES J_SHA
[[ "${Q_BYTES}" -gt 0 && "${J_BYTES}" -gt 0 ]] || die 'Persistence artifact is empty.'
assert_absent "${HOST_PARITY}"
printf '{"artifacts":{"focused_tests_junit":{"host_bytes":%s,"host_rehashed":true,"host_sha256":"%s","inside_bytes":%s,"inside_sha256":"%s","path":"results/m4-run002-q4-preactivation-72a56bd5-attempt-004/records/focused-tests.junit.xml","persisted":true},"qualified_output":{"host_bytes":%s,"host_rehashed":true,"host_sha256":"%s","inside_bytes":%s,"inside_sha256":"%s","path":"results/m4-run002-q4-preactivation-72a56bd5-attempt-004/records/qualified-output-probe.json","persisted":true}},"authority":{"compile_authorized":false,"fabric_simulator_execution_authorized":false,"materialization_authorized":false,"outcome_access_authorized":false,"physical_wse3_execution_authorized":false,"retained_timing_authorized":false},"both_persisted_and_host_rehashed":true,"claim_boundary":"Compiler-free qualification of repaired run-002 governance only; no CSL compile, simulator/runtime execution, timing, chemistry outcome, performance result, or physical WSE-3 observation.","governance_commit":"%s","schema":"waferqeq.m4-run002-q4-host-parity-v1","status":"repository-root-host-rehash-passed","version":1}\n' \
  "${J_BYTES}" "${J_SHA}" "${J_BYTES}" "${J_SHA}" \
  "${Q_BYTES}" "${Q_SHA}" "${Q_BYTES}" "${Q_SHA}" "${G6}" >"${HOST_PARITY}"
[[ "$(mode_file "${HOST_PARITY}")" == '600' ]] || die 'Host-parity record mode differs from 0600.'

# Re-authenticate every mutable host-side prerequisite before the post census
# and one-shot state capture. No Q4 record or run-002 state exists yet.
assert_absent "${Q4_OUTPUT}"
assert_git_clean
verify_claim_state
verify_file "${EXTERNAL_ARCHIVE}" 133120 \
  'e2ca2fe06d25cd78f8f3a507749c82eed14a72b4bdb7b6c34ba478dcbcc813c3'
verify_file "${DATASET_DEST}/manifest.json" 7098 \
  '2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b'
verify_file "${DATASET_DEST}/arrays.npz" 1485578 \
  '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83'
verify_file "${DATASET_DEST}/source-evidence.npz" 1746382 \
  '9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74'
verify_file "${GATE_E_DEST}" 30082067 \
  'd0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f'
verify_sha_only "${SIF}" '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
verify_sha_only "${CS_PYTHON}" '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
verify_sha_only "${CSLC}" 'e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3'
verify_sha_only "${SDK_DEBUG_SHELL}" 'd6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9'
verify_file "${BUNDLE}" "${EXPECTED_BUNDLE_BYTES}" "${EXPECTED_BUNDLE_SHA256}"
verify_file "${BUILDER_CANON}" "${EXPECTED_BUILDER_BYTES}" "${EXPECTED_BUILDER_SHA256}"
verify_file "${STAGED_BUILDER}" "${EXPECTED_BUILDER_BYTES}" "${EXPECTED_BUILDER_SHA256}"
verify_file "${UNBOUND_CONTROL}" 37 \
  'c42773c34277209279f94264d7517e9f3ba1dec815732e8f32faacbcef6cb112'

CACHE_ENTRY="$(/usr/bin/find "${ROOT}" -type d -name __pycache__ -print -quit)" \
  || die 'Could not inspect Python cache state.'
readonly CACHE_ENTRY
[[ -z "${CACHE_ENTRY}" ]] || die "Python cache directory unexpectedly exists: ${CACHE_ENTRY}"
utc_now >"${EVIDENCE}/tmp/pre-builder-utc.txt"
process_census post
POST_ONE_SHOT="$(one_shot_observation)" || die 'Could not capture post-qualification one-shot state.'
readonly POST_ONE_SHOT

assert_absent "${ONE_SHOT_RECORD}"
printf '{"authority":{"compile_authorized":false,"fabric_simulator_execution_authorized":false,"materialization_authorized":false,"outcome_access_authorized":false,"physical_wse3_execution_authorized":false,"retained_timing_authorized":false},"claim_boundary":"Compiler-free qualification of repaired run-002 governance only; no CSL compile, simulator/runtime execution, timing, chemistry outcome, performance result, or physical WSE-3 observation.","governance_commit":"%s","observations":{"post":%s,"pre":%s},"schema":"waferqeq.m4-run002-q4-host-one-shot-state-v1","simulator_lock":{"held_exclusively":true,"path":"/tmp/waferqeq-wse3-fabric-simulator.lock"},"status":"host-one-shot-state-passed","version":1}\n' \
  "${G6}" "${POST_ONE_SHOT}" "${PRE_ONE_SHOT}" >"${ONE_SHOT_RECORD}"
[[ "$(mode_file "${ONE_SHOT_RECORD}")" == '600' ]] || die 'Host one-shot record mode differs from 0600.'

EVIDENCE_TMP_INVENTORY="$(/usr/bin/find "${EVIDENCE}/tmp" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
  || die 'Could not inspect evidence/tmp inventory.'
readonly EVIDENCE_TMP_INVENTORY
[[ "${EVIDENCE_TMP_INVENTORY}" == \
   $'g4-changes.actual\ng4-changes.expected\ng4r-changes.actual\ng4r-changes.expected\ng5-changes.actual\ng5-changes.expected\ng6-changes.actual\ng6-changes.expected\npe-before.csl\npe-reverse-normalized.csl\npre-builder-utc.txt' ]] \
  || die 'Evidence tmp inventory differs from the exact eleven-file contract.'

# These checks bracket the only final builder invocation. The held lock,
# consumed run-001 claim, fresh run-002 claim, and fresh run-002 results state
# must remain unchanged immediately before and after it.
verify_claim_state
assert_absent "${ROOT}/${Q4_V2_REL}"
assert_absent "${Q4_OUTPUT}"
run_cs_logged q4-builder 0 \
  -I -B "${STAGED_BUILDER}" build \
  --repo-root "${ROOT}" \
  --evidence-root "${EVIDENCE}" \
  --output "${Q4_REL}" \
  --governance-commit "${G6}"
verify_claim_state
verify_file "${BUILDER_CANON}" "${EXPECTED_BUILDER_BYTES}" "${EXPECTED_BUILDER_SHA256}"
verify_file "${STAGED_BUILDER}" "${EXPECTED_BUILDER_BYTES}" "${EXPECTED_BUILDER_SHA256}"

assert_regular_nonsymlink "${Q4_OUTPUT}"
Q4_BYTES="$(size_file "${Q4_OUTPUT}")" || die 'Could not size Q4 output.'
Q4_SHA256="$(sha256_file "${Q4_OUTPUT}")" || die 'Could not hash Q4 output.'
readonly Q4_BYTES Q4_SHA256
[[ "$(mode_file "${Q4_OUTPUT}")" == '600' ]] || die 'Q4 output mode is not 0600.'
[[ "$(/usr/bin/readlink -f -- "${Q4_OUTPUT}")" == "${Q4_OUTPUT}" ]] || die 'Q4 output path is not canonical.'
/usr/bin/grep -Fq -- '"schema":"waferqeq.m4-sparse-multicast-run002-preactivation-qualification"' "${Q4_OUTPUT}" \
  || die 'Q4 output schema marker differs.'
/usr/bin/grep -Fq -- '"version":3' "${Q4_OUTPUT}" || die 'Q4 output version marker differs.'
/usr/bin/grep -Fq -- '"status":"compiler-free-run002-preactivation-passed"' "${Q4_OUTPUT}" \
  || die 'Q4 output status marker differs.'
[[ ! -s "${EVIDENCE}/logs/q4-builder.stderr" ]] || die 'Q4 builder wrote program stderr.'

printf -v EXPECTED_BUILDER_RESULT \
  'RESULT_JSON={"bytes":%s,"compiler_invoked":false,"governance_commit":"%s","path":"%s","physical_wse3_invoked":false,"sha256":"%s","simulator_or_runtime_invoked":false,"status":"created","tests":389}' \
  "${Q4_BYTES}" "${G6}" "${Q4_REL}" "${Q4_SHA256}"
readonly EXPECTED_BUILDER_RESULT
[[ "$(<"${EVIDENCE}/logs/q4-builder.stdout")" == "${EXPECTED_BUILDER_RESULT}" ]] \
  || die 'Q4 builder RESULT_JSON does not exactly bind the created Q4.'

POST_STATUS="$(/usr/bin/git -C "${ROOT}" status --porcelain=v1 --untracked-files=all)" \
  || die 'Could not inspect final Git status.'
readonly POST_STATUS
[[ "${POST_STATUS}" == "?? ${Q4_REL}" ]] \
  || die 'Builder changed something other than the one untracked Q4 record.'
/usr/bin/git -C "${ROOT}" diff --quiet -- || die 'Builder changed tracked worktree bytes.'
/usr/bin/git -C "${ROOT}" diff --cached --quiet -- || die 'Builder staged a tracked change.'
POST_CACHE_ENTRY="$(/usr/bin/find "${ROOT}" -type d -name __pycache__ -print -quit)" \
  || die 'Could not inspect final Python cache state.'
readonly POST_CACHE_ENTRY
[[ -z "${POST_CACHE_ENTRY}" ]] || die "Builder created a Python cache directory: ${POST_CACHE_ENTRY}"

FINAL_ONE_SHOT="$(one_shot_observation)" || die 'Could not capture final host one-shot state.'
readonly FINAL_ONE_SHOT
printf '{"observation":%s,"scope":"post-Q4-builder retained host closure; outside the Q4 record"}\n' \
  "${FINAL_ONE_SHOT}" >"${SCRATCH}/post-builder-one-shot-state.json"

printf 'QUALIFICATION_COMPLETE root=%s evidence=%s q4_bytes=%s q4_sha256=%s\n' \
  "${ROOT}" "${EVIDENCE}" "${Q4_BYTES}" "${Q4_SHA256}"
