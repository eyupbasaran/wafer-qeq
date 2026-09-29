#!/usr/bin/env bash
set -euo pipefail
set -o noclobber

die() {
  printf 'RUN003_Q_QUALIFICATION_ERROR: %s\n' "$*" >&2
  exit 2
}

readonly GOVERNANCE_COMMIT='ee74a8e959ccf388c71ceaf0d1c0242b3cd40ef2'
readonly SOURCE_COMMIT='0090e7e9ee160f5043a8736be4e5d71e0b3ed7cc'
readonly BRANCH='agent/m4-sparse-multicast-v2'
readonly ACTIVATION_DATE='2026-09-03'
readonly EXPECTED_HOSTNAME='ip-172-31-47-234'
readonly EXPECTED_MACHINE_ID_SHA256='b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968'
readonly SDK_DIRECTORY='/home/ubuntu/software/cerebras/sdk/cs_sdk'
readonly SDK_ARTIFACT="${SDK_DIRECTORY}/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
readonly SDK_SHA256='4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
readonly CS_PYTHON_SHA256='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
readonly CSLC_SHA256='e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3'
readonly SDK_DEBUG_SHELL_SHA256='d6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9'
readonly RUN001_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-001.claim'
readonly RUN002_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-002.claim'
readonly RUN003_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-003.claim'
readonly QUALIFICATION_NAMESPACE='/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v3'
readonly CONTROL='/home/ubuntu/waferqeq-run003-unbound-control-c0242b3cd40e.txt'
readonly RUN001_ARCHIVE_NAME='wafer-qeq-m4-run-001-compile-failure-478a8079.tar'
readonly GATE_E_ARCHIVE_NAME='m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz'
readonly ATTEMPT004_CLOSURE_NAME='m4_run002_g16_science_attempt004_compiled_tree_audit_failure_closure_v1.json'
readonly ATTEMPT004_VERIFIER_NAME='verify_m4_run002_g16_science_attempt004_failure_closure_v1.py'
readonly ATTEMPT004_ARCHIVE_NAME='m4-run002-g16-science-attempt004-evidence-v2.tar.gz'

[[ "${HOME-}" == '/home/ubuntu' && "${USER-}" == 'ubuntu' \
  && "${LOGNAME-}" == 'ubuntu' && "${PATH-}" == '/usr/bin:/bin' \
  && "${TMPDIR-}" == '/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v3' ]] \
  || die 'initial env-i contract differs'
[[ "${IFS}" == $' \t\n' ]] || die 'initial IFS differs'
[[ "$(declare -F)" == 'declare -f die' ]] \
  || die 'imported shell functions are forbidden'
export LC_ALL=C LANG=C TZ=UTC
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1

for utility in bash base64 chmod cmp cp cut date dirname env find git grep head \
  hostname id mkdir ps python3 readlink realpath sha256sum sort stat tail tar wc; do
  command -v "${utility}" >/dev/null || die "required utility is missing: ${utility}"
done

utc_now() {
  local value
  value="$(date -u +%Y-%m-%dT%H:%M:%SZ)" || return 1
  [[ "${value}" =~ ^2026-09-03T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$ ]] \
    || return 1
  printf '%s\n' "${value}"
}

assert_absent() {
  [[ ! -e "$1" && ! -L "$1" ]] || die "path must be absent: $1"
}

assert_regular() {
  [[ -f "$1" && ! -L "$1" && "$(stat -c '%h' -- "$1")" == '1' ]] \
    || die "not a single-link regular non-symlink: $1"
}

verify_file() {
  local path="$1" bytes="$2" expected="$3" observed
  assert_regular "${path}"
  [[ "$(stat -c '%s' -- "${path}")" == "${bytes}" ]] \
    || die "byte count differs: ${path}"
  observed="$(sha256sum -- "${path}")" || die "cannot hash: ${path}"
  [[ "${observed%% *}" == "${expected}" ]] || die "SHA-256 differs: ${path}"
}

copy_new() {
  local source="$1" destination="$2" mode="$3"
  assert_regular "${source}"
  assert_absent "${destination}"
  mkdir -p -- "$(dirname -- "${destination}")"
  /usr/bin/python3 -I -B "${PACKAGE_TOOLS}" copy-new \
    --source "${source}" --destination "${destination}" --mode "${mode}" \
    >/dev/null || die "exclusive copy failed: ${destination}"
  assert_regular "${destination}"
  cmp -s -- "${source}" "${destination}" || die "new copy differs: ${destination}"
}

