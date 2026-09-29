#!/bin/bash

# Strictly read-only evidence audit for the preserved attempt-005 terminal
# failure.  This file opens no SSH connection and mutates no local or remote
# filesystem state.  A separately controlled SSH process may stream its bytes
# to the authorized host with:
#   /usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu \
#     PATH=/usr/bin:/bin /usr/bin/bash --noprofile --norc -s
#
# The audit authenticates the host, frozen package and G7 bundle, exact G7
# checkout, preserved attempt-005 failure boundary, prior attempts 001--004,
# qualification/run-002 absences, and a point-in-time zero relevant-process
# census.  It then emits deterministic inventory plus stat/SHA-256/base64/raw
# evidence for every completed stage log through failure-replay.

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
readonly G7='75a03b23d26fa5cbd401eac94be3d6c846bbe579'
readonly G7_TREE='5ff3496a7e2c150d4914a22637298b6978a96cb3'
readonly BRANCH='agent/m4-sparse-multicast-v2'
readonly BRANCH_REF="refs/heads/${BRANCH}"
readonly ORIGIN='https://github.com/eyupbasaran/wafer-qeq.git'

readonly PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-75a03b23-attempt-005'
readonly QUALIFIER="${PACKAGE}/m4-run002-q4-qualify-75a03b23-attempt-005-v2.sh"
readonly BUILDER="${PACKAGE}/m4-run002-q4-build-75a03b23-v6.py"
readonly A2_CLOSURE="${PACKAGE}/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json"
readonly A2_VERIFIER="${PACKAGE}/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py"
readonly A3_CLOSURE="${PACKAGE}/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json"
readonly A3_VERIFIER="${PACKAGE}/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py"
readonly A4_CLOSURE="${PACKAGE}/m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json"
readonly A4_VERIFIER="${PACKAGE}/verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py"

readonly BUNDLE='/home/ubuntu/wafer-qeq-m4-g7-75a03b23d26f.bundle'
readonly BUNDLE_BYTES='3576307'
readonly BUNDLE_SHA256='9cc7acac242ca88320723f358bb039c1b183edd748a20782477d20b7cf3c7f84'

readonly ROOT='/home/ubuntu/wafer-qeq-m4-g7-75a03b23-q4-attempt-005'
readonly SCRATCH='/home/ubuntu/wafer-qeq-m4-g7-75a03b23-q4-attempt-005-scratch'
readonly EVIDENCE="${ROOT}/results/m4-run002-q4-preactivation-75a03b23-attempt-005"
readonly LOGS="${EVIDENCE}/logs"
readonly RECORDS="${EVIDENCE}/records"
readonly TMP="${EVIDENCE}/tmp"
readonly LAUNCH="${EVIDENCE}/launch"
readonly STAGED_BUILDER="${LAUNCH}/m4-run002-q4-build-75a03b23-v6.py"
readonly UNBOUND='/home/ubuntu/waferqeq-q4-unbound-control-75a03b23-attempt-005.txt'
readonly DATASET="${ROOT}/data/generated/lammps-reaxff-cho105-exact-v1"
readonly GATE_E="${ROOT}/evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"

readonly Q4_V2_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v2.json'
readonly Q4_V3_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v3.json'
readonly Q4_V4_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v4.json'
readonly RUN002_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-002.claim'
readonly RUN001_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-001.claim'
readonly RUN002_RESULTS="${ROOT}/results/m4-v2-run-002"
readonly CANONICAL_ROOT='/home/ubuntu/wafer-qeq'

readonly PRIOR001_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-3d3a78f4'
readonly PRIOR001_BUILDER="${PRIOR001_PACKAGE}/m4-run002-q4-build-3d3a78f4-v3.py"
readonly PRIOR_G4R_BUNDLE='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4c644.bundle'
readonly PRIOR001_ROOT='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4'
readonly PRIOR001_SCRATCH='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-scratch'

readonly PRIOR002_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-3d3a78f4-attempt-002'
readonly PRIOR002_ROOT='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-attempt-002'
readonly PRIOR002_SCRATCH='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-attempt-002-scratch'
readonly PRIOR12_UNBOUND='/home/ubuntu/waferqeq-q4-unbound-control-3d3a78f4.txt'

readonly PRIOR003_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-98b8805b-attempt-003'
readonly PRIOR003_BUNDLE='/home/ubuntu/wafer-qeq-m4-g5-98b8805bd69e.bundle'
readonly PRIOR003_ROOT='/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003'
readonly PRIOR003_SCRATCH='/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003-scratch'
readonly PRIOR003_EVIDENCE="${PRIOR003_ROOT}/results/m4-run002-q4-preactivation-98b8805b-attempt-003"
readonly PRIOR003_UNBOUND='/home/ubuntu/waferqeq-q4-unbound-control-98b8805b-attempt-003.txt'

