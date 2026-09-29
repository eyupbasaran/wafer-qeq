#!/bin/bash

# Strictly read-only v2 diagnosis of the preserved attempt-006 terminal state.
# This file opens no SSH connection and performs no write, retry, cleanup,
# qualifier, wrapper, compiler, simulator/runtime, timing, or claim action.

set -Eeuo pipefail
umask 077
/usr/bin/printf 'ATTEMPT006_FAILURE_READONLY_AUDIT_V2_BOOTSTRAP\n'

readonly PATH='/usr/bin:/bin'
readonly LC_ALL='C'
readonly LANG='C'
export PATH LC_ALL LANG
export GIT_CONFIG_NOSYSTEM=1
export GIT_CONFIG_GLOBAL=/dev/null
export GIT_OPTIONAL_LOCKS=0
export GIT_TERMINAL_PROMPT=0

readonly EXPECTED_USER='ubuntu'
readonly EXPECTED_HOST='ip-172-31-47-234'
readonly MACHINE_ID='/etc/machine-id'
readonly MACHINE_ID_BYTES='33'
readonly MACHINE_ID_SHA256='b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968'

readonly G8='77131ff68d2aa59c7b2532a6c7e20fc645f5867e'
readonly G8_TREE='903743767c5c89b113dac04d3abdcad411bacbc3'
readonly G7='75a03b23d26fa5cbd401eac94be3d6c846bbe579'
readonly BRANCH_REF='refs/heads/agent/m4-sparse-multicast-v2'
readonly ORIGIN='https://github.com/eyupbasaran/wafer-qeq.git'

readonly PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-77131ff6-attempt-006'
readonly QUALIFIER="${PACKAGE}/m4-run002-q4-qualify-77131ff6-attempt-006.sh"
readonly BUILDER="${PACKAGE}/m4-run002-q4-build-77131ff6-v7.py"
readonly A2_CLOSURE="${PACKAGE}/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json"
readonly A2_VERIFIER="${PACKAGE}/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py"
readonly A3_CLOSURE="${PACKAGE}/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json"
readonly A3_VERIFIER="${PACKAGE}/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py"
readonly A4_CLOSURE="${PACKAGE}/m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json"
readonly A4_VERIFIER="${PACKAGE}/verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py"
readonly A5_CLOSURE="${PACKAGE}/m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json"
readonly A5_VERIFIER="${PACKAGE}/verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py"

readonly BUNDLE='/home/ubuntu/wafer-qeq-m4-g8-77131ff68d2a.bundle'
readonly BUNDLE_BYTES='3603010'
readonly BUNDLE_SHA256='29150ebee53270ab627a2bb2d679b3d235ecc26ad32c45dcc3a6ab56987a1b6a'
readonly ROOT='/home/ubuntu/wafer-qeq-m4-g8-77131ff6-q4-attempt-006'
readonly SCRATCH='/home/ubuntu/wafer-qeq-m4-g8-77131ff6-q4-attempt-006-scratch'
readonly EVIDENCE="${ROOT}/results/m4-run002-q4-preactivation-77131ff6-attempt-006"
readonly LOGS="${EVIDENCE}/logs"
readonly RECORDS="${EVIDENCE}/records"
readonly TMP="${EVIDENCE}/tmp"
readonly LAUNCH="${EVIDENCE}/launch"
readonly UNBOUND='/home/ubuntu/waferqeq-q4-unbound-control-77131ff6-attempt-006.txt'
readonly CANONICAL_ROOT='/home/ubuntu/wafer-qeq'
readonly RUN002_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-002.claim'
readonly RUN002_RESULTS="${ROOT}/results/m4-v2-run-002"
readonly SIMULATOR_LOCK='/tmp/waferqeq-wse3-fabric-simulator.lock'
readonly DATASET="${ROOT}/data/generated/lammps-reaxff-cho105-exact-v1"
readonly GATE_E="${ROOT}/evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
readonly Q4_V2_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v2.json'
readonly Q4_V3_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v3.json'
readonly Q4_V4_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v4.json'
readonly Q4_V5_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v5.json'

die() {
  /usr/bin/printf 'ATTEMPT006_FAILURE_READONLY_AUDIT_V2_ERROR: %s\n' "$*" >&2
  exit 97
}

sha256_file() {
  /usr/bin/sha256sum -- "$1" | /usr/bin/awk '{print $1}'
}

assert_absent() {
  [[ ! -e "$1" && ! -L "$1" ]] || die "required-absent path exists: $1"
}

