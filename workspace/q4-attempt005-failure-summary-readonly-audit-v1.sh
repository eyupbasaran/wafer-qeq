#!/bin/bash

# Compact, strictly read-only supplementary identity audit for preserved Q4
# attempt-005. It emits no retained file body: only authenticated custody,
# exact inventories, per-file mode/bytes/SHA-256, namespace absences, and a
# point-in-time process count. It performs no qualifier, wrapper, compiler,
# simulator/runtime, timing, claim, cleanup, retry, or filesystem write.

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

readonly HOST='ip-172-31-47-234'
readonly MACHINE_ID_SHA='b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968'
readonly G7='75a03b23d26fa5cbd401eac94be3d6c846bbe579'
readonly G7_TREE='5ff3496a7e2c150d4914a22637298b6978a96cb3'
readonly BRANCH_REF='refs/heads/agent/m4-sparse-multicast-v2'
readonly ORIGIN='https://github.com/eyupbasaran/wafer-qeq.git'
readonly PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-75a03b23-attempt-005'
readonly BUNDLE='/home/ubuntu/wafer-qeq-m4-g7-75a03b23d26f.bundle'
readonly ROOT='/home/ubuntu/wafer-qeq-m4-g7-75a03b23-q4-attempt-005'
readonly SCRATCH='/home/ubuntu/wafer-qeq-m4-g7-75a03b23-q4-attempt-005-scratch'
readonly EVIDENCE="${ROOT}/results/m4-run002-q4-preactivation-75a03b23-attempt-005"
readonly LOGS="${EVIDENCE}/logs"
readonly RECORDS="${EVIDENCE}/records"
readonly TMP="${EVIDENCE}/tmp"
readonly LAUNCH="${EVIDENCE}/launch"
readonly UNBOUND='/home/ubuntu/waferqeq-q4-unbound-control-75a03b23-attempt-005.txt'
readonly CANONICAL='/home/ubuntu/wafer-qeq'
readonly RUN002_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-002.claim'
readonly Q4_V2='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v2.json'
readonly Q4_V3='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v3.json'
readonly Q4_V4='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v4.json'

readonly A1_ROOT='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4'
readonly A2_ROOT='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-attempt-002'
readonly A3_ROOT='/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003'
readonly A4_ROOT='/home/ubuntu/wafer-qeq-m4-g6-72a56bd5-q4-attempt-004'

die() {
  /usr/bin/printf 'ATTEMPT005_SUMMARY_AUDIT_ERROR: %s\n' "$*" >&2
  exit 97
}

sha() {
  /usr/bin/sha256sum -- "$1" | /usr/bin/awk '{print $1}'
}

absent() {
  [[ ! -e "$1" && ! -L "$1" ]] || die "required-absent path exists: $1"
}

real_dir() {
  local path="$1" mode="$2"
  [[ -d "${path}" && ! -L "${path}" ]] || die "not a real directory: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] || die "noncanonical directory: ${path}"
  [[ "$(/usr/bin/stat -c '%a:%U:%G' -- "${path}")" == "${mode}:ubuntu:ubuntu" ]] || die "directory custody differs: ${path}"
}

file_exact() {
  local path="$1" mode="$2" bytes="$3" digest="$4"
  [[ -f "${path}" && ! -L "${path}" ]] || die "not a regular non-symlink file: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] || die "noncanonical file: ${path}"
  [[ "$(/usr/bin/stat -c '%a:%U:%G:%s' -- "${path}")" == "${mode}:ubuntu:ubuntu:${bytes}" ]] || die "file custody differs: ${path}"
  [[ "$(sha "${path}")" == "${digest}" ]] || die "file SHA-256 differs: ${path}"
}

children() {
  local path="$1" expected="$2" observed
  observed="$(/usr/bin/find "${path}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die "cannot inventory: ${path}"
  [[ "${observed}" == "${expected}" ]] || die "inventory differs: ${path}"
}