readonly PRIOR004_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-72a56bd5-attempt-004'
readonly PRIOR004_BUNDLE='/home/ubuntu/wafer-qeq-m4-g6-72a56bd5a376.bundle'
readonly PRIOR004_ROOT='/home/ubuntu/wafer-qeq-m4-g6-72a56bd5-q4-attempt-004'
readonly PRIOR004_SCRATCH='/home/ubuntu/wafer-qeq-m4-g6-72a56bd5-q4-attempt-004-scratch'
readonly PRIOR004_EVIDENCE="${PRIOR004_ROOT}/results/m4-run002-q4-preactivation-72a56bd5-attempt-004"
readonly PRIOR004_UNBOUND='/home/ubuntu/waferqeq-q4-unbound-control-72a56bd5-attempt-004.txt'

readonly EMPTY_SHA256='e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
readonly STATUS_ZERO_SHA256='9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa'
readonly STATUS_ONE_SHA256='4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865'
readonly LAUNCHER_PREFIX_BYTES='175'
readonly LAUNCHER_PREFIX_SHA256='e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e'

die() {
  /usr/bin/printf 'ATTEMPT005_READONLY_AUDIT_ERROR: %s\n' "$*" >&2
  exit 97
}

sha256_file() {
  /usr/bin/sha256sum -- "$1" | /usr/bin/awk '{print $1}'
}

assert_absent() {
  [[ ! -e "$1" && ! -L "$1" ]] || die "required-absent path exists: $1"
}

assert_real_dir() {
  local path="$1" expected_mode="$2"
  [[ -d "${path}" && ! -L "${path}" ]] || die "not a real directory: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] || die "noncanonical directory: ${path}"
  [[ "$(/usr/bin/stat -c '%a' -- "${path}")" == "${expected_mode}" ]] || die "wrong directory mode: ${path}"
  [[ "$(/usr/bin/stat -c '%U:%G' -- "${path}")" == 'ubuntu:ubuntu' ]] || die "wrong directory owner: ${path}"
}

assert_file() {
  local path="$1" expected_mode="$2" expected_bytes="$3" expected_sha="$4"
  [[ -f "${path}" && ! -L "${path}" ]] || die "not a regular non-symlink file: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] || die "noncanonical file: ${path}"
  [[ "$(/usr/bin/stat -c '%a' -- "${path}")" == "${expected_mode}" ]] || die "wrong file mode: ${path}"
  [[ "$(/usr/bin/stat -c '%U:%G' -- "${path}")" == 'ubuntu:ubuntu' ]] || die "wrong file owner: ${path}"
  [[ "$(/usr/bin/stat -c '%s' -- "${path}")" == "${expected_bytes}" ]] || die "wrong file size: ${path}"
  [[ "$(sha256_file "${path}")" == "${expected_sha}" ]] || die "wrong file SHA-256: ${path}"
}

assert_observed_file() {
  local path="$1" expected_mode="$2"
  [[ -f "${path}" && ! -L "${path}" ]] || die "not a regular non-symlink file: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] || die "noncanonical file: ${path}"
  [[ "$(/usr/bin/stat -c '%a' -- "${path}")" == "${expected_mode}" ]] || die "wrong file mode: ${path}"
  [[ "$(/usr/bin/stat -c '%U:%G' -- "${path}")" == 'ubuntu:ubuntu' ]] || die "wrong file owner: ${path}"
}

assert_exact_children() {
  local directory="$1" expected="$2" observed
  observed="$(/usr/bin/find "${directory}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die "could not enumerate directory: ${directory}"
  [[ "${observed}" == "${expected}" ]] || die "directory inventory differs: ${directory}"
}

git_ro() {
  /usr/bin/env -i HOME=/home/ubuntu PATH=/usr/bin:/bin LC_ALL=C \
    GIT_OPTIONAL_LOCKS=0 GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null \
    /usr/bin/git -c core.fsmonitor=false -c core.hooksPath=/dev/null "$@"
}

print_inventory() {
  local label="$1" path="$2"
  /usr/bin/printf 'INVENTORY_%s_BEGIN path=%s\n' "${label}" "${path}"
  /usr/bin/find "${path}" -mindepth 1 -maxdepth 1 \
    -printf '%y\t%m\t%U:%G\t%s\t%f\n' | /usr/bin/sort
  /usr/bin/printf 'INVENTORY_%s_END\n' "${label}"
}

