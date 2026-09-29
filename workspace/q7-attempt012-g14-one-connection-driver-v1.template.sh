#!/bin/bash

# Local materialization replaces the sole payload marker below.  This body is
# sent once to the pinned host through one non-interactive SSH connection.

set -Eeuo pipefail
set -o noclobber
umask 077

die() {
  /usr/bin/printf 'ATTEMPT012_DRIVER_ERROR: %s\n' "$*" >&2
  exit 1
}

[[ "$#" -eq 0 ]] || die 'remote driver accepts no arguments'
[[ "${IFS}" == $' \t\n' ]] || die 'initial IFS differs'
[[ "${HOME-}" == '/home/ubuntu' ]] || die 'initial HOME differs'
[[ "${USER-}" == 'ubuntu' ]] || die 'initial USER differs'
[[ "${LOGNAME-}" == 'ubuntu' ]] || die 'initial LOGNAME differs'
[[ "${PATH-}" == '/usr/bin:/bin' ]] || die 'initial PATH differs'
[[ -z "$(declare -F | /usr/bin/awk '$3 != "die" {print}')" ]] \
  || die 'imported shell functions are forbidden'

readonly PATH='/usr/bin:/bin'
readonly LC_ALL='C'
readonly LANG='C'
export PATH LC_ALL LANG

readonly EXPECTED_PUBLIC_IPV4='13.60.31.131'
readonly EXPECTED_PRIVATE_IPV4='172.31.47.234'
readonly EXPECTED_HOSTNAME='ip-172-31-47-234'
readonly EXPECTED_MACHINE_ID_BYTES='33'
readonly EXPECTED_MACHINE_ID_SHA256='b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968'
readonly EXPECTED_OLD_ABSENCE_SHA256='f498fb5f02844210d23a34e0743ff4e2f52823951247152ee681564f82fc1b54'

readonly OLD_PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-011'
readonly OLD_QUALIFIER_NAME='m4-run002-q7-qualify-dcddfd803a2a-attempt-011-v8.sh'
readonly OLD_QUALIFIER_SHA256='6bec9833bc603c7f7d22a66bb73bd6e9a7ea7c62dadce176ca01edce761b186d'
readonly OLD_BUILDER_NAME='m4-run002-q7-build-dcddfd803a2a-v7.py'
readonly OLD_BUILDER_SHA256='82519565f0c11557bd22d6e6782fc1a1e869bca163d0a04087307068780b5480'
readonly OLD_ROOT='/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011'
readonly OLD_EVIDENCE="${OLD_ROOT}/results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011"
readonly OLD_SCRATCH='/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011-scratch'
readonly OLD_CONTROL='/home/ubuntu/waferqeq-q7-unbound-control-dcddfd803a2a-attempt-011.txt'
readonly Q7_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json'
readonly OLD_Q7="${OLD_ROOT}/${Q7_REL}"
readonly OLD_RUN002_RESULTS="${OLD_ROOT}/results/m4-v2-run-002"

readonly PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-012'
readonly QUALIFIER_NAME='m4-run002-q7-qualify-dcddfd803a2a-attempt-012-v2.sh'
readonly QUALIFIER="${PACKAGE}/${QUALIFIER_NAME}"
readonly QUALIFIER_BYTES='205826'
readonly QUALIFIER_SHA256='9754720086e8ddd0ee203b325d9c5073585a18c94e045ced5c3ff6cc0b980246'
readonly BUILDER_NAME='m4-run002-q7-build-dcddfd803a2a-v8.py'
readonly BUILDER="${PACKAGE}/${BUILDER_NAME}"
readonly BUILDER_BYTES='117525'
readonly BUILDER_SHA256='5868c21f3372512cd8704e1df3e6809dc24b18ae5e31ead120b83d7b5f1e6c3d'
readonly PACKAGE_TAR_NAME='wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-012-v2.tar'
readonly PACKAGE_TAR_BYTES='4331520'
readonly PACKAGE_TAR_SHA256='ccbb556eaa9b3ec4ab42057fd76aa4a05356d7285d9638202ac39f9596b0e6ad'
readonly ROOT='/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-012'
readonly EVIDENCE="${ROOT}/results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-012"
readonly SCRATCH='/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-012-scratch'
readonly CONTROL='/home/ubuntu/waferqeq-q7-unbound-control-dcddfd803a2a-attempt-012.txt'
readonly Q7="${ROOT}/${Q7_REL}"
readonly RUN002_RESULTS="${ROOT}/results/m4-v2-run-002"
readonly RUN002_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-002.claim'
readonly BUNDLE_NAME='wafer-qeq-m4-g14-dcddfd803a2a.bundle'
readonly BUNDLE_BYTES='3698059'
readonly BUNDLE_SHA256='8fdda32a892dfd06c0f888cc1b852b6cd8506949d509f073d31c2623c21aabf3'
readonly HOST_PYTHON_LINK='/usr/bin/python3'