git_ro() {
  /usr/bin/env -i HOME=/home/ubuntu PATH=/usr/bin:/bin LC_ALL=C \
    GIT_OPTIONAL_LOCKS=0 GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null \
    /usr/bin/git -c core.fsmonitor=false -c core.hooksPath=/dev/null "$@"
}

emit_id() {
  local path="$1" relative mode bytes digest
  [[ -f "${path}" && ! -L "${path}" ]] || die "identity target is not regular: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] || die "identity target is noncanonical: ${path}"
  [[ "$(/usr/bin/stat -c '%U:%G' -- "${path}")" == 'ubuntu:ubuntu' ]] || die "identity owner differs: ${path}"
  relative="${path#${EVIDENCE}/}"
  mode="$(/usr/bin/stat -c '%a' -- "${path}")"
  bytes="$(/usr/bin/stat -c '%s' -- "${path}")"
  digest="$(sha "${path}")"
  /usr/bin/printf 'ID\t%s\t%s\t%s\t%s\n' "${relative}" "${mode}" "${bytes}" "${digest}"
}

[[ "$(/usr/bin/id -un)" == ubuntu ]] || die 'user differs'
[[ "$(/usr/bin/hostname)" == "${HOST}" ]] || die 'hostname differs'
[[ "$(/usr/bin/stat -c '%s' -- /etc/machine-id)" == 33 ]] || die 'machine-id bytes differ'
[[ "$(sha /etc/machine-id)" == "${MACHINE_ID_SHA}" ]] || die 'machine-id SHA differs'
/usr/bin/printf 'HOST\tubuntu\t%s\t%s\n' "${HOST}" "${MACHINE_ID_SHA}"

real_dir "${PACKAGE}" 700
children "${PACKAGE}" $'m4-run002-q4-build-75a03b23-v6.py\nm4-run002-q4-qualify-75a03b23-attempt-005-v2.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nm4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json\nm4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py\nverify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py\nverify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py'
file_exact "${PACKAGE}/m4-run002-q4-qualify-75a03b23-attempt-005-v2.sh" 400 90119 b21b9026df54e9b093126246f5bd160d711d329c0a95b2aa735f3044dc97d1ad
file_exact "${PACKAGE}/m4-run002-q4-build-75a03b23-v6.py" 400 90827 144783fa9ce4e5a3685c47aa8f707e247879667538bdcfdccd91d25cfd5add46
file_exact "${BUNDLE}" 400 3576307 9cc7acac242ca88320723f358bb039c1b183edd748a20782477d20b7cf3c7f84
/usr/bin/printf 'CUSTODY\tpackage=8\tbundle=3576307:9cc7acac242ca88320723f358bb039c1b183edd748a20782477d20b7cf3c7f84\n'