run_logged() {
  local label="$1" expected="$2"
  shift 2
  local stdout_path="${LOGS}/${label}.stdout"
  local stderr_path="${LOGS}/${label}.stderr"
  local status_path="${LOGS}/${label}.exit-status"
  local status
  assert_absent "${stdout_path}"
  assert_absent "${stderr_path}"
  assert_absent "${status_path}"
  if "$@" >"${stdout_path}" 2>"${stderr_path}"; then status=0; else status=$?; fi
  printf '%s\n' "${status}" >"${status_path}"
  [[ "${status}" == "${expected}" ]] \
    || die "${label} exited ${status}; expected ${expected}"
}

secure_git() {
  /usr/bin/env -i HOME=/nonexistent PATH=/usr/bin:/bin LC_ALL=C LANG=C \
    TMPDIR="${QUALIFICATION_NAMESPACE}" \
    GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 GIT_NO_REPLACE_OBJECTS=1 \
    GIT_OPTIONAL_LOCKS=0 GIT_TERMINAL_PROMPT=0 GIT_PAGER=cat \
    /usr/bin/git -c core.hooksPath=/dev/null -c core.fsmonitor=false \
      -c core.untrackedCache=false "$@"
}

utc_now >/dev/null || die 'actual UTC date differs'
[[ "$(id -un)" == 'ubuntu' ]] || die 'qualifier user differs'
[[ "$(hostname)" == "${EXPECTED_HOSTNAME}" ]] || die 'authorized hostname differs'
verify_file '/etc/machine-id' 33 "${EXPECTED_MACHINE_ID_SHA256}"

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
PAYLOAD="$(cd -- "${SCRIPT_DIR}/.." && pwd -P)"
NAMESPACE="$(cd -- "${PAYLOAD}/.." && pwd -P)"
[[ "${NAMESPACE}" == "${QUALIFICATION_NAMESPACE}" ]] \
  || die 'qualification namespace path differs'
readonly SCRIPT_DIR PAYLOAD NAMESPACE
readonly PACKAGE_TOOLS="${SCRIPT_DIR}/run003_q_artifact_tools_v2r2.py"
readonly RECORD_BUILDER="${SCRIPT_DIR}/run003_q_record_builder_v2r2.py"
readonly CONTAINER_PROBE_SOURCE="${SCRIPT_DIR}/run003_q_container_probe_v2r2.py"
readonly BUNDLE="${PAYLOAD}/governance.bundle"
readonly REPO="${NAMESPACE}/repo"
readonly RUN001_ARCHIVE="${NAMESPACE}/${RUN001_ARCHIVE_NAME}"
readonly ATTEMPT004_CLOSURE="${NAMESPACE}/${ATTEMPT004_CLOSURE_NAME}"
readonly ATTEMPT004_VERIFIER="${NAMESPACE}/${ATTEMPT004_VERIFIER_NAME}"
readonly ATTEMPT004_ARCHIVE="${NAMESPACE}/${ATTEMPT004_ARCHIVE_NAME}"

for path in "${PACKAGE_TOOLS}" "${RECORD_BUILDER}" "${CONTAINER_PROBE_SOURCE}" \
  "${BUNDLE}" "${PAYLOAD}/package-manifest.json"; do
  assert_regular "${path}"
done
assert_absent "${REPO}"
assert_absent "${RUN003_CLAIM}"
assert_absent "${CONTROL}"

PACKAGE_VALIDATION="$(/usr/bin/python3 -I -B "${PACKAGE_TOOLS}" \
  validate-package --package-root "${PAYLOAD}")" \
  || die 'package validation failed'
readonly PACKAGE_VALIDATION

secure_git clone --no-hardlinks --single-branch --branch "${BRANCH}" \
    -- "${BUNDLE}" "${REPO}" \
  >/dev/null 2>&1 || die 'local sealed-bundle clone failed'
[[ "$(secure_git -C "${REPO}" rev-parse 'HEAD^{commit}')" == "${GOVERNANCE_COMMIT}" ]] \
  || die 'cloned governance HEAD differs'

copy_new "${PAYLOAD}/overlay/data/manifest.json" \
  "${REPO}/data/generated/lammps-reaxff-cho105-exact-v1/manifest.json" 0600
