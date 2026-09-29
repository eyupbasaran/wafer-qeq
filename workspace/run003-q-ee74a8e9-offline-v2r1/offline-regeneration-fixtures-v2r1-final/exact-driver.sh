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
readonly NAMESPACE='/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v2'
readonly RUN003_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-003.claim'
readonly CONTROL='/home/ubuntu/waferqeq-run003-unbound-control-f388c71ceaf0.txt'
readonly PRIOR_NAMESPACE='/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v1'
readonly PRIOR_PACKAGE="${PRIOR_NAMESPACE}/wafer-qeq-run003-q-package-ee74a8e959cc-v1.tar"
readonly PRIOR_Q="${PRIOR_NAMESPACE}/m4_sparse_multicast_run003_preactivation_v1.json"
readonly PRIOR_RAW="${PRIOR_NAMESPACE}/m4-run003-preactivation-raw-evidence-v1.tar.gz"
readonly PRIOR_CONTROL='/home/ubuntu/waferqeq-run003-unbound-control-ee74a8e959cc.txt'
readonly PRIOR_RESULTS="${PRIOR_NAMESPACE}/repo/results/m4-v2-run-003"
readonly PRIOR_PACKAGE_BYTES='37386240'
readonly PRIOR_PACKAGE_SHA256='9de47f8c9f1fc189a08e0d5ae7865eb37dafbc3409dedf30ab56aa38ada0c3ab'
readonly PACKAGE_BYTES='31'
readonly PACKAGE_SHA256='fa72d9cf0aaa885fda77b658761290faa1ce4c6f1a46050bde32bb4036b80a67'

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
[[ "${NAMESPACE}" == '/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v2' ]] \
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

readonly PACKAGE="${NAMESPACE}/wafer-qeq-run003-q-package-ee74a8e959cc-v2r1.tar"
[[ ! -e "${PACKAGE}" && ! -L "${PACKAGE}" ]] || die 'remote package path exists'
base64 -d >"${PACKAGE}" <<'RUN003_Q_PACKAGE_BASE64'
b2ZmbGluZS1zeW50aGV0aWMtcGFja2FnZS12MQD/Cg==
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
readonly QUALIFIER="${NAMESPACE}/payload/scripts/run003_q_qualify_v2.sh"
[[ -f "${QUALIFIER}" && ! -L "${QUALIFIER}" \
  && "$(stat -c '%h' -- "${QUALIFIER}")" == '1' ]] \
  || die 'extracted qualifier identity differs'
[[ ! -e "${RUN003_CLAIM}" && ! -L "${RUN003_CLAIM}" ]] \
  || die 'Run003 claim appeared before qualification'

exec /usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu \
  PATH=/usr/bin:/bin TMPDIR="${NAMESPACE}" \
  /usr/bin/bash --noprofile --norc "${QUALIFIER}"
