#!/bin/bash
set -Eeuo pipefail
set -o noclobber
IFS=$' \t\n'

readonly PATH='/usr/bin:/bin'
readonly LC_ALL='C'
readonly LANG='C'
export PATH LC_ALL LANG

export GIT_CONFIG_NOSYSTEM=1
export GIT_CONFIG_GLOBAL=/dev/null
export GIT_TERMINAL_PROMPT=0
export GIT_OPTIONAL_LOCKS=0

readonly G5='98b8805bd69ecd588287b9cb98d563383a1f245a'
readonly BRANCH='agent/m4-sparse-multicast-v2'

readonly PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-98b8805b-attempt-003'
readonly QUALIFIER="${PACKAGE}/m4-run002-q4-qualify-98b8805b-attempt-003.sh"
readonly BUILDER="${PACKAGE}/m4-run002-q4-build-98b8805b-v4.py"
readonly CLOSURE="${PACKAGE}/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json"
readonly VERIFIER="${PACKAGE}/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py"
readonly BUNDLE='/home/ubuntu/wafer-qeq-m4-g5-98b8805bd69e.bundle'

readonly ROOT='/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003'
readonly SCRATCH='/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003-scratch'
readonly EVIDENCE="${ROOT}/results/m4-run002-q4-preactivation-98b8805b-attempt-003"

readonly Q4="${ROOT}/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v2.json"
readonly RUN002_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-002.claim'
readonly RUN002_RESULTS="${ROOT}/results/m4-v2-run-002"

readonly QUALIFIER_BYTES='57876'
readonly QUALIFIER_SHA='863b3a4efb5c0cfa151f2f7276e19d94be02b61bd4097d7f907afcae84c9163b'
readonly BUILDER_BYTES='70408'
readonly BUILDER_SHA='512f3fefd5d52947f62f60282c5fc7abf37aa516c73d18acf830cdace762aefd'
readonly CLOSURE_BYTES='26816'
readonly CLOSURE_SHA='133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48'
readonly VERIFIER_BYTES='33541'
readonly VERIFIER_SHA='a17b9c28e8b7d92ab1d34994d5374b28d2d444485f219a59ef76f9a9acd55e2e'
readonly BUNDLE_BYTES='3525712'
readonly BUNDLE_SHA='8c14200953f5cedd37515735eeaadc45506c4295fa48b2207aabf6090f554810'

readonly AUDIT_UID="$(/usr/bin/id -u)"
readonly AUDIT_GID="$(/usr/bin/id -g)"

die() {
  /usr/bin/printf 'AUDIT_ERROR: %s\n' "$*" >&2
  exit 1
}

sha256_file() {
  /usr/bin/sha256sum -- "$1" | /usr/bin/awk '{print $1}'
}

git_ro() {
  /usr/bin/git \
    -c core.fsmonitor=false \
    -c core.untrackedCache=false \
    -c gc.auto=0 \
    "$@"
}

verify_real_directory() {
  local path="$1"
  [[ -d "${path}" && ! -L "${path}" ]] ||
    die "Expected real directory: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] ||
    die "Directory is not canonical: ${path}"
  [[ "$(/usr/bin/stat -c '%u' -- "${path}")" == "${AUDIT_UID}" ]] ||
    die "Directory owner differs: ${path}"
  /usr/bin/printf \
    'AUTH_DIRECTORY path=%q mode=%s uid=%s gid=%s device_inode=%s\n' \
    "${path}" \
    "$(/usr/bin/stat -c '%a' -- "${path}")" \
    "$(/usr/bin/stat -c '%u' -- "${path}")" \
    "$(/usr/bin/stat -c '%g' -- "${path}")" \
    "$(/usr/bin/stat -c '%d:%i' -- "${path}")"
}

