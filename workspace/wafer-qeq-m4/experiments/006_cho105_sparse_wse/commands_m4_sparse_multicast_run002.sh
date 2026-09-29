#!/usr/bin/env bash
set -euo pipefail

if [[ -n "$(declare -F)" ]]; then
  builtin printf '%s\n' 'ERROR: Imported shell functions are forbidden.' >&2
  exit 2
fi

die() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 2
}

readonly TRUSTED_HOST_PATH="/usr/bin:/bin"
[[ "${HOME-}" == "/home/ubuntu" ]] \
  || die "Initial HOME differs from the frozen env-i launch contract."
[[ "${USER-}" == "ubuntu" ]] \
  || die "Initial USER differs from the frozen env-i launch contract."
[[ "${LOGNAME-}" == "ubuntu" ]] \
  || die "Initial LOGNAME differs from the frozen env-i launch contract."
[[ "${PATH-}" == "${TRUSTED_HOST_PATH}" ]] \
  || die "Initial PATH differs from the frozen env-i launch contract."
[[ "${IFS}" == $' \t\n' ]] \
  || die "Initial IFS differs from the frozen shell contract."
export PATH="${TRUSTED_HOST_PATH}"
export LC_ALL=C

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
repo_root="$(cd -- "${script_dir}/../.." && pwd -P)"

[[ -z "${WAFERQEQ_SIMULATOR_LOCK+x}" ]] \
  || die "WAFERQEQ_SIMULATOR_LOCK overrides are forbidden."
readonly SIMULATOR_LOCK_PATH="/tmp/waferqeq-wse3-fabric-simulator.lock"
readonly ONE_SHOT_CLAIM_PATH="/home/ubuntu/.waferqeq-m4-v2-run-002.claim"
command -v flock >/dev/null || die "flock is required for campaign isolation."
readonly RUN001_CLAIM_PATH='/home/ubuntu/.waferqeq-m4-v2-run-001.claim'
[[ ! -L "${SIMULATOR_LOCK_PATH}" ]] \
  || die "Simulator lock path must not be a symlink."
exec 9>>"${SIMULATOR_LOCK_PATH}"
[[ -f "${SIMULATOR_LOCK_PATH}" && ! -L "${SIMULATOR_LOCK_PATH}" ]] \
  || die "Simulator lock is not a regular non-symlink file."
flock -n 9 || die "Another cooperative WSE-3 Fabric Simulator campaign is active."

for utility in realpath sha256sum find sort xargs cmp tee grep cp chmod git date cut hostname stat ps; do
  command -v "${utility}" >/dev/null \
    || die "Required utility is missing: ${utility}"
done
[[ "${KEEP_SIMFAB_TRACE:-0}" == "0" ]] \
  || die "M4 requires simulator instruction tracing to remain suppressed."
for injection in $(compgen -e); do
  case "${injection}" in
    APPTAINER*|SINGULARITY*|LD_*|GIT_*|PYTHON*|PYTEST*|BASH_FUNC_*|BASH_ENV|BASHOPTS|SHELLOPTS|BASH_XTRACEFD|PROMPT_COMMAND|PS4|IFS|ENV|CDPATH|GLOBIGNORE)
      die "Inherited process/container injection variable is forbidden: ${injection}"
      ;;
  esac
done
export PYTHONDONTWRITEBYTECODE=1
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1

readonly WIDTH=15
readonly HEIGHT=7
readonly N=105
readonly MAX_DEGREE=66
readonly EXPECTED_FOCUSED_TEST_COUNT="583"
readonly FROZEN_SDK_ARTIFACT_PATH="/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
readonly EXPECTED_SDK_ARTIFACT_SHA256="4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
readonly EXPECTED_CS_PYTHON_SHA256="62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6"
readonly EXPECTED_CSLC_SHA256="e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3"
readonly EXPECTED_SDK_DEBUG_SHELL_SHA256="d6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9"
readonly EXPECTED_HOSTNAME="ip-172-31-47-234"
readonly EXPECTED_MACHINE_ID_SHA256="b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968"
readonly SUPPORT_ROUTES_SHA256="8024512e9f6709a390df9cbf18c02f42128da3adad44dcbd67e8f45219d8d807"
readonly SUPPORT_COORD_SHA256="10b2713fd85969a73da3eabd69e5e282fefc95db4f595fb79d04545370a36731"
readonly SUPPORT_DEFAULT_SHA256="dd18cded9615fd59cf2ae0907b7b1a24f95fb68b2acd626fe52ca46eca77e079"
readonly DATASET_MANIFEST_SHA256="2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b"
readonly DATASET_ARRAYS_SHA256="1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83"
readonly DATASET_SOURCE_EVIDENCE_SHA256="9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74"
readonly RUN001_FAILURE_CLOSURE_COMMIT="c24ec9955f330a81c912a9005d00d938fe83898a"
readonly REPAIRED_SCIENTIFIC_SOURCE_COMMIT="aac03152703fc91c3d9af7e5cb2ff291289f10a6"
readonly PRIOR_RUN001_ACTIVATION_COMMIT="478a8079a58af174afd9df70656c5badb7a4f3de"
readonly RUN002_G3_COMMIT="33deff448d313e99e7e443aa8ea8cdb60d823c2a"
readonly RUN002_G4_COMMIT="508d5e5b5cc7264e90717f93d4123779162a56e9"
readonly RUN002_G4R_COMMIT="3d3a78f4c6442e4e9c3479360d0d942b81941041"
readonly RUN002_G5_COMMIT="98b8805bd69ecd588287b9cb98d563383a1f245a"
readonly RUN002_G6_COMMIT="72a56bd5a3769204818ae01c756d0da516e59c04"
readonly RUN002_G7_COMMIT="75a03b23d26fa5cbd401eac94be3d6c846bbe579"
readonly RUN002_G8_COMMIT="77131ff68d2aa59c7b2532a6c7e20fc645f5867e"
readonly RUN002_G9_COMMIT="dc5edbaebec3151d7119dafee37e8c8fcf335d0f"
readonly RUN002_G10_COMMIT="9c9208687b6f377d855f7837e2ad085b07461769"
readonly RUN002_G11_COMMIT="46a24df40d176eef849b004d0426399073ddb784"
readonly RUN002_G12_COMMIT="4082134d8c6b6a0137ae0dfb898d2bf026eb7d5e"
readonly RUN002_G13_COMMIT="63b7b66052e047fbe867e852560dc030b9d99f19"
readonly PRIOR_RUN002_QUALIFICATION_COMMIT="94c00328a26a76a4ec13343b7e7492a39ca18208"
readonly PRIOR_RUN002_ACTIVATION_COMMIT="128bb33412f4cc786632f992ce5e0edcda8d742d"
readonly RUN001_CLAIM_SHA256="6e05d336f8408dded17182d38b6287953a559347db5893e0accdbc4cd3e45346"
readonly RUN001_GATE_SHA256="3e658c34489750a19863b3ab23cb954361eaad04b230f99f24e8e2f20a727992"
readonly RUN001_FAILURE_CLOSURE_SHA256="881587d63b9992c04e4d7f8c51e12d78a595c1cb110cd56462556fc5eddc60c2"
readonly RUN001_FAILURE_ARCHIVE_MANIFEST_SHA256="fc18d9ac472bd15c23d020f5780aa1e3c91e793dd912627dc93e56e511930c9f"
readonly RUN001_FAILURE_VERIFIER_V1_SHA256="974f9e6d096bf70f54ec023a1bc528d9bd27fbfaeb0fce788aad7c50f69976e2"
readonly RUN001_FAILURE_VERIFIER_V2_SHA256="b2d675544294a602ebe46ceb8d9bdd54400b6ac7a0691945623be358da4a83e8"
readonly RUN001_FAILURE_ARCHIVE_NAME="wafer-qeq-m4-run-001-compile-failure-478a8079.tar"
readonly RUN001_FAILURE_ARCHIVE_BYTES=133120
readonly RUN001_FAILURE_ARCHIVE_SHA256="e2ca2fe06d25cd78f8f3a507749c82eed14a72b4bdb7b6c34ba478dcbcc813c3"
readonly INACTIVE_AMENDMENT_3_RECEIPT_SHA256="e01a2e59b828294a5ffd72eef956bc2831d8a171a347775df48e358f7c27eb08"
readonly INACTIVE_AMENDMENT_3_RECEIPT_BYTES=5986
readonly INACTIVE_AMENDMENT_3_RECEIPT_GIT_BLOB="53fbf5b72ed2a59c083010937c8f1f99844d4b5b"
readonly ACTIVE_AMENDMENT_3_RECEIPT_SHA256="6df08c80c370e9320520ad2fa257e1c1862c4da4a068501788e12c81d60d9e2e"
readonly ACTIVE_AMENDMENT_3_RECEIPT_BYTES=5329
readonly INACTIVE_ACTIVATION_REPAIR_RECEIPT_SHA256="2c219412acb02d5e8e2bb155e773fd930ae828c6891427f06d4b2ad19f0045ec"
readonly INACTIVE_ACTIVATION_REPAIR_RECEIPT_BYTES=9511
readonly HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_SHA256="2c219412acb02d5e8e2bb155e773fd930ae828c6891427f06d4b2ad19f0045ec"
readonly HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_BYTES=9511
readonly HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_GIT_BLOB="a8b15ccbbdf506056cc1272c63871691b71b6053"
readonly POST_ACTIVATION_TEST_FIXTURE_ERRATUM_SHA256="e2866465e926a731e2bc620fc3003053d519fe3b82e35117724e8804ea6d045d"
readonly POST_ACTIVATION_TEST_FIXTURE_ERRATUM_BYTES=3877
readonly M4_AMENDMENT_1_RELATIVE="experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_1.md"
readonly M4_AMENDMENT_1_FREEZE_RELATIVE="provenance/protocol_freezes/m4_sparse_multicast_amendment_1_freeze_v1.json"
readonly M4_AMENDMENT_2_RELATIVE="experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_2.md"
readonly M4_AMENDMENT_2_FREEZE_RELATIVE="provenance/protocol_freezes/m4_sparse_multicast_amendment_2_freeze_v1.json"
readonly M4_AMENDMENT_3_RELATIVE="experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_3.md"
readonly M4_AMENDMENT_3_FREEZE_RELATIVE="provenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json"
readonly M4_RUN002_ACTIVATION_REPAIR_RECEIPT_RELATIVE="provenance/protocol_freezes/m4_sparse_multicast_run002_activation_repair_v1.json"
readonly M4_RUN002_PRIOR_PREACTIVATION_QUALIFICATION_RELATIVE="provenance/qualifications/m4_sparse_multicast_run002_preactivation_v6.json"
readonly M4_RUN002_PREACTIVATION_QUALIFICATION_RELATIVE="provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json"
readonly M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_RELATIVE="experiments/006_cho105_sparse_wse/M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_2026-08-19.md"
readonly M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE="experiments/006_cho105_sparse_wse/M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM_2026-08-19.md"
readonly M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE="experiments/006_cho105_sparse_wse/M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM_2026-09-02.md"
readonly M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_RELATIVE="experiments/006_cho105_sparse_wse/M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_2026-09-02.md"
readonly M4_RUN002_HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_RELATIVE="tests/fixtures/m4_run002_activation_repair_g13_63b7b66052e0_inactive_v1.json"
readonly M4_RUN002_CONTAINER_BIND_REPAIR_ADDENDUM_RELATIVE="experiments/006_cho105_sparse_wse/M4_RUN002_CONTAINER_BIND_REPAIR_ADDENDUM_2026-08-17.md"
readonly M4_RUN002_Q3_ATTEMPT001_FAILURE_CLOSURE_RELATIVE="provenance/m4/m4_run002_q3_attempt001_failure_closure_v1.json"
readonly M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE_RELATIVE="provenance/m4/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json"
readonly M4_RUN002_Q4_ATTEMPT002_FAILURE_VERIFIER_V1_RELATIVE="tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py"
readonly M4_RUN002_Q4_ATTEMPT002_FAILURE_VERIFIER_V2_RELATIVE="tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py"
readonly M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE_RELATIVE="provenance/m4/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json"
readonly M4_RUN002_Q4_ATTEMPT003_FAILURE_VERIFIER_RELATIVE="tools/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py"
readonly M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE_RELATIVE="provenance/m4/m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json"
readonly M4_RUN002_Q4_ATTEMPT004_FAILURE_VERIFIER_RELATIVE="tools/verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py"
readonly M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE_RELATIVE="provenance/m4/m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json"
readonly M4_RUN002_Q4_ATTEMPT005_FAILURE_VERIFIER_RELATIVE="tools/verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py"
readonly M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE_RELATIVE="provenance/m4/m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json"
readonly M4_RUN002_Q4_ATTEMPT006_FAILURE_VERIFIER_RELATIVE="tools/verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py"
readonly M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_RELATIVE="experiments/006_cho105_sparse_wse/M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_2026-08-17.md"
readonly M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_RELATIVE="experiments/006_cho105_sparse_wse/M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_2026-08-17.md"
readonly M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_RELATIVE="experiments/006_cho105_sparse_wse/M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_2026-08-17.md"
readonly M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_RELATIVE="experiments/006_cho105_sparse_wse/M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_2026-08-18.md"
readonly M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_RELATIVE="experiments/006_cho105_sparse_wse/M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_2026-08-18.md"
readonly M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE_TEST_RELATIVE="tests/test_experiment006_m4_run002_q4_attempt002_failure_closure.py"
readonly M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE_TEST_RELATIVE="tests/test_experiment006_m4_run002_q4_attempt003_failure_closure.py"
readonly M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE_TEST_RELATIVE="tests/test_experiment006_m4_run002_q4_attempt004_failure_closure.py"
readonly M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE_TEST_RELATIVE="tests/test_experiment006_m4_run002_q4_attempt005_failure_closure.py"
readonly M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE_TEST_RELATIVE="tests/test_experiment006_m4_run002_q4_attempt006_failure_closure.py"
readonly M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_TEST_RELATIVE="tests/test_experiment006_m4_run002_mount_denial_semantics_erratum.py"
readonly M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_TEST_RELATIVE="tests/test_experiment006_m4_run002_python_isolation_semantics_erratum.py"
readonly M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_TEST_RELATIVE="tests/test_experiment006_m4_run002_home_containment_semantics_erratum.py"
readonly M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_TEST_RELATIVE="tests/test_experiment006_m4_run002_run001_replay_isolation_semantics_erratum.py"
readonly M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_TEST_RELATIVE="tests/test_experiment006_m4_run002_container_machine_id_semantics_erratum.py"
readonly M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_TEST_RELATIVE="tests/test_experiment006_m4_run002_activation_receipt_provenance_erratum.py"
readonly M4_RUN002_POST_ACTIVATION_FOCUSED_SUITE_TEST_RELATIVE="tests/test_experiment006_m4_run002_post_activation_focused_suite.py"
readonly M4_RUN001_FAILURE_CLOSURE_RELATIVE="provenance/m4/m4_v2_run001_failure_closure_v1.json"
readonly M4_RUN001_ARCHIVE_MANIFEST_RELATIVE="provenance/m4/run001-evidence/m4_v2_run001_failure_archive_manifest_v1.json"
readonly M4_RUN001_FAILURE_VERIFIER_V1_RELATIVE="tools/verify_m4_v2_run001_failure_closure.py"
readonly M4_RUN001_FAILURE_VERIFIER_V2_RELATIVE="tools/verify_m4_v2_run001_failure_closure_v2.py"
readonly M4_RUN002_GATE_RELATIVE="experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py"
readonly M4_RUN002_WRAPPER_RELATIVE="experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh"

[[ -f "${FROZEN_SDK_ARTIFACT_PATH}" && ! -L "${FROZEN_SDK_ARTIFACT_PATH}" ]] \
  || die "Frozen SDK artifact is not a regular non-symlink file."
SDK_ARTIFACT_PATH="$(realpath -e -- "${FROZEN_SDK_ARTIFACT_PATH}")"
[[ "${SDK_ARTIFACT_PATH}" == "${FROZEN_SDK_ARTIFACT_PATH}" ]] \
  || die "Frozen SDK artifact resolved away from its preregistered path."
SDK_DIRECTORY="$(dirname -- "${SDK_ARTIFACT_PATH}")"
SDK_DIRECTORY="$(cd -- "${SDK_DIRECTORY}" && pwd -P)"

resolve_sdk_launcher() {
  local name="$1"
  local candidate="${SDK_DIRECTORY}/${name}"
  local resolved
  [[ -f "${candidate}" && -x "${candidate}" && ! -L "${candidate}" ]] \
    || die "SDK launcher is not a regular executable: ${candidate}"
  resolved="$(realpath -e -- "${candidate}")"
  [[ "$(dirname -- "${resolved}")" == "${SDK_DIRECTORY}" ]] \
    || die "SDK launcher resolves outside the frozen SDK directory: ${candidate}"
  printf '%s\n' "${resolved}"
}

CS_PYTHON="$(resolve_sdk_launcher cs_python)"
CSLC="$(resolve_sdk_launcher cslc)"
SDK_DEBUG_SHELL="$(resolve_sdk_launcher sdk_debug_shell)"
readonly SDK_ARTIFACT_PATH SDK_DIRECTORY CS_PYTHON CSLC SDK_DEBUG_SHELL

