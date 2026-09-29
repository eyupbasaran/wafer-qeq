#!/bin/bash

# Narrow, strictly read-only capture of the preserved attempt-006 Q4-builder
# boundary. It performs no write, cleanup, retry, qualifier, wrapper, compiler,
# simulator/runtime, timing, claim, or physical WSE-3 action.

set -Eeuo pipefail
umask 077
/usr/bin/printf 'ATTEMPT006_BUILDER_FAILURE_READONLY_AUDIT_V1_BOOTSTRAP\n'

readonly PATH='/usr/bin:/bin'
readonly LC_ALL='C'
readonly LANG='C'
export PATH LC_ALL LANG

readonly EXPECTED_USER='ubuntu'
readonly EXPECTED_HOST='ip-172-31-47-234'
readonly MACHINE_ID='/etc/machine-id'
readonly MACHINE_ID_BYTES='33'
readonly MACHINE_ID_SHA256='b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968'

readonly ROOT='/home/ubuntu/wafer-qeq-m4-g8-77131ff6-q4-attempt-006'
readonly SCRATCH='/home/ubuntu/wafer-qeq-m4-g8-77131ff6-q4-attempt-006-scratch'
readonly EVIDENCE="${ROOT}/results/m4-run002-q4-preactivation-77131ff6-attempt-006"
readonly LOGS="${EVIDENCE}/logs"
readonly Q4_V5="${ROOT}/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v5.json"
readonly POST_BUILDER_STATE="${SCRATCH}/post-builder-one-shot-state.json"
readonly SIMULATOR_LOCK='/tmp/waferqeq-wse3-fabric-simulator.lock'
readonly RUN002_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-002.claim'
readonly RUN002_RESULTS="${ROOT}/results/m4-v2-run-002"

die() {
  /usr/bin/printf 'ATTEMPT006_BUILDER_FAILURE_READONLY_AUDIT_V1_ERROR: %s\n' "$*" >&2
  exit 97
}

sha256_file() {
  /usr/bin/sha256sum -- "$1" | /usr/bin/awk '{print $1}'
}

verify_host() {
  [[ "$(/usr/bin/id -un)" == "${EXPECTED_USER}" ]] || die 'remote user differs'
  [[ "$(/usr/bin/hostname)" == "${EXPECTED_HOST}" ]] || die 'remote hostname differs'
  [[ -f "${MACHINE_ID}" && ! -L "${MACHINE_ID}" ]] || die 'machine-id is not a regular non-symlink file'
  [[ "$(/usr/bin/stat -c '%s' -- "${MACHINE_ID}")" == "${MACHINE_ID_BYTES}" ]] || die 'machine-id byte length differs'
  [[ "$(sha256_file "${MACHINE_ID}")" == "${MACHINE_ID_SHA256}" ]] || die 'machine-id SHA-256 differs'
  /usr/bin/printf 'HOST_AUTHENTICATED\tuser=%s\thost=%s\tmachine_id_sha256=%s\n' \
    "${EXPECTED_USER}" "${EXPECTED_HOST}" "${MACHINE_ID_SHA256}"
}

emit_file_body() {
  local label="$1" path="$2" kind="$3" type mode owner bytes device_inode digest
  if [[ ! -e "${path}" && ! -L "${path}" ]]; then
    /usr/bin/printf '%s_FILE\t%s\tpresent=false\tpath=%s\n' "${kind}" "${label}" "${path}"
    return 0
  fi

  type="$(/usr/bin/stat -c '%F' -- "${path}" 2>/dev/null || /usr/bin/printf 'stat-error')"
  mode="$(/usr/bin/stat -c '%a' -- "${path}" 2>/dev/null || /usr/bin/printf '?')"
  owner="$(/usr/bin/stat -c '%U:%G' -- "${path}" 2>/dev/null || /usr/bin/printf '?:?')"
  bytes="$(/usr/bin/stat -c '%s' -- "${path}" 2>/dev/null || /usr/bin/printf '?')"
  device_inode="$(/usr/bin/stat -c '%d:%i' -- "${path}" 2>/dev/null || /usr/bin/printf '?:?')"
  if [[ ! -f "${path}" || -L "${path}" ]]; then
    /usr/bin/printf '%s_FILE\t%s\tpresent=true\tregular_non_symlink=false\ttype=%s\tmode=%s\towner=%s\tbytes=%s\tdevice_inode=%s\tpath=%s\n' \
      "${kind}" "${label}" "${type}" "${mode}" "${owner}" "${bytes}" "${device_inode}" "${path}"
    return 0
  fi

  digest="$(sha256_file "${path}")"
  /usr/bin/printf '%s_FILE\t%s\tpresent=true\tregular_non_symlink=true\ttype=%s\tmode=%s\towner=%s\tbytes=%s\tsha256=%s\tdevice_inode=%s\tpath=%s\n' \
    "${kind}" "${label}" "${type}" "${mode}" "${owner}" "${bytes}" "${digest}" "${device_inode}" "${path}"
  /usr/bin/printf '%s_BASE64_BEGIN\t%s\n' "${kind}" "${label}"
  /usr/bin/base64 --wrap=76 -- "${path}"
  /usr/bin/printf '%s_BASE64_END\t%s\n' "${kind}" "${label}"
  /usr/bin/printf '%s_RAW_BEGIN\t%s\n' "${kind}" "${label}"
  /usr/bin/cat -- "${path}"
  /usr/bin/printf '\n%s_RAW_END\t%s\n' "${kind}" "${label}"
}

