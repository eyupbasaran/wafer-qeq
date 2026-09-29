#!/usr/bin/env bash
set -euo pipefail
set -o noclobber
umask 077

die() {
  printf 'RUN003_Q_DRIVER_ERROR: %s\n' "$*" >&2
  exit 2
}

readonly GOVERNANCE_COMMIT='ee74a8e959ccf388c71ceaf0d1c0242b3cd40ef2'
readonly ACTIVATION_DATE='2026-09-03'
readonly EXPECTED_HOSTNAME='ip-172-31-47-234'
readonly EXPECTED_MACHINE_ID_SHA256='b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968'
readonly NAMESPACE='/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v3'
readonly RUN003_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-003.claim'
readonly CONTROL='/home/ubuntu/waferqeq-run003-unbound-control-c0242b3cd40e.txt'
readonly PRIOR_NAMESPACE='/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v1'
readonly PRIOR_PACKAGE="${PRIOR_NAMESPACE}/wafer-qeq-run003-q-package-ee74a8e959cc-v1.tar"
readonly PRIOR_Q="${PRIOR_NAMESPACE}/m4_sparse_multicast_run003_preactivation_v1.json"
readonly PRIOR_RAW="${PRIOR_NAMESPACE}/m4-run003-preactivation-raw-evidence-v1.tar.gz"
readonly PRIOR_CONTROL='/home/ubuntu/waferqeq-run003-unbound-control-ee74a8e959cc.txt'
readonly PRIOR_RESULTS="${PRIOR_NAMESPACE}/repo/results/m4-v2-run-003"
readonly PRIOR_PACKAGE_BYTES='37386240'
readonly PRIOR_PACKAGE_SHA256='9de47f8c9f1fc189a08e0d5ae7865eb37dafbc3409dedf30ab56aa38ada0c3ab'
readonly PRIOR_V2_NAMESPACE='/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v2'
readonly PRIOR_V2_PACKAGE="${PRIOR_V2_NAMESPACE}/wafer-qeq-run003-q-package-ee74a8e959cc-v2r1.tar"
readonly PRIOR_V2_Q="${PRIOR_V2_NAMESPACE}/m4_sparse_multicast_run003_preactivation_v1.json"
readonly PRIOR_V2_RAW="${PRIOR_V2_NAMESPACE}/m4-run003-preactivation-raw-evidence-v1.tar.gz"
readonly PRIOR_V2_CONTROL='/home/ubuntu/waferqeq-run003-unbound-control-f388c71ceaf0.txt'
readonly PRIOR_V2_RESULTS="${PRIOR_V2_NAMESPACE}/repo/results/m4-v2-run-003"
readonly PRIOR_V2_EVIDENCE="${PRIOR_V2_NAMESPACE}/repo/tmp/run003-q-ee74a8e959cc-v2"
readonly PRIOR_V2_LOGS="${PRIOR_V2_EVIDENCE}/logs"
readonly PRIOR_V2_RECORDS="${PRIOR_V2_EVIDENCE}/records"
readonly PRIOR_V2_PROBE_STDOUT="${PRIOR_V2_LOGS}/container-probe.stdout"
readonly PRIOR_V2_PROBE_STDERR="${PRIOR_V2_LOGS}/container-probe.stderr"
readonly PRIOR_V2_PROBE_EXIT="${PRIOR_V2_LOGS}/container-probe.exit-status"
readonly PRIOR_V2_MOUNT_RECORD="${PRIOR_V2_RECORDS}/container-mount.json"
readonly PRIOR_V2_QUALIFIED_OUTPUT="${PRIOR_V2_RECORDS}/qualified-output-probe.json"
readonly PRIOR_V2_PACKAGE_BYTES='37386240'
readonly PRIOR_V2_PACKAGE_SHA256='09da8c05a64d82df0e8b2b1d918254454ad53997f662aa3c46bdede884a6cd50'
readonly PRIOR_V2_CONTROL_BYTES='55'
readonly PRIOR_V2_CONTROL_SHA256='f1a968834b2a11bc5e90d17a4b38f0f083ed25b98aa5a4996f8bcb91caee22a5'
readonly PACKAGE_BYTES='@@PACKAGE_BYTES@@'
readonly PACKAGE_SHA256='@@PACKAGE_SHA256@@'

[[ "${HOME-}" == '/home/ubuntu' && "${USER-}" == 'ubuntu' \
  && "${LOGNAME-}" == 'ubuntu' && "${PATH-}" == '/usr/bin:/bin' ]] \
  || die 'initial env-i contract differs'
[[ -z "${TMPDIR-}" ]] || die 'initial TMPDIR must be unset'
[[ "${IFS}" == $' \t\n' ]] || die 'initial IFS differs'
[[ "$(declare -F)" == 'declare -f die' ]] \
  || die 'imported shell functions are forbidden'
export LC_ALL=C LANG=C TZ=UTC

for utility in base64 bash chmod date env hostname id mkdir sha256sum stat tar; do
  command -v "${utility}" >/dev/null || die "required utility is missing: ${utility}"
done