copy_new "${PAYLOAD}/overlay/data/arrays.npz" \
  "${REPO}/data/generated/lammps-reaxff-cho105-exact-v1/arrays.npz" 0600
copy_new "${PAYLOAD}/overlay/data/source-evidence.npz" \
  "${REPO}/data/generated/lammps-reaxff-cho105-exact-v1/source-evidence.npz" 0600
copy_new "${PAYLOAD}/overlay/gate-e/${GATE_E_ARCHIVE_NAME}" \
  "${REPO}/evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz" 0600
copy_new "${PAYLOAD}/overlay/external/${RUN001_ARCHIVE_NAME}" "${RUN001_ARCHIVE}" 0400
copy_new "${PAYLOAD}/overlay/external/${ATTEMPT004_CLOSURE_NAME}" "${ATTEMPT004_CLOSURE}" 0400
copy_new "${PAYLOAD}/overlay/external/${ATTEMPT004_VERIFIER_NAME}" "${ATTEMPT004_VERIFIER}" 0400
copy_new "${PAYLOAD}/overlay/external/${ATTEMPT004_ARCHIVE_NAME}" "${ATTEMPT004_ARCHIVE}" 0400

readonly EVIDENCE="${REPO}/tmp/run003-q-ee74a8e959cc-v3"
readonly RECORDS="${EVIDENCE}/records"
readonly LOGS="${EVIDENCE}/logs"
readonly LAUNCH="${EVIDENCE}/launch"
assert_absent "${REPO}/tmp"
mkdir -m 0700 -- "${REPO}/tmp"
assert_absent "${EVIDENCE}"
mkdir -m 0700 -- "${EVIDENCE}"
assert_absent "${RECORDS}"
mkdir -m 0700 -- "${RECORDS}"
assert_absent "${LOGS}"
mkdir -m 0700 -- "${LOGS}"
assert_absent "${LAUNCH}"
mkdir -m 0700 -- "${LAUNCH}"
copy_new "${CONTAINER_PROBE_SOURCE}" "${LAUNCH}/run003_q_container_probe_v2r2.py" 0600
copy_new "${PACKAGE_TOOLS}" "${LAUNCH}/run003_q_artifact_tools_v2r2.py" 0600
copy_new "${PAYLOAD}/package-manifest.json" "${RECORDS}/package-manifest.json" 0600
printf '%s\n' "${PACKAGE_VALIDATION}" >"${RECORDS}/package-validation.json"

readonly DATASET="${REPO}/data/generated/lammps-reaxff-cho105-exact-v1"
readonly GATE_E="${REPO}/evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
verify_file "${DATASET}/manifest.json" 7098 '2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b'
verify_file "${DATASET}/arrays.npz" 1485578 '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83'
verify_file "${DATASET}/source-evidence.npz" 1746382 '9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74'
verify_file "${GATE_E}" 30082067 'd0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f'
verify_file "${RUN001_ARCHIVE}" 133120 'e2ca2fe06d25cd78f8f3a507749c82eed14a72b4bdb7b6c34ba478dcbcc813c3'
verify_file "${ATTEMPT004_CLOSURE}" 8029 '1b3db93cce02fc167ee6346a5b14c4d3bbc483320e41971fcc3f52057dc0c281'
verify_file "${ATTEMPT004_VERIFIER}" 16667 '8d15ea5476a1dcd1bba8fb807bbc13c30338ce4e8fd17ea8df3840bb8e7e6430'
verify_file "${ATTEMPT004_ARCHIVE}" 56867 '597ef73b2622f21046141893bc6205234373987ced3d8049894a06b37f9b7346'