assert_real_dir() {
  local path="$1" mode="$2"
  [[ -d "${path}" && ! -L "${path}" ]] || die "not a real directory: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] || die "noncanonical directory: ${path}"
  [[ "$(/usr/bin/stat -c '%a:%U:%G' -- "${path}")" == "${mode}:ubuntu:ubuntu" ]] || die "directory custody differs: ${path}"
}

assert_file() {
  local path="$1" mode="$2" bytes="$3" digest="$4"
  [[ -f "${path}" && ! -L "${path}" ]] || die "not a regular non-symlink file: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] || die "noncanonical file: ${path}"
  [[ "$(/usr/bin/stat -c '%a:%U:%G:%s' -- "${path}")" == "${mode}:ubuntu:ubuntu:${bytes}" ]] || die "file custody differs: ${path}"
  [[ "$(sha256_file "${path}")" == "${digest}" ]] || die "file SHA-256 differs: ${path}"
}

assert_children() {
  local path="$1" expected="$2" observed
  observed="$(/usr/bin/find "${path}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die "could not enumerate: ${path}"
  [[ "${observed}" == "${expected}" ]] || die "inventory differs: ${path}"
}

git_ro() {
  /usr/bin/env -i HOME=/home/ubuntu PATH=/usr/bin:/bin LC_ALL=C GIT_OPTIONAL_LOCKS=0 GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null /usr/bin/git -c core.fsmonitor=false -c core.hooksPath=/dev/null "$@"
}