assert_absent() {
  local path="$1"
  [[ ! -e "${path}" && ! -L "${path}" ]] || die "expected absent path exists: ${path}"
}

assert_real_dir() {
  local path="$1" mode="$2"
  [[ -d "${path}" && ! -L "${path}" ]] || die "not a real directory: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] \
    || die "directory is not canonical: ${path}"
  [[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${path}")" == "${mode}:ubuntu:ubuntu" ]] \
    || die "directory metadata differs: ${path}"
}

assert_file() {
  local path="$1" expected_bytes="$2" expected_sha="$3" observed
  [[ -f "${path}" && ! -L "${path}" ]] || die "not a regular non-symlink: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] \
    || die "file is not canonical: ${path}"
  observed="$(/usr/bin/stat -Lc '%a:%U:%G:%h:%s' -- "${path}")" \
    || die "could not stat: ${path}"
  [[ "${observed}" == "400:ubuntu:ubuntu:1:${expected_bytes}" ]] \
    || die "file metadata differs: ${path}"
  [[ "$(/usr/bin/sha256sum -- "${path}" | /usr/bin/awk '{print $1}')" == "${expected_sha}" ]] \
    || die "file SHA-256 differs: ${path}"
}

verify_package() {
  local package="$1" qualifier_name="$2" qualifier_sha="$3"
  local builder_name="$4" builder_sha="$5" observed expected
  assert_real_dir "${package}" 700
  observed="$(/usr/bin/find "${package}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die "could not enumerate package: ${package}"
  expected="$(/usr/bin/printf '%s\n' \
    "${builder_name}" \
    "${qualifier_name}" \
    m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json \
    m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json \
    m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json \
    m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json \
    m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json \
    m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure_v1.json \
    m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure_v1.json \
    verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py \
    verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py \
    verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py \
    verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py \
    verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py \
    verify_m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure.py \
    verify_m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure.py \
    "${BUNDLE_NAME}" | /usr/bin/sort)"
  [[ "${observed}" == "${expected}" ]] || die "package inventory differs: ${package}"
  [[ "$(/usr/bin/find "${package}" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '17' ]] \
    || die "package regular-file count differs: ${package}"
  [[ "$(/usr/bin/find "${package}" -mindepth 1 -maxdepth 1 -type l -printf . | /usr/bin/wc -c)" == '0' ]] \
    || die "package contains a symlink: ${package}"
  [[ "$(/usr/bin/find "${package}" -mindepth 1 -maxdepth 1 -type f ! -links 1 -printf . | /usr/bin/wc -c)" == '0' ]] \
    || die "package contains a multiply-linked file: ${package}"
  assert_file "${package}/${builder_name}" 117525 "${builder_sha}"
  assert_file "${package}/${qualifier_name}" 205826 "${qualifier_sha}"
  assert_file "${package}/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json" 26816 133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48
  assert_file "${package}/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py" 6400 086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e
  assert_file "${package}/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json" 17802 68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1
  assert_file "${package}/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py" 16408 095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0
  assert_file "${package}/m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json" 18933 53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b
  assert_file "${package}/verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py" 21189 8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9
  assert_file "${package}/m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json" 29339 e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a
  assert_file "${package}/verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py" 32906 04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3
  assert_file "${package}/m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json" 14582 38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8
  assert_file "${package}/verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py" 26620 416cda26dd181ce772a11269ea6d8a5fee0e083766e6f25875acf9b8bbd9bd10
  assert_file "${package}/m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure_v1.json" 14847 0db64175b108c8c59929c58ed08a59424ca5d2e1c97e46ade000d62fc0a578ee
  assert_file "${package}/verify_m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure.py" 22464 ffe75fb48237c87a429863a10462dd836c8cf7ae77913401c8134ea1c865ac06
  assert_file "${package}/m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure_v1.json" 14874 2724b03783661267ccf90df556cc88a2457c8fa3cc44df8db968f80996f04975
  assert_file "${package}/verify_m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure.py" 29497 6b3e8568bf16e8515248d6dd1e393a8bfe5b440db58bc7e4d4ce334c1272db87
  assert_file "${package}/${BUNDLE_NAME}" "${BUNDLE_BYTES}" "${BUNDLE_SHA256}"
}

assert_old_absences() {
  assert_absent "${OLD_ROOT}"
  assert_absent "${OLD_EVIDENCE}"
  assert_absent "${OLD_SCRATCH}"
  assert_absent "${OLD_CONTROL}"
  assert_absent "${OLD_Q7}"
  assert_absent "${OLD_RUN002_RESULTS}"
}

old_absence_digest() {
  {
    /usr/bin/printf 'absent|true|%s\n' "${OLD_ROOT}"
    /usr/bin/printf 'absent|true|%s\n' "${OLD_EVIDENCE}"
    /usr/bin/printf 'absent|true|%s\n' "${OLD_SCRATCH}"
    /usr/bin/printf 'absent|true|%s\n' "${OLD_CONTROL}"
    /usr/bin/printf 'absent|true|%s\n' "${OLD_Q7}"
    /usr/bin/printf 'absent|true|%s\n' "${OLD_RUN002_RESULTS}"
  } | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
}

old_state_digest() {
  local name
  {
    /usr/bin/stat -Lc 'dir|%F|%a|%U|%G|%s|%d:%i|%Y|%Z|%n' -- "${OLD_PACKAGE}"
    while IFS= read -r name; do
      /usr/bin/stat -Lc 'file|%F|%a|%U|%G|%h|%s|%d:%i|%Y|%Z|%n' -- "${OLD_PACKAGE}/${name}"
      /usr/bin/sha256sum -- "${OLD_PACKAGE}/${name}"
    done < <(/usr/bin/find "${OLD_PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)
    /usr/bin/printf 'absence|%s\n' "$(old_absence_digest)"
  } | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
}

assert_current_absent() {
  assert_absent "${PACKAGE}"
  assert_absent "${ROOT}"
  assert_absent "${EVIDENCE}"
  assert_absent "${SCRATCH}"
  assert_absent "${CONTROL}"
  assert_absent "${Q7}"
  assert_absent "${RUN002_RESULTS}"
  assert_absent "${RUN002_CLAIM}"
}

verify_host_and_time() {
  local addresses matches observed
  [[ "$(/usr/bin/id -un)" == 'ubuntu' ]] || die 'remote user differs'
  [[ "$(/usr/bin/hostname)" == "${EXPECTED_HOSTNAME}" ]] || die 'remote hostname differs'
  addresses="$(/usr/bin/hostname -I)" || die 'could not inspect interface addresses'
  matches="$(/usr/bin/printf '%s\n' "${addresses}" | /usr/bin/awk -v x="${EXPECTED_PRIVATE_IPV4}" \
    '{for(i=1;i<=NF;i++) if($i==x)n++} END{print n+0}')"
  [[ "${matches}" == '1' ]] || die 'private IPv4 is not present exactly once'
  [[ "$(/usr/bin/wc -c </etc/machine-id | /usr/bin/awk '{print $1}')" == "${EXPECTED_MACHINE_ID_BYTES}" ]] \
    || die 'machine-id byte length differs'
  [[ "$(/usr/bin/sha256sum /etc/machine-id | /usr/bin/awk '{print $1}')" == "${EXPECTED_MACHINE_ID_SHA256}" ]] \
    || die 'machine-id SHA-256 differs'
  observed="$(/usr/bin/date -u '+%Y-%m-%dT%H:%M:%SZ')" || die 'could not read UTC'
  [[ "${observed}" =~ ^2026-09-(0[2-4])T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$ ]] \
    || die "UTC is outside the frozen Q7 window: ${observed}"
  /usr/bin/printf 'ATTEMPT012_PREFLIGHT_UTC=%s\n' "${observed}"
}

verify_host_python() {
  [[ "$(/usr/bin/readlink -f -- "${HOST_PYTHON_LINK}")" == "${HOST_PYTHON}" ]] \
    || die 'host Python target changed'
  [[ -f "${HOST_PYTHON}" && ! -L "${HOST_PYTHON}" && -x "${HOST_PYTHON}" ]] \
    || die 'host Python is not a canonical executable file'
  [[ "$(/usr/bin/stat -Lc '%d:%i:%s:%a:%U:%G' -- "${HOST_PYTHON}")" == "${HOST_PYTHON_IDENTITY}" ]] \
    || die 'host Python metadata changed'
  [[ "$(/usr/bin/sha256sum -- "${HOST_PYTHON}" | /usr/bin/awk '{print $1}')" == "${HOST_PYTHON_SHA256}" ]] \
    || die 'host Python bytes changed'
}

declaration_prefix_smoke() {
  local old_output old_status new_output new_status
  set +e
  old_output="$(
    /usr/bin/awk '/^sha256_file\(\) \{/{exit} {print}' "${OLD_PACKAGE}/${OLD_QUALIFIER_NAME}" | \
      /usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin \
        /usr/bin/bash --noprofile --norc -s -- /tmp/attempt012-prefix-dummy \
        0000000000000000000000000000000000000000000000000000000000000000 1 2>&1
  )"
  old_status=$?
  new_output="$(
    /usr/bin/awk '/^sha256_file\(\) \{/{exit} {print}' "${QUALIFIER}" | \
      /usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin \
        /usr/bin/bash --noprofile --norc -s -- /tmp/attempt012-prefix-dummy \
        0000000000000000000000000000000000000000000000000000000000000000 1 2>&1
  )"
  new_status=$?
  set -e
  [[ "${old_status}" == '1' \
      && "${old_output}" == '/usr/bin/bash: line 197: Q4_REL: unbound variable' ]] \
    || die 'preserved Attempt011 negative shell-initialization control differs'
  [[ "${new_status}" == '0' && -z "${new_output}" ]] \
    || die 'Attempt012 positive shell-initialization control differs'
}

# Everything through this preflight is read-only on the remote host.
verify_host_and_time
HOST_PYTHON="$(/usr/bin/readlink -f -- "${HOST_PYTHON_LINK}")" \
  || die 'could not resolve host Python'
readonly HOST_PYTHON
[[ "${HOST_PYTHON}" == /usr/bin/python3.* ]] \
  || die 'host Python is outside the expected /usr/bin/python3.* family'
HOST_PYTHON_IDENTITY="$(/usr/bin/stat -Lc '%d:%i:%s:%a:%U:%G' -- "${HOST_PYTHON}")" \
  || die 'could not snapshot host Python metadata'
HOST_PYTHON_SHA256="$(/usr/bin/sha256sum -- "${HOST_PYTHON}" | /usr/bin/awk '{print $1}')" \
  || die 'could not snapshot host Python bytes'
readonly HOST_PYTHON_IDENTITY HOST_PYTHON_SHA256
[[ "${HOST_PYTHON_IDENTITY}" =~ ^[0-9]+:[0-9]+:[0-9]+:[0-7]+:[^:]+:[^:]+$ \
    && "${HOST_PYTHON_SHA256}" =~ ^[0-9a-f]{64}$ ]] \
  || die 'host Python identity is malformed'
verify_host_python
verify_package "${OLD_PACKAGE}" "${OLD_QUALIFIER_NAME}" "${OLD_QUALIFIER_SHA256}" \
  "${OLD_BUILDER_NAME}" "${OLD_BUILDER_SHA256}"
assert_old_absences
[[ "$(old_absence_digest)" == "${EXPECTED_OLD_ABSENCE_SHA256}" ]] \
  || die 'Attempt011 six-path absence digest differs'
OLD_STATE_BEFORE="$(old_state_digest)" || die 'could not hash Attempt011 state'
readonly OLD_STATE_BEFORE
[[ "${OLD_STATE_BEFORE}" =~ ^[0-9a-f]{64}$ ]] || die 'Attempt011 state digest is malformed'
assert_current_absent
verify_host_python
verify_package "${OLD_PACKAGE}" "${OLD_QUALIFIER_NAME}" "${OLD_QUALIFIER_SHA256}" \
  "${OLD_BUILDER_NAME}" "${OLD_BUILDER_SHA256}"
assert_old_absences
[[ "$(old_state_digest)" == "${OLD_STATE_BEFORE}" ]] \
  || die 'Attempt011 state changed during prewrite checks'
/usr/bin/printf 'ATTEMPT012_PREFLIGHT_OK package_tar_name=%s package_tar_bytes=%s package_tar_sha256=%s\n' \
  "${PACKAGE_TAR_NAME}" "${PACKAGE_TAR_BYTES}" "${PACKAGE_TAR_SHA256}"

# First Attempt012 write.  The Python gate buffers and authenticates the full
# decoded tar before emitting a byte to tar.
/usr/bin/mkdir -m 700 -- "${PACKAGE}"
/usr/bin/base64 --decode <<'__Q7_G14_ATTEMPT012_PACKAGE_TAR_BASE64__' | \
  "${HOST_PYTHON}" -I -B -c 'import hashlib,sys
data=sys.stdin.buffer.read()
expected_bytes=int(sys.argv[1]); expected_sha=sys.argv[2]
if len(data)!=expected_bytes or hashlib.sha256(data).hexdigest()!=expected_sha:
    raise SystemExit("Attempt012 tar identity differs")
sys.stdout.buffer.write(data)' "${PACKAGE_TAR_BYTES}" "${PACKAGE_TAR_SHA256}" | \
  /usr/bin/tar --extract --directory="${PACKAGE}" --keep-old-files --no-same-owner
__ATTEMPT012_TAR_BASE64_PAYLOAD__
__Q7_G14_ATTEMPT012_PACKAGE_TAR_BASE64__

verify_package "${PACKAGE}" "${QUALIFIER_NAME}" "${QUALIFIER_SHA256}" \
  "${BUILDER_NAME}" "${BUILDER_SHA256}"
declaration_prefix_smoke
verify_host_and_time
verify_host_python
verify_package "${OLD_PACKAGE}" "${OLD_QUALIFIER_NAME}" "${OLD_QUALIFIER_SHA256}" \
  "${OLD_BUILDER_NAME}" "${OLD_BUILDER_SHA256}"
assert_old_absences
[[ "$(old_state_digest)" == "${OLD_STATE_BEFORE}" ]] \
  || die 'Attempt011 state changed before qualifier'
/usr/bin/printf 'ATTEMPT012_PRELAUNCH_OK\n'

QUALIFIER_INVOCATIONS='0'
QUALIFIER_INVOCATIONS='1'
readonly QUALIFIER_INVOCATIONS
/usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin \
  /usr/bin/bash --noprofile --norc "${QUALIFIER}" "${BUILDER}" \
  "${BUILDER_SHA256}" "${BUILDER_BYTES}"
[[ "${QUALIFIER_INVOCATIONS}" == '1' ]] || die 'qualifier invocation count differs'

verify_package "${OLD_PACKAGE}" "${OLD_QUALIFIER_NAME}" "${OLD_QUALIFIER_SHA256}" \
  "${OLD_BUILDER_NAME}" "${OLD_BUILDER_SHA256}"
assert_old_absences
[[ "$(old_state_digest)" == "${OLD_STATE_BEFORE}" ]] \
  || die 'Attempt011 state changed after qualifier'
[[ -f "${Q7}" && ! -L "${Q7}" ]] || die 'Q7 output is not a regular non-symlink file'
[[ "$(/usr/bin/readlink -f -- "${Q7}")" == "${Q7}" ]] || die 'Q7 output is not canonical'
[[ "$(/usr/bin/stat -Lc '%a:%U:%G:%h' -- "${Q7}")" == '600:ubuntu:ubuntu:1' ]] \
  || die 'Q7 output metadata differs'
Q7_BYTES="$(/usr/bin/wc -c <"${Q7}" | /usr/bin/awk '{print $1}')"
Q7_SHA256="$(/usr/bin/sha256sum "${Q7}" | /usr/bin/awk '{print $1}')"
readonly Q7_BYTES Q7_SHA256
[[ "${Q7_BYTES}" =~ ^[1-9][0-9]*$ && "${Q7_SHA256}" =~ ^[0-9a-f]{64}$ ]] \
  || die 'Q7 output identity is malformed'
/usr/bin/printf 'ATTEMPT012_Q7_PAYLOAD_BEGIN\n'
/usr/bin/printf 'Q7_BYTES=%s\n' "${Q7_BYTES}"
/usr/bin/printf 'Q7_SHA256=%s\n' "${Q7_SHA256}"
/usr/bin/printf 'Q7_BASE64='
/usr/bin/base64 --wrap=0 -- "${Q7}"
/usr/bin/printf '\nATTEMPT012_Q7_PAYLOAD_END\n'
/usr/bin/printf 'ATTEMPT012_QUALIFICATION_COMPLETE\n'
