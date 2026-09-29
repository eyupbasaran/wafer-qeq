#!/bin/bash

# Compiler-free Q3 qualification for the frozen M4 run-002 governance commit.
# This script must never invoke the run-002 wrapper, cslc, sdk_debug_shell,
# a Cerebras simulator/runtime, or physical WSE-3 execution.
# REQUIRED LAUNCH PREFIX (no substitutions):
# /usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin /usr/bin/bash --noprofile --norc

set -Eeuo pipefail
set -o noclobber
umask 077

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
    APPTAINERENV_*|SINGULARITYENV_*|BASH_FUNC_*|GIT_*|PYTHON*|PYTEST*|LD_*|SHELLOPTS|BASHOPTS|BASH_XTRACEFD|PS4|PROMPT_COMMAND)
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
export APPTAINERENV_PYTHONDONTWRITEBYTECODE=1
export APPTAINERENV_PYTHONNOUSERSITE=1
export APPTAINERENV_PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
export GIT_CONFIG_NOSYSTEM=1
export GIT_CONFIG_GLOBAL=/dev/null
export GIT_ALLOW_PROTOCOL=file
export GIT_TERMINAL_PROMPT=0

readonly G3='33deff448d313e99e7e443aa8ea8cdb60d823c2a'
readonly R='aac03152703fc91c3d9af7e5cb2ff291289f10a6'
readonly F='c24ec9955f330a81c912a9005d00d938fe83898a'
readonly RUN001_ACTIVATION='478a8079a58af174afd9df70656c5badb7a4f3de'
readonly BRANCH='agent/m4-sparse-multicast-v2'
readonly REMOTE='https://github.com/eyupbasaran/wafer-qeq.git'
readonly G3_TAG='private-m4-v2-run002-governance-inactive-v1'

readonly BUNDLE='/home/ubuntu/wafer-qeq-m4-run002-g3-33deff44.bundle'
readonly ROOT='/home/ubuntu/wafer-qeq-m4-g3-33deff44-q3'
readonly EVIDENCE='/home/ubuntu/wafer-qeq-m4-q3-evidence-33deff44'
readonly SCRATCH='/home/ubuntu/wafer-qeq-m4-q3-scratch-33deff44'
readonly CANONICAL_SOURCE='/home/ubuntu/wafer-qeq-m4-active-478a8079'
readonly EXTERNAL_ARCHIVE='/home/ubuntu/wafer-qeq-m4-run-001-compile-failure-478a8079.tar'
readonly RUN001_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-001.claim'
readonly RUN002_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-002.claim'
readonly LOCK='/tmp/waferqeq-wse3-fabric-simulator.lock'

readonly SDK_DIR='/home/ubuntu/software/cerebras/sdk/cs_sdk'
readonly SIF="${SDK_DIR}/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
readonly CS_PYTHON="${SDK_DIR}/cs_python"
readonly CSLC="${SDK_DIR}/cslc"
readonly SDK_DEBUG_SHELL="${SDK_DIR}/sdk_debug_shell"
readonly CS_PYTHON_LAUNCHER_STDERR_PREFIX=$'\033[34m[INFO]\033[0m === Calling container-hosted python ===\n\033[34m[INFO]\033[0m Using SIF: /home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif\n'
readonly CS_PYTHON_LAUNCHER_STDERR_BYTES='175'
readonly CS_PYTHON_LAUNCHER_STDERR_SHA256='e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e'
[[ "${#CS_PYTHON_LAUNCHER_STDERR_PREFIX}" -eq \
    "${CS_PYTHON_LAUNCHER_STDERR_BYTES}" ]] \
  || die 'Frozen cs_python launcher stderr prefix byte count differs.'
[[ "$(printf '%s' "${CS_PYTHON_LAUNCHER_STDERR_PREFIX}" \
      | /usr/bin/sha256sum | /usr/bin/awk '{print $1}')" == \
    "${CS_PYTHON_LAUNCHER_STDERR_SHA256}" ]] \
  || die 'Frozen cs_python launcher stderr prefix SHA-256 differs.'

readonly BUILDER_INPUT="$1"
readonly BUILDER_SHA256="$2"
readonly BUILDER_BYTES="$3"
readonly EXPECTED_BUILDER_SHA256='fd3c79f1a76e2958ed8e3ea37edc779f4b29dce8bb2d4b47a1785b079cee7b8d'
readonly EXPECTED_BUILDER_BYTES='41384'