print_file_evidence() {
  local label="$1" path="$2" sha
  assert_observed_file "${path}" 600
  sha="$(sha256_file "${path}")" || die "could not hash log: ${path}"
  /usr/bin/printf 'FILE_%s_STAT path=%s type=%s mode=%s owner=%s bytes=%s device_inode=%s sha256=%s\n' \
    "${label}" "${path}" \
    "$(/usr/bin/stat -Lc '%F' -- "${path}")" \
    "$(/usr/bin/stat -Lc '%a' -- "${path}")" \
    "$(/usr/bin/stat -Lc '%U:%G' -- "${path}")" \
    "$(/usr/bin/stat -Lc '%s' -- "${path}")" \
    "$(/usr/bin/stat -Lc '%d:%i' -- "${path}")" "${sha}"
  /usr/bin/printf 'FILE_%s_BASE64_BEGIN\n' "${label}"
  /usr/bin/base64 -w 0 -- "${path}"
  /usr/bin/printf '\nFILE_%s_BASE64_END\n' "${label}"
  /usr/bin/printf 'FILE_%s_RAW_BEGIN\n' "${label}"
  /usr/bin/cat -- "${path}"
  /usr/bin/printf '\nFILE_%s_RAW_END\n' "${label}"
}

verify_host() {
  [[ "$(/usr/bin/id -un)" == "${EXPECTED_USER}" ]] || die 'remote user differs'
  [[ "$(/usr/bin/hostname)" == "${EXPECTED_HOST}" ]] || die 'remote hostname differs'
  [[ -f "${MACHINE_ID}" && ! -L "${MACHINE_ID}" ]] || die 'machine-id identity differs'
  [[ "$(/usr/bin/stat -c '%s' -- "${MACHINE_ID}")" == "${MACHINE_ID_BYTES}" ]] || die 'machine-id bytes differ'
  [[ "$(sha256_file "${MACHINE_ID}")" == "${MACHINE_ID_SHA256}" ]] || die 'machine-id SHA-256 differs'
  /usr/bin/printf 'HOST_AUTHENTICATED user=%s hostname=%s machine_id_sha256=%s\n' \
    "${EXPECTED_USER}" "${EXPECTED_HOST}" "${MACHINE_ID_SHA256}"
}