sdk_inventory_contents() {
  (
    cd -- "${SDK_DIRECTORY}"
    find . -mindepth 1 -maxdepth 1 -printf '%P\t%y\t%s\t%l\n' | sort
  )
}

verify_sdk_identity() {
  local candidates=()
  local digest resolved
  shopt -s nullglob
  candidates=("${SDK_DIRECTORY}"/*.sif)
  shopt -u nullglob
  [[ "${#candidates[@]}" -eq 1 ]] \
    || die "SDK directory must contain exactly one adjacent SIF."
  [[ -f "${candidates[0]}" && ! -L "${candidates[0]}" ]] \
    || die "Adjacent SDK SIF is not a regular non-symlink file."
  resolved="$(realpath -e -- "${candidates[0]}")"
  [[ "${resolved}" == "${SDK_ARTIFACT_PATH}" ]] \
    || die "The sole adjacent SIF is not the frozen SDK artifact."
  digest="$(sha256sum -- "${SDK_ARTIFACT_PATH}")"
  digest="${digest%% *}"
  [[ "${digest}" == "${EXPECTED_SDK_ARTIFACT_SHA256}" ]] \
    || die "SDK artifact SHA-256 differs from the preregistration."
  [[ "$(resolve_sdk_launcher cs_python)" == "${CS_PYTHON}" ]] \
    || die "cs_python launcher binding changed."
  [[ "$(resolve_sdk_launcher cslc)" == "${CSLC}" ]] \
    || die "cslc launcher binding changed."
  [[ "$(resolve_sdk_launcher sdk_debug_shell)" == "${SDK_DEBUG_SHELL}" ]] \
    || die "sdk_debug_shell launcher binding changed."
  digest="$(sha256sum -- "${CS_PYTHON}")"
  [[ "${digest%% *}" == "${EXPECTED_CS_PYTHON_SHA256}" ]] \
    || die "cs_python launcher SHA-256 changed."
  digest="$(sha256sum -- "${CSLC}")"
  [[ "${digest%% *}" == "${EXPECTED_CSLC_SHA256}" ]] \
    || die "cslc launcher SHA-256 changed."
  digest="$(sha256sum -- "${SDK_DEBUG_SHELL}")"
  [[ "${digest%% *}" == "${EXPECTED_SDK_DEBUG_SHELL_SHA256}" ]] \
    || die "sdk_debug_shell launcher SHA-256 changed."
  if [[ -n "${SDK_DIRECTORY_INVENTORY_PATH:-}" ]]; then
    cmp -s -- <(sdk_inventory_contents) "${SDK_DIRECTORY_INVENTORY_PATH}" \
      || die "Frozen SDK-directory inventory changed."
  fi
}

candidate_path() {
  local requested="$1"
  local base="$2"
  if [[ "${requested}" = /* ]]; then
    printf '%s\n' "${requested}"
  else
    printf '%s/%s\n' "${base}" "${requested}"
  fi
}

canonical_new_path() {
  local requested="$1"
  local base="$2"
  local label="$3"
  local candidate canonical
  candidate="$(candidate_path "${requested}" "${base}")"
  [[ ! -e "${candidate}" && ! -L "${candidate}" ]] \
    || die "Refusing to reuse ${label}: ${candidate}"
  canonical="$(realpath -m -- "${candidate}")"
  [[ ! -e "${canonical}" && ! -L "${canonical}" ]] \
    || die "Refusing to reuse canonical ${label}: ${canonical}"
  printf '%s\n' "${canonical}"
}

path_is_at_or_below() {
  local child="$1"
  local parent="$2"
  [[ "${child}" == "${parent}" || "${child}" == "${parent}/"* ]]
}

reject_overlap() {
  local left_name="$1"
  local left="$2"
  local right_name="$3"
  local right="$4"
  if path_is_at_or_below "${left}" "${right}" \
    || path_is_at_or_below "${right}" "${left}"; then
    die "${left_name} (${left}) and ${right_name} (${right}) overlap."
  fi
}

[[ -z "${DATASET_DIR+x}" ]] \
  || die "DATASET_DIR overrides are forbidden for the M4 campaign."
dataset_candidate="${repo_root}/data/generated/lammps-reaxff-cho105-exact-v1"
[[ -d "${dataset_candidate}" && ! -L "${dataset_candidate}" ]] \
  || die "Dataset must be a non-symlink directory: ${dataset_candidate}"
dataset_path="$(realpath -e -- "${dataset_candidate}")"
[[ "${dataset_path}" == "${dataset_candidate}" ]] \
  || die "Default dataset resolved away from its frozen path."

run001_archive_candidate="$(dirname -- "${repo_root}")/${RUN001_FAILURE_ARCHIVE_NAME}"
[[ -f "${run001_archive_candidate}" && ! -L "${run001_archive_candidate}" ]] \
  || die "The sealed run-001 failure archive must be a regular non-symlink sibling file."
RUN001_FAILURE_ARCHIVE_PATH="$(realpath -e -- "${run001_archive_candidate}")"
[[ "${RUN001_FAILURE_ARCHIVE_PATH}" == "${run001_archive_candidate}" ]] \
  || die "The sealed run-001 failure archive resolved away from its fixed sibling path."
readonly RUN001_FAILURE_ARCHIVE_PATH
readonly CS_PYTHON_BINDPATH="${RUN001_FAILURE_ARCHIVE_PATH}:${RUN001_FAILURE_ARCHIVE_PATH}:ro,${RUN001_CLAIM_PATH}:${RUN001_CLAIM_PATH}:ro,${SDK_DIRECTORY}:${SDK_DIRECTORY}:ro"

run_cs_python() {
  (
    cd -- "${repo_root}"
    /usr/bin/env -i \
      HOME=/home/ubuntu \
      USER=ubuntu \
      LOGNAME=ubuntu \
      PATH="${TRUSTED_HOST_PATH}" \
      LC_ALL=C \
      LANG=C \
      TMPDIR=/tmp \
      PYTHONDONTWRITEBYTECODE=1 \
      PYTHONNOUSERSITE=1 \
      PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
      APPTAINER_BINDPATH="${CS_PYTHON_BINDPATH}" \
      APPTAINERENV_PYTHONDONTWRITEBYTECODE=1 \
      APPTAINERENV_PYTHONNOUSERSITE=1 \
      APPTAINERENV_PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
      "${CS_PYTHON}" "$@"
  )
}

verify_prior_run001_failure() {
  local claim_members=()
  local binding digest expected mode name relative result
  [[ -d "${RUN001_CLAIM_PATH}" && ! -L "${RUN001_CLAIM_PATH}" ]] \
    || die "The consumed run-001 machine-global claim is missing or unsafe."
  mode="$(stat -c '%a' -- "${RUN001_CLAIM_PATH}")"
  [[ "${mode}" == "500" ]] || die "The consumed run-001 claim-directory mode differs."
  mapfile -t claim_members < <(
    find "${RUN001_CLAIM_PATH}" -mindepth 1 -maxdepth 1 -printf '%f\n' | sort
  )
  [[ "${#claim_members[@]}" -eq 2 ]] \
    && [[ "${claim_members[0]}" == "activation-gate-initial.json" ]] \
    && [[ "${claim_members[1]}" == "claim.txt" ]] \
    || die "The consumed run-001 claim namespace differs."
  for name in activation-gate-initial.json claim.txt; do
    [[ -f "${RUN001_CLAIM_PATH}/${name}" \
      && ! -L "${RUN001_CLAIM_PATH}/${name}" ]] \
      || die "The consumed run-001 claim member is missing or unsafe: ${name}"
    mode="$(stat -c '%a' -- "${RUN001_CLAIM_PATH}/${name}")"
    [[ "${mode}" == "400" ]] \
      || die "The consumed run-001 claim-member mode differs: ${name}"
  done
  cmp -s -- <(
    printf '%s\n' \
      "campaign_id=m4-v2-run-001" \
      "claimed_utc=2026-08-16T20:37:02Z" \
      "repository_head=${PRIOR_RUN001_ACTIVATION_COMMIT}" \
      "receipt_sha256=93e579793a39d7fb49d89ade73caf9b6029db49c75c2e48273d25c0116d2be5b"
  ) "${RUN001_CLAIM_PATH}/claim.txt" \
    || die "The consumed run-001 claim text differs."
  digest="$(sha256sum -- "${RUN001_CLAIM_PATH}/claim.txt")"
  [[ "${digest%% *}" == "${RUN001_CLAIM_SHA256}" ]] \
    || die "The consumed run-001 claim digest differs."
  digest="$(sha256sum -- "${RUN001_CLAIM_PATH}/activation-gate-initial.json")"
  [[ "${digest%% *}" == "${RUN001_GATE_SHA256}" ]] \
    || die "The consumed run-001 gate digest differs."
  [[ "$(stat -c '%s' -- "${RUN001_FAILURE_ARCHIVE_PATH}")" -eq \
      "${RUN001_FAILURE_ARCHIVE_BYTES}" ]] \
    || die "The sealed run-001 failure-archive byte count differs."
  digest="$(sha256sum -- "${RUN001_FAILURE_ARCHIVE_PATH}")"
  [[ "${digest%% *}" == "${RUN001_FAILURE_ARCHIVE_SHA256}" ]] \
    || die "The sealed run-001 failure-archive digest differs."
  for binding in \
    "${M4_RUN001_FAILURE_CLOSURE_RELATIVE}:${RUN001_FAILURE_CLOSURE_SHA256}" \
    "${M4_RUN001_ARCHIVE_MANIFEST_RELATIVE}:${RUN001_FAILURE_ARCHIVE_MANIFEST_SHA256}" \
    "${M4_RUN001_FAILURE_VERIFIER_V1_RELATIVE}:${RUN001_FAILURE_VERIFIER_V1_SHA256}" \
    "${M4_RUN001_FAILURE_VERIFIER_V2_RELATIVE}:${RUN001_FAILURE_VERIFIER_V2_SHA256}"; do
    relative="${binding%%:*}"
    expected="${binding##*:}"
    [[ -f "${repo_root}/${relative}" && ! -L "${repo_root}/${relative}" ]] \
      || die "A run-001 failure-closure control is missing or unsafe: ${relative}"
    digest="$(sha256sum -- "${repo_root}/${relative}")"
    [[ "${digest%% *}" == "${expected}" ]] \
      || die "A run-001 failure-closure control digest differs: ${relative}"
  done
  result="$(
    run_cs_python -I -B \
      "${repo_root}/${M4_RUN001_FAILURE_VERIFIER_V2_RELATIVE}" \
      --closure "${repo_root}/${M4_RUN001_FAILURE_CLOSURE_RELATIVE}" \
      --manifest "${repo_root}/${M4_RUN001_ARCHIVE_MANIFEST_RELATIVE}" \
      --archive "${RUN001_FAILURE_ARCHIVE_PATH}"
  )" || die "The consumed run-001 failure closure did not verify."
  case "${result}" in
    RESULT_JSON=\{*\}) ;;
    *) die "The consumed run-001 failure verifier emitted a noncanonical result." ;;
  esac
}

verify_sdk_identity
[[ "$(hostname)" == "${EXPECTED_HOSTNAME}" ]] \
  || die "Authorized VM hostname differs."
machine_id_digest="$(sha256sum -- /etc/machine-id)"
[[ "${machine_id_digest%% *}" == "${EXPECTED_MACHINE_ID_SHA256}" ]] \
  || die "Authorized VM machine identity differs."
verify_prior_run001_failure

# The forward-only repair receipt is the sole current activation authority.
# Amendment 3 remains a separately authenticated predecessor. The complete
# compiler-free gate runs before the new machine-global claim.
activation_gate_argv=(
  run_cs_python -I -B "${repo_root}/${M4_RUN002_GATE_RELATIVE}"
  --receipt "${repo_root}/${M4_RUN002_ACTIVATION_REPAIR_RECEIPT_RELATIVE}"
  --prior-active-amendment-3-receipt "${repo_root}/${M4_AMENDMENT_3_FREEZE_RELATIVE}"
  --amendment "${repo_root}/${M4_AMENDMENT_3_RELATIVE}"
  --amendment-2-receipt "${repo_root}/${M4_AMENDMENT_2_FREEZE_RELATIVE}"
  --failure-closure "${repo_root}/${M4_RUN001_FAILURE_CLOSURE_RELATIVE}"
  --archive-manifest "${repo_root}/${M4_RUN001_ARCHIVE_MANIFEST_RELATIVE}"
  --run001-failure-verifier-v2 "${repo_root}/${M4_RUN001_FAILURE_VERIFIER_V2_RELATIVE}"
  --container-bind-repair-addendum "${repo_root}/${M4_RUN002_CONTAINER_BIND_REPAIR_ADDENDUM_RELATIVE}"
  --q3-attempt001-failure-closure "${repo_root}/${M4_RUN002_Q3_ATTEMPT001_FAILURE_CLOSURE_RELATIVE}"
  --q4-attempt002-failure-closure "${repo_root}/${M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE_RELATIVE}"
  --q4-attempt002-failure-verifier-v1 "${repo_root}/${M4_RUN002_Q4_ATTEMPT002_FAILURE_VERIFIER_V1_RELATIVE}"
  --q4-attempt002-failure-verifier-v2 "${repo_root}/${M4_RUN002_Q4_ATTEMPT002_FAILURE_VERIFIER_V2_RELATIVE}"
  --q4-attempt003-failure-closure "${repo_root}/${M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE_RELATIVE}"
  --q4-attempt003-failure-verifier "${repo_root}/${M4_RUN002_Q4_ATTEMPT003_FAILURE_VERIFIER_RELATIVE}"
  --q4-attempt004-failure-closure "${repo_root}/${M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE_RELATIVE}"
  --q4-attempt004-failure-verifier "${repo_root}/${M4_RUN002_Q4_ATTEMPT004_FAILURE_VERIFIER_RELATIVE}"
  --q4-attempt005-failure-closure "${repo_root}/${M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE_RELATIVE}"
  --q4-attempt005-failure-verifier "${repo_root}/${M4_RUN002_Q4_ATTEMPT005_FAILURE_VERIFIER_RELATIVE}"
  --q4-attempt006-failure-closure "${repo_root}/${M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE_RELATIVE}"
  --q4-attempt006-failure-verifier "${repo_root}/${M4_RUN002_Q4_ATTEMPT006_FAILURE_VERIFIER_RELATIVE}"
  --mount-denial-semantics-erratum "${repo_root}/${M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_RELATIVE}"
  --python-isolation-semantics-erratum "${repo_root}/${M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_RELATIVE}"
  --home-containment-semantics-erratum "${repo_root}/${M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_RELATIVE}"
  --run001-replay-isolation-semantics-erratum "${repo_root}/${M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_RELATIVE}"
  --container-machine-id-semantics-erratum "${repo_root}/${M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_RELATIVE}"
  --activation-receipt-provenance-erratum "${repo_root}/${M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_RELATIVE}"
  --q7-qualification-namespace-erratum "${repo_root}/${M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE}"
  --endpoint-and-q7-window-erratum "${repo_root}/${M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE}"
  --preactivation-qualification "${repo_root}/${M4_RUN002_PREACTIVATION_QUALIFICATION_RELATIVE}"
  --repaired-pe "${repo_root}/experiments/006_cho105_sparse_wse/pe_m4_sparse_multicast_v2.csl"
)
readonly -a activation_gate_argv

focused_test_paths=(
  "${repo_root}/tests/test_experiment016_compiler_facts_v2.py"
  "${repo_root}/tests/test_experiment006_m4_sparse_multicast.py"
  "${repo_root}/tests/test_experiment006_m4_device_contract.py"
  "${repo_root}/tests/test_experiment006_m4_csl_source.py"
  "${repo_root}/tests/test_experiment006_m4_runner.py"
  "${repo_root}/tests/test_experiment006_m4_wrapper.py"
  "${repo_root}/tests/test_experiment006_m4_compile_audit.py"
  "${repo_root}/tests/test_experiment006_m4_preregistration_amendment_1.py"
  "${repo_root}/tests/test_experiment006_m4_preregistration_amendment_2.py"
  "${repo_root}/tests/test_experiment006_m4_activation_gate.py"
  "${repo_root}/tests/test_experiment006_m4_run001_failure_closure.py"
  "${repo_root}/tests/test_experiment006_m4_preregistration_amendment_3.py"
  "${repo_root}/tests/test_experiment006_m4_run002_activation_gate.py"
  "${repo_root}/tests/test_experiment006_m4_run002_container_bind_repair_addendum.py"
  "${repo_root}/tests/test_experiment006_m4_run002_q4_attempt002_failure_closure.py"
  "${repo_root}/tests/test_experiment006_m4_run002_mount_denial_semantics_erratum.py"
  "${repo_root}/tests/test_experiment006_m4_run002_q4_attempt003_failure_closure.py"
  "${repo_root}/tests/test_experiment006_m4_run002_python_isolation_semantics_erratum.py"
  "${repo_root}/tests/test_experiment006_m4_run002_q4_attempt004_failure_closure.py"
  "${repo_root}/tests/test_experiment006_m4_run002_home_containment_semantics_erratum.py"
  "${repo_root}/tests/test_experiment006_m4_run002_q4_attempt005_failure_closure.py"
  "${repo_root}/tests/test_experiment006_m4_run002_run001_replay_isolation_semantics_erratum.py"
  "${repo_root}/tests/test_experiment006_m4_run002_q4_attempt006_failure_closure.py"
  "${repo_root}/tests/test_experiment006_m4_run002_container_machine_id_semantics_erratum.py"
  "${repo_root}/${M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_TEST_RELATIVE}"
  "${repo_root}/tests/test_experiment006_m4_run002_wrapper.py"
)
readonly -a focused_test_paths

run_preclaim_focused_suite() {
  local focused_output focused_summary
  [[ "${#focused_test_paths[@]}" -eq 26 ]] \
    || die "Preclaim focused-suite module ledger differs."
  if ! focused_output="$(
    cd -- "${repo_root}"
    run_cs_python -B -m pytest -q -p no:cacheprovider \
      "${focused_test_paths[@]}" 2>&1
  )"; then
    die "Preclaim compiler-free focused suite failed."
  fi
  focused_summary="${focused_output##*$'\n'}"
  [[ "${focused_summary}" =~ \
    ^${EXPECTED_FOCUSED_TEST_COUNT}[[:space:]]passed[[:space:]]in[[:space:]][0-9]+([.][0-9]+)?s$ ]] \
    || die "Preclaim focused suite did not report the exact all-pass count."
}

readonly ACTIVE_RECEIPT_CUSTODY_CODE='
import hashlib
import json
import os
import stat
import sys


def reject_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"non-finite JSON constant: {value}")


def stable_identity(value):
    return (
        value.st_dev,
        value.st_ino,
        value.st_mode,
        value.st_nlink,
        value.st_uid,
        value.st_gid,
        value.st_size,
        value.st_mtime_ns,
        value.st_ctime_ns,
    )


def stable_read(path):
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(path, flags)
    try:
        before = os.fstat(fd)
        payload = b""
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            payload += chunk
        after = os.fstat(fd)
    finally:
        os.close(fd)
    if (
        not stat.S_ISREG(before.st_mode)
        or stable_identity(before) != stable_identity(after)
        or len(payload) != before.st_size
        or not payload
    ):
        raise ValueError("receipt snapshot was unstable or empty")
    return payload


def strict_json(payload):
    return json.loads(
        payload.decode("utf-8"),
        object_pairs_hook=reject_duplicates,
        parse_constant=reject_constant,
    )


def typed_equal(left, right):
    if type(left) is not type(right):
        return False
    if type(left) is dict:
        return set(left) == set(right) and all(
            typed_equal(left[key], right[key]) for key in left
        )
    if type(left) is list:
        return len(left) == len(right) and all(
            typed_equal(a, b) for a, b in zip(left, right, strict=True)
        )
    return left == right


repair_raw = stable_read(sys.argv[1])
prior_active_raw = stable_read(sys.argv[2])
historical_raw = sys.stdin.buffer.read()
if not historical_raw:
    raise ValueError("historical Amendment 3 Git object is empty")
repair = strict_json(repair_raw)
prior_active = strict_json(prior_active_raw)
historical_record = strict_json(historical_raw)
if repair_raw != (
    json.dumps(repair, sort_keys=True, separators=(",", ":")).encode("ascii")
    + b"\n"
):
    raise ValueError("active repair receipt is not canonical")
if prior_active_raw != (
    json.dumps(prior_active, sort_keys=True, separators=(",", ":")).encode("ascii")
    + b"\n"
):
    raise ValueError("prior active Amendment 3 receipt is not canonical")
if (
    type(repair) is not dict
    or repair.get("schema")
    != "waferqeq.m4-sparse-multicast-run002-activation-repair-freeze"
    or repair.get("status") != "active-owner-authorized"
    or type(repair.get("bindings")) is not dict
):
    raise ValueError("active repair receipt shape differs")
historical = repair.get("historical_inactive_amendment3")
expected_historical = {
    "bytes": len(historical_raw),
    "git_blob_oid": sys.argv[8],
    "path": sys.argv[9],
    "qualification_custody_commit": sys.argv[4],
    "sha256": hashlib.sha256(historical_raw).hexdigest(),
    "source_commit": sys.argv[3],
}
if (
    type(historical) is not dict
    or set(historical) != set(expected_historical) | {"record"}
    or not typed_equal(
        {key: historical.get(key) for key in expected_historical},
        expected_historical,
    )
    or not typed_equal(historical.get("record"), historical_record)
):
    raise ValueError("embedded historical Amendment 3 custody differs")
bindings = repair["bindings"]
expected_commits = {
    "prior_governance_commit": sys.argv[3],
    "prior_qualification_custody_commit": sys.argv[4],
    "prior_activation_commit": sys.argv[5],
    "governance_commit": sys.argv[6],
    "qualification_custody_commit": sys.argv[7],
    "activation_parent_commit": sys.argv[7],
}
if any(bindings.get(key) != value for key, value in expected_commits.items()):
    raise ValueError("active repair receipt commit bindings differ")
expected_prior_active = {
    "path": sys.argv[9],
    "bytes": len(prior_active_raw),
    "sha256": hashlib.sha256(prior_active_raw).hexdigest(),
}
if not typed_equal(
    bindings.get("prior_active_amendment_3_receipt"),
    expected_prior_active,
):
    raise ValueError("prior active Amendment 3 binding differs")
if (
    prior_active.get("status") != "active-owner-authorized"
    or prior_active.get("bindings", {}).get("governance_commit") != sys.argv[3]
    or prior_active.get("bindings", {}).get("qualification_custody_commit")
    != sys.argv[4]
    or prior_active.get("bindings", {}).get("activation_parent_commit")
    != sys.argv[4]
):
    raise ValueError("prior active Amendment 3 semantic custody differs")
print("status=active-repair-receipt-custody-verified")
'

verify_git_custody() {
  local activation_changes=()
  local g4_changes=()
  local g4r_changes=()
  local g5_changes=()
  local g6_changes=()
  local g7_changes=()
  local g8_changes=()
  local g9_changes=()
  local g10_changes=()
  local prior_activation_changes=()
  local prior_qualification_changes=()
  local g11_changes=()
  local g12_changes=()
  local g13_changes=()
  local g14_changes=()
  local qualification_changes=()
  local active_receipt_digest active_receipt_size blob custody_result digest
  local historical_fixture_digest historical_fixture_size
  local governance_commit historical_blob historical_size qualification_commit
  local post_activation_erratum_digest post_activation_erratum_size
  local repair_receipt_digest repair_receipt_size revision
  [[ "$(git -C "${repo_root}" rev-parse --show-toplevel)" == "${repo_root}" ]] \
    || return 1
  [[ "$(git -C "${repo_root}" branch --show-current)" == \
      "agent/m4-sparse-multicast-v2" ]] \
    || return 1
  [[ "$(git -C "${repo_root}" rev-parse \
      "${REPAIRED_SCIENTIFIC_SOURCE_COMMIT}^")" == \
      "${RUN001_FAILURE_CLOSURE_COMMIT}" ]] \
    || return 1
  git -C "${repo_root}" merge-base --is-ancestor \
    "${PRIOR_RUN001_ACTIVATION_COMMIT}" "${RUN001_FAILURE_CLOSURE_COMMIT}" \
    || return 1
  git -C "${repo_root}" merge-base --is-ancestor \
    "${RUN001_FAILURE_CLOSURE_COMMIT}" "${REPAIRED_SCIENTIFIC_SOURCE_COMMIT}" \
    || return 1
  git -C "${repo_root}" merge-base --is-ancestor \
    "${REPAIRED_SCIENTIFIC_SOURCE_COMMIT}" HEAD \
    || return 1
  [[ "$(git -C "${repo_root}" rev-parse 'HEAD^^^^^^^^^^^^^^^^^')" == \
      "${REPAIRED_SCIENTIFIC_SOURCE_COMMIT}" ]] \
    || return 1
  [[ "$(git -C "${repo_root}" rev-parse 'HEAD^^^^^^^^^^^^^^^^')" == \
      "${RUN002_G3_COMMIT}" ]] \
    || return 1
  [[ "$(git -C "${repo_root}" rev-parse 'HEAD^^^^^^^^^^^^^^^')" == \
      "${RUN002_G4_COMMIT}" ]] \
    || return 1
  [[ "$(git -C "${repo_root}" rev-parse 'HEAD^^^^^^^^^^^^^^')" == \
      "${RUN002_G4R_COMMIT}" ]] \
    || return 1
  [[ "$(git -C "${repo_root}" rev-parse 'HEAD^^^^^^^^^^^^^')" == \
      "${RUN002_G5_COMMIT}" ]] \
    || return 1
  [[ "$(git -C "${repo_root}" rev-parse 'HEAD^^^^^^^^^^^^')" == \
      "${RUN002_G6_COMMIT}" ]] \
    || return 1
  [[ "$(git -C "${repo_root}" rev-parse 'HEAD^^^^^^^^^^^')" == \
      "${RUN002_G7_COMMIT}" ]] \
    || return 1
  [[ "$(git -C "${repo_root}" rev-parse 'HEAD^^^^^^^^^^')" == \
      "${RUN002_G8_COMMIT}" ]] \
    || return 1
  [[ "$(git -C "${repo_root}" rev-parse 'HEAD^^^^^^^^^')" == \
      "${RUN002_G9_COMMIT}" ]] \
    || return 1
  [[ "$(git -C "${repo_root}" rev-parse 'HEAD^^^^^^^^')" == \
      "${RUN002_G10_COMMIT}" ]] \
    || return 1
  [[ "$(git -C "${repo_root}" rev-parse 'HEAD^^^^^^^')" == \
      "${PRIOR_RUN002_QUALIFICATION_COMMIT}" ]] \
    || return 1
  [[ "$(git -C "${repo_root}" rev-parse 'HEAD^^^^^^')" == \
      "${PRIOR_RUN002_ACTIVATION_COMMIT}" ]] \
    || return 1
  [[ "$(git -C "${repo_root}" rev-parse 'HEAD^^^^^')" == \
      "${RUN002_G11_COMMIT}" ]] \
    || return 1
  [[ "$(git -C "${repo_root}" rev-parse 'HEAD^^^^')" == \
      "${RUN002_G12_COMMIT}" ]] \
    || return 1
  [[ "$(git -C "${repo_root}" rev-parse 'HEAD^^^')" == \
      "${RUN002_G13_COMMIT}" ]] \
    || return 1
  governance_commit="$(git -C "${repo_root}" rev-parse 'HEAD^^')" \
    || return 1
  qualification_commit="$(git -C "${repo_root}" rev-parse 'HEAD^')" \
    || return 1
  historical_blob="$(
    git -C "${repo_root}" rev-parse \
      "${RUN002_G10_COMMIT}:${M4_AMENDMENT_3_FREEZE_RELATIVE}"
  )" || return 1
  [[ "${historical_blob}" == "${INACTIVE_AMENDMENT_3_RECEIPT_GIT_BLOB}" ]] \
    || return 1
  for revision in \
    "${RUN002_G10_COMMIT}" "${PRIOR_RUN002_QUALIFICATION_COMMIT}"; do
    blob="$(
      git -C "${repo_root}" rev-parse \
        "${revision}:${M4_AMENDMENT_3_FREEZE_RELATIVE}"
    )" || return 1
    [[ "${blob}" == "${INACTIVE_AMENDMENT_3_RECEIPT_GIT_BLOB}" ]] \
      || return 1
    historical_size="$(git -C "${repo_root}" cat-file -s "${blob}")" \
      || return 1
    [[ "${historical_size}" == "${INACTIVE_AMENDMENT_3_RECEIPT_BYTES}" ]] \
      || return 1
    digest="$(git -C "${repo_root}" cat-file blob "${blob}" | sha256sum)" \
      || return 1
    [[ "${digest%% *}" == "${INACTIVE_AMENDMENT_3_RECEIPT_SHA256}" ]] \
      || return 1
  done
  for revision in \
    "${PRIOR_RUN002_ACTIVATION_COMMIT}" "${RUN002_G11_COMMIT}" \
    "${RUN002_G12_COMMIT}" "${RUN002_G13_COMMIT}" \
    "${governance_commit}" \
    "${qualification_commit}" HEAD; do
    blob="$(
      git -C "${repo_root}" rev-parse \
        "${revision}:${M4_AMENDMENT_3_FREEZE_RELATIVE}"
    )" || return 1
    active_receipt_size="$(git -C "${repo_root}" cat-file -s "${blob}")" \
      || return 1
    [[ "${active_receipt_size}" == "${ACTIVE_AMENDMENT_3_RECEIPT_BYTES}" ]] \
      || return 1
    digest="$(git -C "${repo_root}" cat-file blob "${blob}" | sha256sum)" \
      || return 1
    [[ "${digest%% *}" == "${ACTIVE_AMENDMENT_3_RECEIPT_SHA256}" ]] \
      || return 1
  done
  for revision in \
    "${RUN002_G11_COMMIT}" "${RUN002_G12_COMMIT}" "${RUN002_G13_COMMIT}" \
    "${governance_commit}" "${qualification_commit}"; do
    blob="$(
      git -C "${repo_root}" rev-parse \
        "${revision}:${M4_RUN002_ACTIVATION_REPAIR_RECEIPT_RELATIVE}"
    )" || return 1
    repair_receipt_size="$(git -C "${repo_root}" cat-file -s "${blob}")" \
      || return 1
    [[ "${repair_receipt_size}" == \
      "${INACTIVE_ACTIVATION_REPAIR_RECEIPT_BYTES}" ]] \
      || return 1
    digest="$(git -C "${repo_root}" cat-file blob "${blob}" | sha256sum)" \
      || return 1
    [[ "${digest%% *}" == \
      "${INACTIVE_ACTIVATION_REPAIR_RECEIPT_SHA256}" ]] \
      || return 1
  done
  blob="$(
    git -C "${repo_root}" rev-parse \
      "${RUN002_G13_COMMIT}:${M4_RUN002_ACTIVATION_REPAIR_RECEIPT_RELATIVE}"
  )" || return 1
  [[ "${blob}" == "${HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_GIT_BLOB}" ]] \
    || return 1
  historical_size="$(git -C "${repo_root}" cat-file -s "${blob}")" \
    || return 1
  [[ "${historical_size}" == \
      "${HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_BYTES}" ]] \
    || return 1
  digest="$(git -C "${repo_root}" cat-file blob "${blob}" | sha256sum)" \
    || return 1
  [[ "${digest%% *}" == \
      "${HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_SHA256}" ]] \
    || return 1
  historical_fixture_size="$(stat -c '%s' -- \
    "${repo_root}/${M4_RUN002_HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_RELATIVE}")" \
    || return 1
  [[ "${historical_fixture_size}" == \
      "${HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_BYTES}" ]] \
    || return 1
  historical_fixture_digest="$(sha256sum -- \
    "${repo_root}/${M4_RUN002_HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_RELATIVE}")" \
    || return 1
  [[ "${historical_fixture_digest%% *}" == \
      "${HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_SHA256}" ]] \
    || return 1
  post_activation_erratum_size="$(stat -c '%s' -- \
    "${repo_root}/${M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_RELATIVE}")" \
    || return 1
  [[ "${post_activation_erratum_size}" == \
      "${POST_ACTIVATION_TEST_FIXTURE_ERRATUM_BYTES}" ]] \
    || return 1
  post_activation_erratum_digest="$(sha256sum -- \
    "${repo_root}/${M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_RELATIVE}")" \
    || return 1
  [[ "${post_activation_erratum_digest%% *}" == \
      "${POST_ACTIVATION_TEST_FIXTURE_ERRATUM_SHA256}" ]] \
    || return 1
  active_receipt_digest="$(
    sha256sum -- "${repo_root}/${M4_AMENDMENT_3_FREEZE_RELATIVE}"
  )" || return 1
  [[ "${active_receipt_digest%% *}" == \
      "${ACTIVE_AMENDMENT_3_RECEIPT_SHA256}" ]] \
    || return 1
  repair_receipt_digest="$(
    sha256sum -- \
      "${repo_root}/${M4_RUN002_ACTIVATION_REPAIR_RECEIPT_RELATIVE}"
  )" || return 1
  [[ "${repair_receipt_digest%% *}" != \
      "${INACTIVE_ACTIVATION_REPAIR_RECEIPT_SHA256}" ]] \
    || return 1
  custody_result="$(
    git -C "${repo_root}" cat-file blob "${historical_blob}" \
      | run_cs_python -I -B -c "${ACTIVE_RECEIPT_CUSTODY_CODE}" \
        "${repo_root}/${M4_RUN002_ACTIVATION_REPAIR_RECEIPT_RELATIVE}" \
        "${repo_root}/${M4_AMENDMENT_3_FREEZE_RELATIVE}" \
        "${RUN002_G10_COMMIT}" \
        "${PRIOR_RUN002_QUALIFICATION_COMMIT}" \
        "${PRIOR_RUN002_ACTIVATION_COMMIT}" \
        "${governance_commit}" \
        "${qualification_commit}" \
        "${INACTIVE_AMENDMENT_3_RECEIPT_GIT_BLOB}" \
        "${M4_AMENDMENT_3_FREEZE_RELATIVE}"
  )" || return 1
  [[ "${custody_result}" == \
      "status=active-repair-receipt-custody-verified" ]] \
    || return 1
  mapfile -t g4_changes < <(
    git -C "${repo_root}" diff-tree --no-commit-id --name-only -r 'HEAD^^^^^^^^^^^^^^^' \
      | sort
  )
  [[ "${#g4_changes[@]}" -eq 7 ]] \
    && [[ "${g4_changes[0]}" == \
      "${M4_RUN002_CONTAINER_BIND_REPAIR_ADDENDUM_RELATIVE}" ]] \
    && [[ "${g4_changes[1]}" == \
      "${M4_RUN002_WRAPPER_RELATIVE}" ]] \
    && [[ "${g4_changes[2]}" == \
      "${M4_RUN002_GATE_RELATIVE}" ]] \
    && [[ "${g4_changes[3]}" == \
      "${M4_RUN002_Q3_ATTEMPT001_FAILURE_CLOSURE_RELATIVE}" ]] \
    && [[ "${g4_changes[4]}" == \
      "tests/test_experiment006_m4_run002_activation_gate.py" ]] \
    && [[ "${g4_changes[5]}" == \
      "tests/test_experiment006_m4_run002_container_bind_repair_addendum.py" ]] \
    && [[ "${g4_changes[6]}" == \
      "tests/test_experiment006_m4_run002_wrapper.py" ]] \
    || return 1
  mapfile -t g4r_changes < <(
    git -C "${repo_root}" diff-tree --no-commit-id --name-only -r 'HEAD^^^^^^^^^^^^^^' \
      | sort
  )
  [[ "${#g4r_changes[@]}" -eq 4 ]] \
    && [[ "${g4r_changes[0]}" == \
      "${M4_RUN002_WRAPPER_RELATIVE}" ]] \
    && [[ "${g4r_changes[1]}" == \
      "${M4_RUN002_GATE_RELATIVE}" ]] \
    && [[ "${g4r_changes[2]}" == \
      "tests/test_experiment006_m4_run002_activation_gate.py" ]] \
    && [[ "${g4r_changes[3]}" == \
      "tests/test_experiment006_m4_run002_wrapper.py" ]] \
    || return 1
  mapfile -t g5_changes < <(
    git -C "${repo_root}" diff-tree --no-commit-id --name-only -r 'HEAD^^^^^^^^^^^^^' \
      | sort
  )
  [[ "${#g5_changes[@]}" -eq 9 ]] \
    && [[ "${g5_changes[0]}" == \
      "${M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_RELATIVE}" ]] \
    && [[ "${g5_changes[1]}" == \
      "${M4_RUN002_WRAPPER_RELATIVE}" ]] \
    && [[ "${g5_changes[2]}" == \
      "${M4_RUN002_GATE_RELATIVE}" ]] \
    && [[ "${g5_changes[3]}" == \
      "${M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE_RELATIVE}" ]] \
    && [[ "${g5_changes[4]}" == \
      "tests/test_experiment006_m4_run002_activation_gate.py" ]] \
    && [[ "${g5_changes[5]}" == \
      "${M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_TEST_RELATIVE}" ]] \
    && [[ "${g5_changes[6]}" == \
      "${M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE_TEST_RELATIVE}" ]] \
    && [[ "${g5_changes[7]}" == \
      "tests/test_experiment006_m4_run002_wrapper.py" ]] \
    && [[ "${g5_changes[8]}" == \
      "${M4_RUN002_Q4_ATTEMPT002_FAILURE_VERIFIER_V1_RELATIVE}" ]] \
    || return 1
  mapfile -t g6_changes < <(
    git -C "${repo_root}" diff-tree --no-commit-id --name-only -r 'HEAD^^^^^^^^^^^^' \
      | sort
  )
  [[ "${#g6_changes[@]}" -eq 11 ]] \
    && [[ "${g6_changes[0]}" == \
      "${M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_RELATIVE}" ]] \
    && [[ "${g6_changes[1]}" == \
      "${M4_RUN002_WRAPPER_RELATIVE}" ]] \
    && [[ "${g6_changes[2]}" == \
      "${M4_RUN002_GATE_RELATIVE}" ]] \
    && [[ "${g6_changes[3]}" == \
      "${M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE_RELATIVE}" ]] \
    && [[ "${g6_changes[4]}" == \
      "tests/test_experiment006_m4_run002_activation_gate.py" ]] \
    && [[ "${g6_changes[5]}" == \
      "${M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_TEST_RELATIVE}" ]] \
    && [[ "${g6_changes[6]}" == \
      "${M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE_TEST_RELATIVE}" ]] \
    && [[ "${g6_changes[7]}" == \
      "${M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE_TEST_RELATIVE}" ]] \
    && [[ "${g6_changes[8]}" == \
      "tests/test_experiment006_m4_run002_wrapper.py" ]] \
    && [[ "${g6_changes[9]}" == \
      "${M4_RUN002_Q4_ATTEMPT002_FAILURE_VERIFIER_V2_RELATIVE}" ]] \
    && [[ "${g6_changes[10]}" == \
      "${M4_RUN002_Q4_ATTEMPT003_FAILURE_VERIFIER_RELATIVE}" ]] \
    || return 1
  mapfile -t g7_changes < <(
    git -C "${repo_root}" diff-tree --no-commit-id --name-only -r 'HEAD^^^^^^^^^^^' \
      | sort
  )
  [[ "${#g7_changes[@]}" -eq 9 ]] \
    && [[ "${g7_changes[0]}" == \
      "${M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_RELATIVE}" ]] \
    && [[ "${g7_changes[1]}" == \
      "${M4_RUN002_WRAPPER_RELATIVE}" ]] \
    && [[ "${g7_changes[2]}" == \
      "${M4_RUN002_GATE_RELATIVE}" ]] \
    && [[ "${g7_changes[3]}" == \
      "${M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE_RELATIVE}" ]] \
    && [[ "${g7_changes[4]}" == \
      "tests/test_experiment006_m4_run002_activation_gate.py" ]] \
    && [[ "${g7_changes[5]}" == \
      "${M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_TEST_RELATIVE}" ]] \
    && [[ "${g7_changes[6]}" == \
      "${M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE_TEST_RELATIVE}" ]] \
    && [[ "${g7_changes[7]}" == \
      "tests/test_experiment006_m4_run002_wrapper.py" ]] \
    && [[ "${g7_changes[8]}" == \
      "${M4_RUN002_Q4_ATTEMPT004_FAILURE_VERIFIER_RELATIVE}" ]] \
    || return 1
  mapfile -t g8_changes < <(
    git -C "${repo_root}" diff-tree --no-commit-id --name-only -r 'HEAD^^^^^^^^^^' \
      | sort
  )
  [[ "${#g8_changes[@]}" -eq 10 ]] \
    && [[ "${g8_changes[0]}" == \
      "${M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_RELATIVE}" ]] \
    && [[ "${g8_changes[1]}" == \
      "${M4_RUN002_WRAPPER_RELATIVE}" ]] \
    && [[ "${g8_changes[2]}" == \
      "${M4_RUN002_GATE_RELATIVE}" ]] \
    && [[ "${g8_changes[3]}" == \
      "${M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE_RELATIVE}" ]] \
    && [[ "${g8_changes[4]}" == \
      "tests/test_experiment006_m4_run002_activation_gate.py" ]] \
    && [[ "${g8_changes[5]}" == \
      "${M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE_TEST_RELATIVE}" ]] \
    && [[ "${g8_changes[6]}" == \
      "${M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_TEST_RELATIVE}" ]] \
    && [[ "${g8_changes[7]}" == \
      "tests/test_experiment006_m4_run002_wrapper.py" ]] \
    && [[ "${g8_changes[8]}" == \
      "${M4_RUN002_Q4_ATTEMPT005_FAILURE_VERIFIER_RELATIVE}" ]] \
    && [[ "${g8_changes[9]}" == \
      "${M4_RUN001_FAILURE_VERIFIER_V2_RELATIVE}" ]] \
    || return 1
  mapfile -t g9_changes < <(
    git -C "${repo_root}" diff-tree --no-commit-id --name-only -r 'HEAD^^^^^^^^^' \
      | sort
  )
  [[ "${#g9_changes[@]}" -eq 9 ]] \
    && [[ "${g9_changes[0]}" == \
      "${M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_RELATIVE}" ]] \
    && [[ "${g9_changes[1]}" == \
      "${M4_RUN002_WRAPPER_RELATIVE}" ]] \
    && [[ "${g9_changes[2]}" == \
      "${M4_RUN002_GATE_RELATIVE}" ]] \
    && [[ "${g9_changes[3]}" == \
      "${M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE_RELATIVE}" ]] \
    && [[ "${g9_changes[4]}" == \
      "tests/test_experiment006_m4_run002_activation_gate.py" ]] \
    && [[ "${g9_changes[5]}" == \
      "${M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_TEST_RELATIVE}" ]] \
    && [[ "${g9_changes[6]}" == \
      "${M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE_TEST_RELATIVE}" ]] \
    && [[ "${g9_changes[7]}" == \
      "tests/test_experiment006_m4_run002_wrapper.py" ]] \
    && [[ "${g9_changes[8]}" == \
      "${M4_RUN002_Q4_ATTEMPT006_FAILURE_VERIFIER_RELATIVE}" ]] \
    || return 1
  mapfile -t g10_changes < <(
    git -C "${repo_root}" diff-tree --no-commit-id --name-only -r 'HEAD^^^^^^^^' \
      | sort
  )
  [[ "${#g10_changes[@]}" -eq 4 ]] \
    && [[ "${g10_changes[0]}" == \
      "${M4_RUN002_WRAPPER_RELATIVE}" ]] \
    && [[ "${g10_changes[1]}" == \
      "${M4_RUN002_GATE_RELATIVE}" ]] \
    && [[ "${g10_changes[2]}" == \
      "tests/test_experiment006_m4_run002_activation_gate.py" ]] \
    && [[ "${g10_changes[3]}" == \
      "tests/test_experiment006_m4_run002_wrapper.py" ]] \
    || return 1
  mapfile -t prior_qualification_changes < <(
    git -C "${repo_root}" diff-tree --no-commit-id --name-only -r 'HEAD^^^^^^^'
  )
  [[ "${#prior_qualification_changes[@]}" -eq 1 ]] \
    && [[ "${prior_qualification_changes[0]}" == \
      "${M4_RUN002_PRIOR_PREACTIVATION_QUALIFICATION_RELATIVE}" ]] \
    || return 1
  mapfile -t prior_activation_changes < <(
    git -C "${repo_root}" diff-tree --no-commit-id --name-only -r 'HEAD^^^^^^'
  )
  [[ "${#prior_activation_changes[@]}" -eq 1 ]] \
    && [[ "${prior_activation_changes[0]}" == \
      "${M4_AMENDMENT_3_FREEZE_RELATIVE}" ]] \
    || return 1
  mapfile -t g11_changes < <(
    git -C "${repo_root}" diff-tree --no-commit-id --name-only -r 'HEAD^^^^^' \
      | sort
  )
  [[ "${#g11_changes[@]}" -eq 9 ]] \
    && [[ "${g11_changes[0]}" == \
      "${M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_RELATIVE}" ]] \
    && [[ "${g11_changes[1]}" == \
      "${M4_RUN002_WRAPPER_RELATIVE}" ]] \
    && [[ "${g11_changes[2]}" == \
      "${M4_RUN002_GATE_RELATIVE}" ]] \
    && [[ "${g11_changes[3]}" == \
      "${M4_RUN002_ACTIVATION_REPAIR_RECEIPT_RELATIVE}" ]] \
    && [[ "${g11_changes[4]}" == \
      "tests/test_experiment006_m4_preregistration_amendment_3.py" ]] \
    && [[ "${g11_changes[5]}" == \
      "tests/test_experiment006_m4_run002_activation_gate.py" ]] \
    && [[ "${g11_changes[6]}" == \
      "${M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_TEST_RELATIVE}" ]] \
    && [[ "${g11_changes[7]}" == \
      "tests/test_experiment006_m4_run002_container_bind_repair_addendum.py" ]] \
    && [[ "${g11_changes[8]}" == \
      "tests/test_experiment006_m4_run002_wrapper.py" ]] \
    || return 1
  mapfile -t g12_changes < <(
    git -C "${repo_root}" diff-tree --no-commit-id --name-only -r 'HEAD^^^^' \
      | sort
  )
  [[ "${#g12_changes[@]}" -eq 5 ]] \
    && [[ "${g12_changes[0]}" == \
      "${M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE}" ]] \
    && [[ "${g12_changes[1]}" == \
      "${M4_RUN002_WRAPPER_RELATIVE}" ]] \
    && [[ "${g12_changes[2]}" == \
      "${M4_RUN002_GATE_RELATIVE}" ]] \
    && [[ "${g12_changes[3]}" == \
      "tests/test_experiment006_m4_run002_activation_gate.py" ]] \
    && [[ "${g12_changes[4]}" == \
      "tests/test_experiment006_m4_run002_wrapper.py" ]] \
    || return 1
  mapfile -t g13_changes < <(
    git -C "${repo_root}" diff-tree --no-commit-id --name-only -r 'HEAD^^^' \
      | sort
  )
  [[ "${#g13_changes[@]}" -eq 5 ]] \
    && [[ "${g13_changes[0]}" == \
      "${M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE}" ]] \
    && [[ "${g13_changes[1]}" == \
      "${M4_RUN002_WRAPPER_RELATIVE}" ]] \
    && [[ "${g13_changes[2]}" == \
      "${M4_RUN002_GATE_RELATIVE}" ]] \
    && [[ "${g13_changes[3]}" == \
      "tests/test_experiment006_m4_run002_activation_gate.py" ]] \
    && [[ "${g13_changes[4]}" == \
      "tests/test_experiment006_m4_run002_wrapper.py" ]] \
    || return 1
  mapfile -t g14_changes < <(
    git -C "${repo_root}" diff-tree --no-commit-id --name-only -r 'HEAD^^' \
      | sort
  )
  [[ "${#g14_changes[@]}" -eq 8 ]] \
    && [[ "${g14_changes[0]}" == \
      "${M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_RELATIVE}" ]] \
    && [[ "${g14_changes[1]}" == \
      "${M4_RUN002_WRAPPER_RELATIVE}" ]] \
    && [[ "${g14_changes[2]}" == \
      "${M4_RUN002_GATE_RELATIVE}" ]] \
    && [[ "${g14_changes[3]}" == \
      "${M4_RUN002_HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_RELATIVE}" ]] \
    && [[ "${g14_changes[4]}" == \
      "tests/test_experiment006_m4_run002_activation_gate.py" ]] \
    && [[ "${g14_changes[5]}" == \
      "${M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_TEST_RELATIVE}" ]] \
    && [[ "${g14_changes[6]}" == \
      "${M4_RUN002_POST_ACTIVATION_FOCUSED_SUITE_TEST_RELATIVE}" ]] \
    && [[ "${g14_changes[7]}" == \
      "tests/test_experiment006_m4_run002_wrapper.py" ]] \
    || return 1
  mapfile -t qualification_changes < <(
    git -C "${repo_root}" diff-tree --no-commit-id --name-only -r 'HEAD^'
  )
  [[ "${#qualification_changes[@]}" -eq 1 ]] \
    && [[ "${qualification_changes[0]}" == \
      "${M4_RUN002_PREACTIVATION_QUALIFICATION_RELATIVE}" ]] \
    || return 1
  mapfile -t activation_changes < <(
    git -C "${repo_root}" diff-tree --no-commit-id --name-only -r HEAD
  )
  [[ "${#activation_changes[@]}" -eq 1 ]] \
    && [[ "${activation_changes[0]}" == \
      "${M4_RUN002_ACTIVATION_REPAIR_RECEIPT_RELATIVE}" ]] \
    || return 1
  git -C "${repo_root}" diff --quiet -- || return 1
  git -C "${repo_root}" diff --cached --quiet -- || return 1
  [[ -z "$(git -C "${repo_root}" status --porcelain=v1 --untracked-files=all)" ]] \
    || return 1
}

verify_no_relevant_live_processes() {
  local args census matched_class pid ppid row
  census="$(ps -ww -eo pid=,ppid=,args=)" \
    || die "Could not obtain the fail-closed live-process census."
  while IFS= read -r row; do
    [[ -n "${row}" ]] || continue
    [[ "${row}" =~ ^[[:space:]]*([0-9]+)[[:space:]]+([0-9]+)[[:space:]]*(.*)$ ]] \
      || die "A live-process census row could not be parsed."
    pid="${BASH_REMATCH[1]}"
    ppid="${BASH_REMATCH[2]}"
    args="${BASH_REMATCH[3]}"
    [[ "${pid}" == "$$" || "${pid}" == "${PPID}" ]] && continue
    matched_class=""
    case "${args}" in
      *commands_m4_sparse_multicast_run002.sh*)
        matched_class="run002-wrapper" ;;
      *commands_m4_sparse_multicast.sh*)
        matched_class="legacy-m4-wrapper" ;;
      *m4_run002_activation_gate.py*)
        matched_class="run002-activation-gate" ;;
      *run_m4_sparse_multicast.py*)
        matched_class="m4-runner" ;;
    esac
    if [[ -z "${matched_class}" \
      && "${args}" =~ (^|[[:space:]/])cslc([[:space:]]|$) ]]; then
      matched_class="cslc"
    elif [[ -z "${matched_class}" \
      && "${args}" =~ (^|[[:space:]/])cs_python([[:space:]]|$) ]]; then
      matched_class="cs-python"
    elif [[ -z "${matched_class}" \
      && "${args}" =~ (^|[[:space:]/])sdk_debug_shell([[:space:]]|$) ]]; then
      matched_class="sdk-debug-shell"
    elif [[ -z "${matched_class}" \
      && "${args}" =~ sdk-cbcore-[^[:space:]]*\.sif ]]; then
      matched_class="cerebras-sdk-sif"
    elif [[ -z "${matched_class}" \
      && "${args}" =~ (^|[[:space:]/])(cs_sim|simfab|fabric_simulator)([[:space:]]|$) ]]; then
      matched_class="cerebras-simulator"
    elif [[ -z "${matched_class}" \
      && "${args}" =~ (^|[[:space:]/])apptainer([[:space:]]|$) ]]; then
      matched_class="apptainer"
    fi
    [[ -z "${matched_class}" ]] \
      || die "Conflicting live process before run-002 claim: pid=${pid}, ppid=${ppid}, class=${matched_class}."
  done <<< "${census}"

  LIVE_PROCESS_CENSUS_UTC="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  LIVE_PROCESS_CENSUS_RECORD="$(printf '%s\n' \
    'schema=waferqeq.m4-run002-live-process-guard-v1' \
    'observation_scope=point-in-time-immediately-before-atomic-run002-claim' \
    "observed_utc=${LIVE_PROCESS_CENSUS_UTC}" \
    'inspection_argv=ps|-ww|-eo|pid=,ppid=,args=' \
    'fail_closed=true' \
    "current_wrapper_pid=$$" \
    "direct_parent_pid=${PPID}" \
    'exempt_process_scope=current-wrapper-pid-and-direct-parent-pid-only' \
    'rejected_process_classes=run002-wrapper;legacy-m4-wrapper;run002-activation-gate;m4-runner;cslc;cs-python;sdk-debug-shell;cerebras-sdk-sif;cerebras-simulator;apptainer' \
    'matched_processes=0' \
    'future_or_global_nonexecution_claim=false')"
}

verify_run002_claim() {
  local members=()
  local member mode
  [[ -d "${ONE_SHOT_CLAIM_PATH}" && ! -L "${ONE_SHOT_CLAIM_PATH}" ]] \
    || die "The run-002 machine-global claim is missing or unsafe."
  [[ "$(stat -c '%a' -- "${ONE_SHOT_CLAIM_PATH}")" == "500" ]] \
    || die "The run-002 claim-directory mode differs."
  mapfile -t members < <(
    find "${ONE_SHOT_CLAIM_PATH}" -mindepth 1 -maxdepth 1 -printf '%f\n' | sort
  )
  [[ "${#members[@]}" -eq 3 ]] \
    && [[ "${members[0]}" == "activation-gate-initial.json" ]] \
    && [[ "${members[1]}" == "claim.txt" ]] \
    && [[ "${members[2]}" == "live-process-census.txt" ]] \
    || die "The run-002 claim namespace differs."
  for member in "${members[@]}"; do
    [[ -f "${ONE_SHOT_CLAIM_PATH}/${member}" \
      && ! -L "${ONE_SHOT_CLAIM_PATH}/${member}" ]] \
      || die "A run-002 claim member is missing or unsafe: ${member}"
    mode="$(stat -c '%a' -- "${ONE_SHOT_CLAIM_PATH}/${member}")"
    [[ "${mode}" == "400" ]] \
      || die "A run-002 claim-member mode differs: ${member}"
  done
  cmp -s -- <(printf '%s\n' "${INITIAL_ACTIVATION_GATE_JSON}") \
    "${ONE_SHOT_CLAIM_PATH}/activation-gate-initial.json" \
    || die "The run-002 claim gate record differs."
  cmp -s -- <(printf '%s\n' \
    "campaign_id=m4-v2-run-002" \
    "claimed_utc=${RUN002_CLAIMED_UTC}" \
    "repository_head=${RUN002_REPOSITORY_HEAD}" \
    "receipt_sha256=${RUN002_RECEIPT_SHA256}") \
    "${ONE_SHOT_CLAIM_PATH}/claim.txt" \
    || die "The run-002 claim text differs."
  cmp -s -- <(printf '%s\n' "${LIVE_PROCESS_CENSUS_RECORD}") \
    "${ONE_SHOT_CLAIM_PATH}/live-process-census.txt" \
    || die "The run-002 point-in-time process-census record differs."
}

pre_run_sources=(
  "pyproject.toml"
  "experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_PREREGISTRATION.md"
  "${M4_AMENDMENT_1_RELATIVE}"
  "${M4_AMENDMENT_1_FREEZE_RELATIVE}"
  "${M4_AMENDMENT_2_RELATIVE}"
  "${M4_AMENDMENT_2_FREEZE_RELATIVE}"
  "${M4_AMENDMENT_3_RELATIVE}"
  "${M4_AMENDMENT_3_FREEZE_RELATIVE}"
  "${M4_RUN002_ACTIVATION_REPAIR_RECEIPT_RELATIVE}"
  "${M4_RUN002_CONTAINER_BIND_REPAIR_ADDENDUM_RELATIVE}"
  "${M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_RELATIVE}"
  "${M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE}"
  "${M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE}"
  "${M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_RELATIVE}"
  "${M4_RUN002_HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_RELATIVE}"
  "${M4_RUN002_Q3_ATTEMPT001_FAILURE_CLOSURE_RELATIVE}"
  "${M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE_RELATIVE}"
  "${M4_RUN002_Q4_ATTEMPT002_FAILURE_VERIFIER_V1_RELATIVE}"
  "${M4_RUN002_Q4_ATTEMPT002_FAILURE_VERIFIER_V2_RELATIVE}"
  "${M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE_RELATIVE}"
  "${M4_RUN002_Q4_ATTEMPT003_FAILURE_VERIFIER_RELATIVE}"
  "${M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE_RELATIVE}"
  "${M4_RUN002_Q4_ATTEMPT004_FAILURE_VERIFIER_RELATIVE}"
  "${M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE_RELATIVE}"
  "${M4_RUN002_Q4_ATTEMPT005_FAILURE_VERIFIER_RELATIVE}"
  "${M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE_RELATIVE}"
  "${M4_RUN002_Q4_ATTEMPT006_FAILURE_VERIFIER_RELATIVE}"
  "${M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_RELATIVE}"
  "${M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_RELATIVE}"
  "${M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_RELATIVE}"
  "${M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_RELATIVE}"
  "${M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_RELATIVE}"
  "${M4_RUN002_PRIOR_PREACTIVATION_QUALIFICATION_RELATIVE}"
  "${M4_RUN002_PREACTIVATION_QUALIFICATION_RELATIVE}"
  "${M4_RUN001_FAILURE_CLOSURE_RELATIVE}"
  "${M4_RUN001_ARCHIVE_MANIFEST_RELATIVE}"
  "${M4_RUN001_FAILURE_VERIFIER_V1_RELATIVE}"
  "${M4_RUN001_FAILURE_VERIFIER_V2_RELATIVE}"
  "experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_DESIGN.md"
  "experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_ABI.md"
  "experiments/006_cho105_sparse_wse/M4_IMPLEMENTATION_LEDGER.md"
  "experiments/006_cho105_sparse_wse/layout_m4_sparse_multicast_v2.csl"
  "experiments/006_cho105_sparse_wse/pe_m4_sparse_multicast_v2.csl"
  "experiments/006_cho105_sparse_wse/m4_sparse_schedule.py"
  "experiments/006_cho105_sparse_wse/m4_device_contract.py"
  "experiments/006_cho105_sparse_wse/m4_compiled_v2_audit.py"
  "${M4_RUN002_GATE_RELATIVE}"
  "experiments/006_cho105_sparse_wse/run_m4_sparse_multicast.py"
  "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast.sh"
  "${M4_RUN002_WRAPPER_RELATIVE}"
  "experiments/006_cho105_sparse_wse/preprocess.py"
  "experiments/006_cho105_sparse_wse/m1_reference.py"
  "experiments/006_cho105_sparse_wse/run_m1.py"
  "experiments/006_cho105_sparse_wse/run_m3_allgather.py"
  "experiments/016_generic_csl_backend/compiler_facts_v2.py"
  "tests/test_experiment016_compiler_facts_v2.py"
  "tests/test_experiment006_m4_sparse_multicast.py"
  "tests/test_experiment006_m4_device_contract.py"
  "tests/test_experiment006_m4_csl_source.py"
  "tests/test_experiment006_m4_runner.py"
  "tests/test_experiment006_m4_wrapper.py"
  "tests/test_experiment006_m4_compile_audit.py"
  "tests/test_experiment006_m4_preregistration_amendment_1.py"
  "tests/test_experiment006_m4_preregistration_amendment_2.py"
  "tests/test_experiment006_m4_activation_gate.py"
  "tests/test_experiment006_m4_run001_failure_closure.py"
  "tests/test_experiment006_m4_preregistration_amendment_3.py"
  "tests/test_experiment006_m4_run002_activation_gate.py"
  "tests/test_experiment006_m4_run002_container_bind_repair_addendum.py"
  "${M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE_TEST_RELATIVE}"
  "${M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_TEST_RELATIVE}"
  "${M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE_TEST_RELATIVE}"
  "${M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_TEST_RELATIVE}"
  "${M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE_TEST_RELATIVE}"
  "${M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_TEST_RELATIVE}"
  "${M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE_TEST_RELATIVE}"
  "${M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_TEST_RELATIVE}"
  "${M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE_TEST_RELATIVE}"
  "${M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_TEST_RELATIVE}"
  "${M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_TEST_RELATIVE}"
  "${M4_RUN002_POST_ACTIVATION_FOCUSED_SUITE_TEST_RELATIVE}"
  "tests/test_experiment006_m4_run002_wrapper.py"
)
readonly -a pre_run_sources

verify_preclaim_static_inputs() {
  local expected first_bytecode first_link index name observed relative source
  local labels=("Third-party source" "WaferQEq source" "Tests" "Dataset")
  local trees=(
    "${script_dir}/third_party"
    "${repo_root}/src/waferqeq"
    "${repo_root}/tests"
    "${dataset_path}"
  )
  for relative in "${pre_run_sources[@]}"; do
    source="${repo_root}/${relative}"
    [[ -f "${source}" && ! -L "${source}" ]] \
      || die "Frozen source is not a regular non-symlink file: ${source}"
  done
  for index in "${!trees[@]}"; do
    [[ -d "${trees[index]}" && ! -L "${trees[index]}" ]] \
      || die "${labels[index]} root is not a non-symlink directory."
    first_link="$(find "${trees[index]}" -type l -print -quit)"
    [[ -z "${first_link}" ]] \
      || die "${labels[index]} contains a symlink: ${first_link}"
  done
  for name in manifest.json arrays.npz source-evidence.npz; do
    [[ -f "${dataset_path}/${name}" && ! -L "${dataset_path}/${name}" ]] \
      || die "Required dataset payload is missing: ${dataset_path}/${name}"
    case "${name}" in
      manifest.json) expected="${DATASET_MANIFEST_SHA256}" ;;
      arrays.npz) expected="${DATASET_ARRAYS_SHA256}" ;;
      source-evidence.npz) expected="${DATASET_SOURCE_EVIDENCE_SHA256}" ;;
      *) die "Internal dataset member ledger differs: ${name}" ;;
    esac
    observed="$(sha256sum -- "${dataset_path}/${name}")"
    [[ "${observed%% *}" == "${expected}" ]] \
      || die "Dataset payload SHA-256 differs: ${name}"
  done
  first_bytecode="$(find \
    "${script_dir}" \
    "${repo_root}/src/waferqeq" \
    "${repo_root}/tests" \
    -type f \( -name '*.pyc' -o -name '*.pyo' \) -print -quit)"
  [[ -z "${first_bytecode}" ]] \
    || die "Python bytecode is forbidden in frozen source trees: ${first_bytecode}"
}

[[ -z "${RESULTS_DIR+x}" ]] \
  || die "RESULTS_DIR overrides are forbidden for the one-shot M4 campaign."
campaign_request="results/m4-v2-run-002"
campaign_root="$(canonical_new_path "${campaign_request}" "${repo_root}" "campaign root")"
results_root="$(realpath -m -- "${repo_root}/results")"
case "${campaign_root}" in
  "${results_root}/"*) ;;
  *) die "Campaign root must be a new child of ${results_root}." ;;
esac
reject_overlap "dataset" "${dataset_path}" "campaign" "${campaign_root}"
readonly campaign_request campaign_root results_root

verify_fresh_run002_namespaces() {
  [[ ! -e "${ONE_SHOT_CLAIM_PATH}" && ! -L "${ONE_SHOT_CLAIM_PATH}" ]] \
    || die "The M4 v2 run-002 one-shot claim is already consumed."
  [[ ! -e "${campaign_root}" && ! -L "${campaign_root}" ]] \
    || die "The M4 v2 run-002 results namespace is already consumed."
}

verify_preclaim_static_inputs
verify_fresh_run002_namespaces

INITIAL_ACTIVATION_GATE_RESULT="$("${activation_gate_argv[@]}")" \
  || die "M4 activation repair receipt is not owner-authorized for run-002."
case "${INITIAL_ACTIVATION_GATE_RESULT}" in
  RESULT_JSON=\{*\}) ;;
  *) die "Initial activation gate did not emit one canonical result." ;;
esac
INITIAL_ACTIVATION_GATE_JSON="${INITIAL_ACTIVATION_GATE_RESULT#RESULT_JSON=}"
readonly INITIAL_ACTIVATION_GATE_RESULT INITIAL_ACTIVATION_GATE_JSON
verify_git_custody || die "M4 Git custody chain is invalid."
run_preclaim_focused_suite
verify_preclaim_static_inputs
PRECLAIM_ACTIVATION_GATE_RESULT="$("${activation_gate_argv[@]}")" \
  || die "M4 activation gate failed after the preclaim focused suite."
[[ "${PRECLAIM_ACTIVATION_GATE_RESULT}" == \
  "${INITIAL_ACTIVATION_GATE_RESULT}" ]] \
  || die "Activation-gate result changed after the preclaim focused suite."
readonly PRECLAIM_ACTIVATION_GATE_RESULT
verify_git_custody \
  || die "M4 Git custody changed after the preclaim focused suite."
RUN002_REPOSITORY_HEAD="$(git -C "${repo_root}" rev-parse HEAD)"
RUN002_RECEIPT_SHA256="$(
  sha256sum -- \
    "${repo_root}/${M4_RUN002_ACTIVATION_REPAIR_RECEIPT_RELATIVE}" \
    | cut -d' ' -f1
)"
GATE_RECEIPT_SHA256="$(
  run_cs_python -I -B -c \
    'import json,sys; value=json.loads(sys.argv[1]); print(value["receipt_sha256"])' \
    "${INITIAL_ACTIVATION_GATE_JSON}"
)" || die "Could not parse the activation-gate receipt binding."
[[ "${GATE_RECEIPT_SHA256}" == "${RUN002_RECEIPT_SHA256}" ]] \
  || die "Activation-gate and claim receipt bindings differ."
readonly RUN002_REPOSITORY_HEAD RUN002_RECEIPT_SHA256 GATE_RECEIPT_SHA256

# This process census is the final external observation before the irreversible
# machine-global claim. Only shell-builtin namespace guards may follow it.
verify_no_relevant_live_processes
readonly LIVE_PROCESS_CENSUS_UTC LIVE_PROCESS_CENSUS_RECORD
verify_fresh_run002_namespaces
mkdir -- "${ONE_SHOT_CLAIM_PATH}" \
  || die "Could not atomically create the M4 v2 run-002 claim."
RUN002_CLAIMED_UTC="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
readonly RUN002_CLAIMED_UTC
printf '%s\n' "${INITIAL_ACTIVATION_GATE_JSON}" \
  > "${ONE_SHOT_CLAIM_PATH}/activation-gate-initial.json"
printf '%s\n' \
  "campaign_id=m4-v2-run-002" \
  "claimed_utc=${RUN002_CLAIMED_UTC}" \
  "repository_head=${RUN002_REPOSITORY_HEAD}" \
  "receipt_sha256=${RUN002_RECEIPT_SHA256}" \
  > "${ONE_SHOT_CLAIM_PATH}/claim.txt"
printf '%s\n' "${LIVE_PROCESS_CENSUS_RECORD}" \
  > "${ONE_SHOT_CLAIM_PATH}/live-process-census.txt"
chmod 0400 -- \
  "${ONE_SHOT_CLAIM_PATH}/activation-gate-initial.json" \
  "${ONE_SHOT_CLAIM_PATH}/claim.txt" \
  "${ONE_SHOT_CLAIM_PATH}/live-process-census.txt"
chmod 0500 -- "${ONE_SHOT_CLAIM_PATH}"
verify_run002_claim

mkdir -p -- "$(dirname -- "${campaign_root}")"
mkdir -- "${campaign_root}"
mkdir -- "${campaign_root}/logs"
mkdir -- "${campaign_root}/records"
mkdir -- "${campaign_root}/pycache-prefixes"
mkdir -- "${campaign_root}/materialization-initial"
mkdir -- "${campaign_root}/materialization-verify"
mkdir -- "${campaign_root}/qualification"
cp -- "${ONE_SHOT_CLAIM_PATH}/activation-gate-initial.json" \
  "${campaign_root}/records/activation-gate-initial.json"
cp -- "${ONE_SHOT_CLAIM_PATH}/claim.txt" \
  "${campaign_root}/records/one-shot-claim.txt"
cp -- "${ONE_SHOT_CLAIM_PATH}/live-process-census.txt" \
  "${campaign_root}/records/live-process-census.txt"
chmod a-w -- \
  "${campaign_root}/records/activation-gate-initial.json" \
  "${campaign_root}/records/one-shot-claim.txt" \
  "${campaign_root}/records/live-process-census.txt"
for slug in packed-exact packed-sparse; do
  mkdir -- "${campaign_root}/qualification/${slug}"
  mkdir -- "${campaign_root}/qualification/${slug}/runtime"
done

out_path="${campaign_root}/compiled-v2"
readonly dataset_path out_path

SDK_DIRECTORY_INVENTORY_PATH="${campaign_root}/logs/sdk-directory.inventory"
readonly SDK_DIRECTORY_INVENTORY_PATH
sdk_inventory_contents > "${SDK_DIRECTORY_INVENTORY_PATH}"
verify_sdk_identity
sdk_hash_line="$(sha256sum -- "${SDK_ARTIFACT_PATH}")"
SDK_ARTIFACT_SHA256="${sdk_hash_line%% *}"
readonly SDK_ARTIFACT_SHA256
printf '%s\n' "${sdk_hash_line}" > "${campaign_root}/logs/sdk-artifact.sha256"

reject_tree_symlinks() {
  local label="$1"
  local tree="$2"
  local first_link
  [[ -d "${tree}" && ! -L "${tree}" ]] \
    || die "${label} root is not a non-symlink directory: ${tree}"
  first_link="$(find "${tree}" -type l -print -quit)"
  [[ -z "${first_link}" ]] || die "${label} contains a symlink: ${first_link}"
}

verify_no_bytecode() {
  local first_bytecode
  first_bytecode="$(find \
    "${script_dir}" \
    "${repo_root}/src/waferqeq" \
    "${repo_root}/tests" \
    -type f \( -name '*.pyc' -o -name '*.pyo' \) -print -quit)"
  [[ -z "${first_bytecode}" ]] \
    || die "Python bytecode is forbidden in frozen source trees: ${first_bytecode}"
}

verify_source_inputs() {
  local claim_member record_name relative source
  for relative in "${pre_run_sources[@]}"; do
    source="${repo_root}/${relative}"
    [[ -f "${source}" && ! -L "${source}" ]] \
      || die "Frozen source is not a regular non-symlink file: ${source}"
  done
  reject_tree_symlinks "Third-party source" "${script_dir}/third_party"
  reject_tree_symlinks "WaferQEq source" "${repo_root}/src/waferqeq"
  reject_tree_symlinks "Tests" "${repo_root}/tests"
  reject_tree_symlinks "Dataset" "${dataset_path}"
  verify_prior_run001_failure
  verify_run002_claim
  for claim_member in \
    activation-gate-initial.json \
    claim.txt \
    live-process-census.txt; do
    case "${claim_member}" in
      activation-gate-initial.json) record_name="activation-gate-initial.json" ;;
      claim.txt) record_name="one-shot-claim.txt" ;;
      live-process-census.txt) record_name="live-process-census.txt" ;;
      *) die "Internal run-002 claim-member map differs." ;;
    esac
    cmp -s -- "${ONE_SHOT_CLAIM_PATH}/${claim_member}" \
      "${campaign_root}/records/${record_name}" \
      || die "A run-002 campaign claim-record copy differs: ${record_name}"
  done
  verify_dataset_identity
  verify_no_bytecode
}

verify_dataset_identity() {
  local name expected observed
  for name in manifest.json arrays.npz source-evidence.npz; do
    [[ -f "${dataset_path}/${name}" && ! -L "${dataset_path}/${name}" ]] \
      || die "Required dataset payload is missing: ${dataset_path}/${name}"
    case "${name}" in
      manifest.json) expected="${DATASET_MANIFEST_SHA256}" ;;
      arrays.npz) expected="${DATASET_ARRAYS_SHA256}" ;;
      source-evidence.npz) expected="${DATASET_SOURCE_EVIDENCE_SHA256}" ;;
      *) die "Internal dataset member ledger differs: ${name}" ;;
    esac
    observed="$(sha256sum -- "${dataset_path}/${name}")"
    observed="${observed%% *}"
    [[ "${observed}" == "${expected}" ]] \
      || die "Dataset payload SHA-256 differs: ${name}"
  done
}

emit_pre_compile_source_manifest() {
  (
    cd -- "${repo_root}"
    {
      printf '%s\0' "${pre_run_sources[@]}"
      find experiments/006_cho105_sparse_wse/third_party -type f -print0
      find src/waferqeq -type f -print0
      find tests -type f -print0
      printf '%s\0' \
        "${dataset_path}/manifest.json" \
        "${dataset_path}/arrays.npz" \
        "${dataset_path}/source-evidence.npz" \
        "${RUN001_CLAIM_PATH}/activation-gate-initial.json" \
        "${RUN001_CLAIM_PATH}/claim.txt" \
        "${RUN001_FAILURE_ARCHIVE_PATH}" \
        "${ONE_SHOT_CLAIM_PATH}/activation-gate-initial.json" \
        "${ONE_SHOT_CLAIM_PATH}/claim.txt" \
        "${ONE_SHOT_CLAIM_PATH}/live-process-census.txt" \
        "${campaign_root}/records/activation-gate-initial.json" \
        "${campaign_root}/records/one-shot-claim.txt" \
        "${campaign_root}/records/live-process-census.txt" \
        "${SDK_ARTIFACT_PATH}" \
        "${CS_PYTHON}" \
        "${CSLC}" \
        "${SDK_DEBUG_SHELL}"
    } | sort -zu | xargs -0 -r sha256sum --
  )
}

verify_pre_compile_source_manifest() {
  local phase="$1"
  [[ -f "${SOURCE_MANIFEST_PATH}" && ! -L "${SOURCE_MANIFEST_PATH}" ]] \
    || die "Pre-compile source manifest is not a regular non-symlink file."
  verify_source_inputs
  verify_sdk_identity
  (
    cd -- "${repo_root}"
    sha256sum --check --strict "${SOURCE_MANIFEST_PATH}"
  ) > "${campaign_root}/logs/source-manifest-${phase}-bytes.log" \
    || die "Pre-compile source manifest byte verification failed: ${phase}"
  cmp -s -- <(emit_pre_compile_source_manifest) "${SOURCE_MANIFEST_PATH}" \
    || die "Pre-compile source manifest regeneration differs: ${phase}"
}

run_logged() {
  local label="$1"
  local log_path="$2"
  shift 2
  local prefix="${campaign_root}/pycache-prefixes/${label}"
  local statuses=()
  local cache_entry
  [[ ! -e "${prefix}" && ! -L "${prefix}" ]] \
    || die "Refusing to reuse Python cache prefix: ${prefix}"
  mkdir -- "${prefix}"
  PYTHONPYCACHEPREFIX="${prefix}" "$@" 2>&1 | tee "${log_path}"
  statuses=("${PIPESTATUS[@]}")
  cache_entry="$(find "${prefix}" -mindepth 1 -print -quit)"
  [[ -z "${cache_entry}" ]] \
    || die "Isolated Python cache is not empty after ${label}: ${cache_entry}"
  [[ "${statuses[0]}" -eq 0 ]] || return "${statuses[0]}"
  [[ "${statuses[1]}" -eq 0 ]] || return "${statuses[1]}"
}

run_step() {
  local label="$1"
  local log_path="$2"
  shift 2
  if ! run_logged "${label}" "${log_path}" "$@"; then
    die "Campaign step failed: ${label}"
  fi
}

verify_source_inputs
SOURCE_MANIFEST_PATH="${campaign_root}/logs/PRE_COMPILE_SOURCE_INPUTS.sha256"
readonly SOURCE_MANIFEST_PATH
emit_pre_compile_source_manifest > "${SOURCE_MANIFEST_PATH}"
verify_pre_compile_source_manifest "initial"

run_step \
  "host-record" \
  "${campaign_root}/logs/host-record.log" \
  run_cs_python -B "${script_dir}/run_m4_sparse_multicast.py" \
  --host-only \
  --dataset-dir "${dataset_path}" \
  --timestep 0 \
  --output "${campaign_root}/records/host-record.json"

verify_pre_compile_source_manifest "before-compile"
run_step \
  "activation-gate-before-compile" \
  "${campaign_root}/logs/activation-gate-before-compile.log" \
  "${activation_gate_argv[@]}" \
  --output "${campaign_root}/records/activation-gate-before-compile.json"
cmp -s -- \
  "${campaign_root}/records/activation-gate-initial.json" \
  "${campaign_root}/records/activation-gate-before-compile.json" \
  || die "Activation-gate inputs changed before compilation."
verify_git_custody || die "M4 Git custody changed before compilation."
verify_prior_run001_failure
verify_pre_compile_source_manifest "after-activation-gate"
verify_sdk_identity
[[ ! -e "${out_path}" && ! -L "${out_path}" ]] \
  || die "Refusing to overwrite compiled output: ${out_path}"
compile_argv=(
  "${CSLC}"
  ./experiments/006_cho105_sparse_wse/layout_m4_sparse_multicast_v2.csl
  --arch=wse3
  --fabric-dims=22,9
  --fabric-offsets=4,1
  --params="width:${WIDTH},height:${HEIGHT},N:${N},MAX_DEGREE:${MAX_DEGREE},REDUCE_COLOR_ID:8"
  --memcpy
  --channels=1
  --width-west-buf=0
  --width-east-buf=0
  -o "${out_path}"
  --out-routes
)
run_step \
  "compile" \
  "${campaign_root}/logs/compile.log" \
  "${compile_argv[@]}"
[[ -d "${out_path}" && ! -L "${out_path}" ]] \
  || die "Compiler did not create the expected non-symlink V2 tree."
printf '%s\0' "${compile_argv[@]}" > "${out_path}/compile-command.argv0"
reject_tree_symlinks "Compiled V2 tree" "${out_path}"
verify_no_bytecode
verify_sdk_identity

emit_compiled_tree_manifest() {
  (
    cd -- "${out_path}"
    find . -type f -print0 | sort -z | xargs -0 -r sha256sum
  )
}

verify_runtime_artifacts() {
  local runtime_dir="$1"
  local name
  reject_tree_symlinks "Materialization runtime" "${runtime_dir}"
  for name in simconfig.json sim_stats.json sim.log; do
    [[ -f "${runtime_dir}/${name}" && ! -L "${runtime_dir}/${name}" ]] \
      || die "Materialization runtime artifact is missing: ${runtime_dir}/${name}"
  done
}

readonly MATERIALIZE_CODE='
import json
import os
from pathlib import Path
import sys

from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime

compile_path = Path(sys.argv[1]).resolve()
runtime_dir = Path(sys.argv[2]).resolve()
if not compile_path.is_dir() or compile_path.is_symlink():
    raise NotADirectoryError(compile_path)
if not runtime_dir.is_dir() or runtime_dir.is_symlink():
    raise NotADirectoryError(runtime_dir)
if any(runtime_dir.iterdir()):
    raise FileExistsError(f"materialization runtime is not empty: {runtime_dir}")
previous_cwd = Path.cwd()
runner = None
try:
    os.chdir(runtime_dir)
    runner = SdkRuntime(
        str(compile_path), cmaddr=None, suppress_simfab_trace=True
    )
    runner.load()
    runner.run()
finally:
    try:
        if runner is not None:
            runner.stop()
    finally:
        os.chdir(previous_cwd)
print(
    "RESULT_JSON="
    + json.dumps(
        {
            "lifecycle": {
                "construct": 1,
                "load": 1,
                "run": 1,
                "stop": 1,
                "get_id": 0,
                "memcpy_h2d": 0,
                "memcpy_d2h": 0,
                "launch": 0,
                "capture": 0,
            },
            "suppress_simfab_trace": True,
            "timing_eligible": False,
            "status": "materialization-lifecycle-complete",
        },
        sort_keys=True,
        separators=(",", ":"),
    )
)
'

before_materialization_manifest="${campaign_root}/logs/compiled-tree-before-materialization.sha256"
after_initial_manifest="${campaign_root}/logs/compiled-tree-after-initial.sha256"
after_verify_manifest="${campaign_root}/logs/compiled-tree-after-verify.sha256"
support_manifest="${campaign_root}/logs/runtime-support.expected.sha256"
stripped_initial_manifest="${campaign_root}/logs/compiled-tree-after-initial-without-support.sha256"
readonly before_materialization_manifest after_initial_manifest after_verify_manifest
readonly support_manifest stripped_initial_manifest

emit_compiled_tree_manifest > "${before_materialization_manifest}"
if [[ -d "${out_path}/generated" ]]; then
  first_generated="$(find "${out_path}/generated" -type f -print -quit)"
  [[ -z "${first_generated}" ]] \
    || die "Fresh compiler output already contains a generated support file."
fi

run_step \
  "compile-audit" \
  "${campaign_root}/logs/compile-audit.log" \
  run_cs_python -B "${script_dir}/m4_compiled_v2_audit.py" \
  --compiled-tree "${out_path}" \
  --compiler "${CSLC}" \
  --sdk-artifact "${SDK_ARTIFACT_PATH}" \
  --expected-sdk-sha256 "${EXPECTED_SDK_ARTIFACT_SHA256}" \
  --compile-log "${campaign_root}/logs/compile.log" \
  --source-manifest "${SOURCE_MANIFEST_PATH}" \
  --output "${campaign_root}/records/m4-compiled-v2-audit.json"

verify_pre_compile_source_manifest "after-compile-audit"
run_step \
  "materialize-initial" \
  "${campaign_root}/logs/materialize-initial.log" \
  run_cs_python -B -c "${MATERIALIZE_CODE}" \
  "${out_path}" "${campaign_root}/materialization-initial"
verify_runtime_artifacts "${campaign_root}/materialization-initial"
reject_tree_symlinks "Materialized compiled V2 tree" "${out_path}"
emit_compiled_tree_manifest > "${after_initial_manifest}"

printf '%s  %s\n' \
  "${SUPPORT_ROUTES_SHA256}" "./generated/MEMCPY_XY_ROUTES.elf" \
  "${SUPPORT_COORD_SHA256}" "./generated/coord.elf" \
  "${SUPPORT_DEFAULT_SHA256}" "./generated/default.elf" \
  > "${support_manifest}"
(
  cd -- "${out_path}"
  sha256sum --check --strict "${support_manifest}"
) > "${campaign_root}/logs/runtime-support-initial-check.log"

while IFS= read -r line; do
  case "${line}" in
    *"  ./generated/MEMCPY_XY_ROUTES.elf"|\
    *"  ./generated/coord.elf"|\
    *"  ./generated/default.elf") ;;
    *) printf '%s\n' "${line}" ;;
  esac
done < "${after_initial_manifest}" > "${stripped_initial_manifest}"
cmp -s -- "${before_materialization_manifest}" "${stripped_initial_manifest}" \
  || die "Initial materialization changed the compiled tree outside the frozen support set."

run_step \
  "materialize-verify" \
  "${campaign_root}/logs/materialize-verify.log" \
  run_cs_python -B -c "${MATERIALIZE_CODE}" \
  "${out_path}" "${campaign_root}/materialization-verify"
verify_runtime_artifacts "${campaign_root}/materialization-verify"
reject_tree_symlinks "Verified compiled V2 tree" "${out_path}"
emit_compiled_tree_manifest > "${after_verify_manifest}"
cmp -s -- "${after_initial_manifest}" "${after_verify_manifest}" \
  || die "Verification lifecycle changed the fully materialized compiled tree."
(
  cd -- "${out_path}"
  sha256sum --check --strict "${support_manifest}"
) > "${campaign_root}/logs/runtime-support-verify-check.log"

COMPILED_TREE_SHA256="$(sha256sum -- "${after_verify_manifest}")"
COMPILED_TREE_SHA256="${COMPILED_TREE_SHA256%% *}"
readonly COMPILED_TREE_SHA256
printf '%s  %s\n' \
  "${COMPILED_TREE_SHA256}" "compiled-tree-after-verify.sha256" \
  > "${campaign_root}/logs/compiled-tree.root.sha256"
(
  cd -- "${campaign_root}/logs"
  sha256sum --check --strict compiled-tree.root.sha256
) > "${campaign_root}/logs/compiled-tree-root-check.log"
printf '%s\n' \
  "status=materialization-audit-passed" \
  "compiled_tree_sha256=${COMPILED_TREE_SHA256}" \
  "support_artifact_count=3" \
  "verification_tree_identical=true" \
  > "${campaign_root}/logs/materialization-audit.log"
verify_no_bytecode
verify_sdk_identity

verify_materialized_tree() {
  reject_tree_symlinks "Frozen compiled V2 tree" "${out_path}"
  cmp -s -- <(emit_compiled_tree_manifest) "${after_verify_manifest}" \
    || die "Fully materialized compiled tree changed."
  verify_no_bytecode
  verify_sdk_identity
}

run_qualification_arm() {
  local arm="$1"
  local slug="${arm//_/-}"
  local arm_root="${campaign_root}/qualification/${slug}"
  run_step \
    "qualification-${slug}" \
    "${arm_root}/child.log" \
    run_cs_python -B "${script_dir}/run_m4_sparse_multicast.py" \
    --name "${out_path}" \
    --dataset-dir "${dataset_path}" \
    --timestep 0 \
    --qualification-arm "${arm}" \
    --runtime-dir "${arm_root}/runtime" \
    --capture "${arm_root}/capture.npz" \
    --invocation-id "qualification-${slug}" \
    --sdk-artifact-path-label "${SDK_ARTIFACT_PATH}" \
    --sdk-artifact-sha256 "${SDK_ARTIFACT_SHA256}" \
    --output "${arm_root}/child.json"
  verify_materialized_tree
}

verify_pre_compile_source_manifest "before-qualification"
# Each qualification arm is a fresh process. No timer entrypoint or timer
# symbol is resolved by the authoritative qualification path.
run_qualification_arm packed_exact
run_qualification_arm packed_sparse

qualification_common_args=(
  --name "${out_path}"
  --dataset-dir "${dataset_path}"
  --timestep 0
  --sdk-artifact-path-label "${SDK_ARTIFACT_PATH}"
  --sdk-artifact-sha256 "${SDK_ARTIFACT_SHA256}"
  --qualification-packed-exact-capture \
    "${campaign_root}/qualification/packed-exact/capture.npz"
  --qualification-packed-sparse-capture \
    "${campaign_root}/qualification/packed-sparse/capture.npz"
)
run_step \
  "aggregate-qualification" \
  "${campaign_root}/qualification/aggregate.log" \
  run_cs_python -B "${script_dir}/run_m4_sparse_multicast.py" \
  --aggregate-qualification \
  "${qualification_common_args[@]}" \
  --output "${campaign_root}/qualification/result.json"
run_step \
  "verify-qualification" \
  "${campaign_root}/qualification/verify.log" \
  run_cs_python -B "${script_dir}/run_m4_sparse_multicast.py" \
  --verify-qualification-result "${campaign_root}/qualification/result.json" \
  "${qualification_common_args[@]}" \
  --output "${campaign_root}/qualification/verification.json"
verify_materialized_tree
verify_pre_compile_source_manifest "after-qualification"

emit_frozen_namespace_inventory() {
  local relative
  {
    for relative in "${pre_run_sources[@]}"; do
      find "${repo_root}/${relative}" -maxdepth 0 \
        -printf '%p\t%y\t%s\t%l\0'
    done
    find "${script_dir}/third_party" -mindepth 1 \
      -printf '%p\t%y\t%s\t%l\0'
    find "${repo_root}/src/waferqeq" -mindepth 1 \
      -printf '%p\t%y\t%s\t%l\0'
    find "${repo_root}/tests" -mindepth 1 \
      -printf '%p\t%y\t%s\t%l\0'
    find "${RUN001_CLAIM_PATH}" -maxdepth 1 \
      -printf '%p\t%y\t%s\t%l\0'
    find "${RUN001_FAILURE_ARCHIVE_PATH}" -maxdepth 0 \
      -printf '%p\t%y\t%s\t%l\0'
    find "${ONE_SHOT_CLAIM_PATH}" -maxdepth 1 \
      -printf '%p\t%y\t%s\t%l\0'
    find "${dataset_path}" -mindepth 1 \
      -printf '%p\t%y\t%s\t%l\0'
    find "${out_path}" -mindepth 1 \
      -printf '%p\t%y\t%s\t%l\0'
    find "${campaign_root}/materialization-initial" -mindepth 1 \
      -printf '%p\t%y\t%s\t%l\0'
    find "${campaign_root}/materialization-verify" -mindepth 1 \
      -printf '%p\t%y\t%s\t%l\0'
    find "${campaign_root}/qualification" -mindepth 1 \
      -printf '%p\t%y\t%s\t%l\0'
    find "${campaign_root}/records" -mindepth 1 \
      -printf '%p\t%y\t%s\t%l\0'
  } | sort -zu
}

verify_pre_compile_source_manifest "before-pre-run-freeze"
FROZEN_NAMESPACE_INVENTORY_PATH="${campaign_root}/logs/frozen-namespace.inventory0"
readonly FROZEN_NAMESPACE_INVENTORY_PATH
emit_frozen_namespace_inventory > "${FROZEN_NAMESPACE_INVENTORY_PATH}"

PRE_RUN_MANIFEST_PATH="${campaign_root}/logs/PRE_RUN_ARTIFACTS.sha256"
PRE_RUN_ANCHOR_PATH="${campaign_root}/logs/PRE_RUN_ARTIFACTS.root.sha256"
readonly PRE_RUN_MANIFEST_PATH PRE_RUN_ANCHOR_PATH
(
  cd -- "${repo_root}"
  {
    printf '%s\0' "${pre_run_sources[@]}"
    find experiments/006_cho105_sparse_wse/third_party -type f -print0
    find src/waferqeq -type f -print0
    find tests -type f -print0
    find "${dataset_path}" -type f -print0
    find "${out_path}" -type f -print0
    find "${campaign_root}/materialization-initial" -type f -print0
    find "${campaign_root}/materialization-verify" -type f -print0
    find "${campaign_root}/qualification" -type f -print0
    find "${campaign_root}/records" -type f -print0
    find "${campaign_root}/logs" -type f \
      ! -name 'PRE_RUN_ARTIFACTS.sha256' \
      ! -name 'PRE_RUN_ARTIFACTS.root.sha256' -print0
    printf '%s\0' \
      "${RUN001_CLAIM_PATH}/activation-gate-initial.json" \
      "${RUN001_CLAIM_PATH}/claim.txt" \
      "${RUN001_FAILURE_ARCHIVE_PATH}" \
      "${ONE_SHOT_CLAIM_PATH}/activation-gate-initial.json" \
      "${ONE_SHOT_CLAIM_PATH}/claim.txt" \
      "${ONE_SHOT_CLAIM_PATH}/live-process-census.txt" \
      "${SDK_ARTIFACT_PATH}" \
      "${CS_PYTHON}" \
      "${CSLC}" \
      "${SDK_DEBUG_SHELL}"
  } | sort -zu | xargs -0 -r sha256sum
) > "${PRE_RUN_MANIFEST_PATH}"

[[ "$(grep -Fxc -- "${EXPECTED_SDK_ARTIFACT_SHA256}  ${SDK_ARTIFACT_PATH}" "${PRE_RUN_MANIFEST_PATH}")" -eq 1 ]] \
  || die "Pre-run manifest does not bind the sole SDK SIF to its frozen digest."
(
  cd -- "${repo_root}"
  sha256sum --check --strict "${PRE_RUN_MANIFEST_PATH}"
) >/dev/null
PRE_RUN_MANIFEST_SHA256="$(sha256sum -- "${PRE_RUN_MANIFEST_PATH}")"
PRE_RUN_MANIFEST_SHA256="${PRE_RUN_MANIFEST_SHA256%% *}"
readonly PRE_RUN_MANIFEST_SHA256
PRE_RUN_ANCHOR_LINE="${PRE_RUN_MANIFEST_SHA256}  PRE_RUN_ARTIFACTS.sha256"
readonly PRE_RUN_ANCHOR_LINE
printf '%s\n' "${PRE_RUN_ANCHOR_LINE}" > "${PRE_RUN_ANCHOR_PATH}"
chmod a-w -- "${PRE_RUN_MANIFEST_PATH}" "${PRE_RUN_ANCHOR_PATH}"

verify_pre_run() {
  local current_manifest
  current_manifest="$(sha256sum -- "${PRE_RUN_MANIFEST_PATH}")"
  current_manifest="${current_manifest%% *}"
  [[ "${current_manifest}" == "${PRE_RUN_MANIFEST_SHA256}" ]] \
    || die "Pre-run manifest digest changed."
  [[ "$(<"${PRE_RUN_ANCHOR_PATH}")" == "${PRE_RUN_ANCHOR_LINE}" ]] \
    || die "Pre-run manifest anchor changed."
  (
    cd -- "${campaign_root}/logs"
    sha256sum --check --strict PRE_RUN_ARTIFACTS.root.sha256
  ) >/dev/null || die "Pre-run anchor verification failed."
  (
    cd -- "${repo_root}"
    sha256sum --check --strict "${PRE_RUN_MANIFEST_PATH}"
  ) >/dev/null || die "Pre-run artifact verification failed."
  cmp -s -- <(emit_frozen_namespace_inventory) \
    "${FROZEN_NAMESPACE_INVENTORY_PATH}" \
    || die "Frozen source/input/qualification namespace changed."
  verify_materialized_tree
  verify_source_inputs
  printf '%s\n' \
    "status=pre-run-verification-passed" \
    "pre_run_manifest_sha256=${PRE_RUN_MANIFEST_SHA256}"
}

verify_pre_run_logged() {
  local phase="$1"
  local statuses=()
  verify_pre_run 2>&1 | tee "${campaign_root}/logs/pre-run-${phase}.log"
  statuses=("${PIPESTATUS[@]}")
  [[ "${statuses[0]}" -eq 0 ]] || return "${statuses[0]}"
  [[ "${statuses[1]}" -eq 0 ]] || return "${statuses[1]}"
}

run_frozen_step() {
  local label="$1"
  local log_path="$2"
  shift 2
  local process_status=0
  local post_status=0
  verify_pre_run_logged "before-${label}" || return $?
  if run_logged "${label}" "${log_path}" "$@"; then
    process_status=0
  else
    process_status=$?
  fi
  if verify_pre_run_logged "after-${label}"; then
    post_status=0
  else
    post_status=$?
  fi
  [[ "${post_status}" -eq 0 ]] || return "${post_status}"
  [[ "${process_status}" -eq 0 ]] || return "${process_status}"
}

run_frozen_or_die() {
  local label="$1"
  local log_path="$2"
  shift 2
  if ! run_frozen_step "${label}" "${log_path}" "$@"; then
    die "Frozen campaign step failed: ${label}"
  fi
}

verify_invocation_references() {
  local invocation_root="$1"
  cmp -s -- "${PRE_RUN_MANIFEST_PATH}" \
    "${invocation_root}/PRE_RUN_ARTIFACTS.sha256" \
    || die "Invocation pre-run manifest copy changed."
  cmp -s -- "${PRE_RUN_ANCHOR_PATH}" \
    "${invocation_root}/PRE_RUN_ARTIFACTS.root.sha256" \
    || die "Invocation pre-run anchor copy changed."
  cmp -s -- "${script_dir}/M4_SPARSE_MULTICAST_PREREGISTRATION.md" \
    "${invocation_root}/M4_SPARSE_MULTICAST_PREREGISTRATION.md" \
    || die "Invocation preregistration copy changed."
  cmp -s -- "${repo_root}/${M4_AMENDMENT_1_RELATIVE}" \
    "${invocation_root}/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_1.md" \
    || die "Invocation Amendment 1 copy changed."
  cmp -s -- "${repo_root}/${M4_AMENDMENT_1_FREEZE_RELATIVE}" \
    "${invocation_root}/m4_sparse_multicast_amendment_1_freeze_v1.json" \
    || die "Invocation Amendment 1 freeze copy changed."
  cmp -s -- "${repo_root}/${M4_AMENDMENT_2_RELATIVE}" \
    "${invocation_root}/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_2.md" \
    || die "Invocation Amendment 2 copy changed."
  cmp -s -- "${repo_root}/${M4_AMENDMENT_2_FREEZE_RELATIVE}" \
    "${invocation_root}/m4_sparse_multicast_amendment_2_freeze_v1.json" \
    || die "Invocation Amendment 2 freeze copy changed."
  cmp -s -- "${repo_root}/${M4_AMENDMENT_3_RELATIVE}" \
    "${invocation_root}/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_3.md" \
    || die "Invocation Amendment 3 copy changed."
  cmp -s -- "${repo_root}/${M4_AMENDMENT_3_FREEZE_RELATIVE}" \
    "${invocation_root}/m4_sparse_multicast_amendment_3_freeze_v1.json" \
    || die "Invocation Amendment 3 freeze copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_ACTIVATION_REPAIR_RECEIPT_RELATIVE}" \
    "${invocation_root}/M4_RUN002_ACTIVATION_REPAIR_RECEIPT.json" \
    || die "Invocation activation-repair receipt copy changed."
  cmp -s -- \
    "${repo_root}/${M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_RELATIVE}" \
    "${invocation_root}/M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM.md" \
    || die "Invocation activation-receipt provenance erratum copy changed."
  cmp -s -- \
    "${repo_root}/${M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM.md" \
    || die "Invocation Q7 qualification-namespace erratum copy changed."
  cmp -s -- \
    "${repo_root}/${M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE}" \
    "${invocation_root}/M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM.md" \
    || die "Invocation endpoint and Q7-window erratum copy changed."
  cmp -s -- \
    "${repo_root}/${M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_RELATIVE}" \
    "${invocation_root}/M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM.md" \
    || die "Invocation post-activation test-fixture erratum copy changed."
  cmp -s -- \
    "${repo_root}/${M4_RUN002_HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_RELATIVE}" \
    "${invocation_root}/M4_RUN002_HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE.json" \
    || die "Invocation historical G13 inactive-repair fixture copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_CONTAINER_BIND_REPAIR_ADDENDUM_RELATIVE}" \
    "${invocation_root}/M4_RUN002_CONTAINER_BIND_REPAIR_ADDENDUM.md" \
    || die "Invocation container-bind repair addendum copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_Q3_ATTEMPT001_FAILURE_CLOSURE_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q3_ATTEMPT001_FAILURE_CLOSURE.json" \
    || die "Invocation Q3 attempt-001 failure-closure copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT002_MOUNT_PROBE_FAILURE_CLOSURE.json" \
    || die "Invocation Q4 attempt-002 failure-closure copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT002_FAILURE_VERIFIER_V1_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT002_MOUNT_PROBE_FAILURE_VERIFIER_V1.py" \
    || die "Invocation Q4 attempt-002 failure-verifier-v1 copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT002_FAILURE_VERIFIER_V2_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT002_MOUNT_PROBE_FAILURE_VERIFIER_V2.py" \
    || die "Invocation Q4 attempt-002 failure-verifier-v2 copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE.json" \
    || die "Invocation Q4 attempt-003 failure-closure copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT003_FAILURE_VERIFIER_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE_VERIFIER.py" \
    || die "Invocation Q4 attempt-003 failure-closure verifier copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE.json" \
    || die "Invocation Q4 attempt-004 failure-closure copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT004_FAILURE_VERIFIER_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE_VERIFIER.py" \
    || die "Invocation Q4 attempt-004 failure-closure verifier copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE.json" \
    || die "Invocation Q4 attempt-005 failure-closure copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT005_FAILURE_VERIFIER_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE_VERIFIER.py" \
    || die "Invocation Q4 attempt-005 failure-closure verifier copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE.json" \
    || die "Invocation Q4 attempt-006 failure-closure copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT006_FAILURE_VERIFIER_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE_VERIFIER.py" \
    || die "Invocation Q4 attempt-006 failure-closure verifier copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_RELATIVE}" \
    "${invocation_root}/M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM.md" \
    || die "Invocation mount-denial semantics erratum copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_RELATIVE}" \
    "${invocation_root}/M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM.md" \
    || die "Invocation Python-isolation semantics erratum copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_RELATIVE}" \
    "${invocation_root}/M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM.md" \
    || die "Invocation home-containment semantics erratum copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_RELATIVE}" \
    "${invocation_root}/M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM.md" \
    || die "Invocation run-001 replay-isolation semantics erratum copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_RELATIVE}" \
    "${invocation_root}/M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM.md" \
    || die "Invocation container machine-ID semantics erratum copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE.py" \
    || die "Invocation Q4 attempt-002 failure-closure test copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM.py" \
    || die "Invocation mount-denial semantics erratum test copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE.py" \
    || die "Invocation Q4 attempt-003 failure-closure test copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM.py" \
    || die "Invocation Python-isolation semantics erratum test copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE.py" \
    || die "Invocation Q4 attempt-004 failure-closure test copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM.py" \
    || die "Invocation home-containment semantics erratum test copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE.py" \
    || die "Invocation Q4 attempt-005 failure-closure test copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM.py" \
    || die "Invocation run-001 replay-isolation semantics erratum test copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE.py" \
    || die "Invocation Q4 attempt-006 failure-closure test copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM.py" \
    || die "Invocation container machine-ID semantics erratum test copy changed."
  cmp -s -- \
    "${repo_root}/${M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM.py" \
    || die "Invocation activation-receipt provenance erratum test copy changed."
  cmp -s -- \
    "${repo_root}/${M4_RUN002_POST_ACTIVATION_FOCUSED_SUITE_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_POST_ACTIVATION_FOCUSED_SUITE.py" \
    || die "Invocation post-activation focused-suite regression copy changed."
  cmp -s -- \
    "${repo_root}/${M4_RUN002_PRIOR_PREACTIVATION_QUALIFICATION_RELATIVE}" \
    "${invocation_root}/M4_RUN002_PRIOR_PREACTIVATION_QUALIFICATION.json" \
    || die "Invocation prior preactivation-qualification copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_PREACTIVATION_QUALIFICATION_RELATIVE}" \
    "${invocation_root}/M4_RUN002_PREACTIVATION_QUALIFICATION.json" \
    || die "Invocation preactivation-qualification copy changed."
  cmp -s -- "${repo_root}/${M4_RUN001_FAILURE_CLOSURE_RELATIVE}" \
    "${invocation_root}/M4_RUN001_FAILURE_CLOSURE.json" \
    || die "Invocation run-001 failure-closure copy changed."
  cmp -s -- "${repo_root}/${M4_RUN001_ARCHIVE_MANIFEST_RELATIVE}" \
    "${invocation_root}/M4_RUN001_FAILURE_ARCHIVE_MANIFEST.json" \
    || die "Invocation run-001 archive-manifest copy changed."
  cmp -s -- "${repo_root}/${M4_RUN001_FAILURE_VERIFIER_V1_RELATIVE}" \
    "${invocation_root}/M4_RUN001_FAILURE_VERIFIER_V1.py" \
    || die "Invocation run-001 failure-verifier-v1 copy changed."
  cmp -s -- "${repo_root}/${M4_RUN001_FAILURE_VERIFIER_V2_RELATIVE}" \
    "${invocation_root}/M4_RUN001_FAILURE_VERIFIER_V2.py" \
    || die "Invocation run-001 failure-verifier-v2 copy changed."
  cmp -s -- "${RUN001_FAILURE_ARCHIVE_PATH}" \
    "${invocation_root}/RUN001_FAILURE_ARCHIVE.tar" \
    || die "Invocation sealed run-001 failure-archive copy changed."
  cmp -s -- "${script_dir}/pe_m4_sparse_multicast_v2.csl" \
    "${invocation_root}/PE_M4_SPARSE_MULTICAST_V2.csl" \
    || die "Invocation repaired PE copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_GATE_RELATIVE}" \
    "${invocation_root}/M4_RUN002_ACTIVATION_GATE.py" \
    || die "Invocation run-002 activation-gate copy changed."
  cmp -s -- "${repo_root}/${M4_RUN002_WRAPPER_RELATIVE}" \
    "${invocation_root}/COMMANDS_M4_SPARSE_MULTICAST_RUN002.sh" \
    || die "Invocation run-002 wrapper copy changed."
  cmp -s -- "${campaign_root}/qualification/result.json" \
    "${invocation_root}/QUALIFICATION_RESULT.json" \
    || die "Invocation qualification-result copy changed."
  cmp -s -- "${campaign_root}/records/host-record.json" \
    "${invocation_root}/HOST_RECORD.json" \
    || die "Invocation host-record copy changed."
  cmp -s -- "${campaign_root}/logs/compiled-tree.root.sha256" \
    "${invocation_root}/compiled-tree.root.sha256" \
    || die "Invocation compiled-tree root copy changed."
  cmp -s -- "${campaign_root}/logs/sdk-artifact.sha256" \
    "${invocation_root}/sdk-artifact.sha256" \
    || die "Invocation SDK-identity copy changed."
}

prepare_invocation() {
  local invocation="$1"
  local invocation_root="${campaign_root}/retained/${invocation}"
  [[ ! -e "${invocation_root}" && ! -L "${invocation_root}" ]] \
    || die "Refusing to reuse retained invocation: ${invocation_root}"
  mkdir -- "${invocation_root}"
  [[ -z "$(find "${invocation_root}" -mindepth 1 -print -quit)" ]] \
    || die "New retained invocation was not initially empty."
  mkdir -- "${invocation_root}/runtime"
  cp -- "${PRE_RUN_MANIFEST_PATH}" \
    "${invocation_root}/PRE_RUN_ARTIFACTS.sha256"
  cp -- "${PRE_RUN_ANCHOR_PATH}" \
    "${invocation_root}/PRE_RUN_ARTIFACTS.root.sha256"
  cp -- "${script_dir}/M4_SPARSE_MULTICAST_PREREGISTRATION.md" \
    "${invocation_root}/M4_SPARSE_MULTICAST_PREREGISTRATION.md"
  cp -- "${repo_root}/${M4_AMENDMENT_1_RELATIVE}" \
    "${invocation_root}/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_1.md"
  cp -- "${repo_root}/${M4_AMENDMENT_1_FREEZE_RELATIVE}" \
    "${invocation_root}/m4_sparse_multicast_amendment_1_freeze_v1.json"
  cp -- "${repo_root}/${M4_AMENDMENT_2_RELATIVE}" \
    "${invocation_root}/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_2.md"
  cp -- "${repo_root}/${M4_AMENDMENT_2_FREEZE_RELATIVE}" \
    "${invocation_root}/m4_sparse_multicast_amendment_2_freeze_v1.json"
  cp -- "${repo_root}/${M4_AMENDMENT_3_RELATIVE}" \
    "${invocation_root}/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_3.md"
  cp -- "${repo_root}/${M4_AMENDMENT_3_FREEZE_RELATIVE}" \
    "${invocation_root}/m4_sparse_multicast_amendment_3_freeze_v1.json"
  cp -- "${repo_root}/${M4_RUN002_ACTIVATION_REPAIR_RECEIPT_RELATIVE}" \
    "${invocation_root}/M4_RUN002_ACTIVATION_REPAIR_RECEIPT.json"
  cp -- \
    "${repo_root}/${M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_RELATIVE}" \
    "${invocation_root}/M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM.md"
  cp -- \
    "${repo_root}/${M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM.md"
  cp -- \
    "${repo_root}/${M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE}" \
    "${invocation_root}/M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM.md"
  cp -- \
    "${repo_root}/${M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_RELATIVE}" \
    "${invocation_root}/M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM.md"
  cp -- \
    "${repo_root}/${M4_RUN002_HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_RELATIVE}" \
    "${invocation_root}/M4_RUN002_HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE.json"
  cp -- "${repo_root}/${M4_RUN002_CONTAINER_BIND_REPAIR_ADDENDUM_RELATIVE}" \
    "${invocation_root}/M4_RUN002_CONTAINER_BIND_REPAIR_ADDENDUM.md"
  cp -- "${repo_root}/${M4_RUN002_Q3_ATTEMPT001_FAILURE_CLOSURE_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q3_ATTEMPT001_FAILURE_CLOSURE.json"
  cp -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT002_MOUNT_PROBE_FAILURE_CLOSURE.json"
  cp -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT002_FAILURE_VERIFIER_V1_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT002_MOUNT_PROBE_FAILURE_VERIFIER_V1.py"
  cp -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT002_FAILURE_VERIFIER_V2_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT002_MOUNT_PROBE_FAILURE_VERIFIER_V2.py"
  cp -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE.json"
  cp -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT003_FAILURE_VERIFIER_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE_VERIFIER.py"
  cp -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE.json"
  cp -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT004_FAILURE_VERIFIER_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE_VERIFIER.py"
  cp -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE.json"
  cp -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT005_FAILURE_VERIFIER_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE_VERIFIER.py"
  cp -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE.json"
  cp -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT006_FAILURE_VERIFIER_RELATIVE}" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE_VERIFIER.py"
  cp -- "${repo_root}/${M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_RELATIVE}" \
    "${invocation_root}/M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM.md"
  cp -- "${repo_root}/${M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_RELATIVE}" \
    "${invocation_root}/M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM.md"
  cp -- "${repo_root}/${M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_RELATIVE}" \
    "${invocation_root}/M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM.md"
  cp -- "${repo_root}/${M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_RELATIVE}" \
    "${invocation_root}/M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM.md"
  cp -- "${repo_root}/${M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_RELATIVE}" \
    "${invocation_root}/M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM.md"
  cp -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE.py"
  cp -- "${repo_root}/${M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM.py"
  cp -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE.py"
  cp -- "${repo_root}/${M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM.py"
  cp -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE.py"
  cp -- "${repo_root}/${M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM.py"
  cp -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE.py"
  cp -- "${repo_root}/${M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM.py"
  cp -- "${repo_root}/${M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE.py"
  cp -- "${repo_root}/${M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM.py"
  cp -- \
    "${repo_root}/${M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM.py"
  cp -- \
    "${repo_root}/${M4_RUN002_POST_ACTIVATION_FOCUSED_SUITE_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_POST_ACTIVATION_FOCUSED_SUITE.py"
  cp -- "${repo_root}/${M4_RUN002_PRIOR_PREACTIVATION_QUALIFICATION_RELATIVE}" \
    "${invocation_root}/M4_RUN002_PRIOR_PREACTIVATION_QUALIFICATION.json"
  cp -- "${repo_root}/${M4_RUN002_PREACTIVATION_QUALIFICATION_RELATIVE}" \
    "${invocation_root}/M4_RUN002_PREACTIVATION_QUALIFICATION.json"
  cp -- "${repo_root}/${M4_RUN001_FAILURE_CLOSURE_RELATIVE}" \
    "${invocation_root}/M4_RUN001_FAILURE_CLOSURE.json"
  cp -- "${repo_root}/${M4_RUN001_ARCHIVE_MANIFEST_RELATIVE}" \
    "${invocation_root}/M4_RUN001_FAILURE_ARCHIVE_MANIFEST.json"
  cp -- "${repo_root}/${M4_RUN001_FAILURE_VERIFIER_V1_RELATIVE}" \
    "${invocation_root}/M4_RUN001_FAILURE_VERIFIER_V1.py"
  cp -- "${repo_root}/${M4_RUN001_FAILURE_VERIFIER_V2_RELATIVE}" \
    "${invocation_root}/M4_RUN001_FAILURE_VERIFIER_V2.py"
  cp -- "${RUN001_FAILURE_ARCHIVE_PATH}" \
    "${invocation_root}/RUN001_FAILURE_ARCHIVE.tar"
  cp -- "${script_dir}/pe_m4_sparse_multicast_v2.csl" \
    "${invocation_root}/PE_M4_SPARSE_MULTICAST_V2.csl"
  cp -- "${repo_root}/${M4_RUN002_GATE_RELATIVE}" \
    "${invocation_root}/M4_RUN002_ACTIVATION_GATE.py"
  cp -- "${repo_root}/${M4_RUN002_WRAPPER_RELATIVE}" \
    "${invocation_root}/COMMANDS_M4_SPARSE_MULTICAST_RUN002.sh"
  cp -- "${campaign_root}/qualification/result.json" \
    "${invocation_root}/QUALIFICATION_RESULT.json"
  cp -- "${campaign_root}/records/host-record.json" \
    "${invocation_root}/HOST_RECORD.json"
  cp -- "${campaign_root}/logs/compiled-tree.root.sha256" \
    "${invocation_root}/compiled-tree.root.sha256"
  cp -- "${campaign_root}/logs/sdk-artifact.sha256" \
    "${invocation_root}/sdk-artifact.sha256"
  chmod a-w -- \
    "${invocation_root}/PRE_RUN_ARTIFACTS.sha256" \
    "${invocation_root}/PRE_RUN_ARTIFACTS.root.sha256" \
    "${invocation_root}/M4_SPARSE_MULTICAST_PREREGISTRATION.md" \
    "${invocation_root}/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_1.md" \
    "${invocation_root}/m4_sparse_multicast_amendment_1_freeze_v1.json" \
    "${invocation_root}/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_2.md" \
    "${invocation_root}/m4_sparse_multicast_amendment_2_freeze_v1.json" \
    "${invocation_root}/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_3.md" \
    "${invocation_root}/m4_sparse_multicast_amendment_3_freeze_v1.json" \
    "${invocation_root}/M4_RUN002_ACTIVATION_REPAIR_RECEIPT.json" \
    "${invocation_root}/M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM.md" \
    "${invocation_root}/M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM.md" \
    "${invocation_root}/M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM.md" \
    "${invocation_root}/M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM.md" \
    "${invocation_root}/M4_RUN002_HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE.json" \
    "${invocation_root}/M4_RUN002_CONTAINER_BIND_REPAIR_ADDENDUM.md" \
    "${invocation_root}/M4_RUN002_Q3_ATTEMPT001_FAILURE_CLOSURE.json" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT002_MOUNT_PROBE_FAILURE_CLOSURE.json" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT002_MOUNT_PROBE_FAILURE_VERIFIER_V1.py" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT002_MOUNT_PROBE_FAILURE_VERIFIER_V2.py" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE.json" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE_VERIFIER.py" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE.json" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE_VERIFIER.py" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE.json" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE_VERIFIER.py" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE.json" \
    "${invocation_root}/M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE_VERIFIER.py" \
    "${invocation_root}/M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM.md" \
    "${invocation_root}/M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM.md" \
    "${invocation_root}/M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM.md" \
    "${invocation_root}/M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM.md" \
    "${invocation_root}/M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM.md" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE.py" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM.py" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE.py" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM.py" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE.py" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM.py" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE.py" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM.py" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE.py" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM.py" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM.py" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN002_POST_ACTIVATION_FOCUSED_SUITE.py" \
    "${invocation_root}/M4_RUN002_PRIOR_PREACTIVATION_QUALIFICATION.json" \
    "${invocation_root}/M4_RUN002_PREACTIVATION_QUALIFICATION.json" \
    "${invocation_root}/M4_RUN001_FAILURE_CLOSURE.json" \
    "${invocation_root}/M4_RUN001_FAILURE_ARCHIVE_MANIFEST.json" \
    "${invocation_root}/M4_RUN001_FAILURE_VERIFIER_V1.py" \
    "${invocation_root}/M4_RUN001_FAILURE_VERIFIER_V2.py" \
    "${invocation_root}/RUN001_FAILURE_ARCHIVE.tar" \
    "${invocation_root}/PE_M4_SPARSE_MULTICAST_V2.csl" \
    "${invocation_root}/M4_RUN002_ACTIVATION_GATE.py" \
    "${invocation_root}/COMMANDS_M4_SPARSE_MULTICAST_RUN002.sh" \
    "${invocation_root}/QUALIFICATION_RESULT.json" \
    "${invocation_root}/HOST_RECORD.json" \
    "${invocation_root}/compiled-tree.root.sha256" \
    "${invocation_root}/sdk-artifact.sha256"
  verify_invocation_references "${invocation_root}"
}

mkdir -- "${campaign_root}/retained"

run_retained_arm() {
  local invocation="$1"
  local arm="$2"
  local schedule_index="$3"
  local invocation_root="${campaign_root}/retained/${invocation}"
  prepare_invocation "${invocation}"
  run_frozen_or_die \
    "${invocation}" \
    "${invocation_root}/child.log" \
    run_cs_python -B "${script_dir}/run_m4_sparse_multicast.py" \
    --name "${out_path}" \
    --dataset-dir "${dataset_path}" \
    --timestep 0 \
    --arm "${arm}" \
    --schedule-index "${schedule_index}" \
    --invocation-id "${invocation}" \
    --runtime-dir "${invocation_root}/runtime" \
    --capture "${invocation_root}/capture.npz" \
    --qualification-result "${campaign_root}/qualification/result.json" \
    --pre-run-manifest-sha256 "${PRE_RUN_MANIFEST_SHA256}" \
    --sdk-artifact-path-label "${SDK_ARTIFACT_PATH}" \
    --sdk-artifact-sha256 "${SDK_ARTIFACT_SHA256}" \
    --output "${invocation_root}/child.json"
  verify_invocation_references "${invocation_root}"
}

# Frozen four-process order: P, S, S, P.
run_retained_arm pair-a-packed-exact packed_exact 1
run_retained_arm pair-a-packed-sparse packed_sparse 2
run_retained_arm pair-b-packed-sparse packed_sparse 3
run_retained_arm pair-b-packed-exact packed_exact 4

retained_common_args=(
  --name "${out_path}"
  --dataset-dir "${dataset_path}"
  --timestep 0
  --qualification-result "${campaign_root}/qualification/result.json"
  --pre-run-manifest-sha256 "${PRE_RUN_MANIFEST_SHA256}"
  --sdk-artifact-path-label "${SDK_ARTIFACT_PATH}"
  --sdk-artifact-sha256 "${SDK_ARTIFACT_SHA256}"
  --pair-a-packed-exact-capture \
    "${campaign_root}/retained/pair-a-packed-exact/capture.npz"
  --pair-a-packed-sparse-capture \
    "${campaign_root}/retained/pair-a-packed-sparse/capture.npz"
  --pair-b-packed-sparse-capture \
    "${campaign_root}/retained/pair-b-packed-sparse/capture.npz"
  --pair-b-packed-exact-capture \
    "${campaign_root}/retained/pair-b-packed-exact/capture.npz"
)
run_frozen_or_die \
  "aggregate-retained" \
  "${campaign_root}/logs/aggregate-retained.log" \
  run_cs_python -B "${script_dir}/run_m4_sparse_multicast.py" \
  --aggregate \
  "${retained_common_args[@]}" \
  --output "${campaign_root}/result.json"
run_frozen_or_die \
  "verify-retained" \
  "${campaign_root}/logs/verify-retained.log" \
  run_cs_python -B "${script_dir}/run_m4_sparse_multicast.py" \
  --verify-result "${campaign_root}/result.json" \
  "${retained_common_args[@]}" \
  --output "${campaign_root}/verification.json"

verify_pre_run_logged "final"
result_symlink="$(find "${campaign_root}" -type l -print -quit)"
[[ -z "${result_symlink}" ]] \
  || die "Campaign result tree contains a symlink: ${result_symlink}"
(
  cd -- "${campaign_root}"
  find . -type f ! -path './ARTIFACTS.sha256' -print0 \
    | sort -z | xargs -0 -r sha256sum
) > "${campaign_root}/ARTIFACTS.sha256"
(
  cd -- "${campaign_root}"
  sha256sum --check --strict ARTIFACTS.sha256
)
chmod a-w -- "${campaign_root}/ARTIFACTS.sha256"
sha256sum -- "${campaign_root}/ARTIFACTS.sha256"