UTC_NOW="$(date -u +%Y-%m-%dT%H:%M:%SZ)" || die 'cannot read UTC time'
[[ "${UTC_NOW}" =~ ^2026-09-03T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$ ]] \
  || die 'actual UTC date is outside the frozen qualification date'
[[ "$(id -un)" == 'ubuntu' ]] || die 'authorized user differs'
[[ "$(hostname)" == "${EXPECTED_HOSTNAME}" ]] || die 'authorized hostname differs'
[[ -f /etc/machine-id && ! -L /etc/machine-id \
  && "$(stat -c '%s' -- /etc/machine-id)" == '33' ]] \
  || die 'authorized machine-id filesystem identity differs'
MACHINE_ID_OBSERVED="$(sha256sum -- /etc/machine-id)" || die 'cannot hash machine-id'
[[ "${MACHINE_ID_OBSERVED%% *}" == "${EXPECTED_MACHINE_ID_SHA256}" ]] \
  || die 'authorized machine-id differs'
[[ "${NAMESPACE}" == '/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v3' ]] \
  || die 'fixed qualification namespace differs'
[[ -d "${PRIOR_NAMESPACE}" && ! -L "${PRIOR_NAMESPACE}" \
  && "$(stat -c '%a' -- "${PRIOR_NAMESPACE}")" == '700' \
  && "$(stat -c '%U' -- "${PRIOR_NAMESPACE}")" == 'ubuntu' ]] \
  || die 'preserved attempt-v1 namespace identity differs'
[[ -f "${PRIOR_PACKAGE}" && ! -L "${PRIOR_PACKAGE}" \
  && "$(stat -c '%h' -- "${PRIOR_PACKAGE}")" == '1' \
  && "$(stat -c '%a' -- "${PRIOR_PACKAGE}")" == '400' \
  && "$(stat -c '%s' -- "${PRIOR_PACKAGE}")" == "${PRIOR_PACKAGE_BYTES}" ]] \
  || die 'preserved attempt-v1 package filesystem identity differs'
PRIOR_PACKAGE_OBSERVED="$(sha256sum -- "${PRIOR_PACKAGE}")" \
  || die 'cannot hash preserved attempt-v1 package'
[[ "${PRIOR_PACKAGE_OBSERVED%% *}" == "${PRIOR_PACKAGE_SHA256}" ]] \
  || die 'preserved attempt-v1 package SHA-256 differs'
for prior_absent in "${PRIOR_Q}" "${PRIOR_RAW}" "${PRIOR_CONTROL}" "${PRIOR_RESULTS}"; do
  [[ ! -e "${prior_absent}" && ! -L "${prior_absent}" ]] \
    || die "preserved attempt-v1 expected-absent path differs: ${prior_absent}"
done
[[ -d "${PRIOR_V2_NAMESPACE}" && ! -L "${PRIOR_V2_NAMESPACE}" \
  && "$(stat -c '%a' -- "${PRIOR_V2_NAMESPACE}")" == '700' \
  && "$(stat -c '%U' -- "${PRIOR_V2_NAMESPACE}")" == 'ubuntu' ]] \
  || die 'preserved attempt-v2r1 namespace identity differs'
[[ -f "${PRIOR_V2_PACKAGE}" && ! -L "${PRIOR_V2_PACKAGE}" \
  && "$(stat -c '%h' -- "${PRIOR_V2_PACKAGE}")" == '1' \
  && "$(stat -c '%a' -- "${PRIOR_V2_PACKAGE}")" == '400' \
  && "$(stat -c '%s' -- "${PRIOR_V2_PACKAGE}")" == "${PRIOR_V2_PACKAGE_BYTES}" ]] \
  || die 'preserved attempt-v2r1 package filesystem identity differs'
PRIOR_V2_PACKAGE_OBSERVED="$(sha256sum -- "${PRIOR_V2_PACKAGE}")" \
  || die 'cannot hash preserved attempt-v2r1 package'
[[ "${PRIOR_V2_PACKAGE_OBSERVED%% *}" == "${PRIOR_V2_PACKAGE_SHA256}" ]] \
  || die 'preserved attempt-v2r1 package SHA-256 differs'
[[ -f "${PRIOR_V2_CONTROL}" && ! -L "${PRIOR_V2_CONTROL}" \
  && "$(stat -c '%h' -- "${PRIOR_V2_CONTROL}")" == '1' \
  && "$(stat -c '%a' -- "${PRIOR_V2_CONTROL}")" == '400' \
  && "$(stat -c '%s' -- "${PRIOR_V2_CONTROL}")" == "${PRIOR_V2_CONTROL_BYTES}" ]] \
  || die 'preserved attempt-v2r1 control filesystem identity differs'
PRIOR_V2_CONTROL_OBSERVED="$(sha256sum -- "${PRIOR_V2_CONTROL}")" \
  || die 'cannot hash preserved attempt-v2r1 control'
[[ "${PRIOR_V2_CONTROL_OBSERVED%% *}" == "${PRIOR_V2_CONTROL_SHA256}" ]] \
  || die 'preserved attempt-v2r1 control SHA-256 differs'
