#!/bin/bash

# Frozen remote body for exactly one SSH connection to ubuntu@16.171.34.189.
# The outer process must use:
#   -T -i C:\Users\eyupa\Desktop\crbrs.pem
#   -o IdentitiesOnly=yes -o BatchMode=yes -o ConnectionAttempts=1
# and this exact sterile remote command:
#   /usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin /usr/bin/bash --noprofile --norc -s
#
# Before use, replace each payload marker exactly once with GNU base64 output
# for the already-frozen artifact named by that marker. Materializing payloads
# and opening SSH are separate, explicitly authorized operations. This frozen
# template performs neither operation by itself.

set -Eeuo pipefail
set -o noclobber
umask 077
export LC_ALL=C

readonly EXPECTED_HOST='ip-172-31-47-234'
readonly EXPECTED_MACHINE_ID_BYTES='33'
readonly EXPECTED_MACHINE_ID_SHA256='b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968'

readonly PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-98b8805b-attempt-003'
readonly QUALIFIER="${PACKAGE}/m4-run002-q4-qualify-98b8805b-attempt-003.sh"
readonly BUILDER="${PACKAGE}/m4-run002-q4-build-98b8805b-v4.py"
readonly ATTEMPT002_CLOSURE="${PACKAGE}/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json"
readonly ATTEMPT002_VERIFIER="${PACKAGE}/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py"
readonly PACKAGE_TAR_BYTES='194560'
readonly PACKAGE_TAR_SHA256='2a76591e4924fad6570780de8f1be362116f2eb082b52b1492f694828711400a'

readonly BUNDLE='/home/ubuntu/wafer-qeq-m4-g5-98b8805bd69e.bundle'
readonly BUNDLE_BYTES='3525712'
readonly BUNDLE_SHA256='8c14200953f5cedd37515735eeaadc45506c4295fa48b2207aabf6090f554810'

readonly G5='98b8805bd69ecd588287b9cb98d563383a1f245a'
readonly G4R='3d3a78f4c6442e4e9c3479360d0d942b81941041'
readonly BRANCH='agent/m4-sparse-multicast-v2'
readonly BRANCH_REF="refs/heads/${BRANCH}"
readonly ORIGIN='https://github.com/eyupbasaran/wafer-qeq.git'

readonly ROOT='/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003'
readonly SCRATCH='/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003-scratch'
readonly EVIDENCE="${ROOT}/results/m4-run002-q4-preactivation-98b8805b-attempt-003"
readonly Q4_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v2.json'
readonly Q4="${ROOT}/${Q4_REL}"
readonly UNBOUND='/home/ubuntu/waferqeq-q4-unbound-control-98b8805b-attempt-003.txt'
readonly RUN002_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-002.claim'
readonly RUN002_RESULTS="${ROOT}/results/m4-v2-run-002"

readonly PRIOR_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-3d3a78f4-attempt-002'
readonly PRIOR_QUALIFIER="${PRIOR_PACKAGE}/m4-run002-q4-qualify-3d3a78f4-attempt-002-v2.sh"
readonly PRIOR_CLOSURE="${PRIOR_PACKAGE}/wafer-qeq-m4-q4-attempt001-failure-closure-v1.json"
readonly PRIOR_VERIFIER="${PRIOR_PACKAGE}/verify-wafer-qeq-m4-q4-attempt001-failure-closure-v1.py"
readonly PRIOR_ROOT_001='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4'
readonly PRIOR_SCRATCH_001='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-scratch'
readonly PRIOR_ROOT_002='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-attempt-002'
readonly PRIOR_SCRATCH_002='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-attempt-002-scratch'
readonly PRIOR_UNBOUND='/home/ubuntu/waferqeq-q4-unbound-control-3d3a78f4.txt'
readonly CANONICAL_ROOT='/home/ubuntu/wafer-qeq'

die() {
  /usr/bin/printf 'ATTEMPT003_DRIVER_ERROR: %s\n' "$*" >&2
  exit 97
}

assert_absent() {
  local path="$1"
  [[ ! -e "${path}" && ! -L "${path}" ]] \
    || die "required-absent path exists: ${path}"
}