verify_exact_file() {
  local path="$1"
  local expected_bytes="$2"
  local expected_sha="$3"
  local expected_mode="$4"
  local observed_sha

  [[ -f "${path}" && ! -L "${path}" ]] ||
    die "Expected regular non-symlink file: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] ||
    die "File path is not canonical: ${path}"
  [[ "$(/usr/bin/stat -c '%u' -- "${path}")" == "${AUDIT_UID}" ]] ||
    die "File owner differs: ${path}"
  [[ "$(/usr/bin/stat -c '%g' -- "${path}")" == "${AUDIT_GID}" ]] ||
    die "File group differs: ${path}"
  [[ "$(/usr/bin/stat -c '%a' -- "${path}")" == "${expected_mode}" ]] ||
    die "File mode differs: ${path}"
  [[ "$(/usr/bin/stat -c '%s' -- "${path}")" == "${expected_bytes}" ]] ||
    die "File byte size differs: ${path}"

  observed_sha="$(sha256_file "${path}")" ||
    die "Could not hash: ${path}"
  [[ "${observed_sha}" == "${expected_sha}" ]] ||
    die "File SHA-256 differs: ${path}"

  /usr/bin/printf \
    'AUTH_FILE path=%q mode=%s uid=%s gid=%s bytes=%s device_inode=%s sha256=%s\n' \
    "${path}" \
    "${expected_mode}" \
    "${AUDIT_UID}" \
    "${AUDIT_GID}" \
    "${expected_bytes}" \
    "$(/usr/bin/stat -c '%d:%i' -- "${path}")" \
    "${observed_sha}"
}

assert_absent() {
  local label="$1"
  local path="$2"
  [[ ! -e "${path}" && ! -L "${path}" ]] ||
    die "${label} must be absent: ${path}"
  /usr/bin/printf 'ABSENCE label=%q path=%q exists=false symlink=false\n' \
    "${label}" "${path}"
}

process_census() {
  local phase="$1"
  local pid ppid args index
  local relevant_count=0
  local row_count=0

  local -a classes=(
    attempt003-qualifier
    attempt003-builder
    attempt002-verifier
    run002-wrapper
    legacy-m4-wrapper
    run002-activation-gate
    m4-runner
    cslc
    cs-python
    sdk-debug-shell
    cerebras-sdk-sif
    cerebras-simulator
    apptainer
    singularity
  )

  local -a patterns=(
    'm4-run002-q4-qualify-98b8805b-attempt-003[.]sh'
    'm4-run002-q4-build-98b8805b-v4[.]py'
    'verify_m4_run002_q4_attempt002_mount_probe_failure_closure[.]py'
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
    '(^|[[:space:]/])singularity([[:space:]]|$)'
  )

  [[ "${#classes[@]}" -eq "${#patterns[@]}" ]] ||
    die 'Process pattern ledger differs.'

  /usr/bin/printf 'PROCESS_CENSUS_BEGIN phase=%s\n' "${phase}"

  while read -r pid ppid args; do
    [[ "${pid}" =~ ^[0-9]+$ && "${ppid}" =~ ^[0-9]+$ && -n "${args}" ]] ||
      die "Malformed process row during ${phase} census"

    row_count=$((row_count + 1))
    /usr/bin/printf \
      'PROCESS phase=%s pid=%s ppid=%s argv=%q\n' \
      "${phase}" "${pid}" "${ppid}" "${args}"

    for index in "${!patterns[@]}"; do
      if [[ "${args}" =~ ${patterns[index]} ]]; then
        relevant_count=$((relevant_count + 1))
        /usr/bin/printf \
          'RELEVANT_PROCESS phase=%s class=%s pid=%s ppid=%s argv=%q\n' \
          "${phase}" "${classes[index]}" "${pid}" "${ppid}" "${args}"
        break
      fi
    done
  done < <(/usr/bin/ps -ww -eo pid=,ppid=,args=)

  [[ "${row_count}" -gt 0 ]] ||
    die "Empty ${phase} process census"

  /usr/bin/printf \
    'PROCESS_CENSUS_END phase=%s rows=%s relevant_process_count=%s\n' \
    "${phase}" "${row_count}" "${relevant_count}"

  [[ "${relevant_count}" -eq 0 ]] ||
    die "Relevant process census is nonzero at ${phase}"
}