readonly SCRIPT_DIR_REL='experiments/006_cho105_sparse_wse'
readonly AMENDMENT_REL="${SCRIPT_DIR_REL}/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_3.md"
readonly WRAPPER_REL="${SCRIPT_DIR_REL}/commands_m4_sparse_multicast_run002.sh"
readonly HISTORICAL_WRAPPER_REL="${SCRIPT_DIR_REL}/commands_m4_sparse_multicast.sh"
readonly GATE_REL="${SCRIPT_DIR_REL}/m4_run002_activation_gate.py"
readonly PE_REL="${SCRIPT_DIR_REL}/pe_m4_sparse_multicast_v2.csl"
readonly AUDIT_REL="${SCRIPT_DIR_REL}/m4_compiled_v2_audit.py"
readonly RUNNER_REL="${SCRIPT_DIR_REL}/run_m4_sparse_multicast.py"
readonly RECEIPT_REL='provenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json'
readonly A2_RECEIPT_REL='provenance/protocol_freezes/m4_sparse_multicast_amendment_2_freeze_v1.json'
readonly CLOSURE_REL='provenance/m4/m4_v2_run001_failure_closure_v1.json'
readonly ARCHIVE_MANIFEST_REL='provenance/m4/run001-evidence/m4_v2_run001_failure_archive_manifest_v1.json'
readonly FAILURE_VERIFIER_REL='tools/verify_m4_v2_run001_failure_closure.py'
readonly Q3_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v1.json'
readonly DATASET_REL='data/generated/lammps-reaxff-cho105-exact-v1'
readonly GATE_E_REL='evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz'

readonly Q3_OUTPUT="${ROOT}/${Q3_REL}"
readonly DATASET_SOURCE="${CANONICAL_SOURCE}/${DATASET_REL}"
readonly DATASET_DEST="${ROOT}/${DATASET_REL}"
readonly GATE_E_SOURCE="${CANONICAL_SOURCE}/${GATE_E_REL}"
readonly GATE_E_DEST="${ROOT}/${GATE_E_REL}"
readonly RUN002_RESULTS="${ROOT}/results/m4-v2-run-002"

sha256_file() {
  /usr/bin/sha256sum -- "$1" | /usr/bin/awk '{print $1}'
}

size_file() {
  /usr/bin/stat -c '%s' -- "$1"
}

mode_file() {
  /usr/bin/stat -c '%a' -- "$1"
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

utc_now() {
  local observed
  observed="$(/usr/bin/date -u '+%Y-%m-%dT%H:%M:%SZ')"
  [[ "${observed}" =~ ^2026-08-(1[7-9]|2[0-9]|3[01])T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$ ]] \
    || die "Actual UTC is outside the frozen Q3 acceptance window: ${observed}"
  printf '%s\n' "${observed}"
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
  if "$@" >"${stdout_path}" 2>"${stderr_path}"; then
    status=0
  else
    status=$?
  fi
  printf '%s\n' "${status}" >"${status_path}"
  [[ "${status}" -eq "${expected_status}" ]] \
    || die "${label} exited ${status}; expected ${expected_status}"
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

  # These descriptors exclusively create and retain the raw launcher stream,
  # while exposing an empty program-stderr file to the in-process Q3 builder.
  exec {stdout_fd}>"${stdout_path}"
  exec {launcher_stderr_fd}>"${launcher_stderr_path}"
  exec {stderr_fd}>"${stderr_path}"
  stdout_identity="$(/usr/bin/stat -Lc '%d:%i' "/proc/$$/fd/${stdout_fd}")" \
    || die "Could not identify ${label} stdout descriptor."
  launcher_stderr_identity="$(
    /usr/bin/stat -Lc '%d:%i' "/proc/$$/fd/${launcher_stderr_fd}"
  )" || die "Could not identify ${label} launcher-stderr descriptor."
  stderr_identity="$(/usr/bin/stat -Lc '%d:%i' "/proc/$$/fd/${stderr_fd}")" \
    || die "Could not identify ${label} stderr descriptor."
  [[ "${stdout_identity}" == "$(/usr/bin/stat -Lc '%d:%i' -- "${stdout_path}")" \
      && "${launcher_stderr_identity}" == \
        "$(/usr/bin/stat -Lc '%d:%i' -- "${launcher_stderr_path}")" \
      && "${stderr_identity}" == "$(/usr/bin/stat -Lc '%d:%i' -- "${stderr_path}")" ]] \
    || die "${label} log descriptor/path identity differs before launch."

  if "$@" >&${stdout_fd} 2>&${launcher_stderr_fd}; then
    status=0
  else
    status=$?
  fi
  exec {stdout_fd}>&-
  exec {launcher_stderr_fd}>&-
  printf '%s\n' "${status}" >"${status_path}"

  assert_regular_nonsymlink "${stdout_path}"
  assert_regular_nonsymlink "${launcher_stderr_path}"
  assert_regular_nonsymlink "${stderr_path}"
  [[ "${stdout_identity}" == "$(/usr/bin/stat -Lc '%d:%i' -- "${stdout_path}")" \
      && "${launcher_stderr_identity}" == \
        "$(/usr/bin/stat -Lc '%d:%i' -- "${launcher_stderr_path}")" \
      && "${stderr_identity}" == "$(/usr/bin/stat -Lc '%d:%i' -- "${stderr_path}")" ]] \
    || die "${label} log descriptor/path identity differs after launch."
  [[ "$(size_file "${launcher_stderr_path}")" -ge \
      "${CS_PYTHON_LAUNCHER_STDERR_BYTES}" ]] \
    || die "${label} raw launcher stderr is shorter than the frozen banner."
  observed_prefix_sha="$(
    /usr/bin/head -c "${CS_PYTHON_LAUNCHER_STDERR_BYTES}" \
      -- "${launcher_stderr_path}" \
      | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
  )" || die "Could not authenticate ${label} launcher stderr prefix."
  [[ "${observed_prefix_sha}" == "${CS_PYTHON_LAUNCHER_STDERR_SHA256}" ]] \
    || die "${label} launcher stderr prefix differs from frozen cs_python."

  /usr/bin/tail -c "+$((CS_PYTHON_LAUNCHER_STDERR_BYTES + 1))" \
    -- "${launcher_stderr_path}" >&${stderr_fd}
  exec {stderr_fd}>&-
  [[ "${status}" -eq "${expected_status}" ]] \
    || die "${label} exited ${status}; expected ${expected_status}"
}