emit_inventory() {
  local label="$1" path="$2" entry rel type mode owner group bytes digest
  if [[ ! -e "${path}" && ! -L "${path}" ]]; then
    /usr/bin/printf 'INVENTORY\t%s\tpresent=false\n' "${label}"
    return
  fi
  assert_real_dir "${path}" 700
  /usr/bin/printf 'INVENTORY_BEGIN\t%s\t%s\n' "${label}" "${path}"
  while IFS= read -r -d '' entry; do
    rel="${entry#${path}/}"
    if [[ -d "${entry}" && ! -L "${entry}" ]]; then
      type='dir'
      bytes='-'
      digest='-'
    elif [[ -f "${entry}" && ! -L "${entry}" ]]; then
      type='file'
      bytes="$(/usr/bin/stat -c '%s' -- "${entry}")"
      digest="$(sha256_file "${entry}")"
    else
      die "symlink or special entry in ${label}: ${entry}"
    fi
    mode="$(/usr/bin/stat -c '%a' -- "${entry}")"
    owner="$(/usr/bin/stat -c '%U' -- "${entry}")"
    group="$(/usr/bin/stat -c '%G' -- "${entry}")"
    [[ "${owner}:${group}" == 'ubuntu:ubuntu' ]] || die "owner differs: ${entry}"
    if [[ "${type}" == 'dir' ]]; then
      [[ "${mode}" == '700' ]] || die "directory mode differs: ${entry}"
    else
      expected_mode='600'
      [[ "${label}" != 'EVIDENCE' || "${rel}" != launch/* ]] || expected_mode='400'
      [[ "${mode}" == "${expected_mode}" ]] || die "file mode differs: ${entry}"
    fi
    /usr/bin/printf 'ENTRY\t%s\t%s\t%s\t%s:%s\t%s\t%s\t%s\n' "${label}" "${type}" "${mode}" "${owner}" "${group}" "${bytes}" "${digest}" "${rel}"
  done < <(/usr/bin/find "${path}" -mindepth 1 -print0 | /usr/bin/sort -z)
  /usr/bin/printf 'INVENTORY_END\t%s\n' "${label}"
}

emit_log_bodies() {
  local label="$1" path="$2" entry name mode bytes digest
  if [[ ! -d "${path}" || -L "${path}" ]]; then
    /usr/bin/printf 'LOG_SET\t%s\tpresent=false\n' "${label}"
    return
  fi
  while IFS= read -r -d '' entry; do
    [[ -f "${entry}" && ! -L "${entry}" ]] || die "non-file log entry: ${entry}"
    [[ "$(/usr/bin/stat -c '%U:%G' -- "${entry}")" == 'ubuntu:ubuntu' ]] || die "log owner differs: ${entry}"
    name="${entry#${path}/}"
    mode="$(/usr/bin/stat -c '%a' -- "${entry}")"
    bytes="$(/usr/bin/stat -c '%s' -- "${entry}")"
    digest="$(sha256_file "${entry}")"
    [[ "${mode}" == '600' ]] || die "log mode differs: ${entry}"
    /usr/bin/printf 'LOG_BEGIN\t%s\t%s\tmode=%s\tbytes=%s\tsha256=%s\n' "${label}" "${name}" "${mode}" "${bytes}" "${digest}"
    /usr/bin/printf 'LOG_BASE64_BEGIN\t%s\t%s\n' "${label}" "${name}"
    /usr/bin/base64 --wrap=76 -- "${entry}"
    /usr/bin/printf 'LOG_BASE64_END\t%s\t%s\n' "${label}" "${name}"
    /usr/bin/printf 'LOG_RAW_BEGIN\t%s\t%s\n' "${label}" "${name}"
    /usr/bin/cat -- "${entry}"
    [[ "${bytes}" == '0' ]] || [[ "$(/usr/bin/tail -c 1 -- "${entry}" | /usr/bin/od -An -tuC)" =~ 10 ]] || /usr/bin/printf '\n'
    /usr/bin/printf 'LOG_RAW_END\t%s\t%s\n' "${label}" "${name}"
  done < <(/usr/bin/find "${path}" -mindepth 1 -maxdepth 1 -type f -print0 | /usr/bin/sort -z)
}

emit_json_record_bodies() {
  local entry name mode bytes digest
  if [[ ! -d "${RECORDS}" || -L "${RECORDS}" ]]; then
    /usr/bin/printf 'JSON_RECORD_SET\tpresent=false\n'
    return
  fi
  while IFS= read -r -d '' entry; do
    [[ -f "${entry}" && ! -L "${entry}" ]] || die "non-file JSON record entry: ${entry}"
    [[ "$(/usr/bin/stat -c '%a:%U:%G' -- "${entry}")" == '600:ubuntu:ubuntu' ]] || die "JSON record custody differs: ${entry}"
    name="${entry#${RECORDS}/}"
    mode="$(/usr/bin/stat -c '%a' -- "${entry}")"
    bytes="$(/usr/bin/stat -c '%s' -- "${entry}")"
    digest="$(sha256_file "${entry}")"
    /usr/bin/printf 'JSON_RECORD_BEGIN\t%s\tmode=%s\tbytes=%s\tsha256=%s\n' "${name}" "${mode}" "${bytes}" "${digest}"
    /usr/bin/printf 'JSON_RECORD_BASE64_BEGIN\t%s\n' "${name}"
    /usr/bin/base64 --wrap=76 -- "${entry}"
    /usr/bin/printf 'JSON_RECORD_BASE64_END\t%s\n' "${name}"
    /usr/bin/printf 'JSON_RECORD_RAW_BEGIN\t%s\n' "${name}"
    /usr/bin/cat -- "${entry}"
    [[ "${bytes}" == '0' ]] || [[ "$(/usr/bin/tail -c 1 -- "${entry}" | /usr/bin/od -An -tuC)" =~ 10 ]] || /usr/bin/printf '\n'
    /usr/bin/printf 'JSON_RECORD_RAW_END\t%s\n' "${name}"
  done < <(/usr/bin/find "${RECORDS}" -mindepth 1 -maxdepth 1 -type f -name '*.json' -print0 | /usr/bin/sort -z)
}

emit_evidence_counts() {
  local logs=0 records=0 tmp=0 launch=0 dirs=0 files=0 entries=0
  if [[ -d "${EVIDENCE}" && ! -L "${EVIDENCE}" ]]; then
    dirs="$(/usr/bin/find "${EVIDENCE}" -mindepth 1 -type d -printf . | /usr/bin/wc -c)"
    files="$(/usr/bin/find "${EVIDENCE}" -mindepth 1 -type f -printf . | /usr/bin/wc -c)"
    entries="$(/usr/bin/find "${EVIDENCE}" -mindepth 1 -printf . | /usr/bin/wc -c)"
    [[ ! -d "${LOGS}" ]] || logs="$(/usr/bin/find "${LOGS}" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)"
    [[ ! -d "${RECORDS}" ]] || records="$(/usr/bin/find "${RECORDS}" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)"
    [[ ! -d "${TMP}" ]] || tmp="$(/usr/bin/find "${TMP}" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)"
    [[ ! -d "${LAUNCH}" ]] || launch="$(/usr/bin/find "${LAUNCH}" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)"
  fi
  /usr/bin/printf 'EVIDENCE_COUNTS\tentries=%s\tdirs=%s\tfiles=%s\tlogs=%s\trecords=%s\ttmp=%s\tlaunch=%s\n' "${entries}" "${dirs}" "${files}" "${logs}" "${records}" "${tmp}" "${launch}"
  /usr/bin/printf 'EXPECTED_PROGRESS\tcomplete_logs=0,4,8,12,16,19,23,27,31,35,39,43,47\tpartial_logs=3,7,11,15,18,22,26,30,34,38,42,46\trecords=0..9\ttmp=0..15\tlaunch=0..1\n'
}

emit_boundary_file() {
  local label="$1" path="$2" bytes digest
  if [[ ! -e "${path}" && ! -L "${path}" ]]; then
    /usr/bin/printf 'BOUNDARY\t%s\tpresent=false\tpath=%s\n' "${label}" "${path}"
    return
  fi
  if [[ -d "${path}" && ! -L "${path}" ]]; then
    /usr/bin/printf 'BOUNDARY\t%s\tpresent=true\ttype=dir\tpath=%s\tmode=%s\towner=%s\tdevice_inode=%s\n' "${label}" "${path}" "$(/usr/bin/stat -c '%a' -- "${path}")" "$(/usr/bin/stat -c '%U:%G' -- "${path}")" "$(/usr/bin/stat -c '%d:%i' -- "${path}")"
    return
  fi
  [[ -f "${path}" && ! -L "${path}" ]] || die "boundary path is a symlink or special entry: ${path}"
  bytes="$(/usr/bin/stat -c '%s' -- "${path}")"
  digest="$(sha256_file "${path}")"
  /usr/bin/printf 'BOUNDARY\t%s\tpresent=true\tpath=%s\tmode=%s\towner=%s\tdevice_inode=%s\tbytes=%s\tsha256=%s\n' "${label}" "${path}" "$(/usr/bin/stat -c '%a' -- "${path}")" "$(/usr/bin/stat -c '%U:%G' -- "${path}")" "$(/usr/bin/stat -c '%d:%i' -- "${path}")" "${bytes}" "${digest}"
  /usr/bin/printf 'BOUNDARY_RAW_BEGIN\t%s\n' "${label}"
  /usr/bin/cat -- "${path}"
  [[ "${bytes}" == '0' ]] || [[ "$(/usr/bin/tail -c 1 -- "${path}" | /usr/bin/od -An -tuC)" =~ 10 ]] || /usr/bin/printf '\n'
  /usr/bin/printf 'BOUNDARY_RAW_END\t%s\n' "${label}"
}

emit_path_fingerprint() {
  local label="$1" path="$2" type bytes='-' digest='-'
  if [[ ! -e "${path}" && ! -L "${path}" ]]; then
    /usr/bin/printf 'PATH_FINGERPRINT\t%s\tpresent=false\tpath=%s\n' "${label}" "${path}"
    return
  fi
  if [[ -d "${path}" && ! -L "${path}" ]]; then
    type='dir'
  elif [[ -f "${path}" && ! -L "${path}" ]]; then
    type='file'
    bytes="$(/usr/bin/stat -c '%s' -- "${path}")"
    digest="$(sha256_file "${path}")"
  else
    /usr/bin/printf 'PATH_FINGERPRINT\t%s\tpresent=true\ttype=special-or-symlink\tpath=%s\n' "${label}" "${path}"
    return
  fi
  /usr/bin/printf 'PATH_FINGERPRINT\t%s\tpresent=true\ttype=%s\tpath=%s\tmode=%s\towner=%s\tdevice_inode=%s\tbytes=%s\tsha256=%s\n' "${label}" "${type}" "${path}" "$(/usr/bin/stat -c '%a' -- "${path}")" "$(/usr/bin/stat -c '%U:%G' -- "${path}")" "$(/usr/bin/stat -c '%d:%i' -- "${path}")" "${bytes}" "${digest}"
}

emit_package_shallow_fingerprint() {
  local entry name type bytes digest
  emit_path_fingerprint PACKAGE "${PACKAGE}"
  [[ -d "${PACKAGE}" && ! -L "${PACKAGE}" ]] || return
  while IFS= read -r -d '' entry; do
    name="${entry#${PACKAGE}/}"
    if [[ -f "${entry}" && ! -L "${entry}" ]]; then
      type='file'
      bytes="$(/usr/bin/stat -c '%s' -- "${entry}")"
      digest="$(sha256_file "${entry}")"
    elif [[ -d "${entry}" && ! -L "${entry}" ]]; then
      type='dir'
      bytes='-'
      digest='-'
    else
      type='special-or-symlink'
      bytes='-'
      digest='-'
    fi
    /usr/bin/printf 'PACKAGE_ENTRY\t%s\ttype=%s\tmode=%s\towner=%s\tbytes=%s\tsha256=%s\n' "${name}" "${type}" "$(/usr/bin/stat -c '%a' -- "${entry}" 2>/dev/null || /usr/bin/printf '?')" "$(/usr/bin/stat -c '%U:%G' -- "${entry}" 2>/dev/null || /usr/bin/printf '?')" "${bytes}" "${digest}"
  done < <(/usr/bin/find "${PACKAGE}" -mindepth 1 -maxdepth 1 -print0 | /usr/bin/sort -z)
}

verify_lock_boundary() {
  if [[ ! -e "${SIMULATOR_LOCK}" && ! -L "${SIMULATOR_LOCK}" ]]; then
    /usr/bin/printf 'SIMULATOR_LOCK\tpresent=false\n'
    return
  fi
  [[ -f "${SIMULATOR_LOCK}" && ! -L "${SIMULATOR_LOCK}" ]] || die 'simulator lock is a directory, symlink, or special entry'
  [[ "$(/usr/bin/stat -c '%a:%U:%G:%s' -- "${SIMULATOR_LOCK}")" == '600:ubuntu:ubuntu:0' ]] || die 'simulator lock custody differs'
  /usr/bin/printf 'SIMULATOR_LOCK\tpresent=true\tmode=0600\towner=ubuntu:ubuntu\tbytes=0\tsha256=%s\tdevice_inode=%s\n' "$(sha256_file "${SIMULATOR_LOCK}")" "$(/usr/bin/stat -c '%d:%i' -- "${SIMULATOR_LOCK}")"
}

verify_host() {
  [[ "$(/usr/bin/id -un)" == "${EXPECTED_USER}" ]] || die 'remote user differs'
  [[ "$(/usr/bin/hostname)" == "${EXPECTED_HOST}" ]] || die 'remote hostname differs'
  [[ -f "${MACHINE_ID}" && ! -L "${MACHINE_ID}" ]] || die 'machine-id is not a regular non-symlink file'
  [[ "$(/usr/bin/stat -c '%s' -- "${MACHINE_ID}")" == "${MACHINE_ID_BYTES}" ]] || die 'machine-id byte length differs'
  [[ "$(sha256_file "${MACHINE_ID}")" == "${MACHINE_ID_SHA256}" ]] || die 'machine-id SHA-256 differs'
  /usr/bin/printf 'HOST_AUTHENTICATED\tuser=%s\thost=%s\tmachine_id_sha256=%s\tobserved_utc=%s\n' "${EXPECTED_USER}" "${EXPECTED_HOST}" "${MACHINE_ID_SHA256}" "$(/usr/bin/date -u '+%Y-%m-%dT%H:%M:%SZ')"
}

verify_package() {
  assert_real_dir "${PACKAGE}" 700
  assert_children "${PACKAGE}" $'m4-run002-q4-build-77131ff6-v7.py\nm4-run002-q4-qualify-77131ff6-attempt-006.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nm4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json\nm4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json\nm4_run002_q4_attempt005_run001_replay_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py\nverify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py\nverify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py\nverify_m4_run002_q4_attempt005_run001_replay_failure_closure.py'
  assert_file "${QUALIFIER}" 400 111469 d8b8899617add2c8d2e46338c64c4a615000165cdd65e02af05d07e9caf9bcaf
  assert_file "${BUILDER}" 400 98146 94ed7903d661c8d7f0d9b5f8af2ebf6386bedb4d2154923a9199fe52d6940dd2
  assert_file "${A2_CLOSURE}" 400 26816 133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48
  assert_file "${A2_VERIFIER}" 400 6400 086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e
  assert_file "${A3_CLOSURE}" 400 17802 68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1
  assert_file "${A3_VERIFIER}" 400 16408 095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0
  assert_file "${A4_CLOSURE}" 400 18933 53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b
  assert_file "${A4_VERIFIER}" 400 21189 8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9
  assert_file "${A5_CLOSURE}" 400 29339 e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a
  assert_file "${A5_VERIFIER}" 400 32906 04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3
  /usr/bin/printf 'PACKAGE_AUTHENTICATED\tmembers=10\n'
}

verify_bundle() {
  local heads
  assert_file "${BUNDLE}" 400 "${BUNDLE_BYTES}" "${BUNDLE_SHA256}"
  heads="$(git_ro bundle list-heads "${BUNDLE}")" || die 'could not list G8 bundle heads'
  [[ "${heads}" == "${G8} ${BRANCH_REF}" ]] || die 'G8 bundle head differs'
  git_ro -C "${CANONICAL_ROOT}" bundle verify "${BUNDLE}" >/dev/null 2>&1 || die 'G8 bundle verification failed'
  /usr/bin/printf 'BUNDLE_AUTHENTICATED\tbytes=%s\tsha256=%s\thead=%s\n' "${BUNDLE_BYTES}" "${BUNDLE_SHA256}" "${G8}"
}

verify_root_if_present() {
  local status head origin
  if [[ ! -e "${ROOT}" && ! -L "${ROOT}" ]]; then
    /usr/bin/printf 'ROOT_STATE\tpresent=false\n'
    return
  fi
  assert_real_dir "${ROOT}" 700
  if [[ ! -d "${ROOT}/.git" || -L "${ROOT}/.git" ]]; then
    /usr/bin/printf 'ROOT_STATE\tpresent=true\tcheckout=false\tclassification=reserved-or-partial-pre-git\n'
    return
  fi
  if ! head="$(git_ro -C "${ROOT}" rev-parse HEAD 2>/dev/null)"; then
    /usr/bin/printf 'ROOT_STATE\tpresent=true\tcheckout=false\tclassification=partial-git-without-head\n'
    return
  fi
  [[ "${head}" == "${G8}" ]] || die 'ROOT HEAD differs from G8'
  [[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^{tree}')" == "${G8_TREE}" ]] || die 'ROOT Git object tree differs'
  origin="$(git_ro -C "${ROOT}" config --get remote.origin.url 2>/dev/null || true)"
  if ! git_ro -C "${ROOT}" diff-index --quiet HEAD --; then
    /usr/bin/printf 'ROOT_STATE\tpresent=true\tcheckout=false\tclassification=cloned-or-partial-pre-checkout\thead=%s\ttree=%s\torigin=%s\n' "${G8}" "${G8_TREE}" "${origin}"
    return
  fi
  [[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^{tree}')" == "${G8_TREE}" ]] || die 'ROOT tree differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^)" == "${G7}" ]] || die 'ROOT parent differs'
  [[ "$(git_ro -C "${ROOT}" symbolic-ref --quiet HEAD)" == "${BRANCH_REF}" ]] || die 'ROOT branch differs'
  [[ "${origin}" == "${ORIGIN}" ]] || die 'ROOT origin differs'
  git_ro -C "${ROOT}" diff --quiet -- || die 'ROOT tracked worktree differs'
  git_ro -C "${ROOT}" diff --cached --quiet -- || die 'ROOT index differs'
  status="$(git_ro -C "${ROOT}" status --porcelain=v1 --untracked-files=all)" || die 'could not inspect ROOT status'
  [[ -z "${status}" || "${status}" == "?? ${Q4_V5_REL}" ]] || die 'ROOT untracked state exceeds Q4 boundary'
  /usr/bin/printf 'ROOT_STATE\tpresent=true\thead=%s\ttree=%s\tstatus_base64=' "${G8}" "${G8_TREE}"
  /usr/bin/printf '%s' "${status}" | /usr/bin/base64 --wrap=0
  /usr/bin/printf '\n'
}

derive_failure_stage() {
  local stage path code expected suffix present expected_files
  local inferred='' last_complete='none' first_missing='' gap_seen='0'
  local -a stages=(
    q4-attempt002-failure-replay q4-attempt003-failure-replay
    q4-attempt004-failure-replay q4-attempt005-failure-replay
    bash-syntax mount-probe pytest junit-verify failure-replay
    host-only inactive-gate q4-builder
  )
  if [[ -d "${LOGS}" && ! -L "${LOGS}" ]]; then
    for stage in "${stages[@]}"; do
      path="${LOGS}/${stage}.exit-status"
      present='0'
      expected_files='4'
      [[ "${stage}" != 'bash-syntax' ]] || expected_files='3'
      for suffix in stdout stderr exit-status; do
        [[ ! -e "${LOGS}/${stage}.${suffix}" && ! -L "${LOGS}/${stage}.${suffix}" ]] || present=$((present + 1))
      done
      if [[ "${stage}" != 'bash-syntax' ]]; then
        [[ ! -e "${LOGS}/${stage}.launcher-stderr" && ! -L "${LOGS}/${stage}.launcher-stderr" ]] || present=$((present + 1))
      fi
      if [[ "${gap_seen}" == '1' && "${present}" != '0' ]]; then
        die "later stage artifacts follow an incomplete or failed stage: ${stage}"
      fi
      if [[ "${present}" == '0' ]]; then
        [[ -n "${first_missing}" ]] || first_missing="${stage}"
        gap_seen='1'
        continue
      fi
      if [[ "${present}" != "${expected_files}" ]]; then
        /usr/bin/printf 'STAGE_PARTIAL\t%s\tfiles=%s\texpected_complete_files=%s\n' "${stage}" "${present}" "${expected_files}"
        [[ -n "${first_missing}" ]] || first_missing="${stage}"
        gap_seen='1'
        continue
      fi
      if [[ -f "${path}" && ! -L "${path}" ]]; then
        code="$(/usr/bin/tr -d '\r\n' <"${path}")"
        [[ "${code}" =~ ^[0-9]+$ ]] || die "non-numeric exit status for ${stage}"
        expected='0'
        [[ "${stage}" != 'inactive-gate' ]] || expected='1'
        /usr/bin/printf 'STAGE_STATUS\t%s\texit=%s\texpected=%s\n' "${stage}" "${code}" "${expected}"
        if [[ "${code}" == "${expected}" ]]; then
          [[ -z "${inferred}" ]] || die 'a completed stage follows a failed stage'
          last_complete="${stage}"
        else
          [[ -z "${inferred}" ]] || die 'multiple failed-stage exit statuses exist'
          inferred="${stage}"
          gap_seen='1'
        fi
      else
        die "complete file count lacks regular exit-status: ${stage}"
      fi
    done
  fi
  if [[ -z "${inferred}" && -f "${SCRATCH}/logs/clone.exit-status" ]]; then
    code="$(/usr/bin/tr -d '\r\n' <"${SCRATCH}/logs/clone.exit-status")"
    [[ "${code}" == '0' ]] || inferred='clone'
  fi
  if [[ -z "${inferred}" && -f "${SCRATCH}/logs/bundle-verify.exit-status" ]]; then
    code="$(/usr/bin/tr -d '\r\n' <"${SCRATCH}/logs/bundle-verify.exit-status")"
    [[ "${code}" == '0' ]] || inferred='bundle-verify'
  fi
  if [[ -z "${inferred}" ]]; then
    if [[ "${last_complete}" == 'q4-builder' ]]; then
      inferred='post-builder-qualifier-or-driver'
    elif [[ ! -d "${ROOT}" ]]; then
      inferred='qualifier-pre-root'
    elif [[ ! -d "${EVIDENCE}" ]]; then
      inferred='qualifier-pre-evidence'
    elif [[ -n "${first_missing}" ]]; then
      inferred="before-or-during-${first_missing}"
    else
      inferred='undetermined-preserved-boundary'
    fi
  fi
  /usr/bin/printf 'FAILURE_DERIVATION\tinferred_stage=%s\tlast_completed=%s\tfirst_missing=%s\n' "${inferred}" "${last_complete}" "${first_missing}"
  readonly INFERRED_STAGE="${inferred}"
}

verify_zero_relevant_processes() {
  local line pattern count=0 snapshot
  local -a patterns=(
    'm4-run002-q4-(qualify|build)-[^[:space:]]*'
    'commands_m4_sparse_multicast_run002[.]sh'
    'commands_m4_sparse_multicast[.]sh'
    'm4_run002_activation_gate[.]py'
    'run_m4_sparse_multicast[.]py'
    '(^|[[:space:]/])cslc([[:space:]]|$)'
    '(^|[[:space:]/])cs_python([[:space:]]|$)'
    '(^|[[:space:]/])sdk_debug_shell([[:space:]]|$)'
    'sdk-cbcore-2[.]10[.]0-sdk-202604101435-4586d3f0d8[.]sif'
    '(^|[[:space:]/])(cs_sim|cerebras_sim|fabric_simulator|simfab)([[:space:]]|$)'
    '(^|[[:space:]/])(apptainer|singularity)([[:space:]]|$)'
  )
  if ! snapshot="$(/usr/bin/ps -ww -eo pid=,ppid=,args=)"; then
    /usr/bin/printf 'RELEVANT_PROCESS_CENSUS\tdiagnostic_only=true\tnonfatal=true\tavailable=false\tcount=unknown\n'
    return 0
  fi
  /usr/bin/printf 'RELEVANT_PROCESS_MATCHES_BEGIN\n'
  while IFS= read -r line; do
    [[ -n "${line}" ]] || continue
    for pattern in "${patterns[@]}"; do
      if [[ "${line}" =~ ${pattern} ]]; then
        /usr/bin/printf '%s\n' "${line}"
        count=$((count + 1))
        break
      fi
    done
  done <<<"${snapshot}"
  /usr/bin/printf 'RELEVANT_PROCESS_MATCHES_END\tcount=%s\n' "${count}"
  /usr/bin/printf 'RELEVANT_PROCESS_CENSUS\tdiagnostic_only=true\tnonfatal=true\tcount=%s\n' "${count}"
}

verify_host
/usr/bin/printf 'PRIOR_LAUNCH_OBSERVATION\tssh_exit=1\touter_die_exit=97\tqualifier_die_exit=1\tstrongest_inference=qualifier-failed\n'
/usr/bin/printf 'AUDIT_V1_LAUNCH_OBSERVATION\tstdin_broken_pipe=true\tcaptured_streams_emitted=false\tretry_performed=false\n'
verify_zero_relevant_processes
emit_package_shallow_fingerprint
emit_path_fingerprint BUNDLE "${BUNDLE}"
verify_package
verify_bundle
verify_root_if_present

emit_inventory SCRATCH "${SCRATCH}"
emit_inventory EVIDENCE "${EVIDENCE}"
emit_inventory DATASET "${DATASET}"
emit_path_fingerprint GATE_E "${GATE_E}"
emit_evidence_counts
emit_log_bodies SCRATCH_LOGS "${SCRATCH}/logs"
emit_log_bodies EVIDENCE_LOGS "${LOGS}"
emit_json_record_bodies
derive_failure_stage

if [[ -e "${UNBOUND}" || -L "${UNBOUND}" ]]; then
  assert_file "${UNBOUND}" 400 37 319b577efe63b4a5e6cfb273b8914e16e301f322bb95c621a1294b7e177a77e6
  /usr/bin/printf 'UNBOUND_STATE\tpresent=true\tmode=0400\tbytes=37\tsha256=319b577efe63b4a5e6cfb273b8914e16e301f322bb95c621a1294b7e177a77e6\n'
else
  /usr/bin/printf 'UNBOUND_STATE\tpresent=false\n'
fi

emit_boundary_file RUN002_CLAIM "${RUN002_CLAIM}"
emit_boundary_file RUN002_RESULTS_MARKER "${RUN002_RESULTS}"
verify_lock_boundary
for q4_rel in "${Q4_V2_REL}" "${Q4_V3_REL}" "${Q4_V4_REL}" "${Q4_V5_REL}"; do
  emit_boundary_file "ROOT_${q4_rel##*/}" "${ROOT}/${q4_rel}"
  emit_boundary_file "CANONICAL_${q4_rel##*/}" "${CANONICAL_ROOT}/${q4_rel}"
done
assert_absent "${RUN002_CLAIM}"
assert_absent "${RUN002_RESULTS}"
for q4_rel in "${Q4_V2_REL}" "${Q4_V3_REL}" "${Q4_V4_REL}"; do
  assert_absent "${ROOT}/${q4_rel}"
done
for q4_rel in "${Q4_V2_REL}" "${Q4_V3_REL}" "${Q4_V4_REL}" "${Q4_V5_REL}"; do
  assert_absent "${CANONICAL_ROOT}/${q4_rel}"
done
if [[ -e "${ROOT}/${Q4_V5_REL}" || -L "${ROOT}/${Q4_V5_REL}" ]]; then
  [[ -f "${ROOT}/${Q4_V5_REL}" && ! -L "${ROOT}/${Q4_V5_REL}" ]] || die 'ROOT Q4-v5 is not regular'
  [[ "$(/usr/bin/stat -c '%a:%U:%G' -- "${ROOT}/${Q4_V5_REL}")" == '600:ubuntu:ubuntu' ]] || die 'ROOT Q4-v5 custody differs'
  /usr/bin/grep -Fq -- '"schema":"waferqeq.m4-sparse-multicast-run002-preactivation-qualification"' "${ROOT}/${Q4_V5_REL}" || die 'ROOT Q4-v5 schema differs'
  /usr/bin/grep -Fq -- '"version":5' "${ROOT}/${Q4_V5_REL}" || die 'ROOT Q4-v5 version differs'
  /usr/bin/grep -Fq -- '"governance_commit":"77131ff68d2aa59c7b2532a6c7e20fc645f5867e"' "${ROOT}/${Q4_V5_REL}" || die 'ROOT Q4-v5 governance differs'
  /usr/bin/printf 'ROOT_Q4_V5_CLASSIFICATION\tpresent=true\tauthenticated=true\n'
else
  /usr/bin/printf 'ROOT_Q4_V5_CLASSIFICATION\tpresent=false\n'
fi
/usr/bin/printf 'QUALIFICATION_BOUNDARIES\troot_q4_v2_v3_v4_absent=true\tcanonical_q4_v2_v3_v4_v5_absent=true\trun002_claim_absent=true\trun002_results_absent=true\n'

/usr/bin/printf 'ATTEMPT006_FAILURE_READONLY_AUDIT_V2_COMPLETE\tstatus=preserved-terminal-state-audited\tinferred_stage=%s\tread_only=true\tretry_performed=false\n' "${INFERRED_STAGE}"