print_raw_log() {
  local path="$1"
  local name="${path##*/}"
  local before_identity before_mode before_bytes before_sha
  local after_identity after_mode after_bytes after_sha

  [[ -f "${path}" && ! -L "${path}" ]] ||
    die "Replay log is not a regular non-symlink file: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] ||
    die "Replay log path is not canonical: ${path}"

  before_identity="$(
    /usr/bin/stat -c '%d:%i:%u:%g' -- "${path}"
  )"
  before_mode="$(/usr/bin/stat -c '%a' -- "${path}")"
  before_bytes="$(/usr/bin/stat -c '%s' -- "${path}")"
  before_sha="$(sha256_file "${path}")"

  /usr/bin/printf \
    'RAW_LOG_BEGIN name=%q path=%q mode=%s bytes=%s sha256=%s\n' \
    "${name}" "${path}" "${before_mode}" "${before_bytes}" "${before_sha}"

  /usr/bin/cat -- "${path}"

  /usr/bin/printf \
    '\nRAW_LOG_END name=%q bytes=%s sha256=%s\n' \
    "${name}" "${before_bytes}" "${before_sha}"

  after_identity="$(
    /usr/bin/stat -c '%d:%i:%u:%g' -- "${path}"
  )"
  after_mode="$(/usr/bin/stat -c '%a' -- "${path}")"
  after_bytes="$(/usr/bin/stat -c '%s' -- "${path}")"
  after_sha="$(sha256_file "${path}")"

  [[ "${after_identity}" == "${before_identity}" &&
      "${after_mode}" == "${before_mode}" &&
      "${after_bytes}" == "${before_bytes}" &&
      "${after_sha}" == "${before_sha}" ]] ||
    die "Replay log changed while being read: ${path}"

  /usr/bin/printf \
    'RAW_LOG_STABLE name=%q device_inode_uid_gid=%q mode=%s bytes=%s sha256=%s\n' \
    "${name}" "${after_identity}" "${after_mode}" "${after_bytes}" "${after_sha}"
}

inventory_tree() {
  local label="$1"
  local root="$2"
  local path mode uid gid bytes device_inode
  local kind sha target
  local count=0

  verify_real_directory "${root}"
  /usr/bin/printf 'INVENTORY_BEGIN label=%s root=%q\n' "${label}" "${root}"

  while IFS= read -r -d '' path; do
    mode="$(/usr/bin/stat -c '%a' -- "${path}")"
    uid="$(/usr/bin/stat -c '%u' -- "${path}")"
    gid="$(/usr/bin/stat -c '%g' -- "${path}")"
    bytes="$(/usr/bin/stat -c '%s' -- "${path}")"
    device_inode="$(/usr/bin/stat -c '%d:%i' -- "${path}")"
    sha='-'
    target='-'

    if [[ -L "${path}" ]]; then
      kind='symlink'
      target="$(/usr/bin/readlink -- "${path}")"
    elif [[ -f "${path}" ]]; then
      kind='regular'
      sha="$(sha256_file "${path}")"
    elif [[ -d "${path}" ]]; then
      kind='directory'
    elif [[ -p "${path}" ]]; then
      kind='fifo'
    elif [[ -S "${path}" ]]; then
      kind='socket'
    elif [[ -b "${path}" ]]; then
      kind='block-device'
    elif [[ -c "${path}" ]]; then
      kind='character-device'
    else
      kind='other'
    fi

    count=$((count + 1))
    /usr/bin/printf \
      'INVENTORY label=%s kind=%s mode=%s uid=%s gid=%s bytes=%s device_inode=%s sha256=%s path=%q target=%q\n' \
      "${label}" "${kind}" "${mode}" "${uid}" "${gid}" "${bytes}" \
      "${device_inode}" "${sha}" "${path}" "${target}"
  done < <(/usr/bin/find -P "${root}" -xdev -print0)

  [[ "${count}" -gt 0 ]] ||
    die "Empty inventory: ${root}"

  /usr/bin/printf \
    'INVENTORY_END label=%s root=%q entries=%s\n' \
    "${label}" "${root}" "${count}"
}

/usr/bin/printf \
  'AUDIT_BEGIN user=%s uid=%s gid=%s host=%s utc=%s\n' \
  "$(/usr/bin/id -un)" \
  "${AUDIT_UID}" \
  "${AUDIT_GID}" \
  "$(/usr/bin/hostname)" \
  "$(/usr/bin/date -u '+%Y-%m-%dT%H:%M:%SZ')"

[[ "$(/usr/bin/id -un)" == 'ubuntu' ]] ||
  die 'Remote identity is not ubuntu'

process_census pre

verify_real_directory "${PACKAGE}"
[[ "$(/usr/bin/stat -c '%a' -- "${PACKAGE}")" == '700' ]] ||
  die 'Package directory mode differs from 0700'