assert_real_dir() {
  local path="$1"
  local expected_mode="$2"
  [[ -d "${path}" && ! -L "${path}" ]] \
    || die "not a real directory: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] \
    || die "noncanonical directory: ${path}"
  [[ "$(/usr/bin/stat -c '%a' -- "${path}")" == "${expected_mode}" ]] \
    || die "wrong directory mode: ${path}"
  [[ "$(/usr/bin/stat -c '%U:%G' -- "${path}")" == 'ubuntu:ubuntu' ]] \
    || die "wrong directory owner: ${path}"
}

verify_bytes_sha() {
  local path="$1"
  local expected_bytes="$2"
  local expected_sha="$3"
  local observed_sha
  [[ -f "${path}" && ! -L "${path}" ]] \
    || die "not a regular non-symlink file: ${path}"
  [[ "$(/usr/bin/stat -c '%s' -- "${path}")" == "${expected_bytes}" ]] \
    || die "wrong file size: ${path}"
  observed_sha="$(/usr/bin/sha256sum -- "${path}")" \
    || die "could not hash file: ${path}"
  observed_sha="${observed_sha%% *}"
  [[ "${observed_sha}" == "${expected_sha}" ]] \
    || die "wrong file SHA-256: ${path}"
}

assert_file() {
  local path="$1"
  local expected_mode="$2"
  local expected_bytes="$3"
  local expected_sha="$4"
  verify_bytes_sha "${path}" "${expected_bytes}" "${expected_sha}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] \
    || die "noncanonical file: ${path}"
  [[ "$(/usr/bin/stat -c '%a' -- "${path}")" == "${expected_mode}" ]] \
    || die "wrong file mode: ${path}"
  [[ "$(/usr/bin/stat -c '%U:%G' -- "${path}")" == 'ubuntu:ubuntu' ]] \
    || die "wrong file owner: ${path}"
}

git_ro() {
  /usr/bin/env -i HOME=/home/ubuntu PATH=/usr/bin:/bin LC_ALL=C \
    GIT_OPTIONAL_LOCKS=0 GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null \
    /usr/bin/git -c core.fsmonitor=false -c core.hooksPath=/dev/null "$@"
}

verify_utc_window() {
  local observed
  observed="$(/usr/bin/date -u '+%Y-%m-%dT%H:%M:%SZ')" \
    || die 'could not obtain current UTC'
  [[ "${observed}" =~ ^2026-08-(1[7-9]|2[0-9]|3[01])T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$ ]] \
    || die "UTC is outside the frozen Q4 window: ${observed}"
  /usr/bin/printf 'ATTEMPT003_PREFLIGHT_UTC=%s\n' "${observed}"
}

