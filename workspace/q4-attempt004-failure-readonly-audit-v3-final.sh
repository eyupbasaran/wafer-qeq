#!/bin/bash

# Read-only evidence audit for the preserved attempt-004 terminal failure.
#
# This script does not open SSH and performs no filesystem mutation.  If a
# later, separately controlled SSH process streams it to the authorized host,
# use a sterile shell such as:
#   /usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu \
#     PATH=/usr/bin:/bin /usr/bin/bash --noprofile --norc -s
#
# The audit authenticates the host, frozen package and bundle, exact clean G6
# checkout, retained pre-failure evidence, terminal mount-probe exit, downstream
# absences, run-002 namespace absences, and a zero prohibited-process census.

set -Eeuo pipefail
umask 077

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

readonly F='c24ec9955f330a81c912a9005d00d938fe83898a'
readonly R='aac03152703fc91c3d9af7e5cb2ff291289f10a6'
readonly G3='33deff448d313e99e7e443aa8ea8cdb60d823c2a'
readonly G4='508d5e5b5cc7264e90717f93d4123779162a56e9'
readonly G4R='3d3a78f4c6442e4e9c3479360d0d942b81941041'
readonly G5='98b8805bd69ecd588287b9cb98d563383a1f245a'
readonly G6='72a56bd5a3769204818ae01c756d0da516e59c04'
readonly G6_TREE='e7ac3eb1d16a63fbc6500f384fa2e69435459da1'
readonly BRANCH='agent/m4-sparse-multicast-v2'
readonly BRANCH_REF="refs/heads/${BRANCH}"
readonly ORIGIN='https://github.com/eyupbasaran/wafer-qeq.git'

readonly PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-72a56bd5-attempt-004'
readonly QUALIFIER="${PACKAGE}/m4-run002-q4-qualify-72a56bd5-attempt-004.sh"
readonly BUILDER="${PACKAGE}/m4-run002-q4-build-72a56bd5-v5.py"
readonly ATTEMPT002_CLOSURE="${PACKAGE}/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json"
readonly ATTEMPT002_VERIFIER="${PACKAGE}/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py"
readonly ATTEMPT003_CLOSURE="${PACKAGE}/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json"
readonly ATTEMPT003_VERIFIER="${PACKAGE}/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py"

readonly BUNDLE='/home/ubuntu/wafer-qeq-m4-g6-72a56bd5a376.bundle'
readonly BUNDLE_BYTES='3561224'
readonly BUNDLE_SHA256='601bd36371510355920214681945cc3816bcf4743a91ba1219d3773469212cac'

readonly ROOT='/home/ubuntu/wafer-qeq-m4-g6-72a56bd5-q4-attempt-004'
readonly SCRATCH='/home/ubuntu/wafer-qeq-m4-g6-72a56bd5-q4-attempt-004-scratch'
readonly EVIDENCE="${ROOT}/results/m4-run002-q4-preactivation-72a56bd5-attempt-004"
readonly LOGS="${EVIDENCE}/logs"
readonly RECORDS="${EVIDENCE}/records"
readonly TMP="${EVIDENCE}/tmp"
readonly LAUNCH="${EVIDENCE}/launch"
readonly STAGED_BUILDER="${LAUNCH}/m4-run002-q4-build-72a56bd5-v5.py"
readonly UNBOUND='/home/ubuntu/waferqeq-q4-unbound-control-72a56bd5-attempt-004.txt'

readonly Q4_V2_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v2.json'
readonly Q4_V3_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v3.json'
readonly Q4_V2="${ROOT}/${Q4_V2_REL}"
readonly Q4_V3="${ROOT}/${Q4_V3_REL}"
readonly RUN002_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-002.claim'
readonly RUN002_RESULTS="${ROOT}/results/m4-v2-run-002"
readonly CANONICAL_ROOT='/home/ubuntu/wafer-qeq'
readonly PRIOR001_ROOT='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4'
readonly PRIOR002_ROOT='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-attempt-002'
readonly PRIOR003_ROOT='/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003'