real_dir "${ROOT}" 700
[[ "$(git_ro -C "${ROOT}" rev-parse HEAD)" == "${G7}" ]] || die 'G7 HEAD differs'
[[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^{tree}')" == "${G7_TREE}" ]] || die 'G7 tree differs'
[[ "$(git_ro -C "${ROOT}" symbolic-ref --quiet HEAD)" == "${BRANCH_REF}" ]] || die 'branch differs'
[[ "$(git_ro -C "${ROOT}" config --get remote.origin.url)" == "${ORIGIN}" ]] || die 'origin differs'
[[ -z "$(git_ro -C "${ROOT}" status --porcelain=v1 --untracked-files=all)" ]] || die 'ROOT is not clean'
/usr/bin/printf 'ROOT\t%s\t%s\tclean=true\n' "${G7}" "${G7_TREE}"

real_dir "${SCRATCH}" 700
children "${SCRATCH}" 'logs'
real_dir "${SCRATCH}/logs" 700
children "${SCRATCH}/logs" $'bundle-verify.exit-status\nbundle-verify.stderr\nbundle-verify.stdout\nclone.exit-status\nclone.stderr\nclone.stdout'
real_dir "${EVIDENCE}" 700
children "${EVIDENCE}" $'launch\nlogs\nrecords\ntmp'
real_dir "${LOGS}" 700
real_dir "${RECORDS}" 700
real_dir "${TMP}" 700
real_dir "${LAUNCH}" 700

children "${LOGS}" $'bash-syntax.exit-status\nbash-syntax.stderr\nbash-syntax.stdout\nfailure-replay.exit-status\nfailure-replay.launcher-stderr\nfailure-replay.stderr\nfailure-replay.stdout\njunit-verify.exit-status\njunit-verify.launcher-stderr\njunit-verify.stderr\njunit-verify.stdout\nmount-probe.exit-status\nmount-probe.launcher-stderr\nmount-probe.stderr\nmount-probe.stdout\npytest.exit-status\npytest.launcher-stderr\npytest.stderr\npytest.stdout\nq4-attempt002-failure-replay.exit-status\nq4-attempt002-failure-replay.launcher-stderr\nq4-attempt002-failure-replay.stderr\nq4-attempt002-failure-replay.stdout\nq4-attempt003-failure-replay.exit-status\nq4-attempt003-failure-replay.launcher-stderr\nq4-attempt003-failure-replay.stderr\nq4-attempt003-failure-replay.stdout\nq4-attempt004-failure-replay.exit-status\nq4-attempt004-failure-replay.launcher-stderr\nq4-attempt004-failure-replay.stderr\nq4-attempt004-failure-replay.stdout'
children "${RECORDS}" $'focused-tests.junit.xml\nhome-containment-host.json\nmount-probe.json\nprocess-census-pre.json\nqualified-output-probe.json'
children "${TMP}" $'g4-changes.actual\ng4-changes.expected\ng4r-changes.actual\ng4r-changes.expected\ng5-changes.actual\ng5-changes.expected\ng6-changes.actual\ng6-changes.expected\ng7-changes.actual\ng7-changes.expected\npe-before.csl\npe-reverse-normalized.csl'
children "${LAUNCH}" 'm4-run002-q4-build-75a03b23-v6.py'
/usr/bin/printf 'INVENTORY\tlogs=31\trecords=5\ttmp=12\tlaunch=1\tscratch_logs=6\n'

while IFS= read -r -d '' path; do
  emit_id "${path}"
done < <(/usr/bin/find "${LOGS}" "${RECORDS}" "${TMP}" "${LAUNCH}" -mindepth 1 -maxdepth 1 -type f -print0 | /usr/bin/sort -z)
file_exact "${UNBOUND}" 400 37 68694cee35defbc8dc8899e8af0128f9fb3f648cc005b23127313879fae6be06
/usr/bin/printf 'UNBOUND\t0400\t37\t68694cee35defbc8dc8899e8af0128f9fb3f648cc005b23127313879fae6be06\n'

for root in "${ROOT}" "${CANONICAL}" "${A1_ROOT}" "${A2_ROOT}" "${A3_ROOT}" "${A4_ROOT}"; do
  absent "${root}/${Q4_V2}"
  absent "${root}/${Q4_V3}"
  absent "${root}/${Q4_V4}"
  absent "${root}/results/m4-v2-run-002"
done
absent "${RUN002_CLAIM}"
/usr/bin/printf 'ABSENT\tq4_v2_v3_v4_roots=6\trun002_results_roots=6\trun002_claim=true\n'

readonly -a PROCESS_PATTERNS=(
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
snapshot="$(/usr/bin/ps -eo pid=,ppid=,args=)" || die 'process snapshot failed'
count=0
while IFS= read -r line; do
  for pattern in "${PROCESS_PATTERNS[@]}"; do
    if [[ "${line}" =~ ${pattern} ]]; then count=$((count + 1)); break; fi
  done
done <<<"${snapshot}"
[[ "${count}" -eq 0 ]] || die 'relevant process count differs'
/usr/bin/printf 'PROCESS\trelevant_count=0\n'
/usr/bin/printf 'ATTEMPT005_SUMMARY_AUDIT_COMPLETE\tstatus=passed\tread_only=true\n'