# Refuse backdating: this observes the VM's real UTC before creating any state.
STARTED_UTC="$(utc_now)" || die 'Could not observe an accepted UTC timestamp.'
readonly STARTED_UTC

[[ "$(/usr/bin/id -un)" == 'ubuntu' ]] || die 'Qualifier must run as ubuntu.'
[[ "${HOME-}" == '/home/ubuntu' && "${USER-}" == 'ubuntu' \
    && "${LOGNAME-}" == 'ubuntu' ]] \
  || die 'Qualifier requires the disclosed minimal HOME/USER/LOGNAME environment.'
[[ "$(/usr/bin/hostname)" == 'ip-172-31-47-234' ]] \
  || die 'Authorized hostname differs.'
verify_file '/etc/machine-id' 33 \
  'b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968'

[[ "${BUILDER_INPUT}" == /* ]] || die 'Builder path must be absolute.'
[[ "${BUILDER_SHA256}" =~ ^[0-9a-f]{64}$ ]] \
  || die 'Builder SHA-256 argument is malformed.'
[[ "${BUILDER_BYTES}" =~ ^[1-9][0-9]*$ ]] \
  || die 'Builder byte-size argument is malformed.'
[[ "${BUILDER_SHA256}" == "${EXPECTED_BUILDER_SHA256}" \
    && "${BUILDER_BYTES}" == "${EXPECTED_BUILDER_BYTES}" ]] \
  || die 'Builder argv identity is not the qualifier-frozen builder identity.'
assert_regular_nonsymlink "${BUILDER_INPUT}"
BUILDER_CANON="$(/usr/bin/readlink -f -- "${BUILDER_INPUT}")" \
  || die 'Could not resolve builder path.'
readonly BUILDER_CANON
[[ "${BUILDER_CANON}" == "${BUILDER_INPUT}" ]] \
  || die 'Builder path must already be canonical and contain no symlink.'
case "${BUILDER_CANON}" in
  "${ROOT}"/*|"${EVIDENCE}"/*) die 'Builder cannot reside in a fresh output root.' ;;
esac
verify_file "${BUILDER_CANON}" "${BUILDER_BYTES}" "${BUILDER_SHA256}"

assert_absent "${ROOT}"
assert_absent "${EVIDENCE}"
assert_absent "${SCRATCH}"
assert_absent "${Q3_OUTPUT}"
assert_absent "${RUN002_CLAIM}"
assert_absent "${RUN002_RESULTS}"

# Custody and qualification stages follow below; every created artifact is
# retained on failure and every write is exclusive under noclobber.

verify_sha_only() {
  local path="$1"
  local expected_sha="$2"
  assert_regular_nonsymlink "${path}"
  [[ "$(sha256_file "${path}")" == "${expected_sha}" ]] \
    || die "SHA-256 mismatch: ${path}"
}

verify_claim_state() {
  [[ -d "${RUN001_CLAIM}" && ! -L "${RUN001_CLAIM}" ]] \
    || die 'Consumed run-001 claim is missing or is a symlink.'
  [[ "$(mode_file "${RUN001_CLAIM}")" == '500' ]] \
    || die 'Run-001 claim directory mode differs.'
  local claim_entries=()
  mapfile -t claim_entries < <(
    /usr/bin/find "${RUN001_CLAIM}" -mindepth 1 -maxdepth 1 -printf '%f\n' \
      | /usr/bin/sort
  )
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

# Hold the shared Fabric Simulator lock for the entire qualification even
# though this script is forbidden to launch the simulator.
[[ ! -L "${LOCK}" ]] || die 'Simulator lock path is a symlink.'
if [[ ! -e "${LOCK}" ]]; then
  : >"${LOCK}" || die 'Could not exclusively create simulator lock file.'
fi
[[ -f "${LOCK}" && ! -L "${LOCK}" ]] \
  || die 'Simulator lock is not a regular non-symlink file.'
exec 9>>"${LOCK}"
[[ -f "${LOCK}" && ! -L "${LOCK}" ]] \
  || die 'Simulator lock changed type after descriptor open.'
[[ "$(/usr/bin/stat -Lc '%d:%i' /proc/$$/fd/9)" == \
   "$(/usr/bin/stat -Lc '%d:%i' -- "${LOCK}")" ]] \
  || die 'Simulator lock descriptor/path identity differs.'
/usr/bin/flock -n 9 || die 'Simulator lock is already held.'

verify_sha_only "${SIF}" \
  '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
verify_sha_only "${CS_PYTHON}" \
  '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
verify_sha_only "${CSLC}" \
  'e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3'
verify_sha_only "${SDK_DEBUG_SHELL}" \
  'd6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9'
[[ -x "${CS_PYTHON}" ]] || die 'Authenticated cs_python is not executable.'

assert_regular_nonsymlink "${BUNDLE}"
[[ "$(/usr/bin/readlink -f -- "${BUNDLE}")" == "${BUNDLE}" ]] \
  || die 'Bundle path is not canonical.'
BUNDLE_BYTES="$(size_file "${BUNDLE}")" || die 'Could not size bundle.'
BUNDLE_SHA256="$(sha256_file "${BUNDLE}")" || die 'Could not hash bundle.'
readonly BUNDLE_BYTES BUNDLE_SHA256
[[ "${BUNDLE_BYTES}" == '3478399' \
    && "${BUNDLE_SHA256}" == \
      '8c68114ee7942a34376a15dffb131b3d50f7c22cf810877e7fcab2a7ae648ed0' ]] \
  || die 'Uploaded G3 bundle identity differs from the frozen transfer.'

verify_file "${EXTERNAL_ARCHIVE}" 133120 \
  'e2ca2fe06d25cd78f8f3a507749c82eed14a72b4bdb7b6c34ba478dcbcc813c3'
verify_claim_state

[[ -d "${CANONICAL_SOURCE}" && ! -L "${CANONICAL_SOURCE}" ]] \
  || die 'Canonical source repository is missing or is a symlink.'
[[ "$(/usr/bin/readlink -f -- "${CANONICAL_SOURCE}")" == \
   "${CANONICAL_SOURCE}" ]] \
  || die 'Canonical source repository path differs.'
[[ "$(/usr/bin/git -C "${CANONICAL_SOURCE}" rev-parse HEAD)" == \
   "${RUN001_ACTIVATION}" ]] \
  || die 'Canonical source repository is not at frozen run-001 activation.'

verify_file "${DATASET_SOURCE}/manifest.json" 7098 \
  '2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b'
verify_file "${DATASET_SOURCE}/arrays.npz" 1485578 \
  '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83'
verify_file "${DATASET_SOURCE}/source-evidence.npz" 1746382 \
  '9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74'
DATASET_MEMBER_LIST="$(
  /usr/bin/find "${DATASET_SOURCE}" -mindepth 1 -maxdepth 1 -printf '%f\n' \
    | /usr/bin/sort
)" || die 'Could not enumerate canonical dataset.'
readonly DATASET_MEMBER_LIST
[[ "${DATASET_MEMBER_LIST}" == $'arrays.npz\nmanifest.json\nsource-evidence.npz' ]] \
  || die 'Canonical dataset member set differs.'
verify_file "${GATE_E_SOURCE}" 30082067 \
  'd0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f'

/usr/bin/mkdir -m 700 -- "${EVIDENCE}"
/usr/bin/mkdir -m 700 -- \
  "${EVIDENCE}/logs" "${EVIDENCE}/records" "${EVIDENCE}/tmp"
/usr/bin/mkdir -m 700 -- "${SCRATCH}"
[[ -d "${SCRATCH}" && ! -L "${SCRATCH}" \
    && "$(/usr/bin/readlink -f -- "${SCRATCH}")" == "${SCRATCH}" ]] \
  || die 'Fresh scratch root identity differs.'
readonly TMPDIR="${SCRATCH}"
export TMPDIR

run_logged clone 0 \
  /usr/bin/git clone --no-checkout --no-local --branch "${BRANCH}" \
    -- "${BUNDLE}" "${ROOT}"
[[ -d "${ROOT}" && ! -L "${ROOT}" \
    && "$(/usr/bin/readlink -f -- "${ROOT}")" == "${ROOT}" ]] \
  || die 'Fresh clone root identity differs.'
run_logged bundle-verify 0 \
  /usr/bin/git -C "${ROOT}" bundle verify "${BUNDLE}"
[[ "$(size_file "${BUNDLE}")" == "${BUNDLE_BYTES}" \
    && "$(sha256_file "${BUNDLE}")" == "${BUNDLE_SHA256}" ]] \
  || die 'Uploaded bundle changed during clone/verification.'

/usr/bin/git -C "${ROOT}" config --local core.hooksPath /dev/null
/usr/bin/git -C "${ROOT}" config --local core.fsmonitor false
/usr/bin/git -C "${ROOT}" remote set-url origin "${REMOTE}"
/usr/bin/git -C "${ROOT}" -c advice.detachedHead=false checkout --detach "${G3}"
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD)" == "${G3}" ]] \
  || die 'Detached checkout is not G3.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD^)" == "${R}" ]] \
  || die 'G3 parent is not the frozen source repair.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD^^)" == "${F}" ]] \
  || die 'G3 grandparent is not the frozen failure closure.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse "refs/remotes/origin/${BRANCH}")" == \
   "${G3}" ]] \
  || die 'Bundle branch ref is not G3.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse "${G3_TAG}^{commit}")" == "${G3}" ]] \
  || die 'Frozen G3 tag does not peel to G3.'
[[ "$(/usr/bin/git -C "${ROOT}" config --get remote.origin.url)" == \
   "${REMOTE}" ]] \
  || die 'Repository remote identity differs.'

assert_git_clean() {
  local status_text
  status_text="$(
    /usr/bin/git -C "${ROOT}" status --porcelain=v1 --untracked-files=all
  )" || die 'Could not inspect Git worktree status.'
  [[ -z "${status_text}" ]] || die 'G3 worktree has a visible change.'
  /usr/bin/git -C "${ROOT}" diff --quiet -- \
    || die 'G3 worktree has an unstaged tracked change.'
  /usr/bin/git -C "${ROOT}" diff --cached --quiet -- \
    || die 'G3 worktree has a staged tracked change.'
}

/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status \
  --no-renames -r "${R}" "${G3}" | /usr/bin/sort \
  >"${EVIDENCE}/tmp/g3-changes.actual"
printf '%s\n' \
  $'A\texperiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_3.md' \
  $'A\texperiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh' \
  $'A\texperiments/006_cho105_sparse_wse/m4_run002_activation_gate.py' \
  $'A\tprovenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json' \
  $'A\ttests/test_experiment006_m4_preregistration_amendment_3.py' \
  $'A\ttests/test_experiment006_m4_run002_activation_gate.py' \
  $'A\ttests/test_experiment006_m4_run002_wrapper.py' \
  | /usr/bin/sort >"${EVIDENCE}/tmp/g3-changes.expected"
/usr/bin/cmp -s -- \
  "${EVIDENCE}/tmp/g3-changes.expected" \
  "${EVIDENCE}/tmp/g3-changes.actual" \
  || die 'G3 diff is not the exact seven-file add-only allowlist.'

verify_file "${ROOT}/${AMENDMENT_REL}" 8468 \
  '29b8daccb1bc9ea9883016402b51aaa0362c36a0ae909bab5bbbed79b3a3f327'
verify_file "${ROOT}/${WRAPPER_REL}" 65702 \
  '4a327ff85d7439969a1f79294c2cd324375a21ef3a51a872ec6dc5e462d484c7'
verify_file "${ROOT}/${GATE_REL}" 51741 \
  'b74d16ba5f04fc61766009d0673ec4886e21d0519e80b468d4476ca3bc5d2c34'
verify_file "${ROOT}/${RECEIPT_REL}" 5986 \
  'e01a2e59b828294a5ffd72eef956bc2831d8a171a347775df48e358f7c27eb08'
verify_file "${ROOT}/tests/test_experiment006_m4_preregistration_amendment_3.py" 12790 \
  'e701b52b175532885b5285bc27369ec63faf6103be0c7a44ed4188fcff59ac5e'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_activation_gate.py" 24429 \
  '723c2e4b7e1d6c185b35c14543969ac48dc5f7637dbffa30da8cfe28885102fb'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_wrapper.py" 18649 \
  '61ab0868f6c04f0b0a0ceee44351a328f162ed1af0e4691b391ccd0688e3d68c'
verify_file "${ROOT}/${A2_RECEIPT_REL}" 3393 \
  '93e579793a39d7fb49d89ade73caf9b6029db49c75c2e48273d25c0116d2be5b'
verify_file "${ROOT}/${CLOSURE_REL}" 11482 \
  '881587d63b9992c04e4d7f8c51e12d78a595c1cb110cd56462556fc5eddc60c2'
verify_file "${ROOT}/${ARCHIVE_MANIFEST_REL}" 9179 \
  'fc18d9ac472bd15c23d020f5780aa1e3c91e793dd912627dc93e56e511930c9f'
verify_file "${ROOT}/${FAILURE_VERIFIER_REL}" 37580 \
  '974f9e6d096bf70f54ec023a1bc528d9bd27fbfaeb0fce788aad7c50f69976e2'
verify_file "${ROOT}/${PE_REL}" 30800 \
  'c1b3459769d9c957c50512870174596e82235eb233b93c0bc5c4468d4541a2b2'
verify_sha_only "${ROOT}/${HISTORICAL_WRAPPER_REL}" \
  'cbb4ea1ff148faa4c6733253137fb3655d89db325b0ecfb8e81a8dccaa4f15e5'

# Reproduce the exact procedural-repair proof without compiling or executing
# CSL: 12 repaired identifiers normalize back to the frozen pre-repair bytes.
/usr/bin/git -C "${ROOT}" show "${F}:${PE_REL}" \
  >"${EVIDENCE}/tmp/pe-before.csl"
verify_file "${EVIDENCE}/tmp/pe-before.csl" 30728 \
  '5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012'
PACKED_INDEX_COUNT="$(
  /usr/bin/awk '{ count += gsub(/packed_index/, "&") } END { print count + 0 }' \
    "${ROOT}/${PE_REL}"
)" || die 'Could not count repaired identifiers.'
readonly PACKED_INDEX_COUNT
[[ "${PACKED_INDEX_COUNT}" == '12' ]] \
  || die 'Repaired identifier count is not exactly 12.'
/usr/bin/sed 's/packed_index/packed/g' "${ROOT}/${PE_REL}" \
  >"${EVIDENCE}/tmp/pe-reverse-normalized.csl"
verify_file "${EVIDENCE}/tmp/pe-reverse-normalized.csl" 30728 \
  '5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012'
/usr/bin/cmp -s -- \
  "${EVIDENCE}/tmp/pe-before.csl" \
  "${EVIDENCE}/tmp/pe-reverse-normalized.csl" \
  || die 'Reverse normalization does not reconstruct frozen pre-repair bytes.'

assert_git_clean
assert_absent "${DATASET_DEST}"
assert_absent "${GATE_E_DEST}"
/usr/bin/git -C "${ROOT}" check-ignore -q -- "${DATASET_REL}/manifest.json" \
  || die 'Dataset destination is not ignored by frozen G3.'
/usr/bin/git -C "${ROOT}" check-ignore -q -- "${GATE_E_REL}" \
  || die 'Gate-E destination is not ignored by frozen G3.'

/usr/bin/mkdir -p -- "${DATASET_DEST}"
/usr/bin/mkdir -p -- "$(/usr/bin/dirname -- "${GATE_E_DEST}")"
[[ -d "${DATASET_DEST}" && ! -L "${DATASET_DEST}" ]] \
  || die 'Dataset destination directory identity differs.'
assert_absent "${DATASET_DEST}/manifest.json"
assert_absent "${DATASET_DEST}/arrays.npz"
assert_absent "${DATASET_DEST}/source-evidence.npz"
assert_absent "${GATE_E_DEST}"
/usr/bin/cp --no-clobber -- "${DATASET_SOURCE}/manifest.json" \
  "${DATASET_DEST}/manifest.json"
/usr/bin/cp --no-clobber -- "${DATASET_SOURCE}/arrays.npz" \
  "${DATASET_DEST}/arrays.npz"
/usr/bin/cp --no-clobber -- "${DATASET_SOURCE}/source-evidence.npz" \
  "${DATASET_DEST}/source-evidence.npz"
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

process_census() {
  local phase="$1" record observed process_snapshot line index
  local -a relevant=()
  record="${EVIDENCE}/records/process-census-${phase}.json"
  assert_absent "${record}"
  process_snapshot="$(/usr/bin/ps -ww -eo pid=,ppid=,args=)" \
    || die "Could not obtain ${phase} process census."
  while IFS= read -r line; do
    for index in "${!PROCESS_PATTERNS[@]}"; do
      if [[ "${line}" =~ ${PROCESS_PATTERNS[index]} ]]; then
        relevant+=("${PROCESS_CLASSES[index]}|${line}")
        break
      fi
    done
  done <<<"${process_snapshot}"
  if [[ "${#relevant[@]}" -ne 0 ]]; then
    printf '%s\n' "${relevant[@]}" \
      >"${EVIDENCE}/tmp/process-census-${phase}.relevant"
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
  'tests/test_experiment006_m4_run002_wrapper.py'
)

process_census pre
readonly JUNIT="${EVIDENCE}/records/focused-tests.junit.xml"
readonly HOST_ONLY_RECORD="${EVIDENCE}/records/host-only.json"
assert_absent "${JUNIT}"
assert_absent "${HOST_ONLY_RECORD}"

cd -- "${ROOT}"
run_logged bash-syntax 0 /usr/bin/bash -n "${ROOT}/${WRAPPER_REL}"
[[ ! -s "${EVIDENCE}/logs/bash-syntax.stdout" \
    && ! -s "${EVIDENCE}/logs/bash-syntax.stderr" ]] \
  || die 'Bash syntax qualification produced unexpected output.'

pytest_argv=("${CS_PYTHON}" -B -m pytest -q -p no:cacheprovider)
for test_relative in "${FOCUSED_TESTS[@]}"; do
  pytest_argv+=("${ROOT}/${test_relative}")
done
pytest_argv+=("--junitxml=${JUNIT}")
run_cs_logged pytest 0 "${pytest_argv[@]}"
assert_regular_nonsymlink "${JUNIT}"

run_cs_logged junit-verify 0 \
  "${CS_PYTHON}" -B "${ROOT}/${AUDIT_REL}" --verify-junit "${JUNIT}"
[[ "$(<"${EVIDENCE}/logs/junit-verify.stdout")" == \
   'RESULT_JSON={"errors":0,"failures":0,"skipped":0,"tests":256}' ]] \
  || die 'Focused JUnit is not exactly 256/256 all-pass with zero skips.'
[[ ! -s "${EVIDENCE}/logs/junit-verify.stderr" ]] \
  || die 'JUnit verifier wrote stderr.'

run_cs_logged failure-replay 0 \
  "${CS_PYTHON}" -I -B "${ROOT}/${FAILURE_VERIFIER_REL}" \
    --closure "${ROOT}/${CLOSURE_REL}" \
    --manifest "${ROOT}/${ARCHIVE_MANIFEST_REL}" \
    --archive "${EXTERNAL_ARCHIVE}"
verify_file "${EVIDENCE}/logs/failure-replay.stdout" 613 \
  '60e1b613dfee17842c7de4acabd76fe36a7950de4098d5c968016c1a6bef6692'
verify_file "${EVIDENCE}/logs/failure-replay.stderr" 0 \
  'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
/usr/bin/grep -Fq -- \
  '"status":"verified-consumed-terminal-compile-syntax-failure"' \
  "${EVIDENCE}/logs/failure-replay.stdout" \
  || die 'Failure replay RESULT_JSON status differs.'
/usr/bin/grep -Fq -- \
  '"archive_sha256":"e2ca2fe06d25cd78f8f3a507749c82eed14a72b4bdb7b6c34ba478dcbcc813c3"' \
  "${EVIDENCE}/logs/failure-replay.stdout" \
  || die 'Failure replay RESULT_JSON archive binding differs.'

run_cs_logged host-only 0 \
  "${CS_PYTHON}" -B "${ROOT}/${RUNNER_REL}" \
    --host-only --dataset-dir "${DATASET_DEST}" --timestep 0 \
    --output "${HOST_ONLY_RECORD}"
verify_file "${HOST_ONLY_RECORD}" 5994 \
  'aebba852a6abfe66feda7d845a207da0a217186cae2e7d3795481ddec3dabfce'

run_cs_logged inactive-gate 1 \
  "${CS_PYTHON}" -I -B "${ROOT}/${GATE_REL}" \
    --receipt "${ROOT}/${RECEIPT_REL}" \
    --amendment "${ROOT}/${AMENDMENT_REL}" \
    --amendment-2-receipt "${ROOT}/${A2_RECEIPT_REL}" \
    --failure-closure "${ROOT}/${CLOSURE_REL}" \
    --archive-manifest "${ROOT}/${ARCHIVE_MANIFEST_REL}" \
    --preactivation-qualification "${Q3_OUTPUT}" \
    --repaired-pe "${ROOT}/${PE_REL}"
[[ ! -s "${EVIDENCE}/logs/inactive-gate.stdout" ]] \
  || die 'Inactive activation gate unexpectedly wrote stdout.'
/usr/bin/grep -Fq -- 'ValueError: activation receipt is inactive' \
  "${EVIDENCE}/logs/inactive-gate.stderr" \
  || die 'Inactive gate did not reject for the canonical inactive reason.'

# Final pre-builder checks are read-only and occur before the post census.
assert_absent "${Q3_OUTPUT}"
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
verify_sha_only "${SIF}" \
  '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
verify_sha_only "${CS_PYTHON}" \
  '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
verify_sha_only "${CSLC}" \
  'e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3'
verify_sha_only "${SDK_DEBUG_SHELL}" \
  'd6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9'
[[ "$(size_file "${BUNDLE}")" == '3478399' \
    && "$(sha256_file "${BUNDLE}")" == \
      '8c68114ee7942a34376a15dffb131b3d50f7c22cf810877e7fcab2a7ae648ed0' ]] \
  || die 'G3 bundle changed during qualification.'
verify_file "${BUILDER_CANON}" "${EXPECTED_BUILDER_BYTES}" \
  "${EXPECTED_BUILDER_SHA256}"

CACHE_ENTRY="$(
  /usr/bin/find "${ROOT}" -type d -name __pycache__ -print -quit
)" || die 'Could not inspect Python cache state.'
readonly CACHE_ENTRY
[[ -z "${CACHE_ENTRY}" ]] \
  || die "Python cache directory unexpectedly exists: ${CACHE_ENTRY}"
utc_now >"${EVIDENCE}/tmp/pre-builder-utc.txt"
EVIDENCE_TMP_INVENTORY="$(
  /usr/bin/find "${EVIDENCE}/tmp" -mindepth 1 -maxdepth 1 -printf '%f\n' \
    | /usr/bin/sort
)" || die 'Could not inspect deterministic evidence/tmp inventory.'
readonly EVIDENCE_TMP_INVENTORY
[[ "${EVIDENCE_TMP_INVENTORY}" == \
   $'g3-changes.actual\ng3-changes.expected\npe-before.csl\npe-reverse-normalized.csl\npre-builder-utc.txt' ]] \
  || die 'Evidence tmp inventory differs from the exact five-file contract.'
process_census post
assert_absent "${Q3_OUTPUT}"
verify_file "${BUILDER_CANON}" "${EXPECTED_BUILDER_BYTES}" \
  "${EXPECTED_BUILDER_SHA256}"

run_cs_logged q3-builder 0 \
  "${CS_PYTHON}" -I -B "${BUILDER_CANON}" \
    --repo-root "${ROOT}" \
    --evidence-root "${EVIDENCE}" \
    --output "${Q3_OUTPUT}" \
    --governance-commit "${G3}"

verify_file "${BUILDER_CANON}" "${EXPECTED_BUILDER_BYTES}" \
  "${EXPECTED_BUILDER_SHA256}"
assert_regular_nonsymlink "${Q3_OUTPUT}"
Q3_BYTES="$(size_file "${Q3_OUTPUT}")" || die 'Could not size Q3 output.'
Q3_SHA256="$(sha256_file "${Q3_OUTPUT}")" || die 'Could not hash Q3 output.'
readonly Q3_BYTES Q3_SHA256
[[ "$(mode_file "${Q3_OUTPUT}")" == '600' ]] \
  || die 'Q3 output mode is not 0600.'
[[ "$(/usr/bin/readlink -f -- "${Q3_OUTPUT}")" == "${Q3_OUTPUT}" ]] \
  || die 'Q3 output path is not canonical.'
/usr/bin/grep -Fq -- \
  '"schema":"waferqeq.m4-sparse-multicast-run002-preactivation-qualification"' \
  "${Q3_OUTPUT}" || die 'Q3 output schema marker differs.'
/usr/bin/grep -Fq -- \
  '"status":"compiler-free-run002-preactivation-passed"' \
  "${Q3_OUTPUT}" || die 'Q3 output status marker differs.'
[[ ! -s "${EVIDENCE}/logs/q3-builder.stderr" ]] \
  || die 'Q3 builder wrote stderr on reported success.'
printf -v EXPECTED_BUILDER_RESULT \
  'RESULT_JSON={"bytes":%s,"governance_commit":"%s","path":"%s","sha256":"%s","status":"created"}' \
  "${Q3_BYTES}" "${G3}" "${Q3_REL}" "${Q3_SHA256}"
readonly EXPECTED_BUILDER_RESULT
EXPECTED_BUILDER_RESULT_BYTES="$((${#EXPECTED_BUILDER_RESULT} + 1))"
EXPECTED_BUILDER_RESULT_SHA256="$(
  printf '%s\n' "${EXPECTED_BUILDER_RESULT}" \
    | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
)" || die 'Could not hash canonical expected builder result.'
readonly EXPECTED_BUILDER_RESULT_BYTES EXPECTED_BUILDER_RESULT_SHA256
verify_file "${EVIDENCE}/logs/q3-builder.stdout" \
  "${EXPECTED_BUILDER_RESULT_BYTES}" "${EXPECTED_BUILDER_RESULT_SHA256}"
verify_file "${EVIDENCE}/logs/q3-builder.stderr" 0 \
  'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
[[ "$(<"${EVIDENCE}/logs/q3-builder.stdout")" == \
   "${EXPECTED_BUILDER_RESULT}" ]] \
  || die 'Q3 builder RESULT_JSON does not exactly bind the created Q3.'

POST_STATUS="$(
  /usr/bin/git -C "${ROOT}" status --porcelain=v1 --untracked-files=all
)" || die 'Could not inspect final Git status.'
readonly POST_STATUS
[[ "${POST_STATUS}" == "?? ${Q3_REL}" ]] \
  || die 'Builder changed something other than the one untracked Q3 record.'
/usr/bin/git -C "${ROOT}" diff --quiet -- \
  || die 'Builder changed tracked worktree bytes.'
/usr/bin/git -C "${ROOT}" diff --cached --quiet -- \
  || die 'Builder staged a tracked change.'
verify_claim_state
POST_CACHE_ENTRY="$(
  /usr/bin/find "${ROOT}" -type d -name __pycache__ -print -quit
)" || die 'Could not inspect final Python cache state.'
readonly POST_CACHE_ENTRY
[[ -z "${POST_CACHE_ENTRY}" ]] \
  || die "Builder created a Python cache directory: ${POST_CACHE_ENTRY}"
utc_now >"${EVIDENCE}/tmp/completed-utc.txt"

printf 'QUALIFICATION_COMPLETE root=%s evidence=%s q3_bytes=%s q3_sha256=%s\n' \
  "${ROOT}" "${EVIDENCE}" "${Q3_BYTES}" "${Q3_SHA256}"