verify_claim_directory() {
  local root="$1" expected_names="$2"; shift 2
  [[ -d "${root}" && ! -L "${root}" && "$(stat -c '%a' -- "${root}")" == '500' ]] \
    || die "consumed claim directory differs: ${root}"
  local observed
  observed="$(find "${root}" -mindepth 1 -maxdepth 1 -printf '%f\n' | sort)"
  [[ "${observed}" == "${expected_names}" ]] || die "claim inventory differs: ${root}"
  while (( $# )); do
    local name="$1" bytes="$2" digest="$3"; shift 3
    verify_file "${root}/${name}" "${bytes}" "${digest}"
    [[ "$(stat -c '%a' -- "${root}/${name}")" == '400' ]] \
      || die "claim member mode differs: ${root}/${name}"
  done
}

verify_claim_directory "${RUN001_CLAIM}" $'activation-gate-initial.json\nclaim.txt' \
  activation-gate-initial.json 2653 '3e658c34489750a19863b3ab23cb954361eaad04b230f99f24e8e2f20a727992' \
  claim.txt 196 '6e05d336f8408dded17182d38b6287953a559347db5893e0accdbc4cd3e45346'
verify_claim_directory "${RUN002_CLAIM}" $'activation-gate-initial.json\nclaim.txt\nlive-process-census.txt' \
  activation-gate-initial.json 3895 '69d97cd5de3413432e342f2fc5ad1843666c27b13ba416de24ba256849d1842f' \
  claim.txt 196 'c4bdc697d0ea6c1e08e310eb0958690e5c2c3eb025ce34968eacd1ce560394db' \
  live-process-census.txt 562 '66381a2902fcbf8ae7d77386f22b0d43eee48fb1dc39acaf53abf2f23cfe3ec4'

[[ -d "${SDK_DIRECTORY}" && ! -L "${SDK_DIRECTORY}" ]] || die 'SDK directory differs'
verify_file "${SDK_ARTIFACT}" 3456897024 "${SDK_SHA256}"
verify_file "${SDK_DIRECTORY}/cs_python" 881 "${CS_PYTHON_SHA256}"
verify_file "${SDK_DIRECTORY}/cslc" 413 "${CSLC_SHA256}"
verify_file "${SDK_DIRECTORY}/sdk_debug_shell" 2054 "${SDK_DEBUG_SHELL_SHA256}"
readonly CS_PYTHON="${SDK_DIRECTORY}/cs_python"
readonly CSLC="${SDK_DIRECTORY}/cslc"
readonly SDK_DEBUG_SHELL="${SDK_DIRECTORY}/sdk_debug_shell"

(cd -- "${SDK_DIRECTORY}" && find . -mindepth 1 -maxdepth 1 -printf '%P\t%y\t%s\t%l\n' | sort) \
  >"${RECORDS}/sdk-directory.actual.inventory"
tar -xOf "${GATE_E}" \
  'm3-geometry-batching-campaign-v4/logs/sdk-directory.inventory' \
  >"${RECORDS}/sdk-directory.gate-e.inventory"
cmp -s -- "${RECORDS}/sdk-directory.actual.inventory" \
  "${RECORDS}/sdk-directory.gate-e.inventory" \
  || die 'installed SDK inventory differs from authenticated Gate-E inventory'
[[ "$(wc -l <"${RECORDS}/sdk-directory.actual.inventory")" == '11' ]] \
  || die 'SDK inventory is not exactly 11 entries'
SDK_INVENTORY_BYTES="$(stat -c '%s' -- "${RECORDS}/sdk-directory.actual.inventory")"
SDK_INVENTORY_SHA="$(sha256sum -- "${RECORDS}/sdk-directory.actual.inventory")"
SDK_INVENTORY_SHA="${SDK_INVENTORY_SHA%% *}"
readonly SDK_INVENTORY_BYTES SDK_INVENTORY_SHA
printf '{"actual_bytes":%s,"actual_sha256":"%s","expected_bytes":%s,"expected_sha256":"%s","identical":true,"inventory_entries":11,"status":"installed-sdk-inventory-matches-authenticated-gate-e"}\n' \
  "${SDK_INVENTORY_BYTES}" "${SDK_INVENTORY_SHA}" \
  "${SDK_INVENTORY_BYTES}" "${SDK_INVENTORY_SHA}" \
  >"${RECORDS}/sdk-inventory-comparison.json"

printf '{"hostname":"%s","machine_id":{"bytes":33,"path":"/etc/machine-id","sha256":"%s"},"sdk":{"artifact":{"bytes":3456897024,"path":"%s","sha256":"%s"},"cs_python":{"bytes":881,"path":"%s","sha256":"%s"},"cslc":{"bytes":413,"path":"%s","sha256":"%s"},"directory_inventory":{"bytes":%s,"entries":11,"gate_e_identical":true,"sha256":"%s"},"sdk_debug_shell":{"bytes":2054,"path":"%s","sha256":"%s"}},"status":"host-identity-and-launchers-passed"}\n' \
  "${EXPECTED_HOSTNAME}" "${EXPECTED_MACHINE_ID_SHA256}" \
  "${SDK_ARTIFACT}" "${SDK_SHA256}" \
  "${SDK_DIRECTORY}/cs_python" "${CS_PYTHON_SHA256}" \
  "${SDK_DIRECTORY}/cslc" "${CSLC_SHA256}" \
  "${SDK_INVENTORY_BYTES}" "${SDK_INVENTORY_SHA}" \
  "${SDK_DIRECTORY}/sdk_debug_shell" "${SDK_DEBUG_SHELL_SHA256}" \
  >"${RECORDS}/host-identity.json"

readonly CS_PYTHON_BINDPATH="${RUN001_ARCHIVE}:${RUN001_ARCHIVE}:ro,${RUN001_CLAIM}:${RUN001_CLAIM}:ro,${RUN002_CLAIM}:${RUN002_CLAIM}:ro,${ATTEMPT004_CLOSURE}:${ATTEMPT004_CLOSURE}:ro,${ATTEMPT004_VERIFIER}:${ATTEMPT004_VERIFIER}:ro,${ATTEMPT004_ARCHIVE}:${ATTEMPT004_ARCHIVE}:ro,${SDK_DIRECTORY}:${SDK_DIRECTORY}:ro"
[[ "$(printf '%s' "${CS_PYTHON_BINDPATH}" | grep -o ',' | wc -l)" == '6' ]] \
  || die 'explicit bind allowlist is not exactly seven entries'
[[ "${CS_PYTHON_BINDPATH}" != *'/home/ubuntu:/home/ubuntu'* ]] \
  || die 'host-home root bind is forbidden'
printf '%s\n' "${CS_PYTHON_BINDPATH}" >"${RECORDS}/explicit-apptainer-bindpath.txt"
/usr/bin/python3 -I -B "${PACKAGE_TOOLS}" bind-ledger \
  --bindpath "${CS_PYTHON_BINDPATH}" \
  >"${RECORDS}/explicit-apptainer-bindpath.json" \
  || die 'explicit APPTAINER_BINDPATH ledger validation failed'

run_cs_python() {
  (
    cd -- "${REPO}"
    /usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin \
      LC_ALL=C LANG=C TZ=UTC TMPDIR=/tmp PYTHONDONTWRITEBYTECODE=1 \
      PYTHONNOUSERSITE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
      APPTAINER_BINDPATH="${CS_PYTHON_BINDPATH}" \
      APPTAINERENV_PYTHONDONTWRITEBYTECODE=1 \
      APPTAINERENV_PYTHONNOUSERSITE=1 \
      APPTAINERENV_PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
      "${CS_PYTHON}" "$@"
  )
}

run_cs_logged() {
  local label="$1" expected="$2"
  shift 2
  local stdout_path="${LOGS}/${label}.stdout"
  local stderr_path="${LOGS}/${label}.stderr"
  local status_path="${LOGS}/${label}.exit-status"
  local status
  assert_absent "${stdout_path}"; assert_absent "${stderr_path}"; assert_absent "${status_path}"
  if run_cs_python "$@" >"${stdout_path}" 2>"${stderr_path}"; then status=0; else status=$?; fi
  printf '%s\n' "${status}" >"${status_path}"
  [[ "${status}" == "${expected}" ]] || die "${label} exited ${status}; expected ${expected}"
}

readonly POINT_SCOPE='Read-only point-in-time observation on the authorized host; not a global or future-state proof.'
readonly -a PROCESS_CLASSES=(
  run003-wrapper run002-wrapper legacy-m4-wrapper run003-activation-gate
  run002-activation-gate m4-runner cslc cs-python sdk-debug-shell
  cerebras-sdk-sif cerebras-simulator apptainer
)
readonly -a PROCESS_PATTERNS=(
  'commands_m4_sparse_multicast_run003.sh'
  'commands_m4_sparse_multicast_run002.sh'
  'commands_m4_sparse_multicast.sh'
  'm4_run003_activation_gate.py'
  'm4_run002_activation_gate.py'
  'run_m4_sparse_multicast.py'
  '(^|[[:space:]/])cslc([[:space:]]|$)'
  '(^|[[:space:]/])cs_python([[:space:]]|$)'
  '(^|[[:space:]/])sdk_debug_shell([[:space:]]|$)'
  'sdk-cbcore-[^[:space:]]*[.]sif'
  '(^|[[:space:]/])(cs_sim|simfab|fabric_simulator)([[:space:]]|$)'
  '(^|[[:space:]/])apptainer([[:space:]]|$)'
)
[[ "${#PROCESS_CLASSES[@]}" == '12' && "${#PROCESS_PATTERNS[@]}" == '12' ]] \
  || die 'process-pattern ledger differs'

process_census() {
  local phase="$1" output="$2" snapshot line args index observed
  local -a relevant=()
  snapshot="$(ps -ww -eo pid=,ppid=,args=)" || die "cannot capture ${phase} census"
  while IFS= read -r line; do
    [[ -n "${line}" ]] || continue
    [[ "${line}" =~ ^[[:space:]]*[0-9]+[[:space:]]+[0-9]+[[:space:]]+(.+[^[:space:]])[[:space:]]*$ ]] \
      || die "malformed process row during ${phase} census"
    args="${BASH_REMATCH[1]}"
    for index in "${!PROCESS_PATTERNS[@]}"; do
      if [[ "${args}" =~ ${PROCESS_PATTERNS[index]} ]]; then
        relevant+=("${PROCESS_CLASSES[index]}|${line}")
        break
      fi
    done
  done <<<"${snapshot}"
  [[ "${#relevant[@]}" == '0' ]] || {
    printf '%s\n' "${relevant[@]}" >"${LOGS}/${phase}-census.relevant"
    die "relevant process census is nonzero: ${phase}"
  }
  observed="$(utc_now)" || die "cannot timestamp ${phase} census"
  printf '{"command":"ps -ww -eo pid=,ppid=,args=","observation_scope":"%s","observed_utc":"%s","relevant_process_count":0,"relevant_processes":[]}\n' \
    "${POINT_SCOPE}" "${observed}" >"${output}"
}

absence_record() {
  local observed
  assert_absent "${RUN003_CLAIM}"
  assert_absent "${REPO}/results/m4-v2-run-003"
  observed="$(utc_now)" || die 'cannot timestamp Run003 absence'
  printf '{"fresh_namespace_created":false,"machine_global_claim":{"exists":false,"path":"/home/ubuntu/.waferqeq-m4-v2-run-003.claim","symlink":false},"observation_scope":"%s","observed_utc":"%s","results_root":{"exists":false,"path":"results/m4-v2-run-003","symlink":false}}\n' \
    "${POINT_SCOPE}" "${observed}" >"${RECORDS}/absence.json"
}

absence_record
process_census pre "${RECORDS}/process-census-pre.json"
run_logged bash-syntax 0 /usr/bin/bash -n \
  "${REPO}/experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run003.sh"
[[ ! -s "${LOGS}/bash-syntax.stdout" && ! -s "${LOGS}/bash-syntax.stderr" ]] \
  || die 'Run003 wrapper bash syntax check was noisy'
WRAPPER_PATH="${REPO}/experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run003.sh"
WRAPPER_BYTES="$(stat -c '%s' -- "${WRAPPER_PATH}")"
WRAPPER_SHA="$(sha256sum -- "${WRAPPER_PATH}")"; WRAPPER_SHA="${WRAPPER_SHA%% *}"
readonly WRAPPER_PATH WRAPPER_BYTES WRAPPER_SHA
printf '{"argv":["/usr/bin/bash","-n","%s"],"exit_status":0,"status":"exact-run003-wrapper-bash-syntax-passed","wrapper":{"bytes":%s,"path":"experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run003.sh","sha256":"%s"}}\n' \
  "${WRAPPER_PATH}" "${WRAPPER_BYTES}" "${WRAPPER_SHA}" \
  >"${RECORDS}/wrapper-bash-syntax.json"

/usr/bin/python3 -I -B "${PACKAGE_TOOLS}" create-control --path "${CONTROL}" \
  >"${RECORDS}/control-creation.json" \
  || die 'atomic contained-home control creation failed'
assert_regular "${CONTROL}"
/usr/bin/python3 -I -B "${PACKAGE_TOOLS}" snapshot-control --path "${CONTROL}" \
  >"${RECORDS}/control-before.json"

run_cs_logged container-probe 0 -I -B "${LAUNCH}/run003_q_container_probe_v2r2.py" \
  --repo-root "${REPO}" \
  --output-record "${RECORDS}/container-mount.json" \
  --qualified-output "${RECORDS}/qualified-output-probe.json" \
  --unbound-control "${CONTROL}" \
  --governance-commit "${GOVERNANCE_COMMIT}" \
  --external-run001-archive "${RUN001_ARCHIVE}" \
  --run001-claim "${RUN001_CLAIM}" \
  --run002-claim "${RUN002_CLAIM}" \
  --attempt004-closure "${ATTEMPT004_CLOSURE}" \
  --attempt004-verifier "${ATTEMPT004_VERIFIER}" \
  --attempt004-archive "${ATTEMPT004_ARCHIVE}" \
  --sdk-directory "${SDK_DIRECTORY}" \
  --sdk-artifact "${SDK_ARTIFACT}"

readonly -a FOCUSED_TESTS=(
  tests/test_experiment016_compiler_facts_v2.py
  tests/test_experiment006_m4_sparse_multicast.py
  tests/test_experiment006_m4_device_contract.py
  tests/test_experiment006_m4_csl_source.py
  tests/test_experiment006_m4_runner.py
  tests/test_experiment006_m4_wrapper.py
  tests/test_experiment006_m4_compile_audit.py
  tests/test_experiment006_m4_preregistration_amendment_1.py
  tests/test_experiment006_m4_preregistration_amendment_2.py
  tests/test_experiment006_m4_activation_gate.py
  tests/test_experiment006_m4_run001_failure_closure.py
  tests/test_experiment006_m4_preregistration_amendment_3.py
  tests/test_experiment006_m4_run002_activation_gate.py
  tests/test_experiment006_m4_run002_container_bind_repair_addendum.py
  tests/test_experiment006_m4_run002_q4_attempt002_failure_closure.py
  tests/test_experiment006_m4_run002_mount_denial_semantics_erratum.py
  tests/test_experiment006_m4_run002_q4_attempt003_failure_closure.py
  tests/test_experiment006_m4_run002_python_isolation_semantics_erratum.py
  tests/test_experiment006_m4_run002_q4_attempt004_failure_closure.py
  tests/test_experiment006_m4_run002_home_containment_semantics_erratum.py
  tests/test_experiment006_m4_run002_q4_attempt005_failure_closure.py
  tests/test_experiment006_m4_run002_run001_replay_isolation_semantics_erratum.py
  tests/test_experiment006_m4_run002_q4_attempt006_failure_closure.py
  tests/test_experiment006_m4_run002_container_machine_id_semantics_erratum.py
  tests/test_experiment006_m4_run002_activation_receipt_provenance_erratum.py
  tests/test_experiment006_m4_run002_wrapper.py
  tests/test_experiment006_m4_preregistration_amendment_4.py
  tests/test_experiment006_m4_amendment_4_inactive_receipt.py
  tests/test_experiment006_m4_run003_activation_gate.py
  tests/test_experiment006_m4_run003_wrapper.py
)
[[ "${#FOCUSED_TESTS[@]}" == '30' ]] || die 'focused module count differs'
pytest_argv=(-B -m pytest -q -p no:cacheprovider)
for relative in "${FOCUSED_TESTS[@]}"; do pytest_argv+=("${REPO}/${relative}"); done
pytest_argv+=("--junitxml=${RECORDS}/focused-tests.junit.xml")
run_cs_logged focused-tests 0 "${pytest_argv[@]}"
run_cs_logged junit-verify 0 -I -B \
  "${REPO}/experiments/006_cho105_sparse_wse/m4_compiled_v2_audit.py" \
  --verify-junit "${RECORDS}/focused-tests.junit.xml"
[[ "$(tail -n 1 -- "${LOGS}/junit-verify.stdout")" == \
  'RESULT_JSON={"errors":0,"failures":0,"skipped":0,"tests":667}' ]] \
  || die 'focused JUnit is not exactly 667/667 all-pass'

run_cs_logged host-oracle 0 -I -B \
  "${REPO}/experiments/006_cho105_sparse_wse/run_m4_sparse_multicast.py" \
  --host-only --dataset-dir "${DATASET}" --timestep 0 \
  --output "${RECORDS}/host-oracle.json"

run_cs_logged persistence-inside 0 -I -B \
  "${LAUNCH}/run003_q_artifact_tools_v2r2.py" persistence \
  --junit "${RECORDS}/focused-tests.junit.xml" \
  --qualified-output "${RECORDS}/qualified-output-probe.json"
tail -n 1 -- "${LOGS}/persistence-inside.stdout" \
  >"${RECORDS}/persistence-inside.json"

process_census post "${RECORDS}/process-census-post.json"
assert_absent "${RUN003_CLAIM}"
assert_absent "${REPO}/results/m4-v2-run-003"
assert_regular "${CONTROL}"
/usr/bin/python3 -I -B "${PACKAGE_TOOLS}" snapshot-control --path "${CONTROL}" \
  >"${RECORDS}/control-after.json"
cmp -s -- "${RECORDS}/control-before.json" "${RECORDS}/control-after.json" \
  || die 'host-home control changed during qualification'

run_logged record-builder 0 /usr/bin/python3 -I -B "${RECORD_BUILDER}" \
  --repo-root "${REPO}" \
  --mount-record "${RECORDS}/container-mount.json" \
  --control-before "${RECORDS}/control-before.json" \
  --control-after "${RECORDS}/control-after.json" \
  --unbound-control "${CONTROL}" \
  --absence-record "${RECORDS}/absence.json" \
  --pre-census "${RECORDS}/process-census-pre.json" \
  --post-census "${RECORDS}/process-census-post.json" \
  --junit "${RECORDS}/focused-tests.junit.xml" \
  --persistence-inside "${RECORDS}/persistence-inside.json" \
  --qualified-output "${RECORDS}/qualified-output-probe.json" \
  --host-oracle "${RECORDS}/host-oracle.json" \
  --sdk-inventory-actual "${RECORDS}/sdk-directory.actual.inventory" \
  --sdk-inventory-expected "${RECORDS}/sdk-directory.gate-e.inventory" \
  --source-verification-output "${RECORDS}/source-verification.json" \
  --output "${RECORDS}/run003-preactivation-q.json"

readonly Q="${NAMESPACE}/m4_sparse_multicast_run003_preactivation_v1.json"
copy_new "${RECORDS}/run003-preactivation-q.json" "${Q}" 0400
assert_absent "${RUN003_CLAIM}"
assert_absent "${REPO}/results/m4-v2-run-003"
[[ -z "$(secure_git -C "${REPO}" status --porcelain=v1 --untracked-files=all)" ]] \
  || die 'qualified G worktree is not clean'

readonly RAW_ARCHIVE="${NAMESPACE}/m4-run003-preactivation-raw-evidence-v1.tar.gz"
RAW_RESULT="$(/usr/bin/python3 -I -B "${PACKAGE_TOOLS}" build-raw \
  --evidence-root "${EVIDENCE}" --output "${RAW_ARCHIVE}")" \
  || die 'raw qualification evidence archiving failed'
readonly RAW_RESULT
assert_regular "${RAW_ARCHIVE}"

Q_BYTES="$(stat -c '%s' -- "${Q}")"
Q_SHA="$(sha256sum -- "${Q}")"; Q_SHA="${Q_SHA%% *}"
RAW_BYTES="$(stat -c '%s' -- "${RAW_ARCHIVE}")"
RAW_SHA="$(sha256sum -- "${RAW_ARCHIVE}")"; RAW_SHA="${RAW_SHA%% *}"
readonly Q_BYTES Q_SHA RAW_BYTES RAW_SHA
[[ "${Q_BYTES}" -gt 0 && "${RAW_BYTES}" -gt 0 ]] || die 'terminal evidence is empty'

printf '%s\n' 'RUN003_Q_PAYLOAD_BEGIN'
printf 'Q_BYTES=%s\nQ_SHA256=%s\nQ_BASE64=' "${Q_BYTES}" "${Q_SHA}"
base64 -w0 -- "${Q}"
printf '\n%s\n' 'RUN003_Q_PAYLOAD_END'
printf '%s\n' 'RUN003_Q_RAW_EVIDENCE_BEGIN'
printf 'RAW_BYTES=%s\nRAW_SHA256=%s\nRAW_BASE64=' "${RAW_BYTES}" "${RAW_SHA}"
base64 -w0 -- "${RAW_ARCHIVE}"
printf '\n%s\n' 'RUN003_Q_RAW_EVIDENCE_END'
printf 'RUN003_Q_QUALIFICATION_PASS governance=%s q=%s:%s raw=%s:%s retry=false compiler=false simulator=false\n' \
  "${GOVERNANCE_COMMIT}" "${Q_BYTES}" "${Q_SHA}" "${RAW_BYTES}" "${RAW_SHA}"
printf '%s\n' 'RUN003_Q_QUALIFICATION_COMPLETE'