verify_package() {
  assert_real_dir "${PACKAGE}" 700
  assert_exact_children "${PACKAGE}" \
    $'m4-run002-q4-build-75a03b23-v6.py\nm4-run002-q4-qualify-75a03b23-attempt-005-v2.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nm4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json\nm4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py\nverify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py\nverify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py'
  [[ "$(/usr/bin/find "${PACKAGE}" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '8' ]] \
    || die 'attempt-005 package does not contain exactly eight regular files'
  [[ "$(/usr/bin/find "${PACKAGE}" -mindepth 1 -maxdepth 1 -type l -printf . | /usr/bin/wc -c)" == '0' ]] \
    || die 'attempt-005 package contains a symlink'
  assert_file "${QUALIFIER}" 400 90119 b21b9026df54e9b093126246f5bd160d711d329c0a95b2aa735f3044dc97d1ad
  assert_file "${BUILDER}" 400 90827 144783fa9ce4e5a3685c47aa8f707e247879667538bdcfdccd91d25cfd5add46
  assert_file "${A2_CLOSURE}" 400 26816 133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48
  assert_file "${A2_VERIFIER}" 400 6400 086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e
  assert_file "${A3_CLOSURE}" 400 17802 68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1
  assert_file "${A3_VERIFIER}" 400 16408 095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0
  assert_file "${A4_CLOSURE}" 400 18933 53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b
  assert_file "${A4_VERIFIER}" 400 21189 8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9
  /usr/bin/printf 'PACKAGE_AUTHENTICATED path=%s members=8\n' "${PACKAGE}"
}

verify_bundle() {
  local heads verify_output
  assert_file "${BUNDLE}" 400 "${BUNDLE_BYTES}" "${BUNDLE_SHA256}"
  heads="$(git_ro bundle list-heads "${BUNDLE}")" || die 'could not list G7 bundle heads'
  [[ "${heads}" == "${G7} ${BRANCH_REF}" ]] || die 'G7 bundle head differs'
  verify_output="$(git_ro -C "${ROOT}" bundle verify "${BUNDLE}" 2>&1)" || die 'G7 bundle verify failed'
  /usr/bin/printf 'BUNDLE_AUTHENTICATED path=%s bytes=%s sha256=%s sole_head=%s\n' \
    "${BUNDLE}" "${BUNDLE_BYTES}" "${BUNDLE_SHA256}" "${heads}"
  /usr/bin/printf 'BUNDLE_VERIFY_OUTPUT_BEGIN\n%s\nBUNDLE_VERIFY_OUTPUT_END\n' "${verify_output}"
}

verify_root() {
  local status ignored ignored_path
  assert_real_dir "${ROOT}" 700
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD)" == "${G7}" ]] || die 'ROOT HEAD differs from G7'
  [[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^{tree}')" == "${G7_TREE}" ]] || die 'ROOT G7 tree differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^)" == "${G6}" ]] || die 'ROOT G7 parent differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^)" == "${G5}" ]] || die 'ROOT G5 lineage differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^)" == "${G4R}" ]] || die 'ROOT G4R lineage differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^^)" == "${G4}" ]] || die 'ROOT G4 lineage differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^^^)" == "${G3}" ]] || die 'ROOT G3 lineage differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^^^^)" == "${R}" ]] || die 'ROOT R lineage differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^^^^^)" == "${F}" ]] || die 'ROOT F lineage differs'
  [[ "$(git_ro -C "${ROOT}" symbolic-ref --quiet HEAD)" == "${BRANCH_REF}" ]] || die 'ROOT branch differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse "refs/remotes/origin/${BRANCH}")" == "${G7}" ]] || die 'ROOT origin branch ref differs'
  [[ "$(git_ro -C "${ROOT}" config --get remote.origin.url)" == "${ORIGIN}" ]] || die 'ROOT origin differs'
  status="$(git_ro -C "${ROOT}" status --porcelain=v1 --untracked-files=all)" || die 'could not inspect ROOT status'
  [[ -z "${status}" ]] || die 'ROOT has a visible Git change'
  git_ro -C "${ROOT}" diff --quiet -- || die 'ROOT has an unstaged tracked change'
  git_ro -C "${ROOT}" diff --cached --quiet -- || die 'ROOT has a staged tracked change'
  ignored="$(git_ro -C "${ROOT}" ls-files --others --ignored --exclude-standard)" || die 'could not enumerate ignored ROOT files'
  while IFS= read -r ignored_path; do
    [[ -n "${ignored_path}" ]] || continue
    case "${ignored_path}" in
      data/generated/lammps-reaxff-cho105-exact-v1/arrays.npz|\
      data/generated/lammps-reaxff-cho105-exact-v1/manifest.json|\
      data/generated/lammps-reaxff-cho105-exact-v1/source-evidence.npz|\
      evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz|\
      results/m4-run002-q4-preactivation-75a03b23-attempt-005/*) ;;
      *) die "unexpected ignored ROOT file: ${ignored_path}" ;;
    esac
  done <<<"${ignored}"
  /usr/bin/printf 'ROOT_IGNORED_FILE_INVENTORY_BEGIN\n%s\nROOT_IGNORED_FILE_INVENTORY_END\n' "${ignored}"

  assert_file "${STAGED_BUILDER}" 400 90827 144783fa9ce4e5a3685c47aa8f707e247879667538bdcfdccd91d25cfd5add46
  /usr/bin/cmp -s -- "${BUILDER}" "${STAGED_BUILDER}" || die 'package/staged builders differ'
  assert_real_dir "${DATASET}" 700
  assert_exact_children "${DATASET}" $'arrays.npz\nmanifest.json\nsource-evidence.npz'
  assert_file "${DATASET}/manifest.json" 600 7098 2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b
  assert_file "${DATASET}/arrays.npz" 600 1485578 1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83
  assert_file "${DATASET}/source-evidence.npz" 600 1746382 9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74
  assert_file "${GATE_E}" 600 30082067 d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f
  assert_file "${UNBOUND}" 400 37 68694cee35defbc8dc8899e8af0128f9fb3f648cc005b23127313879fae6be06
  /usr/bin/printf 'ROOT_AUTHENTICATED path=%s head=%s tree=%s clean=true\n' "${ROOT}" "${G7}" "${G7_TREE}"
}

verify_cs_log() {
  local stage="$1" expected_status="$2" status_sha
  [[ "${expected_status}" == 0 ]] && status_sha="${STATUS_ZERO_SHA256}" || status_sha="${STATUS_ONE_SHA256}"
  assert_observed_file "${LOGS}/${stage}.stdout" 600
  assert_observed_file "${LOGS}/${stage}.launcher-stderr" 600
  assert_observed_file "${LOGS}/${stage}.stderr" 600
  assert_file "${LOGS}/${stage}.exit-status" 600 2 "${status_sha}"
  [[ "$(/usr/bin/stat -c '%s' -- "${LOGS}/${stage}.launcher-stderr")" -ge "${LAUNCHER_PREFIX_BYTES}" ]] \
    || die "${stage} launcher stderr is shorter than the frozen prefix"
  [[ "$(/usr/bin/head -c "${LAUNCHER_PREFIX_BYTES}" -- "${LOGS}/${stage}.launcher-stderr" | /usr/bin/sha256sum | /usr/bin/awk '{print $1}')" == "${LAUNCHER_PREFIX_SHA256}" ]] \
    || die "${stage} launcher stderr prefix differs"
  /usr/bin/cmp -s -- \
    <(/usr/bin/tail -c "+$((LAUNCHER_PREFIX_BYTES + 1))" -- "${LOGS}/${stage}.launcher-stderr") \
    "${LOGS}/${stage}.stderr" || die "${stage} separated program stderr differs from launcher tail"
}

verify_attempt005_boundary() {
  local expected_logs stage suffix
  assert_real_dir "${SCRATCH}" 700
  assert_real_dir "${SCRATCH}/logs" 700
  assert_exact_children "${SCRATCH}" 'logs'
  assert_exact_children "${SCRATCH}/logs" \
    $'bundle-verify.exit-status\nbundle-verify.stderr\nbundle-verify.stdout\nclone.exit-status\nclone.stderr\nclone.stdout'
  assert_file "${SCRATCH}/logs/clone.exit-status" 600 2 "${STATUS_ZERO_SHA256}"
  assert_file "${SCRATCH}/logs/bundle-verify.exit-status" 600 2 "${STATUS_ZERO_SHA256}"

  assert_real_dir "${ROOT}/results" 700
  assert_exact_children "${ROOT}/results" 'm4-run002-q4-preactivation-75a03b23-attempt-005'
  assert_real_dir "${EVIDENCE}" 700
  assert_real_dir "${LOGS}" 700
  assert_real_dir "${RECORDS}" 700
  assert_real_dir "${TMP}" 700
  assert_real_dir "${LAUNCH}" 700
  assert_exact_children "${EVIDENCE}" $'launch\nlogs\nrecords\ntmp'
  assert_exact_children "${LAUNCH}" 'm4-run002-q4-build-75a03b23-v6.py'

  expected_logs=$'bash-syntax.exit-status\nbash-syntax.stderr\nbash-syntax.stdout\nfailure-replay.exit-status\nfailure-replay.launcher-stderr\nfailure-replay.stderr\nfailure-replay.stdout\njunit-verify.exit-status\njunit-verify.launcher-stderr\njunit-verify.stderr\njunit-verify.stdout\nmount-probe.exit-status\nmount-probe.launcher-stderr\nmount-probe.stderr\nmount-probe.stdout\npytest.exit-status\npytest.launcher-stderr\npytest.stderr\npytest.stdout\nq4-attempt002-failure-replay.exit-status\nq4-attempt002-failure-replay.launcher-stderr\nq4-attempt002-failure-replay.stderr\nq4-attempt002-failure-replay.stdout\nq4-attempt003-failure-replay.exit-status\nq4-attempt003-failure-replay.launcher-stderr\nq4-attempt003-failure-replay.stderr\nq4-attempt003-failure-replay.stdout\nq4-attempt004-failure-replay.exit-status\nq4-attempt004-failure-replay.launcher-stderr\nq4-attempt004-failure-replay.stderr\nq4-attempt004-failure-replay.stdout'
  assert_exact_children "${LOGS}" "${expected_logs}"
  assert_exact_children "${RECORDS}" \
    $'focused-tests.junit.xml\nhome-containment-host.json\nmount-probe.json\nprocess-census-pre.json\nqualified-output-probe.json'
  assert_exact_children "${TMP}" \
    $'g4-changes.actual\ng4-changes.expected\ng4r-changes.actual\ng4r-changes.expected\ng5-changes.actual\ng5-changes.expected\ng6-changes.actual\ng6-changes.expected\ng7-changes.actual\ng7-changes.expected\npe-before.csl\npe-reverse-normalized.csl'

  assert_file "${LOGS}/q4-attempt002-failure-replay.stdout" 600 506 567bda62874d488ec63e649bff3d1983788bd5dd3f2df04f020a8b4d750c8ad3
  assert_file "${LOGS}/q4-attempt003-failure-replay.stdout" 600 586 39499b22352d1ef77fd89d3e64f416cb1df830b729afdd02695368580c8aa0c1
  assert_file "${LOGS}/q4-attempt004-failure-replay.stdout" 600 679 5071761f0082dd23ffd1d9a6c0d015c3fda75934a8e4d8be31ff2f01f7a76966
  for stage in q4-attempt002-failure-replay q4-attempt003-failure-replay q4-attempt004-failure-replay; do
    assert_file "${LOGS}/${stage}.launcher-stderr" 600 175 "${LAUNCHER_PREFIX_SHA256}"
    assert_file "${LOGS}/${stage}.stderr" 600 0 "${EMPTY_SHA256}"
    assert_file "${LOGS}/${stage}.exit-status" 600 2 "${STATUS_ZERO_SHA256}"
  done
  assert_file "${LOGS}/bash-syntax.stdout" 600 0 "${EMPTY_SHA256}"
  assert_file "${LOGS}/bash-syntax.stderr" 600 0 "${EMPTY_SHA256}"
  assert_file "${LOGS}/bash-syntax.exit-status" 600 2 "${STATUS_ZERO_SHA256}"
  for stage in mount-probe pytest junit-verify; do
    verify_cs_log "${stage}" 0
    assert_file "${LOGS}/${stage}.stderr" 600 0 "${EMPTY_SHA256}"
  done
  /usr/bin/grep -Fq -- '"status":"mount-probe-created"' "${LOGS}/mount-probe.stdout" \
    || die 'mount-probe success summary marker differs'
  [[ "$(<"${LOGS}/junit-verify.stdout")" == 'RESULT_JSON={"errors":0,"failures":0,"skipped":0,"tests":463}' ]] \
    || die 'junit-verify did not report exact 463/463 success'
  /usr/bin/grep -Fq -- '463 passed' "${LOGS}/pytest.stdout" || die 'pytest did not report 463 passing tests'

  verify_cs_log failure-replay 1
  [[ -s "${LOGS}/failure-replay.stderr" ]] || die 'failure-replay terminal program stderr is unexpectedly empty'

  for stage in host-only inactive-gate q4-builder; do
    for suffix in stdout launcher-stderr stderr exit-status; do
      assert_absent "${LOGS}/${stage}.${suffix}"
    done
  done
  for stage in host-only.json host-parity.json one-shot-state-host.json process-census-post.json; do
    assert_absent "${RECORDS}/${stage}"
  done
  assert_absent "${TMP}/pre-builder-utc.txt"
  assert_absent "${SCRATCH}/post-builder-one-shot-state.json"

  for stage in q4-attempt002-failure-replay q4-attempt003-failure-replay \
    q4-attempt004-failure-replay bash-syntax mount-probe pytest junit-verify failure-replay; do
    case "${stage}" in
      bash-syntax)
        for suffix in stdout stderr exit-status; do
          print_file_evidence "${stage//-/_}_${suffix//-/_}" "${LOGS}/${stage}.${suffix}"
        done ;;
      *)
        for suffix in stdout launcher-stderr stderr exit-status; do
          print_file_evidence "${stage//-/_}_${suffix//-/_}" "${LOGS}/${stage}.${suffix}"
        done ;;
    esac
  done
  for stage in clone bundle-verify; do
    for suffix in stdout stderr exit-status; do
      print_file_evidence "scratch_${stage//-/_}_${suffix//-/_}" "${SCRATCH}/logs/${stage}.${suffix}"
    done
  done
}

verify_prior_git_root() {
  local label="$1" path="$2" commit="$3" tree="$4"
  assert_real_dir "${path}" 700
  [[ "$(git_ro -C "${path}" rev-parse HEAD)" == "${commit}" ]] || die "${label} HEAD differs"
  [[ "$(git_ro -C "${path}" rev-parse 'HEAD^{tree}')" == "${tree}" ]] || die "${label} tree differs"
  [[ "$(git_ro -C "${path}" symbolic-ref --quiet HEAD)" == "${BRANCH_REF}" ]] || die "${label} branch differs"
  [[ "$(git_ro -C "${path}" config --get remote.origin.url)" == "${ORIGIN}" ]] || die "${label} origin differs"
  [[ -z "$(git_ro -C "${path}" status --porcelain=v1 --untracked-files=all)" ]] || die "${label} has a visible Git change"
  git_ro -C "${path}" diff --quiet -- || die "${label} has an unstaged tracked change"
  git_ro -C "${path}" diff --cached --quiet -- || die "${label} has a staged tracked change"
}

verify_preserved_attempt004() {
  local stage suffix
  assert_real_dir "${PRIOR004_PACKAGE}" 700
  assert_exact_children "${PRIOR004_PACKAGE}" \
    $'m4-run002-q4-build-72a56bd5-v5.py\nm4-run002-q4-qualify-72a56bd5-attempt-004.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nm4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py\nverify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py'
  assert_file "${PRIOR004_PACKAGE}/m4-run002-q4-qualify-72a56bd5-attempt-004.sh" 400 67511 fea5dcd67f0c54372a0a7a0f6d9a53795d6e28389680f7b1f2161f961a16fe78
  assert_file "${PRIOR004_PACKAGE}/m4-run002-q4-build-72a56bd5-v5.py" 400 77740 41d2f830c8e7653959c7465430f0391e61d65711e324677782d7cef925e74f97
  assert_file "${PRIOR004_BUNDLE}" 400 3561224 601bd36371510355920214681945cc3816bcf4743a91ba1219d3773469212cac
  verify_prior_git_root attempt004 "${PRIOR004_ROOT}" "${G6}" e7ac3eb1d16a63fbc6500f384fa2e69435459da1
  assert_real_dir "${PRIOR004_SCRATCH}" 700
  assert_real_dir "${PRIOR004_EVIDENCE}" 700
  assert_file "${PRIOR004_UNBOUND}" 600 37 c42773c34277209279f94264d7517e9f3ba1dec815732e8f32faacbcef6cb112
  assert_exact_children "${PRIOR004_EVIDENCE}" $'launch\nlogs\nrecords\ntmp'
  assert_exact_children "${PRIOR004_EVIDENCE}/records" 'process-census-pre.json'
  /usr/bin/grep -Fq -- '"relevant_process_count":0' "${PRIOR004_EVIDENCE}/records/process-census-pre.json" \
    || die 'attempt004 retained pre-census differs'
  assert_file "${PRIOR004_EVIDENCE}/logs/mount-probe.stdout" 600 0 "${EMPTY_SHA256}"
  assert_file "${PRIOR004_EVIDENCE}/logs/mount-probe.launcher-stderr" 600 218 c4fa033737a8ba29be21d118c1a7ca019e7cae5db0484dfdf07f4d5af7be47cf
  assert_file "${PRIOR004_EVIDENCE}/logs/mount-probe.stderr" 600 43 9f839209ccfdd47cb52e94240e897dc0b65d84a52750b1292199dcbe34716ffe
  assert_file "${PRIOR004_EVIDENCE}/logs/mount-probe.exit-status" 600 2 "${STATUS_ONE_SHA256}"
  for stage in pytest junit-verify failure-replay host-only inactive-gate q4-builder; do
    for suffix in stdout launcher-stderr stderr exit-status; do
      assert_absent "${PRIOR004_EVIDENCE}/logs/${stage}.${suffix}"
    done
  done
  assert_absent "${PRIOR004_ROOT}/${Q4_V2_REL}"
  assert_absent "${PRIOR004_ROOT}/${Q4_V3_REL}"
  assert_absent "${PRIOR004_ROOT}/${Q4_V4_REL}"
  assert_absent "${PRIOR004_ROOT}/results/m4-v2-run-002"
}

verify_preserved_attempts() {
  local path
  assert_real_dir "${PRIOR001_PACKAGE}" 700
  assert_file "${PRIOR001_BUILDER}" 400 61877 c03096e53b5d5ba47fdde74793b6c98b413dff6829b3508e74c4b982f0b57665
  assert_file "${PRIOR_G4R_BUNDLE}" 400 3495520 98ae3d3831445264eae038c09e6d8ff5546bdaa0ff1ef6a130f89fe5be85ae19
  verify_prior_git_root attempt001 "${PRIOR001_ROOT}" "${G4R}" f8d8171bd20cd5cce02a3b2f0a5220d91a86a4bf
  assert_real_dir "${PRIOR001_SCRATCH}" 700

  assert_real_dir "${PRIOR002_PACKAGE}" 700
  assert_exact_children "${PRIOR002_PACKAGE}" \
    $'m4-run002-q4-qualify-3d3a78f4-attempt-002-v2.sh\nverify-wafer-qeq-m4-q4-attempt001-failure-closure-v1.py\nwafer-qeq-m4-q4-attempt001-failure-closure-v1.json'
  assert_file "${PRIOR002_PACKAGE}/m4-run002-q4-qualify-3d3a78f4-attempt-002-v2.sh" 400 48012 1eb3666d8d0468901abea9aa0595e3bc7a832665847256b4df92cf08c4c19756
  assert_file "${PRIOR002_PACKAGE}/wafer-qeq-m4-q4-attempt001-failure-closure-v1.json" 400 10395 25c2a08daad3052a1874b8e96ff3b73ff38c825b040c97154894b1a36780671a
  assert_file "${PRIOR002_PACKAGE}/verify-wafer-qeq-m4-q4-attempt001-failure-closure-v1.py" 400 4208 6baedbaa351a583a2e93b6e4c779a58d262720b0ed0af3a252b1e3a10754bb5e
  verify_prior_git_root attempt002 "${PRIOR002_ROOT}" "${G4R}" f8d8171bd20cd5cce02a3b2f0a5220d91a86a4bf
  assert_real_dir "${PRIOR002_SCRATCH}" 700
  assert_file "${PRIOR12_UNBOUND}" 600 37 fc5caf87f2672458ec28f452cee8247ab52abd1235dc365ad22267836ddf646f

  assert_real_dir "${PRIOR003_PACKAGE}" 700
  assert_exact_children "${PRIOR003_PACKAGE}" \
    $'m4-run002-q4-build-98b8805b-v4.py\nm4-run002-q4-qualify-98b8805b-attempt-003.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure.py'
  assert_file "${PRIOR003_PACKAGE}/m4-run002-q4-qualify-98b8805b-attempt-003.sh" 400 57876 863b3a4efb5c0cfa151f2f7276e19d94be02b61bd4097d7f907afcae84c9163b
  assert_file "${PRIOR003_PACKAGE}/m4-run002-q4-build-98b8805b-v4.py" 400 70408 512f3fefd5d52947f62f60282c5fc7abf37aa516c73d18acf830cdace762aefd
  assert_file "${PRIOR003_BUNDLE}" 400 3525712 8c14200953f5cedd37515735eeaadc45506c4295fa48b2207aabf6090f554810
  verify_prior_git_root attempt003 "${PRIOR003_ROOT}" "${G5}" 7b096ef2904522d476e3915596ff01a39fa736ba
  assert_real_dir "${PRIOR003_SCRATCH}" 700
  assert_real_dir "${PRIOR003_EVIDENCE}" 700
  assert_absent "${PRIOR003_UNBOUND}"

  verify_preserved_attempt004
  for path in "${PRIOR001_ROOT}" "${PRIOR002_ROOT}" "${PRIOR003_ROOT}" "${PRIOR004_ROOT}" "${CANONICAL_ROOT}"; do
    assert_absent "${path}/${Q4_V2_REL}"
    assert_absent "${path}/${Q4_V3_REL}"
    assert_absent "${path}/${Q4_V4_REL}"
    assert_absent "${path}/results/m4-v2-run-002"
  done
  /usr/bin/printf 'PRESERVED_ATTEMPTS_AUTHENTICATED attempts=001,002,003,004\n'
}

verify_claim_and_result_absence() {
  local path
  assert_real_dir "${RUN001_CLAIM}" 500
  assert_exact_children "${RUN001_CLAIM}" $'activation-gate-initial.json\nclaim.txt'
  assert_file "${RUN001_CLAIM}/activation-gate-initial.json" 400 2653 3e658c34489750a19863b3ab23cb954361eaad04b230f99f24e8e2f20a727992
  assert_file "${RUN001_CLAIM}/claim.txt" 400 196 6e05d336f8408dded17182d38b6287953a559347db5893e0accdbc4cd3e45346
  assert_absent "${RUN002_CLAIM}"
  assert_absent "${RUN002_RESULTS}"
  for path in "${ROOT}" "${CANONICAL_ROOT}" "${PRIOR001_ROOT}" "${PRIOR002_ROOT}" "${PRIOR003_ROOT}" "${PRIOR004_ROOT}"; do
    assert_absent "${path}/${Q4_V2_REL}"
    assert_absent "${path}/${Q4_V3_REL}"
    assert_absent "${path}/${Q4_V4_REL}"
    assert_absent "${path}/results/m4-v2-run-002"
  done
  /usr/bin/printf 'QUALIFICATION_AND_RUN002_NAMESPACES_ABSENT=true\n'
}

verify_zero_relevant_processes() {
  local line class pattern relevant_count=0
  local process_snapshot
  local -a classes=(
    attempt005-qualifier run002-wrapper legacy-m4-wrapper run002-activation-gate
    m4-runner cslc cs-python sdk-debug-shell cerebras-sdk-sif
    cerebras-simulator apptainer
  )
  local -a patterns=(
    'm4-run002-q4-qualify-75a03b23-attempt-005-v2[.]sh'
    'commands_m4_sparse_multicast_run002[.]sh'
    'commands_m4_sparse_multicast[.]sh'
    'm4_run002_activation_gate[.]py'
    'run_m4_sparse_multicast[.]py'
    '(^|[[:space:]/])cslc([[:space:]]|$)'
    '(^|[[:space:]/])cs_python([[:space:]]|$)'
    '(^|[[:space:]/])sdk_debug_shell([[:space:]]|$)'
    'sdk-cbcore-2[.]10[.]0-sdk-202604101435-4586d3f0d8[.]sif'
    '(^|[[:space:]/])(cs_sim|cerebras_sim|fabric_simulator)([[:space:]]|$)'
    '(^|[[:space:]/])(apptainer|singularity)([[:space:]]|$)'
  )
  process_snapshot="$(/usr/bin/ps -eo pid=,ppid=,args=)" || die 'could not capture process list'
  /usr/bin/printf 'RELEVANT_PROCESS_MATCHES_BEGIN\n'
  while IFS= read -r line; do
    [[ -n "${line}" ]] || continue
    for class in "${!patterns[@]}"; do
      pattern="${patterns[${class}]}"
      if [[ "${line}" =~ ${pattern} ]]; then
        /usr/bin/printf 'class=%s process=%s\n' "${classes[${class}]}" "${line}"
        relevant_count=$((relevant_count + 1))
        break
      fi
    done
  done <<<"${process_snapshot}"
  /usr/bin/printf 'RELEVANT_PROCESS_MATCHES_END count=%s\n' "${relevant_count}"
  [[ "${relevant_count}" -eq 0 ]] || die 'relevant process count is not zero'
}

verify_host
verify_package
verify_root
verify_bundle
verify_attempt005_boundary
verify_preserved_attempts
verify_claim_and_result_absence
verify_zero_relevant_processes

print_inventory PACKAGE "${PACKAGE}"
print_inventory SCRATCH "${SCRATCH}"
print_inventory SCRATCH_LOGS "${SCRATCH}/logs"
print_inventory EVIDENCE "${EVIDENCE}"
print_inventory LOGS "${LOGS}"
print_inventory RECORDS "${RECORDS}"
print_inventory TMP "${TMP}"
print_inventory LAUNCH "${LAUNCH}"

/usr/bin/printf 'ATTEMPT005_READONLY_AUDIT_COMPLETE status=terminal-failure-preserved failed_stage=failure-replay qualifier_invocations_observed=1 retry_performed=false q4_present=false run002_claim_present=false run002_results_present=false relevant_process_count=0\n'