for prior_v2_absent in "${PRIOR_V2_Q}" "${PRIOR_V2_RAW}" "${PRIOR_V2_RESULTS}"; do
  [[ ! -e "${prior_v2_absent}" && ! -L "${prior_v2_absent}" ]] \
    || die "preserved attempt-v2r1 expected-absent path differs: ${prior_v2_absent}"
done
verify_prior_v2_probe_file() {
  local path="$1" bytes="$2" expected_sha256="$3" observed
  [[ -f "${path}" && ! -L "${path}" \
    && "$(stat -c '%h' -- "${path}")" == '1' \
    && "$(stat -c '%a' -- "${path}")" == '600' \
    && "$(stat -c '%U' -- "${path}")" == 'ubuntu' \
    && "$(stat -c '%s' -- "${path}")" == "${bytes}" ]] \
    || die "preserved attempt-v2r1 probe artifact filesystem identity differs: ${path}"
  observed="$(sha256sum -- "${path}")" \
    || die "cannot hash preserved attempt-v2r1 probe artifact: ${path}"
  [[ "${observed%% *}" == "${expected_sha256}" ]] \
    || die "preserved attempt-v2r1 probe artifact SHA-256 differs: ${path}"
}
verify_prior_v2_probe_file "${PRIOR_V2_PROBE_STDOUT}" '0' \
  'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
verify_prior_v2_probe_file "${PRIOR_V2_PROBE_STDERR}" '830' \
  'a6207b866a60ad6e9c47291f4adacb03848af365be4127a4dc90bcb33e218f3b'
verify_prior_v2_probe_file "${PRIOR_V2_PROBE_EXIT}" '2' \
  '4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865'
[[ "$(<"${PRIOR_V2_PROBE_EXIT}")" == '1' ]] \
  || die 'preserved attempt-v2r1 probe exit-status content differs'
for prior_v2_probe_absent in "${PRIOR_V2_MOUNT_RECORD}" "${PRIOR_V2_QUALIFIED_OUTPUT}"; do
  [[ ! -e "${prior_v2_probe_absent}" && ! -L "${prior_v2_probe_absent}" ]] \
    || die "preserved attempt-v2r1 probe output must be absent: ${prior_v2_probe_absent}"
done
[[ ! -e "${RUN003_CLAIM}" && ! -L "${RUN003_CLAIM}" ]] \
  || die 'Run003 claim already exists'
[[ ! -e "${CONTROL}" && ! -L "${CONTROL}" ]] \
  || die 'fixed contained-home control already exists'
[[ ! -e "${NAMESPACE}" && ! -L "${NAMESPACE}" ]] \
  || die 'fixed qualification namespace already exists'

# This mkdir is deliberately the first remote filesystem write.
mkdir -m 0700 -- "${NAMESPACE}" || die 'fresh qualification namespace creation failed'
export TMPDIR="${NAMESPACE}"
[[ "${TMPDIR}" == "${NAMESPACE}" ]] || die 'qualification TMPDIR confinement differs'
[[ -d "${NAMESPACE}" && ! -L "${NAMESPACE}" \
  && "$(stat -c '%a' -- "${NAMESPACE}")" == '700' ]] \
  || die 'fresh qualification namespace identity differs'

readonly PACKAGE="${NAMESPACE}/wafer-qeq-run003-q-package-ee74a8e959cc-v2r2.tar"
[[ ! -e "${PACKAGE}" && ! -L "${PACKAGE}" ]] || die 'remote package path exists'
base64 -d >"${PACKAGE}" <<'RUN003_Q_PACKAGE_BASE64'
@@PACKAGE_BASE64@@
RUN003_Q_PACKAGE_BASE64
chmod 0400 -- "${PACKAGE}"
[[ -f "${PACKAGE}" && ! -L "${PACKAGE}" \
  && "$(stat -c '%h' -- "${PACKAGE}")" == '1' \
  && "$(stat -c '%s' -- "${PACKAGE}")" == "${PACKAGE_BYTES}" ]] \
  || die 'streamed package filesystem identity differs'
PACKAGE_OBSERVED="$(sha256sum -- "${PACKAGE}")" || die 'cannot hash streamed package'
[[ "${PACKAGE_OBSERVED%% *}" == "${PACKAGE_SHA256}" ]] \
  || die 'streamed package SHA-256 differs'

tar --extract --file "${PACKAGE}" --directory "${NAMESPACE}" \
  --no-same-owner --keep-old-files --delay-directory-restore \
  || die 'sealed package extraction failed'
readonly QUALIFIER="${NAMESPACE}/payload/scripts/run003_q_qualify_v2r2.sh"
[[ -f "${QUALIFIER}" && ! -L "${QUALIFIER}" \
  && "$(stat -c '%h' -- "${QUALIFIER}")" == '1' ]] \
  || die 'extracted qualifier identity differs'
[[ ! -e "${RUN003_CLAIM}" && ! -L "${RUN003_CLAIM}" ]] \
  || die 'Run003 claim appeared before qualification'

exec /usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu \
  PATH=/usr/bin:/bin TMPDIR="${NAMESPACE}" \
  /usr/bin/bash --noprofile --norc "${QUALIFIER}"