verify_package() {
  local inventory
  assert_real_dir "${PACKAGE}" 700
  inventory="$(/usr/bin/find "${PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate attempt-003 package'
  [[ "${inventory}" == $'m4-run002-q4-build-98b8805b-v4.py\nm4-run002-q4-qualify-98b8805b-attempt-003.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure.py' ]] \
    || die 'attempt-003 package inventory differs'
  [[ "$(/usr/bin/find "${PACKAGE}" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '4' ]] \
    || die 'attempt-003 package does not contain exactly four regular files'
  [[ "$(/usr/bin/find "${PACKAGE}" -mindepth 1 -maxdepth 1 -type l -printf . | /usr/bin/wc -c)" == '0' ]] \
    || die 'attempt-003 package contains a symlink'
  assert_file "${QUALIFIER}" 400 57876 \
    863b3a4efb5c0cfa151f2f7276e19d94be02b61bd4097d7f907afcae84c9163b
  assert_file "${BUILDER}" 400 70408 \
    512f3fefd5d52947f62f60282c5fc7abf37aa516c73d18acf830cdace762aefd
  assert_file "${ATTEMPT002_CLOSURE}" 400 26816 \
    133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48
  assert_file "${ATTEMPT002_VERIFIER}" 400 33541 \
    a17b9c28e8b7d92ab1d34994d5374b28d2d444485f219a59ef76f9a9acd55e2e
}

verify_bundle() {
  local heads
  assert_file "${BUNDLE}" 400 "${BUNDLE_BYTES}" "${BUNDLE_SHA256}"
  heads="$(git_ro bundle list-heads "${BUNDLE}")" \
    || die 'could not list G5 bundle heads'
  [[ "${heads}" == "${G5} ${BRANCH_REF}" ]] \
    || die 'G5 bundle does not contain the sole frozen branch head'
  git_ro -C "${CANONICAL_ROOT}" bundle verify "${BUNDLE}" >/dev/null 2>&1 \
    || die 'G5 bundle verification failed'
}

verify_preserved_state() {
  local inventory
  assert_real_dir "${PRIOR_PACKAGE}" 700
  inventory="$(/usr/bin/find "${PRIOR_PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-002 package'
  [[ "${inventory}" == $'m4-run002-q4-qualify-3d3a78f4-attempt-002-v2.sh\nverify-wafer-qeq-m4-q4-attempt001-failure-closure-v1.py\nwafer-qeq-m4-q4-attempt001-failure-closure-v1.json' ]] \
    || die 'preserved attempt-002 package inventory differs'
  assert_file "${PRIOR_QUALIFIER}" 400 48012 \
    1eb3666d8d0468901abea9aa0595e3bc7a832665847256b4df92cf08c4c19756
  assert_file "${PRIOR_CLOSURE}" 400 10395 \
    25c2a08daad3052a1874b8e96ff3b73ff38c825b040c97154894b1a36780671a
  assert_file "${PRIOR_VERIFIER}" 400 4208 \
    6baedbaa351a583a2e93b6e4c779a58d262720b0ed0af3a252b1e3a10754bb5e
  assert_real_dir "${PRIOR_ROOT_001}" 700
  assert_real_dir "${PRIOR_SCRATCH_001}" 700
  assert_real_dir "${PRIOR_ROOT_002}" 700
  assert_real_dir "${PRIOR_SCRATCH_002}" 700
  assert_absent "${PRIOR_ROOT_001}/${Q4_REL}"
  assert_absent "${PRIOR_ROOT_002}/${Q4_REL}"
  assert_absent "${PRIOR_ROOT_001}/results/m4-v2-run-002"
  assert_absent "${PRIOR_ROOT_002}/results/m4-v2-run-002"
  assert_absent "${CANONICAL_ROOT}/${Q4_REL}"
  assert_absent "${CANONICAL_ROOT}/results/m4-v2-run-002"
  assert_file "${PRIOR_UNBOUND}" 600 37 \
    fc5caf87f2672458ec28f452cee8247ab52abd1235dc365ad22267836ddf646f
}

verify_qualification_absences() {
  assert_absent "${ROOT}"
  assert_absent "${SCRATCH}"
  assert_absent "${EVIDENCE}"
  assert_absent "${Q4}"
  assert_absent "${UNBOUND}"
  assert_absent "${RUN002_CLAIM}"
  assert_absent "${RUN002_RESULTS}"
}

verify_no_prohibited_processes() {
  local snapshot line
  snapshot="$(/usr/bin/ps -ww -eo pid=,ppid=,args=)" \
    || die 'could not obtain read-only process census'
  [[ -n "${snapshot}" ]] || die 'process census is empty'
  while IFS= read -r line; do
    [[ -n "${line}" ]] || continue
    case "${line}" in
      *commands_m4_sparse_multicast_run002.sh*|\
      *commands_m4_sparse_multicast.sh*|\
      *m4_run002_activation_gate.py*|\
      *run_m4_sparse_multicast.py*|\
      *m4-run002-q4-qualify-*|\
      *m4-run002-q4-build-*|\
      *sdk-cbcore-*.sif*)
        die "prohibited process is active: ${line}" ;;
    esac
    [[ ! "${line}" =~ (^|[[:space:]/])cslc([[:space:]]|$) ]] \
      || die "cslc process is active: ${line}"
    [[ ! "${line}" =~ (^|[[:space:]/])cs_python([[:space:]]|$) ]] \
      || die "cs_python process is active: ${line}"
    [[ ! "${line}" =~ (^|[[:space:]/])sdk_debug_shell([[:space:]]|$) ]] \
      || die "sdk_debug_shell process is active: ${line}"
    [[ ! "${line}" =~ (^|[[:space:]/])(cs_sim|simfab|fabric_simulator)([[:space:]]|$) ]] \
      || die "simulator process is active: ${line}"
    [[ ! "${line}" =~ (^|[[:space:]/])apptainer([[:space:]]|$) ]] \
      || die "apptainer process is active: ${line}"
  done <<<"${snapshot}"
}

verify_post_success() {
  local status inventory q4_sha
  assert_real_dir "${ROOT}" 700
  assert_real_dir "${SCRATCH}" 700
  assert_real_dir "${EVIDENCE}" 700
  assert_file "${UNBOUND}" 600 37 \
    c398fb9d03188652be50821fe4cc3b3b2d17e971e39ad16b5dd4d91a6d6f2c2a
  [[ -f "${Q4}" && ! -L "${Q4}" ]] || die 'Q4 record is missing or not regular'
  [[ "$(/usr/bin/readlink -f -- "${Q4}")" == "${Q4}" ]] \
    || die 'Q4 record is noncanonical'
  [[ "$(/usr/bin/stat -c '%a' -- "${Q4}")" == '600' ]] \
    || die 'Q4 record mode differs from 0600'
  [[ "$(/usr/bin/stat -c '%U:%G' -- "${Q4}")" == 'ubuntu:ubuntu' ]] \
    || die 'Q4 record owner differs'
  /usr/bin/grep -Fq -- '"schema":"waferqeq.m4-sparse-multicast-run002-preactivation-qualification"' "${Q4}" \
    || die 'Q4 record schema differs'
  /usr/bin/grep -Fq -- '"version":2' "${Q4}" \
    || die 'Q4 record version differs'
  /usr/bin/grep -Fq -- '"status":"compiler-free-run002-preactivation-passed"' "${Q4}" \
    || die 'Q4 record status differs'
  /usr/bin/grep -Fq -- '"governance_commit":"98b8805bd69ecd588287b9cb98d563383a1f245a"' "${Q4}" \
    || die 'Q4 record governance commit differs'
  assert_absent "${RUN002_CLAIM}"
  assert_absent "${RUN002_RESULTS}"
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD)" == "${G5}" ]] \
    || die 'post-success HEAD is not G5'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^)" == "${G4R}" ]] \
    || die 'post-success G5 parent is not G4R'
  [[ "$(git_ro -C "${ROOT}" symbolic-ref --quiet HEAD)" == "${BRANCH_REF}" ]] \
    || die 'post-success branch differs'
  [[ "$(git_ro -C "${ROOT}" config --get remote.origin.url)" == "${ORIGIN}" ]] \
    || die 'post-success origin differs'
  status="$(git_ro -C "${ROOT}" status --porcelain=v1 --untracked-files=all)" \
    || die 'could not inspect post-success Git status'
  [[ "${status}" == "?? ${Q4_REL}" ]] \
    || die 'post-success worktree differs from the one-record contract'
  git_ro -C "${ROOT}" diff --quiet -- \
    || die 'post-success tracked worktree differs'
  git_ro -C "${ROOT}" diff --cached --quiet -- \
    || die 'post-success index differs'
  inventory="$(/usr/bin/find "${EVIDENCE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate retained evidence root'
  [[ "${inventory}" == $'launch\nlogs\nrecords\ntmp' ]] \
    || die 'retained evidence top-level inventory differs'
  q4_sha="$(/usr/bin/sha256sum -- "${Q4}")" \
    || die 'could not hash Q4 record'
  q4_sha="${q4_sha%% *}"
  /usr/bin/printf 'Q4_RECORD_BYTES=%s\n' "$(/usr/bin/stat -c '%s' -- "${Q4}")"
  /usr/bin/printf 'Q4_RECORD_SHA256=%s\n' "${q4_sha}"
  /usr/bin/printf 'Q4_RECORD_JSON_BEGIN\n'
  /usr/bin/cat -- "${Q4}"
  /usr/bin/printf '\nQ4_RECORD_JSON_END\n'
}

verify_retained_inventories() {
  local inventory
  [[ "$(/usr/bin/find "${EVIDENCE}" -mindepth 1 -printf . | /usr/bin/wc -c)" == '57' ]] \
    || die 'retained evidence does not contain exactly 57 entries'
  [[ "$(/usr/bin/find "${EVIDENCE}" -mindepth 1 -type d -printf . | /usr/bin/wc -c)" == '4' ]] \
    || die 'retained evidence does not contain exactly four directories'
  [[ "$(/usr/bin/find "${EVIDENCE}" -mindepth 1 -type f -printf . | /usr/bin/wc -c)" == '53' ]] \
    || die 'retained evidence does not contain exactly 53 regular files'
  [[ "$(/usr/bin/find "${EVIDENCE}" -mindepth 1 -type l -printf . | /usr/bin/wc -c)" == '0' ]] \
    || die 'retained evidence contains a symlink'
  [[ "$(/usr/bin/find "${EVIDENCE}/logs" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '35' ]] \
    || die 'retained evidence logs count differs from 35'
  [[ "$(/usr/bin/find "${EVIDENCE}/records" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '8' ]] \
    || die 'retained evidence records count differs from eight'
  [[ "$(/usr/bin/find "${EVIDENCE}/tmp" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '9' ]] \
    || die 'retained evidence tmp count differs from nine'
  [[ "$(/usr/bin/find "${EVIDENCE}/launch" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '1' ]] \
    || die 'retained evidence launch count differs from one'
  inventory="$(/usr/bin/find "${EVIDENCE}/records" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate retained evidence records'
  [[ "${inventory}" == $'focused-tests.junit.xml\nhost-only.json\nhost-parity.json\nmount-probe.json\none-shot-state-host.json\nprocess-census-post.json\nprocess-census-pre.json\nqualified-output-probe.json' ]] \
    || die 'retained evidence record inventory differs'
  inventory="$(/usr/bin/find "${SCRATCH}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate attempt-003 scratch'
  [[ "${inventory}" == $'logs\npost-builder-one-shot-state.json' ]] \
    || die 'attempt-003 scratch top-level inventory differs'
  inventory="$(/usr/bin/find "${SCRATCH}/logs" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate attempt-003 scratch logs'
  [[ "${inventory}" == $'bundle-verify.exit-status\nbundle-verify.stderr\nbundle-verify.stdout\nclone.exit-status\nclone.stderr\nclone.stdout' ]] \
    || die 'attempt-003 scratch log inventory differs'
}


verify_post_builder_state() {
  local record="${SCRATCH}/post-builder-one-shot-state.json"
  [[ -f "${record}" && ! -L "${record}" ]] \
    || die 'post-builder one-shot state is missing or not regular'
  [[ "$(/usr/bin/readlink -f -- "${record}")" == "${record}" ]] \
    || die 'post-builder one-shot state is noncanonical'
  [[ "$(/usr/bin/stat -c '%a' -- "${record}")" == '600' ]] \
    || die 'post-builder one-shot state mode differs from 0600'
  [[ "$(/usr/bin/stat -c '%U:%G' -- "${record}")" == 'ubuntu:ubuntu' ]] \
    || die 'post-builder one-shot state owner differs'
  /usr/bin/grep -Fq -- '"scope":"post-Q4-builder retained host closure; outside the Q4 record"' "${record}" \
    || die 'post-builder one-shot state scope differs'
  /usr/bin/grep -Fq -- '"run002_claim":{"exists":false,"path":"/home/ubuntu/.waferqeq-m4-v2-run-002.claim","symlink":false}' "${record}" \
    || die 'post-builder one-shot state run-002 claim boundary differs'
  /usr/bin/grep -Fq -- '"run002_results_root":{"exists":false,"path":"results/m4-v2-run-002","symlink":false}' "${record}" \
    || die 'post-builder one-shot state run-002 results boundary differs'
  /usr/bin/printf 'POST_BUILDER_ONE_SHOT_STATE_JSON_BEGIN\n'
  /usr/bin/cat -- "${record}"
  /usr/bin/printf '\nPOST_BUILDER_ONE_SHOT_STATE_JSON_END\n'
}

print_retained_evidence_manifest() {
  local path rel mode bytes digest
  /usr/bin/printf 'ATTEMPT003_EVIDENCE_MANIFEST_BEGIN\n'
  while IFS= read -r -d '' path; do
    rel="${path#${EVIDENCE}/}"
    if [[ -d "${path}" && ! -L "${path}" ]]; then
      mode="$(/usr/bin/stat -c '%a' -- "${path}")"
      /usr/bin/printf 'DIR\t%s\t%s\n' "${mode}" "${rel}"
    elif [[ -f "${path}" && ! -L "${path}" ]]; then
      mode="$(/usr/bin/stat -c '%a' -- "${path}")"
      bytes="$(/usr/bin/stat -c '%s' -- "${path}")"
      digest="$(/usr/bin/sha256sum -- "${path}")" \
        || die "could not hash retained evidence: ${path}"
      digest="${digest%% *}"
      /usr/bin/printf 'FILE\t%s\t%s\t%s\t%s\n' \
        "${mode}" "${bytes}" "${digest}" "${rel}"
    else
      die "retained evidence contains symlink or special entry: ${path}"
    fi
  done < <(/usr/bin/find "${EVIDENCE}" -mindepth 1 -print0 | /usr/bin/sort -z)
  /usr/bin/printf 'ATTEMPT003_EVIDENCE_MANIFEST_END\n'
}

# All checks through ATTEMPT003_PREFLIGHT_OK are read-only and occur before the
# first attempt-003 namespace-creating command.
[[ "$(/usr/bin/id -un)" == 'ubuntu' ]] || die 'wrong remote user'
[[ "$(/usr/bin/hostname)" == "${EXPECTED_HOST}" ]] || die 'wrong remote host'
verify_bytes_sha /etc/machine-id \
  "${EXPECTED_MACHINE_ID_BYTES}" "${EXPECTED_MACHINE_ID_SHA256}"
verify_utc_window
assert_absent "${PACKAGE}"
assert_absent "${BUNDLE}"
verify_qualification_absences
verify_preserved_state
verify_no_prohibited_processes
/usr/bin/printf 'ATTEMPT003_PREFLIGHT_OK package_tar_bytes=%s package_tar_sha256=%s\n' \
  "${PACKAGE_TAR_BYTES}" "${PACKAGE_TAR_SHA256}"

# No-clobber package transport. A failed extraction remains in place.
/usr/bin/mkdir -m 700 -- "${PACKAGE}"
assert_real_dir "${PACKAGE}" 700
/usr/bin/base64 --decode <<'__Q4_G5_ATTEMPT003_PACKAGE_TAR_BASE64__' | \
  /usr/bin/tar --extract --directory="${PACKAGE}" --keep-old-files --no-same-owner
__Q4_G5_ATTEMPT003_PACKAGE_TAR_PAYLOAD__
__Q4_G5_ATTEMPT003_PACKAGE_TAR_BASE64__
verify_package

# No-clobber G5 bundle transport. umask 0377 creates the bundle as mode 0400;
# a failed decode is preserved and never removed, replaced, copied, or retried.
assert_absent "${BUNDLE}"
(
  umask 0377
  /usr/bin/base64 --decode >"${BUNDLE}" <<'__Q4_G5_BUNDLE_BASE64__'
__Q4_G5_BUNDLE_BASE64_PAYLOAD__
__Q4_G5_BUNDLE_BASE64__
)
verify_bundle

# Reauthenticate all inputs and boundaries before the sole qualifier call.
verify_package
verify_bundle
verify_qualification_absences
verify_preserved_state
verify_no_prohibited_processes
verify_utc_window
/usr/bin/printf 'ATTEMPT003_PRELAUNCH_OK\n'

QUALIFIER_INVOCATIONS='0'
[[ "${QUALIFIER_INVOCATIONS}" == '0' ]] || die 'qualifier invocation counter is not fresh'
QUALIFIER_INVOCATIONS='1'
readonly QUALIFIER_INVOCATIONS
/usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin \
  /usr/bin/bash --noprofile --norc "${QUALIFIER}" "${BUILDER}" \
  512f3fefd5d52947f62f60282c5fc7abf37aa516c73d18acf830cdace762aefd 70408

[[ "${QUALIFIER_INVOCATIONS}" == '1' ]] || die 'qualifier invocation count differs'
verify_post_success
verify_retained_inventories
verify_post_builder_state
verify_package
verify_bundle
verify_preserved_state
verify_no_prohibited_processes
print_retained_evidence_manifest
/usr/bin/printf 'ATTEMPT003_QUALIFICATION_COMPLETE\n'