emit_lstat_only() {
  local label="$1" path="$2" type mode owner bytes device_inode
  if [[ ! -e "${path}" && ! -L "${path}" ]]; then
    /usr/bin/printf 'LSTAT\t%s\tpresent=false\tpath=%s\n' "${label}" "${path}"
    return 0
  fi
  type="$(/usr/bin/stat -c '%F' -- "${path}" 2>/dev/null || /usr/bin/printf 'stat-error')"
  mode="$(/usr/bin/stat -c '%a' -- "${path}" 2>/dev/null || /usr/bin/printf '?')"
  owner="$(/usr/bin/stat -c '%U:%G' -- "${path}" 2>/dev/null || /usr/bin/printf '?:?')"
  bytes="$(/usr/bin/stat -c '%s' -- "${path}" 2>/dev/null || /usr/bin/printf '?')"
  device_inode="$(/usr/bin/stat -c '%d:%i' -- "${path}" 2>/dev/null || /usr/bin/printf '?:?')"
  /usr/bin/printf 'LSTAT\t%s\tpresent=true\ttype=%s\tmode=%s\towner=%s\tbytes=%s\tdevice_inode=%s\tpath=%s\n' \
    "${label}" "${type}" "${mode}" "${owner}" "${bytes}" "${device_inode}" "${path}"
}

emit_process_census() {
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
  /usr/bin/printf 'RELEVANT_PROCESS_CENSUS\tdiagnostic_only=true\tnonfatal=true\tavailable=true\tcount=%s\n' "${count}"
}

verify_host

# Fixed four-member builder log surface only; no other logs are enumerated.
emit_file_body Q4_BUILDER_STDOUT "${LOGS}/q4-builder.stdout" BUILDER_LOG
emit_file_body Q4_BUILDER_STDERR "${LOGS}/q4-builder.stderr" BUILDER_LOG
emit_file_body Q4_BUILDER_LAUNCHER_STDERR "${LOGS}/q4-builder.launcher-stderr" BUILDER_LOG
emit_file_body Q4_BUILDER_EXIT_STATUS "${LOGS}/q4-builder.exit-status" BUILDER_LOG

emit_file_body ROOT_Q4_V5 "${Q4_V5}" BOUNDARY
emit_file_body POST_BUILDER_ONE_SHOT_STATE "${POST_BUILDER_STATE}" BOUNDARY

# The lock is evidence only. Any absent, regular, directory, symlink, or special
# state is reported without an ownership/mode/type assumption and without exit.
emit_lstat_only SIMULATOR_LOCK "${SIMULATOR_LOCK}"
/usr/bin/printf 'SIMULATOR_LOCK_POLICY\tdiagnostic_only=true\tnonfatal=true\n'

emit_lstat_only RUN002_CLAIM "${RUN002_CLAIM}"
emit_lstat_only RUN002_RESULTS "${RUN002_RESULTS}"
claim_absent='false'
results_absent='false'
[[ ! -e "${RUN002_CLAIM}" && ! -L "${RUN002_CLAIM}" ]] && claim_absent='true'
[[ ! -e "${RUN002_RESULTS}" && ! -L "${RUN002_RESULTS}" ]] && results_absent='true'
/usr/bin/printf 'RUN002_ABSENCES\tclaim_absent=%s\tresults_absent=%s\n' "${claim_absent}" "${results_absent}"

emit_process_census

if [[ "${claim_absent}" != 'true' || "${results_absent}" != 'true' ]]; then
  die 'run-002 claim or results namespace is present; targeted evidence was preserved'
fi

/usr/bin/printf 'ATTEMPT006_BUILDER_FAILURE_READONLY_AUDIT_V1_COMPLETE\tread_only=true\tretry_performed=false\n'