verify_exact_file "${QUALIFIER}" "${QUALIFIER_BYTES}" "${QUALIFIER_SHA}" '400'
verify_exact_file "${BUILDER}" "${BUILDER_BYTES}" "${BUILDER_SHA}" '400'
verify_exact_file "${CLOSURE}" "${CLOSURE_BYTES}" "${CLOSURE_SHA}" '400'
verify_exact_file "${VERIFIER}" "${VERIFIER_BYTES}" "${VERIFIER_SHA}" '400'

package_count=0
while IFS= read -r -d '' package_member; do
  package_count=$((package_count + 1))
  case "${package_member}" in
    "${QUALIFIER}"|"${BUILDER}"|"${CLOSURE}"|"${VERIFIER}")
      ;;
    *)
      die "Unexpected attempt-003 package member: ${package_member}"
      ;;
  esac
done < <(/usr/bin/find -P "${PACKAGE}" -mindepth 1 -maxdepth 1 -print0)

[[ "${package_count}" -eq 4 ]] ||
  die "Attempt-003 package member count is ${package_count}; expected 4"

/usr/bin/printf 'PACKAGE_AUTHENTICATED members=4 mode=0700\n'

verify_exact_file "${BUNDLE}" "${BUNDLE_BYTES}" "${BUNDLE_SHA}" '400'
verify_real_directory "${ROOT}"

bundle_heads="$(git_ro -C "${ROOT}" bundle list-heads "${BUNDLE}")" ||
  die 'Could not list G5 bundle heads'
[[ "${bundle_heads}" == "${G5} refs/heads/${BRANCH}" ]] ||
  die "G5 bundle sole ref differs: ${bundle_heads}"

git_ro -C "${ROOT}" bundle verify "${BUNDLE}" ||
  die 'G5 bundle verification failed'

/usr/bin/printf \
  'BUNDLE_AUTHENTICATED sole_ref=%q commit=%s\n' \
  "refs/heads/${BRANCH}" "${G5}"

head_commit="$(git_ro -C "${ROOT}" rev-parse --verify 'HEAD^{commit}')" ||
  die 'Could not resolve ROOT HEAD'
head_branch="$(git_ro -C "${ROOT}" symbolic-ref --quiet --short HEAD)" ||
  die 'ROOT is not on a branch'

[[ "${head_commit}" == "${G5}" ]] ||
  die "ROOT HEAD differs: ${head_commit}"
[[ "${head_branch}" == "${BRANCH}" ]] ||
  die "ROOT branch differs: ${head_branch}"

git_status="$(
  git_ro -C "${ROOT}" status --porcelain=v1 --untracked-files=all
)" || die 'Could not inspect ROOT Git status'

[[ -z "${git_status}" ]] ||
  die "ROOT has visible Git changes: ${git_status}"

git_ro -C "${ROOT}" diff --quiet --no-ext-diff -- ||
  die 'ROOT has an unstaged tracked change'
git_ro -C "${ROOT}" diff --cached --quiet --no-ext-diff -- ||
  die 'ROOT has a staged tracked change'

/usr/bin/printf \
  'GIT_CLEAN commit=%s branch=%q status_bytes=0 optional_locks=disabled\n' \
  "${head_commit}" "${head_branch}"

assert_absent q4-preactivation-record "${Q4}"
assert_absent run002-claim "${RUN002_CLAIM}"
assert_absent run002-results "${RUN002_RESULTS}"

verify_real_directory "${SCRATCH}"
verify_real_directory "${EVIDENCE}"

print_raw_log "${EVIDENCE}/logs/q4-attempt002-failure-replay.stdout"
print_raw_log "${EVIDENCE}/logs/q4-attempt002-failure-replay.launcher-stderr"
print_raw_log "${EVIDENCE}/logs/q4-attempt002-failure-replay.stderr"
print_raw_log "${EVIDENCE}/logs/q4-attempt002-failure-replay.exit-status"

inventory_tree ROOT "${ROOT}"
inventory_tree SCRATCH "${SCRATCH}"
inventory_tree EVIDENCE "${EVIDENCE}"

assert_absent q4-preactivation-record-post-audit "${Q4}"
assert_absent run002-claim-post-audit "${RUN002_CLAIM}"
assert_absent run002-results-post-audit "${RUN002_RESULTS}"

process_census post

/usr/bin/printf \
  'AUDIT_COMPLETE status=preserved-attempt003-read-only utc=%s\n' \
  "$(/usr/bin/date -u '+%Y-%m-%dT%H:%M:%SZ')"