readonly DATASET="${ROOT}/data/generated/lammps-reaxff-cho105-exact-v1"
readonly GATE_E="${ROOT}/evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
readonly TRACKED_ATTEMPT002_CLOSURE="${ROOT}/provenance/m4/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json"
readonly TRACKED_ATTEMPT002_VERIFIER_V1="${ROOT}/tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py"
readonly TRACKED_ATTEMPT002_VERIFIER="${ROOT}/tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py"
readonly TRACKED_ATTEMPT003_CLOSURE="${ROOT}/provenance/m4/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json"
readonly TRACKED_ATTEMPT003_VERIFIER="${ROOT}/tools/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py"

readonly EMPTY_SHA256='e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
readonly STATUS_ZERO_SHA256='9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa'
readonly STATUS_ONE_SHA256='4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865'
readonly LAUNCHER_PREFIX_BYTES='175'
readonly LAUNCHER_PREFIX_SHA256='e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e'

die() {
  /usr/bin/printf 'ATTEMPT004_READONLY_AUDIT_ERROR: %s\n' "$*" >&2
  exit 97
}

sha256_file() {
  /usr/bin/sha256sum -- "$1" | /usr/bin/awk '{print $1}'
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

assert_file() {
  local path="$1"
  local expected_mode="$2"
  local expected_bytes="$3"
  local expected_sha="$4"
  [[ -f "${path}" && ! -L "${path}" ]] \
    || die "not a regular non-symlink file: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] \
    || die "noncanonical file: ${path}"
  [[ "$(/usr/bin/stat -c '%a' -- "${path}")" == "${expected_mode}" ]] \
    || die "wrong file mode: ${path}"
  [[ "$(/usr/bin/stat -c '%U:%G' -- "${path}")" == 'ubuntu:ubuntu' ]] \
    || die "wrong file owner: ${path}"
  [[ "$(/usr/bin/stat -c '%s' -- "${path}")" == "${expected_bytes}" ]] \
    || die "wrong file size: ${path}"
  [[ "$(sha256_file "${path}")" == "${expected_sha}" ]] \
    || die "wrong file SHA-256: ${path}"
}

assert_observed_file() {
  local path="$1"
  local expected_mode="$2"
  [[ -f "${path}" && ! -L "${path}" ]] \
    || die "not a regular non-symlink file: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] \
    || die "noncanonical file: ${path}"
  [[ "$(/usr/bin/stat -c '%a' -- "${path}")" == "${expected_mode}" ]] \
    || die "wrong file mode: ${path}"
  [[ "$(/usr/bin/stat -c '%U:%G' -- "${path}")" == 'ubuntu:ubuntu' ]] \
    || die "wrong file owner: ${path}"
}

assert_exact_children() {
  local directory="$1"
  local expected="$2"
  local observed
  observed="$(/usr/bin/find "${directory}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die "could not inventory directory: ${directory}"
  [[ "${observed}" == "${expected}" ]] \
    || die "directory inventory differs: ${directory}"
}

git_ro() {
  /usr/bin/env -i HOME=/home/ubuntu PATH=/usr/bin:/bin LC_ALL=C \
    GIT_OPTIONAL_LOCKS=0 GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null \
    /usr/bin/git -c core.fsmonitor=false -c core.hooksPath=/dev/null "$@"
}

print_inventory() {
  local label="$1"
  local path="$2"
  /usr/bin/printf 'INVENTORY_%s_BEGIN path=%s\n' "${label}" "${path}"
  /usr/bin/find "${path}" -mindepth 1 \
    -printf '%y\t%m\t%U:%G\t%s\t%D:%i\t%p\n' | /usr/bin/sort
  /usr/bin/printf 'INVENTORY_%s_END\n' "${label}"
}

print_raw_file() {
  local label="$1"
  local path="$2"
  local sha
  sha="$(sha256_file "${path}")" || die "could not hash observed file: ${path}"
  /usr/bin/printf 'FILE_%s_STAT path=%s type=%s mode=%s owner=%s bytes=%s device_inode=%s sha256=%s\n' \
    "${label}" "${path}" \
    "$(/usr/bin/stat -Lc '%F' -- "${path}")" \
    "$(/usr/bin/stat -Lc '%a' -- "${path}")" \
    "$(/usr/bin/stat -Lc '%U:%G' -- "${path}")" \
    "$(/usr/bin/stat -Lc '%s' -- "${path}")" \
    "$(/usr/bin/stat -Lc '%d:%i' -- "${path}")" \
    "${sha}"
  /usr/bin/printf 'FILE_%s_RAW_BEGIN\n' "${label}"
  /usr/bin/cat -- "${path}"
  /usr/bin/printf '\nFILE_%s_RAW_END\n' "${label}"
  /usr/bin/printf 'FILE_%s_BASE64=' "${label}"
  /usr/bin/base64 -w 0 -- "${path}"
  /usr/bin/printf '\n'
}

verify_host() {
  [[ "$(/usr/bin/id -un)" == "${EXPECTED_USER}" ]] \
    || die 'remote user differs'
  [[ "$(/usr/bin/hostname)" == "${EXPECTED_HOST}" ]] \
    || die 'remote hostname differs'
  [[ -f "${MACHINE_ID}" && ! -L "${MACHINE_ID}" ]] \
    || die 'machine-id is not a regular non-symlink file'
  [[ "$(/usr/bin/stat -c '%s' -- "${MACHINE_ID}")" == "${MACHINE_ID_BYTES}" ]] \
    || die 'machine-id byte size differs'
  [[ "$(sha256_file "${MACHINE_ID}")" == "${MACHINE_ID_SHA256}" ]] \
    || die 'machine-id SHA-256 differs'
  /usr/bin/printf 'HOST_AUTHENTICATED user=%s hostname=%s machine_id_sha256=%s\n' \
    "${EXPECTED_USER}" "${EXPECTED_HOST}" "${MACHINE_ID_SHA256}"
}

verify_package() {
  assert_real_dir "${PACKAGE}" 700
  assert_exact_children "${PACKAGE}" \
    $'m4-run002-q4-build-72a56bd5-v5.py\nm4-run002-q4-qualify-72a56bd5-attempt-004.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nm4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py\nverify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py'
  [[ "$(/usr/bin/find "${PACKAGE}" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '6' ]] \
    || die 'package does not contain exactly six regular files'
  [[ "$(/usr/bin/find "${PACKAGE}" -mindepth 1 -maxdepth 1 -type l -printf . | /usr/bin/wc -c)" == '0' ]] \
    || die 'package contains a symlink'
  assert_file "${QUALIFIER}" 400 67511 \
    'fea5dcd67f0c54372a0a7a0f6d9a53795d6e28389680f7b1f2161f961a16fe78'
  assert_file "${BUILDER}" 400 77740 \
    '41d2f830c8e7653959c7465430f0391e61d65711e324677782d7cef925e74f97'
  assert_file "${ATTEMPT002_CLOSURE}" 400 26816 \
    '133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48'
  assert_file "${ATTEMPT002_VERIFIER}" 400 6400 \
    '086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e'
  assert_file "${ATTEMPT003_CLOSURE}" 400 17802 \
    '68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1'
  assert_file "${ATTEMPT003_VERIFIER}" 400 16408 \
    '095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0'
  /usr/bin/printf 'PACKAGE_AUTHENTICATED path=%s members=6\n' "${PACKAGE}"
}

verify_bundle() {
  local heads verify_output
  assert_file "${BUNDLE}" 400 "${BUNDLE_BYTES}" "${BUNDLE_SHA256}"
  heads="$(git_ro bundle list-heads "${BUNDLE}")" \
    || die 'could not list bundle heads'
  [[ "${heads}" == "${G6} ${BRANCH_REF}" ]] \
    || die 'bundle does not have the sole frozen G6 branch head'
  verify_output="$(git_ro -C "${ROOT}" bundle verify "${BUNDLE}" 2>&1)" \
    || die 'bundle verification failed'
  /usr/bin/printf 'BUNDLE_AUTHENTICATED path=%s bytes=%s sha256=%s sole_head=%s\n' \
    "${BUNDLE}" "${BUNDLE_BYTES}" "${BUNDLE_SHA256}" "${heads}"
  /usr/bin/printf 'BUNDLE_VERIFY_OUTPUT_BEGIN\n%s\nBUNDLE_VERIFY_OUTPUT_END\n' "${verify_output}"
}

verify_root() {
  local status ignored ignored_path
  assert_real_dir "${ROOT}" 700
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD)" == "${G6}" ]] \
    || die 'ROOT HEAD is not exact G6'
  [[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^{tree}')" == "${G6_TREE}" ]] \
    || die 'ROOT tree is not exact G6 tree'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^)" == "${G5}" ]] \
    || die 'ROOT G6 parent is not G5'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^)" == "${G4R}" ]] \
    || die 'ROOT lineage does not contain G4R at depth two'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^)" == "${G4}" ]] \
    || die 'ROOT lineage does not contain G4 at depth three'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^^)" == "${G3}" ]] \
    || die 'ROOT lineage does not contain G3 at depth four'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^^^)" == "${R}" ]] \
    || die 'ROOT lineage does not contain R at depth five'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^^^^)" == "${F}" ]] \
    || die 'ROOT lineage does not contain F at depth six'
  [[ "$(git_ro -C "${ROOT}" symbolic-ref --quiet HEAD)" == "${BRANCH_REF}" ]] \
    || die 'ROOT branch differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse "refs/remotes/origin/${BRANCH}")" == "${G6}" ]] \
    || die 'ROOT origin branch ref is not exact G6'
  [[ "$(git_ro -C "${ROOT}" config --get remote.origin.url)" == "${ORIGIN}" ]] \
    || die 'ROOT origin differs'
  status="$(git_ro -C "${ROOT}" status --porcelain=v1 --untracked-files=all)" \
    || die 'could not inspect ROOT status'
  [[ -z "${status}" ]] || die 'ROOT is not Git-clean'
  git_ro -C "${ROOT}" diff --quiet -- \
    || die 'ROOT has an unstaged tracked change'
  git_ro -C "${ROOT}" diff --cached --quiet -- \
    || die 'ROOT has a staged tracked change'
  ignored="$(git_ro -C "${ROOT}" ls-files --others --ignored --exclude-standard)" \
    || die 'could not enumerate ignored ROOT files'
  while IFS= read -r ignored_path; do
    [[ -n "${ignored_path}" ]] || continue
    case "${ignored_path}" in
      data/generated/lammps-reaxff-cho105-exact-v1/arrays.npz|\
      data/generated/lammps-reaxff-cho105-exact-v1/manifest.json|\
      data/generated/lammps-reaxff-cho105-exact-v1/source-evidence.npz|\
      evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz|\
      results/m4-run002-q4-preactivation-72a56bd5-attempt-004/*) ;;
      *) die "unexpected ignored file exists in ROOT: ${ignored_path}" ;;
    esac
  done <<<"${ignored}"
  /usr/bin/printf 'ROOT_IGNORED_FILE_INVENTORY_BEGIN\n%s\nROOT_IGNORED_FILE_INVENTORY_END\n' "${ignored}"

  assert_file "${TRACKED_ATTEMPT002_CLOSURE}" 600 26816 \
    '133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48'
  assert_file "${TRACKED_ATTEMPT002_VERIFIER_V1}" 600 33541 \
    'a17b9c28e8b7d92ab1d34994d5374b28d2d444485f219a59ef76f9a9acd55e2e'
  assert_file "${TRACKED_ATTEMPT002_VERIFIER}" 600 6400 \
    '086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e'
  assert_file "${TRACKED_ATTEMPT003_CLOSURE}" 600 17802 \
    '68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1'
  assert_file "${TRACKED_ATTEMPT003_VERIFIER}" 600 16408 \
    '095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0'
  /usr/bin/cmp -s -- "${ATTEMPT002_CLOSURE}" "${TRACKED_ATTEMPT002_CLOSURE}" \
    || die 'package/tracked attempt-002 closures differ'
  /usr/bin/cmp -s -- "${ATTEMPT002_VERIFIER}" "${TRACKED_ATTEMPT002_VERIFIER}" \
    || die 'package/tracked attempt-002 verifiers differ'
  /usr/bin/cmp -s -- "${ATTEMPT003_CLOSURE}" "${TRACKED_ATTEMPT003_CLOSURE}" \
    || die 'package/tracked attempt-003 closures differ'
  /usr/bin/cmp -s -- "${ATTEMPT003_VERIFIER}" "${TRACKED_ATTEMPT003_VERIFIER}" \
    || die 'package/tracked attempt-003 verifiers differ'

  assert_file "${STAGED_BUILDER}" 400 77740 \
    '41d2f830c8e7653959c7465430f0391e61d65711e324677782d7cef925e74f97'
  /usr/bin/cmp -s -- "${BUILDER}" "${STAGED_BUILDER}" \
    || die 'package/staged builders differ'

  assert_real_dir "${DATASET}" 700
  assert_exact_children "${DATASET}" $'arrays.npz\nmanifest.json\nsource-evidence.npz'
  assert_file "${DATASET}/manifest.json" 600 7098 \
    '2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b'
  assert_file "${DATASET}/arrays.npz" 600 1485578 \
    '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83'
  assert_file "${DATASET}/source-evidence.npz" 600 1746382 \
    '9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74'
  assert_file "${GATE_E}" 600 30082067 \
    'd0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f'
  assert_file "${UNBOUND}" 600 37 \
    'c42773c34277209279f94264d7517e9f3ba1dec815732e8f32faacbcef6cb112'
  /usr/bin/printf 'ROOT_AUTHENTICATED path=%s head=%s tree=%s clean=true\n' \
    "${ROOT}" "${G6}" "${G6_TREE}"
}

verify_preserved_layout() {
  local records_inventory record_name
  assert_real_dir "${SCRATCH}" 700
  assert_real_dir "${SCRATCH}/logs" 700
  assert_exact_children "${SCRATCH}" 'logs'
  assert_exact_children "${SCRATCH}/logs" \
    $'bundle-verify.exit-status\nbundle-verify.stderr\nbundle-verify.stdout\nclone.exit-status\nclone.stderr\nclone.stdout'
  while IFS= read -r record_name; do
    [[ -n "${record_name}" ]] || continue
    assert_observed_file "${SCRATCH}/logs/${record_name}" 600
  done < <(/usr/bin/find "${SCRATCH}/logs" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)
  assert_file "${SCRATCH}/logs/clone.exit-status" 600 2 "${STATUS_ZERO_SHA256}"
  assert_file "${SCRATCH}/logs/bundle-verify.exit-status" 600 2 "${STATUS_ZERO_SHA256}"

  assert_real_dir "${ROOT}/results" 700
  assert_exact_children "${ROOT}/results" \
    'm4-run002-q4-preactivation-72a56bd5-attempt-004'
  assert_real_dir "${EVIDENCE}" 700
  assert_real_dir "${LOGS}" 700
  assert_real_dir "${RECORDS}" 700
  assert_real_dir "${TMP}" 700
  assert_real_dir "${LAUNCH}" 700
  assert_exact_children "${EVIDENCE}" $'launch\nlogs\nrecords\ntmp'
  assert_exact_children "${LAUNCH}" 'm4-run002-q4-build-72a56bd5-v5.py'
  assert_exact_children "${LOGS}" \
    $'bash-syntax.exit-status\nbash-syntax.stderr\nbash-syntax.stdout\nmount-probe.exit-status\nmount-probe.launcher-stderr\nmount-probe.stderr\nmount-probe.stdout\nq4-attempt002-failure-replay.exit-status\nq4-attempt002-failure-replay.launcher-stderr\nq4-attempt002-failure-replay.stderr\nq4-attempt002-failure-replay.stdout\nq4-attempt003-failure-replay.exit-status\nq4-attempt003-failure-replay.launcher-stderr\nq4-attempt003-failure-replay.stderr\nq4-attempt003-failure-replay.stdout'
  assert_exact_children "${TMP}" \
    $'g4-changes.actual\ng4-changes.expected\ng4r-changes.actual\ng4r-changes.expected\ng5-changes.actual\ng5-changes.expected\ng6-changes.actual\ng6-changes.expected\npe-before.csl\npe-reverse-normalized.csl'

  records_inventory="$(/usr/bin/find "${RECORDS}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not inventory preserved records'
  [[ -n "${records_inventory}" ]] || die 'preserved records inventory is empty'
  while IFS= read -r record_name; do
    [[ -n "${record_name}" ]] || continue
    case "${record_name}" in
      mount-probe.json|process-census-pre.json|qualified-output-probe.json) ;;
      *) die "unexpected pre-failure record exists: ${record_name}" ;;
    esac
    assert_observed_file "${RECORDS}/${record_name}" 600
  done <<<"${records_inventory}"
  assert_observed_file "${RECORDS}/process-census-pre.json" 600
  /usr/bin/grep -Fq -- '"relevant_process_count":0' "${RECORDS}/process-census-pre.json" \
    || die 'retained pre-census is not zero'

  /usr/bin/printf 'PRESERVED_RECORD_MEMBER_LIST_BEGIN\n%s\nPRESERVED_RECORD_MEMBER_LIST_END\n' \
    "${records_inventory}"
}

verify_logs() {
  local label path identity prefix_sha
  local -a labels=(
    q4-attempt002-failure-replay.stdout
    q4-attempt002-failure-replay.launcher-stderr
    q4-attempt002-failure-replay.stderr
    q4-attempt002-failure-replay.exit-status
    q4-attempt003-failure-replay.stdout
    q4-attempt003-failure-replay.launcher-stderr
    q4-attempt003-failure-replay.stderr
    q4-attempt003-failure-replay.exit-status
    mount-probe.stdout
    mount-probe.launcher-stderr
    mount-probe.stderr
    mount-probe.exit-status
  )
  local -A seen_identity=()

  assert_file "${LOGS}/bash-syntax.stdout" 600 0 "${EMPTY_SHA256}"
  assert_file "${LOGS}/bash-syntax.stderr" 600 0 "${EMPTY_SHA256}"
  assert_file "${LOGS}/bash-syntax.exit-status" 600 2 "${STATUS_ZERO_SHA256}"

  assert_file "${LOGS}/q4-attempt002-failure-replay.stdout" 600 506 \
    '567bda62874d488ec63e649bff3d1983788bd5dd3f2df04f020a8b4d750c8ad3'
  assert_file "${LOGS}/q4-attempt002-failure-replay.launcher-stderr" 600 175 \
    "${LAUNCHER_PREFIX_SHA256}"
  assert_file "${LOGS}/q4-attempt002-failure-replay.stderr" 600 0 "${EMPTY_SHA256}"
  assert_file "${LOGS}/q4-attempt002-failure-replay.exit-status" 600 2 "${STATUS_ZERO_SHA256}"

  assert_file "${LOGS}/q4-attempt003-failure-replay.stdout" 600 586 \
    '39499b22352d1ef77fd89d3e64f416cb1df830b729afdd02695368580c8aa0c1'
  assert_file "${LOGS}/q4-attempt003-failure-replay.launcher-stderr" 600 175 \
    "${LAUNCHER_PREFIX_SHA256}"
  assert_file "${LOGS}/q4-attempt003-failure-replay.stderr" 600 0 "${EMPTY_SHA256}"
  assert_file "${LOGS}/q4-attempt003-failure-replay.exit-status" 600 2 "${STATUS_ZERO_SHA256}"

  assert_observed_file "${LOGS}/mount-probe.stdout" 600
  assert_observed_file "${LOGS}/mount-probe.launcher-stderr" 600
  assert_observed_file "${LOGS}/mount-probe.stderr" 600
  assert_file "${LOGS}/mount-probe.exit-status" 600 2 "${STATUS_ONE_SHA256}"
  [[ "$(/usr/bin/stat -c '%s' -- "${LOGS}/mount-probe.launcher-stderr")" -ge "${LAUNCHER_PREFIX_BYTES}" ]] \
    || die 'mount-probe launcher stderr is shorter than the frozen launcher prefix'
  prefix_sha="$(/usr/bin/head -c "${LAUNCHER_PREFIX_BYTES}" -- \
    "${LOGS}/mount-probe.launcher-stderr" | /usr/bin/sha256sum | /usr/bin/awk '{print $1}')" \
    || die 'could not hash mount-probe launcher prefix'
  [[ "${prefix_sha}" == "${LAUNCHER_PREFIX_SHA256}" ]] \
    || die 'mount-probe launcher prefix differs'
  /usr/bin/cmp -s -- \
    <(/usr/bin/tail -c "+$((LAUNCHER_PREFIX_BYTES + 1))" -- "${LOGS}/mount-probe.launcher-stderr") \
    "${LOGS}/mount-probe.stderr" \
    || die 'mount-probe stripped stderr is not the exact raw launcher tail'

  for label in "${labels[@]}"; do
    path="${LOGS}/${label}"
    assert_observed_file "${path}" 600
    identity="$(/usr/bin/stat -Lc '%d:%i' -- "${path}")" \
      || die "could not identify log inode: ${path}"
    [[ ! -v "seen_identity[${identity}]" ]] \
      || die "log files share an inode: ${seen_identity[${identity}]} and ${path}"
    seen_identity["${identity}"]="${path}"
  done
  [[ "${#seen_identity[@]}" -eq 12 ]] \
    || die 'the dual-replay/mount-probe log set does not have twelve distinct inodes'

  for label in "${labels[@]}"; do
    print_raw_file "${label//[^A-Za-z0-9]/_}" "${LOGS}/${label}"
  done
  /usr/bin/printf 'DISTINCT_LOG_STREAMS_AUTHENTICATED count=12 terminal_stage=mount-probe terminal_exit=1\n'
}

verify_downstream_absence() {
  local stage suffix
  local -a downstream_stages=(pytest junit-verify failure-replay host-only inactive-gate q4-builder)
  local -a cs_suffixes=(stdout launcher-stderr stderr exit-status)
  for stage in "${downstream_stages[@]}"; do
    for suffix in "${cs_suffixes[@]}"; do
      assert_absent "${LOGS}/${stage}.${suffix}"
    done
  done
  for stage in \
    "${RECORDS}/focused-tests.junit.xml" \
    "${RECORDS}/host-only.json" \
    "${RECORDS}/host-parity.json" \
    "${RECORDS}/one-shot-state-host.json" \
    "${RECORDS}/process-census-post.json" \
    "${TMP}/pre-builder-utc.txt" \
    "${SCRATCH}/post-builder-one-shot-state.json"; do
    assert_absent "${stage}"
  done
  /usr/bin/printf 'DOWNSTREAM_STAGE_ABSENCE_AUTHENTICATED first_unpassed_stage=mount-probe\n'
}

verify_claim_and_result_absence() {
  local root
  assert_absent "${Q4_V2}"
  assert_absent "${Q4_V3}"
  assert_absent "${RUN002_CLAIM}"
  assert_absent "${RUN002_RESULTS}"
  for root in "${CANONICAL_ROOT}" "${PRIOR001_ROOT}" "${PRIOR002_ROOT}" "${PRIOR003_ROOT}"; do
    assert_absent "${root}/${Q4_V2_REL}"
    assert_absent "${root}/${Q4_V3_REL}"
    assert_absent "${root}/results/m4-v2-run-002"
  done
  /usr/bin/printf 'Q4_AND_RUN002_ABSENCE_AUTHENTICATED q4_v2=false q4_v3=false run002_claim=false run002_results=false\n'
}

verify_process_census_zero() {
  local snapshot line args
  local relevant_count=0
  snapshot="$(/usr/bin/ps -ww -eo pid=,ppid=,args=)" \
    || die 'could not obtain process census'
  [[ -n "${snapshot}" ]] || die 'process census is empty'
  while IFS= read -r line; do
    [[ -n "${line}" ]] || continue
    [[ "${line}" =~ ^[[:space:]]*[0-9]+[[:space:]]+[0-9]+[[:space:]]+(.+[^[:space:]])[[:space:]]*$ ]] \
      || die 'malformed process-census row'
    args="${BASH_REMATCH[1]}"
    case "${args}" in
      *commands_m4_sparse_multicast_run002.sh*|\
      *commands_m4_sparse_multicast.sh*|\
      *m4_run002_activation_gate.py*|\
      *run_m4_sparse_multicast.py*|\
      *m4-run002-q4-qualify-*|\
      *m4-run002-q4-build-*|\
      *sdk-cbcore-*.sif*)
        /usr/bin/printf 'PROHIBITED_PROCESS=%s\n' "${line}"
        relevant_count=$((relevant_count + 1)) ;;
    esac
    if [[ "${args}" =~ (^|[[:space:]/])(cslc|cs_python|sdk_debug_shell|cs_sim|simfab|fabric_simulator|apptainer)([[:space:]]|$) ]]; then
      /usr/bin/printf 'PROHIBITED_PROCESS=%s\n' "${line}"
      relevant_count=$((relevant_count + 1))
    fi
  done <<<"${snapshot}"
  [[ "${relevant_count}" -eq 0 ]] \
    || die "prohibited process census is nonzero: ${relevant_count}"
  /usr/bin/printf 'PROCESS_CENSUS_AUTHENTICATED relevant_process_count=0\n'
}

verify_host
verify_package
verify_root
verify_bundle
verify_preserved_layout
verify_logs
verify_downstream_absence
verify_claim_and_result_absence
verify_process_census_zero

print_inventory PACKAGE "${PACKAGE}"
/usr/bin/printf 'INVENTORY_ROOT_TOPLEVEL_BEGIN path=%s\n' "${ROOT}"
/usr/bin/find "${ROOT}" -mindepth 1 -maxdepth 1 \
  -printf '%y\t%m\t%U:%G\t%s\t%D:%i\t%p\n' | /usr/bin/sort
/usr/bin/printf 'INVENTORY_ROOT_TOPLEVEL_END\n'
print_inventory ROOT_RESULTS "${ROOT}/results"
print_inventory ROOT_DATASET "${DATASET}"
/usr/bin/printf 'INVENTORY_ROOT_GATE_E_FILE_BEGIN\n'
/usr/bin/stat -Lc '%F\t%a\t%U:%G\t%s\t%d:%i\t%n' -- "${GATE_E}"
/usr/bin/sha256sum -- "${GATE_E}"
/usr/bin/printf 'INVENTORY_ROOT_GATE_E_FILE_END\n'
print_inventory SCRATCH "${SCRATCH}"
print_inventory EVIDENCE "${EVIDENCE}"

for observed_record in \
  "${RECORDS}/process-census-pre.json" \
  "${RECORDS}/mount-probe.json" \
  "${RECORDS}/qualified-output-probe.json"; do
  if [[ -e "${observed_record}" || -L "${observed_record}" ]]; then
    print_raw_file "record_$(/usr/bin/basename -- "${observed_record}" | /usr/bin/tr '.-' '__')" \
      "${observed_record}"
  fi
done

for scratch_log in \
  "${SCRATCH}/logs/clone.stdout" \
  "${SCRATCH}/logs/clone.stderr" \
  "${SCRATCH}/logs/clone.exit-status" \
  "${SCRATCH}/logs/bundle-verify.stdout" \
  "${SCRATCH}/logs/bundle-verify.stderr" \
  "${SCRATCH}/logs/bundle-verify.exit-status"; do
  print_raw_file "scratch_$(/usr/bin/basename -- "${scratch_log}" | /usr/bin/tr '.-' '__')" \
    "${scratch_log}"
done

/usr/bin/printf 'ATTEMPT004_READONLY_FAILURE_AUDIT_COMPLETE status=preserved-terminal-failure terminal_stage=mount-probe terminal_exit=1 writes_performed=false\n'
