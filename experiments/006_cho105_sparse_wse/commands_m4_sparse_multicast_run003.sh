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
readonly ONE_SHOT_CLAIM_PATH="/home/ubuntu/.waferqeq-m4-v2-run-003.claim"
command -v flock >/dev/null || die "flock is required for campaign isolation."
readonly RUN001_CLAIM_PATH='/home/ubuntu/.waferqeq-m4-v2-run-001.claim'
readonly RUN002_CLAIM_PATH='/home/ubuntu/.waferqeq-m4-v2-run-002.claim'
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
# Filled only after the exact compiler-free module ledger is final and measured.
# A non-numeric or zero value is rejected before the one-shot claim.
readonly EXPECTED_FOCUSED_TEST_COUNT="667"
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
readonly RUN002_CLAIM_GATE_BYTES=3895
readonly RUN002_CLAIM_GATE_SHA256="69d97cd5de3413432e342f2fc5ad1843666c27b13ba416de24ba256849d1842f"
readonly RUN002_CLAIM_TEXT_BYTES=196
readonly RUN002_CLAIM_TEXT_SHA256="c4bdc697d0ea6c1e08e310eb0958690e5c2c3eb025ce34968eacd1ce560394db"
readonly RUN002_CLAIM_CENSUS_BYTES=562
readonly RUN002_CLAIM_CENSUS_SHA256="66381a2902fcbf8ae7d77386f22b0d43eee48fb1dc39acaf53abf2f23cfe3ec4"
readonly RUN002_TERMINAL_CLOSURE_NAME="m4_run002_g16_science_attempt004_compiled_tree_audit_failure_closure_v1.json"
readonly RUN002_TERMINAL_CLOSURE_BYTES=8029
readonly RUN002_TERMINAL_CLOSURE_SHA256="1b3db93cce02fc167ee6346a5b14c4d3bbc483320e41971fcc3f52057dc0c281"
readonly RUN002_TERMINAL_VERIFIER_NAME="verify_m4_run002_g16_science_attempt004_failure_closure_v1.py"
readonly RUN002_TERMINAL_VERIFIER_BYTES=16667
readonly RUN002_TERMINAL_VERIFIER_SHA256="8d15ea5476a1dcd1bba8fb807bbc13c30338ce4e8fd17ea8df3840bb8e7e6430"
readonly RUN002_TERMINAL_ARCHIVE_NAME="m4-run002-g16-science-attempt004-evidence-v2.tar.gz"
readonly RUN002_TERMINAL_ARCHIVE_BYTES=56867
readonly RUN002_TERMINAL_ARCHIVE_SHA256="597ef73b2622f21046141893bc6205234373987ced3d8049894a06b37f9b7346"
readonly INACTIVE_AMENDMENT_4_RECEIPT_BYTES=7557
readonly INACTIVE_AMENDMENT_4_RECEIPT_SHA256="54b1a973e3f073ef6bec85065d37fb263362549c9a029d66d3445c9eb687ed5e"
readonly INACTIVE_AMENDMENT_4_RECEIPT_GIT_BLOB="31ee6e7cb9861117c7461859cab0612fa08233ec"
readonly AMENDMENT_4_SOURCE_COMMIT="0090e7e9ee160f5043a8736be4e5d71e0b3ed7cc"
readonly AMENDMENT_4_SOURCE_TREE="14effb7865dc80c1912ac680e54fe5f66e9c461b"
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
readonly M4_AMENDMENT_4_RELATIVE="experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_4.md"
readonly M4_AMENDMENT_4_FREEZE_RELATIVE="provenance/protocol_freezes/m4_sparse_multicast_amendment_4_freeze_v1.json"
readonly M4_AMENDMENT_4_INACTIVE_FIXTURE_RELATIVE="tests/fixtures/m4_sparse_multicast_amendment_4_freeze_inactive_v1.json"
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
readonly M4_RUN003_GATE_RELATIVE="experiments/006_cho105_sparse_wse/m4_run003_activation_gate.py"
readonly M4_RUN003_WRAPPER_RELATIVE="experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run003.sh"
readonly M4_RUN003_PREACTIVATION_QUALIFICATION_RELATIVE="provenance/qualifications/m4_sparse_multicast_run003_preactivation_v1.json"
readonly M4_AMENDMENT_4_INACTIVE_RECEIPT_TEST_RELATIVE="tests/test_experiment006_m4_amendment_4_inactive_receipt.py"
readonly M4_RUN003_GATE_TEST_RELATIVE="tests/test_experiment006_m4_run003_activation_gate.py"
readonly M4_RUN003_WRAPPER_TEST_RELATIVE="tests/test_experiment006_m4_run003_wrapper.py"
readonly M4_RUN003_POST_ACTIVATION_FOCUSED_SUITE_TEST_RELATIVE="tests/test_experiment006_m4_run003_post_activation_focused_suite.py"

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

resolve_exact_readonly_sibling() {
  local name="$1"
  local expected_bytes="$2"
  local candidate resolved mode
  candidate="$(dirname -- "${repo_root}")/${name}"
  [[ -f "${candidate}" && ! -L "${candidate}" ]] \
    || die "Required terminal evidence is not a regular non-symlink sibling: ${name}"
  [[ "$(stat -c '%h' -- "${candidate}")" == "1" ]] \
    || die "Required terminal evidence link count differs: ${name}"
  [[ "$(stat -c '%s' -- "${candidate}")" -eq "${expected_bytes}" ]] \
    || die "Required terminal evidence byte count differs: ${name}"
  mode="$(stat -c '%a' -- "${candidate}")"
  [[ "${mode}" =~ ^[0-7]{3,4}$ ]] \
    || die "Required terminal evidence mode is not canonical: ${name}"
  (( (8#${mode} & 8#222) == 0 )) \
    || die "Required terminal evidence must be read-only: ${name}"
  resolved="$(realpath -e -- "${candidate}")"
  [[ "${resolved}" == "${candidate}" ]] \
    || die "Required terminal evidence resolved away from its sibling path: ${name}"
  printf '%s\n' "${resolved}"
}

RUN002_TERMINAL_CLOSURE_PATH="$(resolve_exact_readonly_sibling \
  "${RUN002_TERMINAL_CLOSURE_NAME}" "${RUN002_TERMINAL_CLOSURE_BYTES}")"
RUN002_TERMINAL_VERIFIER_PATH="$(resolve_exact_readonly_sibling \
  "${RUN002_TERMINAL_VERIFIER_NAME}" "${RUN002_TERMINAL_VERIFIER_BYTES}")"
RUN002_TERMINAL_ARCHIVE_PATH="$(resolve_exact_readonly_sibling \
  "${RUN002_TERMINAL_ARCHIVE_NAME}" "${RUN002_TERMINAL_ARCHIVE_BYTES}")"
readonly RUN002_TERMINAL_CLOSURE_PATH RUN002_TERMINAL_VERIFIER_PATH
readonly RUN002_TERMINAL_ARCHIVE_PATH
readonly CS_PYTHON_BINDPATH="${RUN001_FAILURE_ARCHIVE_PATH}:${RUN001_FAILURE_ARCHIVE_PATH}:ro,${RUN001_CLAIM_PATH}:${RUN001_CLAIM_PATH}:ro,${RUN002_CLAIM_PATH}:${RUN002_CLAIM_PATH}:ro,${RUN002_TERMINAL_CLOSURE_PATH}:${RUN002_TERMINAL_CLOSURE_PATH}:ro,${RUN002_TERMINAL_VERIFIER_PATH}:${RUN002_TERMINAL_VERIFIER_PATH}:ro,${RUN002_TERMINAL_ARCHIVE_PATH}:${RUN002_TERMINAL_ARCHIVE_PATH}:ro,${SDK_DIRECTORY}:${SDK_DIRECTORY}:ro"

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

readonly RUN002_TERMINAL_VERIFY_CODE='
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import sys
import tarfile

def fail(message):
    raise RuntimeError(message)

def sha256(payload):
    return hashlib.sha256(payload).hexdigest()

def reject_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            fail("duplicate JSON key")
        result[key] = value
    return result

def reject_constant(value):
    fail("non-finite JSON constant")

def load_json(payload):
    return json.loads(
        payload.decode("utf-8"),
        object_pairs_hook=reject_duplicates,
        parse_constant=reject_constant,
    )

closure_path = Path(sys.argv[1])
archive_path = Path(sys.argv[2])
verifier_path = Path(sys.argv[3])
claim_path = Path(sys.argv[4])

closure_payload = closure_path.read_bytes()
archive_payload = archive_path.read_bytes()
verifier_payload = verifier_path.read_bytes()
if sha256(closure_payload) != sys.argv[5]:
    fail("terminal closure identity differs")
if sha256(archive_payload) != sys.argv[6]:
    fail("terminal archive identity differs")
if sha256(verifier_payload) != sys.argv[7]:
    fail("terminal verifier identity differs")

closure = load_json(closure_payload)
terminal_status = (
    "closed-postclaim-postcompile-compiled-tree-audit-symbol-selector-"
    "failure-no-scientific-result"
)
if closure.get("status") != terminal_status:
    fail("terminal closure status differs")
attempt = closure["attempt"]
if set(attempt) != {
    "series", "number", "endpoint", "remote_namespace_tag",
    "connection_processes_started", "manual_retry_performed",
    "automatic_retry_performed", "retry_performed_within_attempt",
    "driver_submitted_via_communicate", "remote_full_consumption_proven",
    "ssh_exit_code", "wrapper_invocations", "wrapper_exit_code",
    "transport_postvalidation_status", "started_utc", "ended_utc",
    "elapsed_seconds",
}:
    fail("terminal attempt keyset differs")
if attempt["number"] != 4 or attempt["connection_processes_started"] != 1:
    fail("terminal connection ledger differs")
if attempt["wrapper_invocations"] != 1:
    fail("terminal wrapper ledger differs")
if attempt["ssh_exit_code"] != 2 or attempt["wrapper_exit_code"] != 2:
    fail("terminal exit ledger differs")
if attempt["transport_postvalidation_status"] != 0:
    fail("terminal postvalidation ledger differs")
if attempt["automatic_retry_performed"] or attempt["retry_performed_within_attempt"]:
    fail("terminal retry ledger differs")

authority = closure["authority"]
for key in (
    "attempt004_transport_authority_consumed",
    "one_shot_science_campaign_consumed",
    "machine_global_run002_claim_consumed",
):
    if authority.get(key) is not True:
        fail("terminal consumed-authority ledger differs")
if authority.get("connection_allowance_consumed") != "1/1":
    fail("terminal connection allowance differs")
if authority.get("wrapper_allowance_consumed") != "1/1":
    fail("terminal wrapper allowance differs")
for key in (
    "automatic_retry_authorized", "retry_within_attempt_authorized",
    "subsequent_manual_retry_authorized", "cleanup_authorized",
):
    if authority.get(key) is not False:
        fail("terminal non-authority ledger differs")

boundary = closure["execution_boundary"]
if boundary != {
    "compiler_executed": True,
    "compiled_tree_audit_passed": False,
    "materialization_executed": False,
    "fabric_simulator_executed": False,
    "qualification_executed": False,
    "retained_timing_executed": False,
    "scientific_entrypoints_executed": False,
    "performance_outcome_observed": False,
    "chemistry_outcome_observed": False,
    "physical_wse3_executed": False,
    "scientific_result_exists": False,
}:
    fail("terminal execution boundary differs")
if closure["passed_boundaries"].get("cslc_invocations") != 1:
    fail("terminal compile ledger differs")
if closure["failure"].get("stage") != "postclaim-postcompile-before-materialization":
    fail("terminal failure stage differs")
if closure["failure"].get("not_a_chemistry_failure") is not True:
    fail("terminal failure classification differs")

with tarfile.open(fileobj=io.BytesIO(archive_payload), mode="r:gz") as archive:
    members = archive.getmembers()
    if len(members) != 42:
        fail("terminal archive member count differs")
    names = [member.name for member in members]
    if len(names) != len(set(names)):
        fail("terminal archive has duplicate paths")
    member_bytes = {}
    for member in members:
        pure = PurePosixPath(member.name)
        if pure.is_absolute() or ".." in pure.parts or pure.as_posix() != member.name:
            fail("terminal archive path is unsafe")
        if not member.isfile() or member.issym() or member.islnk():
            fail("terminal archive member is not regular")
        extracted = archive.extractfile(member)
        if extracted is None:
            fail("terminal archive member cannot be read")
        member_bytes[member.name] = extracted.read()

manifest = load_json(member_bytes["transport/evidence-members.json"])
records = manifest["members"]
if len(records) != 41:
    fail("terminal evidence manifest count differs")
if [record["path"] for record in records] != sorted(
    set(names) - {"transport/evidence-members.json"}
):
    fail("terminal evidence manifest paths differ")
for record in records:
    payload = member_bytes[record["path"]]
    if record["bytes"] != len(payload) or record["sha256"] != sha256(payload):
        fail("terminal evidence manifest binding differs")

inventory_lines = member_bytes["transport/campaign-inventory.jsonl"].splitlines()
if len(inventory_lines) != 160:
    fail("terminal campaign inventory count differs")
inventory = [load_json(line) for line in inventory_lines]
if any(
    entry["path"].endswith(("result.json", "verification.json"))
    for entry in inventory
):
    fail("terminal inventory contains a scientific result")
if any(
    entry["type"] == "file"
    and entry["path"].startswith(("materialization-", "qualification/", "retained/"))
    for entry in inventory
):
    fail("terminal inventory contains post-audit execution files")

for name in ("activation-gate-initial.json", "claim.txt", "live-process-census.txt"):
    if (claim_path / name).read_bytes() != member_bytes["claim/" + name]:
        fail("consumed run002 claim differs from terminal archive")

print("RUN002_TERMINAL_EVIDENCE_VERIFY_PASS")
'

verify_prior_run002_terminal() {
  local digest member mode result
  local members=()
  [[ -d "${RUN002_CLAIM_PATH}" && ! -L "${RUN002_CLAIM_PATH}" ]] \
    || die "The consumed run-002 machine-global claim is missing or unsafe."
  [[ "$(stat -c '%a' -- "${RUN002_CLAIM_PATH}")" == "500" ]] \
    || die "The consumed run-002 claim-directory mode differs."
  mapfile -t members < <(
    find "${RUN002_CLAIM_PATH}" -mindepth 1 -maxdepth 1 -printf '%f\n' | sort
  )
  [[ "${#members[@]}" -eq 3 ]] \
    && [[ "${members[0]}" == "activation-gate-initial.json" ]] \
    && [[ "${members[1]}" == "claim.txt" ]] \
    && [[ "${members[2]}" == "live-process-census.txt" ]] \
    || die "The consumed run-002 claim namespace differs."
  for member in "${members[@]}"; do
    [[ -f "${RUN002_CLAIM_PATH}/${member}" \
      && ! -L "${RUN002_CLAIM_PATH}/${member}" ]] \
      || die "A consumed run-002 claim member is missing or unsafe: ${member}"
    [[ "$(stat -c '%h' -- "${RUN002_CLAIM_PATH}/${member}")" == "1" ]] \
      || die "A consumed run-002 claim-member link count differs: ${member}"
    mode="$(stat -c '%a' -- "${RUN002_CLAIM_PATH}/${member}")"
    [[ "${mode}" == "400" ]] \
      || die "A consumed run-002 claim-member mode differs: ${member}"
  done
  cmp -s -- <(printf '%s\n' \
    "campaign_id=m4-v2-run-002" \
    "claimed_utc=2026-09-03T11:05:21Z" \
    "repository_head=0cd4f62da6f207b18277af65913c65fb2d396487" \
    "receipt_sha256=1b8add0aa570e02aa39a919b60687acc0d8eac86da700e83cc760ed3ffda3106") \
    "${RUN002_CLAIM_PATH}/claim.txt" \
    || die "The consumed run-002 claim text differs."
  for binding in \
    "activation-gate-initial.json:${RUN002_CLAIM_GATE_BYTES}:${RUN002_CLAIM_GATE_SHA256}" \
    "claim.txt:${RUN002_CLAIM_TEXT_BYTES}:${RUN002_CLAIM_TEXT_SHA256}" \
    "live-process-census.txt:${RUN002_CLAIM_CENSUS_BYTES}:${RUN002_CLAIM_CENSUS_SHA256}"; do
    member="${binding%%:*}"
    binding="${binding#*:}"
    [[ "$(stat -c '%s' -- "${RUN002_CLAIM_PATH}/${member}")" -eq "${binding%%:*}" ]] \
      || die "A consumed run-002 claim-member byte count differs: ${member}"
    digest="$(sha256sum -- "${RUN002_CLAIM_PATH}/${member}")"
    [[ "${digest%% *}" == "${binding##*:}" ]] \
      || die "A consumed run-002 claim-member digest differs: ${member}"
  done
  for binding in \
    "${RUN002_TERMINAL_CLOSURE_PATH}:${RUN002_TERMINAL_CLOSURE_BYTES}:${RUN002_TERMINAL_CLOSURE_SHA256}" \
    "${RUN002_TERMINAL_VERIFIER_PATH}:${RUN002_TERMINAL_VERIFIER_BYTES}:${RUN002_TERMINAL_VERIFIER_SHA256}" \
    "${RUN002_TERMINAL_ARCHIVE_PATH}:${RUN002_TERMINAL_ARCHIVE_BYTES}:${RUN002_TERMINAL_ARCHIVE_SHA256}"; do
    member="${binding%%:*}"
    binding="${binding#*:}"
    [[ "$(stat -c '%s' -- "${member}")" -eq "${binding%%:*}" ]] \
      || die "A terminal run-002 evidence byte count differs: ${member}"
    digest="$(sha256sum -- "${member}")"
    [[ "${digest%% *}" == "${binding##*:}" ]] \
      || die "A terminal run-002 evidence digest differs: ${member}"
  done
  result="$(run_cs_python -I -B -c "${RUN002_TERMINAL_VERIFY_CODE}" \
    "${RUN002_TERMINAL_CLOSURE_PATH}" \
    "${RUN002_TERMINAL_ARCHIVE_PATH}" \
    "${RUN002_TERMINAL_VERIFIER_PATH}" \
    "${RUN002_CLAIM_PATH}" \
    "${RUN002_TERMINAL_CLOSURE_SHA256}" \
    "${RUN002_TERMINAL_ARCHIVE_SHA256}" \
    "${RUN002_TERMINAL_VERIFIER_SHA256}")" \
    || die "The consumed run-002 terminal evidence did not verify."
  [[ "${result}" == "RUN002_TERMINAL_EVIDENCE_VERIFY_PASS" ]] \
    || die "The consumed run-002 terminal verifier emitted a noncanonical result."
}

verify_sdk_identity
[[ "$(hostname)" == "${EXPECTED_HOSTNAME}" ]] \
  || die "Authorized VM hostname differs."
machine_id_digest="$(sha256sum -- /etc/machine-id)"
[[ "${machine_id_digest%% *}" == "${EXPECTED_MACHINE_ID_SHA256}" ]] \
  || die "Authorized VM machine identity differs."
verify_prior_run001_failure
verify_prior_run002_terminal

# The active Amendment-4 receipt is the sole current activation authority.
# Every evidence location other than the receipt and qualification is fixed by
# the gate itself, so a caller cannot substitute a different historical input.
activation_gate_argv=(
  run_cs_python -I -B "${repo_root}/${M4_RUN003_GATE_RELATIVE}"
  --repository-root "${repo_root}"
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
  "${repo_root}/tests/test_experiment006_m4_preregistration_amendment_4.py"
  "${repo_root}/${M4_AMENDMENT_4_INACTIVE_RECEIPT_TEST_RELATIVE}"
  "${repo_root}/${M4_RUN003_GATE_TEST_RELATIVE}"
  "${repo_root}/${M4_RUN003_WRAPPER_TEST_RELATIVE}"
)
readonly -a focused_test_paths

run_preclaim_focused_suite() {
  local focused_output focused_summary
  [[ "${#focused_test_paths[@]}" -eq 30 ]] \
    || die "Preclaim focused-suite module ledger differs."
  [[ "${EXPECTED_FOCUSED_TEST_COUNT}" =~ ^[1-9][0-9]*$ ]] \
    || die "Preclaim focused-suite expected test count is not activated."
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

readonly RUN003_RECEIPT_COMMIT_EXTRACT_CODE='
import json
import re
import sys

def reject_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result

def reject_constant(value):
    raise ValueError("non-finite JSON constant")

payload = open(sys.argv[1], "rb").read()
text = payload.decode("ascii")
value = json.loads(
    text,
    object_pairs_hook=reject_duplicates,
    parse_constant=reject_constant,
)
canonical = (
    json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    + "\n"
).encode("ascii")
if payload != canonical or not isinstance(value, dict):
    raise ValueError("active receipt is not canonical")
if value.get("status") != "active-owner-authorized":
    raise ValueError("active receipt status differs")
bindings = value.get("bindings")
if not isinstance(bindings, dict):
    raise ValueError("active receipt bindings differ")
commits = [
    bindings.get("run003_governance_commit"),
    bindings.get("qualification_custody_commit"),
    bindings.get("activation_parent_commit"),
]
if not all(isinstance(item, str) and re.fullmatch("[0-9a-f]{40}", item) for item in commits):
    raise ValueError("active receipt commit binding differs")
print(*commits, sep="\n")
'

readonly RUN003_ACTIVE_RECEIPT_CUSTODY_CODE='
import hashlib
import json
from pathlib import Path
import re
import sys

def fail(message):
    raise RuntimeError(message)

def sha256(payload):
    return hashlib.sha256(payload).hexdigest()

def reject_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            fail("duplicate JSON key")
        result[key] = value
    return result

def reject_constant(value):
    fail("non-finite JSON constant")

def strict_json(payload):
    text = payload.decode("ascii")
    value = json.loads(
        text,
        object_pairs_hook=reject_duplicates,
        parse_constant=reject_constant,
    )
    canonical = (
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        + "\n"
    ).encode("ascii")
    if canonical != payload or not isinstance(value, dict):
        fail("JSON is not a canonical object")
    return value

def exact_binding(record, path, expected_relative):
    if set(record) != {"path", "bytes", "sha256"}:
        fail("artifact binding keyset differs")
    payload = path.read_bytes()
    expected = {
        "path": expected_relative,
        "bytes": len(payload),
        "sha256": sha256(payload),
    }
    if record != expected:
        fail("artifact binding differs: " + expected_relative)

receipt_path = Path(sys.argv[1])
fixture_path = Path(sys.argv[2])
gate_path = Path(sys.argv[3])
wrapper_path = Path(sys.argv[4])
qualification_path = Path(sys.argv[5])
closure_path = Path(sys.argv[6])
verifier_path = Path(sys.argv[7])
archive_path = Path(sys.argv[8])
source_commit, governance_commit, qualification_commit, activation_parent = sys.argv[9:13]

receipt_payload = receipt_path.read_bytes()
fixture_payload = fixture_path.read_bytes()
receipt = strict_json(receipt_payload)
fixture = strict_json(fixture_payload)
if set(receipt) != {
    "schema", "version", "status", "freeze_date_utc", "authority",
    "owner_approval", "claim_boundary", "bindings",
    "historical_inactive_amendment4", "terminal_predecessor",
    "execution_scope", "activation_requirements", "nonclaims",
}:
    fail("active receipt top-level keyset differs")
if receipt["schema"] != "waferqeq.m4-sparse-multicast-amendment-4-freeze":
    fail("active receipt schema differs")
if receipt["version"] != 1 or receipt["status"] != "active-owner-authorized":
    fail("active receipt status/version differs")
if not isinstance(receipt["freeze_date_utc"], str):
    fail("active receipt freeze date differs")
if not isinstance(receipt["owner_approval"], dict):
    fail("active receipt owner approval differs")

bindings = receipt["bindings"]
if set(bindings) != {
    "activation_parent_commit", "amendment_4", "amendment_source_commit",
    "amendment_source_tree", "attempt004_curated_terminal_archive",
    "attempt004_failure_closure", "attempt004_failure_verifier",
    "corrected_compile_auditor", "gate_e_archive", "governance_tests",
    "literal_symbol_fixture", "prior_run002_activation_repair_receipt",
    "qualification_custody_commit", "run003_activation_gate",
    "run003_governance_commit", "run003_preactivation_qualification",
    "run003_wrapper",
}:
    fail("active receipt binding keyset differs")
if bindings["amendment_source_commit"] != source_commit:
    fail("Amendment-4 source commit differs")
if bindings["amendment_source_tree"] != "14effb7865dc80c1912ac680e54fe5f66e9c461b":
    fail("Amendment-4 source tree differs")
if bindings["run003_governance_commit"] != governance_commit:
    fail("run003 governance commit differs")
if bindings["qualification_custody_commit"] != qualification_commit:
    fail("qualification custody commit differs")
if bindings["activation_parent_commit"] != activation_parent:
    fail("activation parent commit differs")
if activation_parent != qualification_commit:
    fail("activation parent is not the qualification commit")

exact_binding(
    bindings["run003_activation_gate"],
    gate_path,
    "experiments/006_cho105_sparse_wse/m4_run003_activation_gate.py",
)
exact_binding(
    bindings["run003_wrapper"],
    wrapper_path,
    "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run003.sh",
)
exact_binding(
    bindings["run003_preactivation_qualification"],
    qualification_path,
    "provenance/qualifications/m4_sparse_multicast_run003_preactivation_v1.json",
)

historical = receipt["historical_inactive_amendment4"]
if historical != {
    "path": "tests/fixtures/m4_sparse_multicast_amendment_4_freeze_inactive_v1.json",
    "bytes": 7557,
    "sha256": "54b1a973e3f073ef6bec85065d37fb263362549c9a029d66d3445c9eb687ed5e",
    "git_blob_oid": "31ee6e7cb9861117c7461859cab0612fa08233ec",
    "source_commit": governance_commit,
    "record": fixture,
}:
    fail("historical inactive Amendment-4 binding differs")
if len(fixture_payload) != 7557 or sha256(fixture_payload) != (
    "54b1a973e3f073ef6bec85065d37fb263362549c9a029d66d3445c9eb687ed5e"
):
    fail("inactive Amendment-4 fixture identity differs")

expected_external = {
    "attempt004_failure_closure": (
        closure_path,
        "m4_run002_g16_science_attempt004_compiled_tree_audit_failure_closure_v1.json",
        8029,
        "1b3db93cce02fc167ee6346a5b14c4d3bbc483320e41971fcc3f52057dc0c281",
    ),
    "attempt004_failure_verifier": (
        verifier_path,
        "verify_m4_run002_g16_science_attempt004_failure_closure_v1.py",
        16667,
        "8d15ea5476a1dcd1bba8fb807bbc13c30338ce4e8fd17ea8df3840bb8e7e6430",
    ),
    "attempt004_curated_terminal_archive": (
        archive_path,
        "m4-run002-g16-science-attempt004-evidence-v2.tar.gz",
        56867,
        "597ef73b2622f21046141893bc6205234373987ced3d8049894a06b37f9b7346",
    ),
}
for key, (path, name, expected_bytes, expected_sha256) in expected_external.items():
    record = bindings[key]
    if record != {
        "location_policy": "sibling-of-repository-root",
        "sibling_filename": name,
        "bytes": expected_bytes,
        "sha256": expected_sha256,
    }:
        fail("external evidence receipt binding differs: " + key)
    payload = path.read_bytes()
    if len(payload) != expected_bytes or sha256(payload) != expected_sha256:
        fail("external evidence live identity differs: " + key)

if bindings["prior_run002_activation_repair_receipt"] != {
    "path": "provenance/protocol_freezes/m4_sparse_multicast_run002_activation_repair_v1.json",
    "bytes": 10035,
    "sha256": "1b8add0aa570e02aa39a919b60687acc0d8eac86da700e83cc760ed3ffda3106",
    "consumed_historical_authority": True,
    "reactivation_allowed": False,
}:
    fail("prior run002 receipt binding differs")
if bindings["corrected_compile_auditor"] != {
    "path": "experiments/006_cho105_sparse_wse/m4_compiled_v2_audit.py",
    "bytes": 32333,
    "sha256": "b517344e5dcaa041740e36f5b2c5306572ba1793ba4d6aca97765a2bce9d712c",
    "before_bytes": 32289,
    "before_sha256": "a5bc0f1c027c2bada987f1456240ce505854e8e0fe287edd43130811385f05a6",
    "selector_replacements_exactly": 4,
    "reverse_normalization_reconstructs_before_bytes": True,
}:
    fail("corrected compile auditor binding differs")
if bindings["literal_symbol_fixture"] != {
    "path": "tests/fixtures/m4_compiled_task_symbols_gate_e_r2_rank0_v1.json",
    "bytes": 2810,
    "sha256": "c17cdf17df99beb9af7b1ed4cc0e373daf75257a5415acf2aa6d60301005ccab",
}:
    fail("literal symbol fixture binding differs")
if bindings["gate_e_archive"] != {
    "path": "evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz",
    "bytes": 30082067,
    "sha256": "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f",
    "sdk_sha256": "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a",
}:
    fail("Gate-E archive binding differs")

terminal = receipt["terminal_predecessor"]
if terminal != {
    "campaign_id": "m4-v2-run-002",
    "attempt": 4,
    "status": (
        "closed-postclaim-postcompile-compiled-tree-audit-symbol-selector-"
        "failure-no-scientific-result"
    ),
    "campaign_consumed": True,
    "machine_global_claim_consumed": True,
    "claim_or_compiled_tree_reuse_allowed": False,
}:
    fail("terminal predecessor differs")

scope = receipt["execution_scope"]
if scope.get("campaign_id") != "m4-v2-run-003":
    fail("active campaign identity differs")
if scope.get("machine_global_claim") != "/home/ubuntu/.waferqeq-m4-v2-run-003.claim":
    fail("active claim path differs")
if scope.get("results_root") != "results/m4-v2-run-003":
    fail("active results root differs")
for key in (
    "fresh_namespace_required", "fresh_campaign_root_required",
    "fresh_authoritative_compile_and_compiled_tree_required",
):
    if scope.get(key) is not True:
        fail("active freshness contract differs")
for key in (
    "attempt004_claim_or_compiled_tree_salvage_allowed",
    "attempt004_artifacts_promotable", "overwrite_allowed",
    "automatic_retry_authorized", "physical_wse3_execution_authorized",
):
    if scope.get(key) is not False:
        fail("active non-authority scope differs")
transport = scope.get("transport", {})
if transport.get("manual_connection_processes_maximum") != 1:
    fail("active transport connection bound differs")
if transport.get("wrapper_invocations_maximum") != 1:
    fail("active transport wrapper bound differs")
if transport.get("automatic_retry_authorized") is not False:
    fail("active transport retry authority differs")
if transport.get("within_attempt_retry_authorized") is not False:
    fail("active within-attempt retry authority differs")
if transport.get("preclaim_failure_consumes_transport_allowance") is not True:
    fail("active transport consumption semantics differ")
compile_scope = scope.get("compile", {})
if compile_scope.get("arch") != "wse3":
    fail("active compile architecture differs")
if compile_scope.get("layout") != (
    "experiments/006_cho105_sparse_wse/layout_m4_sparse_multicast_v2.csl"
):
    fail("active compile source differs")
if compile_scope.get("cslc_invocations_exactly") != 1:
    fail("active compiler invocation bound differs")
if compile_scope.get("compiled_tree_audit_invocations_exactly") != 1:
    fail("active compile-audit invocation bound differs")
if compile_scope.get("calibration_compile_authorized") is not False:
    fail("active calibration authority differs")
if compile_scope.get("automatic_retry_authorized") is not False:
    fail("active compile retry authority differs")

authority = receipt["authority"]
for key in (
    "owner_review_completed", "procedural_repair_bytes_frozen",
    "network_authorized", "compile_authorized", "execution_authorized",
    "materialization_authorized", "fabric_simulator_execution_authorized",
    "retained_timing_authorized", "outcome_access_authorized",
):
    if authority.get(key) is not True:
        fail("active owner authority differs")
for key in (
    "retry_authorized", "cleanup_authorized", "overwrite_authorized",
    "scope_expansion_authorized", "physical_wse3_execution_authorized",
    "production_readiness_claimed", "scientific_evidence_claimed",
):
    if authority.get(key) is not False:
        fail("active owner non-authority differs")

print("RUN003_ACTIVE_RECEIPT_CUSTODY_VERIFY_PASS")
'

verify_git_custody() {
  local activation_commit activation_parent blob digest governance_commit
  local parent_line qualification_commit result revision source_tree
  local receipt_commits=()
  local g_changes=() q_changes=() a_changes=()
  local expected_g_changes=(
    "${M4_AMENDMENT_4_FREEZE_RELATIVE}"
    "${M4_AMENDMENT_4_INACTIVE_FIXTURE_RELATIVE}"
    "${M4_AMENDMENT_4_INACTIVE_RECEIPT_TEST_RELATIVE}"
    "${M4_RUN003_GATE_RELATIVE}"
    "${M4_RUN003_GATE_TEST_RELATIVE}"
    "${M4_RUN003_POST_ACTIVATION_FOCUSED_SUITE_TEST_RELATIVE}"
    "${M4_RUN003_WRAPPER_RELATIVE}"
    "${M4_RUN003_WRAPPER_TEST_RELATIVE}"
  )

  mapfile -t receipt_commits < <(
    run_cs_python -I -B -c "${RUN003_RECEIPT_COMMIT_EXTRACT_CODE}" \
      "${repo_root}/${M4_AMENDMENT_4_FREEZE_RELATIVE}"
  ) || return 1
  [[ "${#receipt_commits[@]}" -eq 3 ]] || return 1
  governance_commit="${receipt_commits[0]}"
  qualification_commit="${receipt_commits[1]}"
  activation_parent="${receipt_commits[2]}"
  [[ "${activation_parent}" == "${qualification_commit}" ]] || return 1

  activation_commit="$(git -C "${repo_root}" rev-parse HEAD)" || return 1
  [[ "$(git -C "${repo_root}" rev-parse "${governance_commit}^")" == \
    "${AMENDMENT_4_SOURCE_COMMIT}" ]] || return 1
  [[ "$(git -C "${repo_root}" rev-parse "${qualification_commit}^")" == \
    "${governance_commit}" ]] || return 1
  [[ "$(git -C "${repo_root}" rev-parse "${activation_commit}^")" == \
    "${qualification_commit}" ]] || return 1
  for revision in \
    "${AMENDMENT_4_SOURCE_COMMIT}" \
    "${governance_commit}" \
    "${qualification_commit}" \
    "${activation_commit}"; do
    [[ "$(git -C "${repo_root}" rev-parse --verify "${revision}^{commit}")" == \
      "${revision}" ]] || return 1
    mapfile -t parent_line < <(
      git -C "${repo_root}" rev-list --parents -n 1 "${revision}"
    ) || return 1
    [[ "${#parent_line[@]}" -eq 1 ]] || return 1
    read -r -a parent_line <<< "${parent_line[0]}"
    [[ "${#parent_line[@]}" -eq 2 ]] || return 1
  done
  git -C "${repo_root}" merge-base --is-ancestor \
    "${AMENDMENT_4_SOURCE_COMMIT}" "${governance_commit}" || return 1
  git -C "${repo_root}" merge-base --is-ancestor \
    "${governance_commit}" HEAD || return 1
  source_tree="$(git -C "${repo_root}" rev-parse \
    "${AMENDMENT_4_SOURCE_COMMIT}^{tree}")" || return 1
  [[ "${source_tree}" == "${AMENDMENT_4_SOURCE_TREE}" ]] || return 1

  mapfile -t g_changes < <(
    git -C "${repo_root}" diff-tree --no-commit-id --name-only -r \
      "${governance_commit}" | sort
  ) || return 1
  mapfile -t expected_g_changes < <(printf '%s\n' "${expected_g_changes[@]}" | sort)
  [[ "${g_changes[*]}" == "${expected_g_changes[*]}" ]] || return 1
  mapfile -t q_changes < <(
    git -C "${repo_root}" diff-tree --no-commit-id --name-only -r \
      "${qualification_commit}"
  ) || return 1
  [[ "${#q_changes[@]}" -eq 1 ]] \
    && [[ "${q_changes[0]}" == "${M4_RUN003_PREACTIVATION_QUALIFICATION_RELATIVE}" ]] \
    || return 1
  mapfile -t a_changes < <(
    git -C "${repo_root}" diff-tree --no-commit-id --name-only -r \
      "${activation_commit}"
  ) || return 1
  [[ "${#a_changes[@]}" -eq 1 ]] \
    && [[ "${a_changes[0]}" == "${M4_AMENDMENT_4_FREEZE_RELATIVE}" ]] \
    || return 1

  for revision in "${governance_commit}" "${qualification_commit}"; do
    for path in \
      "${M4_AMENDMENT_4_FREEZE_RELATIVE}" \
      "${M4_AMENDMENT_4_INACTIVE_FIXTURE_RELATIVE}"; do
      blob="$(git -C "${repo_root}" rev-parse "${revision}:${path}")" \
        || return 1
      [[ "${blob}" == "${INACTIVE_AMENDMENT_4_RECEIPT_GIT_BLOB}" ]] \
        || return 1
      [[ "$(git -C "${repo_root}" cat-file -s "${blob}")" -eq \
        "${INACTIVE_AMENDMENT_4_RECEIPT_BYTES}" ]] || return 1
      digest="$(git -C "${repo_root}" cat-file blob "${blob}" | sha256sum)" \
        || return 1
      [[ "${digest%% *}" == "${INACTIVE_AMENDMENT_4_RECEIPT_SHA256}" ]] \
        || return 1
    done
  done
  blob="$(git -C "${repo_root}" rev-parse \
    "HEAD:${M4_AMENDMENT_4_INACTIVE_FIXTURE_RELATIVE}")" || return 1
  [[ "${blob}" == "${INACTIVE_AMENDMENT_4_RECEIPT_GIT_BLOB}" ]] || return 1
  cmp -s -- \
    "${repo_root}/${M4_AMENDMENT_4_INACTIVE_FIXTURE_RELATIVE}" \
    <(git -C "${repo_root}" cat-file blob "${blob}") || return 1

  result="$(run_cs_python -I -B -c "${RUN003_ACTIVE_RECEIPT_CUSTODY_CODE}" \
    "${repo_root}/${M4_AMENDMENT_4_FREEZE_RELATIVE}" \
    "${repo_root}/${M4_AMENDMENT_4_INACTIVE_FIXTURE_RELATIVE}" \
    "${repo_root}/${M4_RUN003_GATE_RELATIVE}" \
    "${repo_root}/${M4_RUN003_WRAPPER_RELATIVE}" \
    "${repo_root}/${M4_RUN003_PREACTIVATION_QUALIFICATION_RELATIVE}" \
    "${RUN002_TERMINAL_CLOSURE_PATH}" \
    "${RUN002_TERMINAL_VERIFIER_PATH}" \
    "${RUN002_TERMINAL_ARCHIVE_PATH}" \
    "${AMENDMENT_4_SOURCE_COMMIT}" \
    "${governance_commit}" \
    "${qualification_commit}" \
    "${activation_parent}")" || return 1
  [[ "${result}" == "RUN003_ACTIVE_RECEIPT_CUSTODY_VERIFY_PASS" ]] || return 1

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
      *commands_m4_sparse_multicast_run003.sh*)
        matched_class="run003-wrapper" ;;
      *commands_m4_sparse_multicast_run002.sh*)
        matched_class="run002-wrapper" ;;
      *commands_m4_sparse_multicast.sh*)
        matched_class="legacy-m4-wrapper" ;;
      *m4_run003_activation_gate.py*)
        matched_class="run003-activation-gate" ;;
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
      || die "Conflicting live process before run-003 claim: pid=${pid}, ppid=${ppid}, class=${matched_class}."
  done <<< "${census}"

  LIVE_PROCESS_CENSUS_UTC="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  LIVE_PROCESS_CENSUS_RECORD="$(printf '%s\n' \
    'schema=waferqeq.m4-run003-live-process-guard-v1' \
    'observation_scope=point-in-time-immediately-before-atomic-run003-claim' \
    "observed_utc=${LIVE_PROCESS_CENSUS_UTC}" \
    'inspection_argv=ps|-ww|-eo|pid=,ppid=,args=' \
    'fail_closed=true' \
    "current_wrapper_pid=$$" \
    "direct_parent_pid=${PPID}" \
    'exempt_process_scope=current-wrapper-pid-and-direct-parent-pid-only' \
    'rejected_process_classes=run003-wrapper;run002-wrapper;legacy-m4-wrapper;run003-activation-gate;run002-activation-gate;m4-runner;cslc;cs-python;sdk-debug-shell;cerebras-sdk-sif;cerebras-simulator;apptainer' \
    'matched_processes=0' \
    'future_or_global_nonexecution_claim=false')"
}

verify_run003_claim() {
  local members=()
  local member mode
  [[ -d "${ONE_SHOT_CLAIM_PATH}" && ! -L "${ONE_SHOT_CLAIM_PATH}" ]] \
    || die "The run-003 machine-global claim is missing or unsafe."
  [[ "$(stat -c '%a' -- "${ONE_SHOT_CLAIM_PATH}")" == "500" ]] \
    || die "The run-003 claim-directory mode differs."
  mapfile -t members < <(
    find "${ONE_SHOT_CLAIM_PATH}" -mindepth 1 -maxdepth 1 -printf '%f\n' | sort
  )
  [[ "${#members[@]}" -eq 3 ]] \
    && [[ "${members[0]}" == "activation-gate-initial.json" ]] \
    && [[ "${members[1]}" == "claim.txt" ]] \
    && [[ "${members[2]}" == "live-process-census.txt" ]] \
    || die "The run-003 claim namespace differs."
  for member in "${members[@]}"; do
    [[ -f "${ONE_SHOT_CLAIM_PATH}/${member}" \
      && ! -L "${ONE_SHOT_CLAIM_PATH}/${member}" ]] \
      || die "A run-003 claim member is missing or unsafe: ${member}"
    mode="$(stat -c '%a' -- "${ONE_SHOT_CLAIM_PATH}/${member}")"
    [[ "${mode}" == "400" ]] \
      || die "A run-003 claim-member mode differs: ${member}"
  done
  cmp -s -- <(printf '%s\n' "${INITIAL_ACTIVATION_GATE_JSON}") \
    "${ONE_SHOT_CLAIM_PATH}/activation-gate-initial.json" \
    || die "The run-003 claim gate record differs."
  cmp -s -- <(printf '%s\n' \
    "campaign_id=m4-v2-run-003" \
    "claimed_utc=${RUN003_CLAIMED_UTC}" \
    "repository_head=${RUN003_REPOSITORY_HEAD}" \
    "receipt_sha256=${RUN003_RECEIPT_SHA256}") \
    "${ONE_SHOT_CLAIM_PATH}/claim.txt" \
    || die "The run-003 claim text differs."
  cmp -s -- <(printf '%s\n' "${LIVE_PROCESS_CENSUS_RECORD}") \
    "${ONE_SHOT_CLAIM_PATH}/live-process-census.txt" \
    || die "The run-003 point-in-time process-census record differs."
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
  "${M4_AMENDMENT_4_RELATIVE}"
  "${M4_AMENDMENT_4_FREEZE_RELATIVE}"
  "${M4_AMENDMENT_4_INACTIVE_FIXTURE_RELATIVE}"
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
  "${M4_RUN003_GATE_RELATIVE}"
  "${M4_RUN003_WRAPPER_RELATIVE}"
  "${M4_RUN003_PREACTIVATION_QUALIFICATION_RELATIVE}"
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
  "tests/test_experiment006_m4_preregistration_amendment_4.py"
  "${M4_AMENDMENT_4_INACTIVE_RECEIPT_TEST_RELATIVE}"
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
  "${M4_RUN003_GATE_TEST_RELATIVE}"
  "${M4_RUN003_WRAPPER_TEST_RELATIVE}"
  "${M4_RUN003_POST_ACTIVATION_FOCUSED_SUITE_TEST_RELATIVE}"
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
campaign_request="results/m4-v2-run-003"
campaign_root="$(canonical_new_path "${campaign_request}" "${repo_root}" "campaign root")"
results_root="$(realpath -m -- "${repo_root}/results")"
case "${campaign_root}" in
  "${results_root}/"*) ;;
  *) die "Campaign root must be a new child of ${results_root}." ;;
esac
reject_overlap "dataset" "${dataset_path}" "campaign" "${campaign_root}"
readonly campaign_request campaign_root results_root

verify_fresh_run003_namespaces() {
  [[ ! -e "${ONE_SHOT_CLAIM_PATH}" && ! -L "${ONE_SHOT_CLAIM_PATH}" ]] \
    || die "The M4 v2 run-003 one-shot claim is already consumed."
  [[ ! -e "${campaign_root}" && ! -L "${campaign_root}" ]] \
    || die "The M4 v2 run-003 results namespace is already consumed."
}

verify_preclaim_static_inputs
verify_fresh_run003_namespaces

INITIAL_ACTIVATION_GATE_RESULT="$("${activation_gate_argv[@]}")" \
  || die "M4 Amendment-4 receipt is not owner-authorized for run-003."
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
RUN003_REPOSITORY_HEAD="$(git -C "${repo_root}" rev-parse HEAD)"
RUN003_RECEIPT_SHA256="$(
  sha256sum -- \
    "${repo_root}/${M4_AMENDMENT_4_FREEZE_RELATIVE}" \
    | cut -d' ' -f1
)"
GATE_RECEIPT_SHA256="$(
  run_cs_python -I -B -c \
    'import json,sys; value=json.loads(sys.argv[1]); print(value["receipt_sha256"])' \
    "${INITIAL_ACTIVATION_GATE_JSON}"
)" || die "Could not parse the activation-gate receipt binding."
[[ "${GATE_RECEIPT_SHA256}" == "${RUN003_RECEIPT_SHA256}" ]] \
  || die "Activation-gate and claim receipt bindings differ."
readonly RUN003_REPOSITORY_HEAD RUN003_RECEIPT_SHA256 GATE_RECEIPT_SHA256

# This process census is the final external observation before the irreversible
# machine-global claim. Only shell-builtin namespace guards may follow it.
verify_no_relevant_live_processes
readonly LIVE_PROCESS_CENSUS_UTC LIVE_PROCESS_CENSUS_RECORD
verify_fresh_run003_namespaces
mkdir -- "${ONE_SHOT_CLAIM_PATH}" \
  || die "Could not atomically create the M4 v2 run-003 claim."
RUN003_CLAIMED_UTC="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
readonly RUN003_CLAIMED_UTC
printf '%s\n' "${INITIAL_ACTIVATION_GATE_JSON}" \
  > "${ONE_SHOT_CLAIM_PATH}/activation-gate-initial.json"
printf '%s\n' \
  "campaign_id=m4-v2-run-003" \
  "claimed_utc=${RUN003_CLAIMED_UTC}" \
  "repository_head=${RUN003_REPOSITORY_HEAD}" \
  "receipt_sha256=${RUN003_RECEIPT_SHA256}" \
  > "${ONE_SHOT_CLAIM_PATH}/claim.txt"
printf '%s\n' "${LIVE_PROCESS_CENSUS_RECORD}" \
  > "${ONE_SHOT_CLAIM_PATH}/live-process-census.txt"
chmod 0400 -- \
  "${ONE_SHOT_CLAIM_PATH}/activation-gate-initial.json" \
  "${ONE_SHOT_CLAIM_PATH}/claim.txt" \
  "${ONE_SHOT_CLAIM_PATH}/live-process-census.txt"
chmod 0500 -- "${ONE_SHOT_CLAIM_PATH}"
verify_run003_claim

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
  verify_prior_run002_terminal
  verify_run003_claim
  for claim_member in \
    activation-gate-initial.json \
    claim.txt \
    live-process-census.txt; do
    case "${claim_member}" in
      activation-gate-initial.json) record_name="activation-gate-initial.json" ;;
      claim.txt) record_name="one-shot-claim.txt" ;;
      live-process-census.txt) record_name="live-process-census.txt" ;;
      *) die "Internal run-003 claim-member map differs." ;;
    esac
    cmp -s -- "${ONE_SHOT_CLAIM_PATH}/${claim_member}" \
      "${campaign_root}/records/${record_name}" \
      || die "A run-003 campaign claim-record copy differs: ${record_name}"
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
        "${RUN002_CLAIM_PATH}/activation-gate-initial.json" \
        "${RUN002_CLAIM_PATH}/claim.txt" \
        "${RUN002_CLAIM_PATH}/live-process-census.txt" \
        "${RUN002_TERMINAL_CLOSURE_PATH}" \
        "${RUN002_TERMINAL_VERIFIER_PATH}" \
        "${RUN002_TERMINAL_ARCHIVE_PATH}" \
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
verify_prior_run002_terminal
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
    find "${RUN002_CLAIM_PATH}" -maxdepth 1 \
      -printf '%p\t%y\t%s\t%l\0'
    find \
      "${RUN002_TERMINAL_CLOSURE_PATH}" \
      "${RUN002_TERMINAL_VERIFIER_PATH}" \
      "${RUN002_TERMINAL_ARCHIVE_PATH}" \
      -maxdepth 0 -printf '%p\t%y\t%s\t%l\0'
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
      "${RUN002_CLAIM_PATH}/activation-gate-initial.json" \
      "${RUN002_CLAIM_PATH}/claim.txt" \
      "${RUN002_CLAIM_PATH}/live-process-census.txt" \
      "${RUN002_TERMINAL_CLOSURE_PATH}" \
      "${RUN002_TERMINAL_VERIFIER_PATH}" \
      "${RUN002_TERMINAL_ARCHIVE_PATH}" \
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
  cmp -s -- "${repo_root}/${M4_AMENDMENT_4_RELATIVE}" \
    "${invocation_root}/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_4.md" \
    || die "Invocation Amendment 4 copy changed."
  cmp -s -- "${repo_root}/${M4_AMENDMENT_4_FREEZE_RELATIVE}" \
    "${invocation_root}/M4_AMENDMENT_4_ACTIVE_RECEIPT.json" \
    || die "Invocation active Amendment-4 receipt copy changed."
  cmp -s -- "${repo_root}/${M4_AMENDMENT_4_INACTIVE_FIXTURE_RELATIVE}" \
    "${invocation_root}/M4_AMENDMENT_4_INACTIVE_FIXTURE.json" \
    || die "Invocation inactive Amendment-4 fixture copy changed."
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
  cmp -s -- "${repo_root}/${M4_RUN003_PREACTIVATION_QUALIFICATION_RELATIVE}" \
    "${invocation_root}/M4_RUN003_PREACTIVATION_QUALIFICATION.json" \
    || die "Invocation run-003 preactivation qualification copy changed."
  cmp -s -- "${repo_root}/${M4_RUN003_GATE_RELATIVE}" \
    "${invocation_root}/M4_RUN003_ACTIVATION_GATE.py" \
    || die "Invocation run-003 activation-gate copy changed."
  cmp -s -- "${repo_root}/${M4_RUN003_WRAPPER_RELATIVE}" \
    "${invocation_root}/COMMANDS_M4_SPARSE_MULTICAST_RUN003.sh" \
    || die "Invocation run-003 wrapper copy changed."
  cmp -s -- "${repo_root}/${M4_AMENDMENT_4_INACTIVE_RECEIPT_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_AMENDMENT_4_INACTIVE_RECEIPT.py" \
    || die "Invocation Amendment-4 receipt regression copy changed."
  cmp -s -- "${repo_root}/${M4_RUN003_GATE_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN003_ACTIVATION_GATE.py" \
    || die "Invocation run-003 gate regression copy changed."
  cmp -s -- "${repo_root}/${M4_RUN003_WRAPPER_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN003_WRAPPER.py" \
    || die "Invocation run-003 wrapper regression copy changed."
  cmp -s -- "${repo_root}/${M4_RUN003_POST_ACTIVATION_FOCUSED_SUITE_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN003_POST_ACTIVATION_FOCUSED_SUITE.py" \
    || die "Invocation run-003 post-activation regression copy changed."
  cmp -s -- <(printf '%s\n' \
    "${RUN002_TERMINAL_CLOSURE_SHA256}  ${RUN002_TERMINAL_CLOSURE_NAME}" \
    "${RUN002_TERMINAL_VERIFIER_SHA256}  ${RUN002_TERMINAL_VERIFIER_NAME}" \
    "${RUN002_TERMINAL_ARCHIVE_SHA256}  ${RUN002_TERMINAL_ARCHIVE_NAME}") \
    "${invocation_root}/RUN002_ATTEMPT004_TERMINAL_EVIDENCE.sha256" \
    || die "Invocation terminal run-002 evidence binding changed."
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
  cp -- "${repo_root}/${M4_AMENDMENT_4_RELATIVE}" \
    "${invocation_root}/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_4.md"
  cp -- "${repo_root}/${M4_AMENDMENT_4_FREEZE_RELATIVE}" \
    "${invocation_root}/M4_AMENDMENT_4_ACTIVE_RECEIPT.json"
  cp -- "${repo_root}/${M4_AMENDMENT_4_INACTIVE_FIXTURE_RELATIVE}" \
    "${invocation_root}/M4_AMENDMENT_4_INACTIVE_FIXTURE.json"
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
  cp -- "${repo_root}/${M4_RUN003_PREACTIVATION_QUALIFICATION_RELATIVE}" \
    "${invocation_root}/M4_RUN003_PREACTIVATION_QUALIFICATION.json"
  cp -- "${repo_root}/${M4_RUN003_GATE_RELATIVE}" \
    "${invocation_root}/M4_RUN003_ACTIVATION_GATE.py"
  cp -- "${repo_root}/${M4_RUN003_WRAPPER_RELATIVE}" \
    "${invocation_root}/COMMANDS_M4_SPARSE_MULTICAST_RUN003.sh"
  cp -- "${repo_root}/${M4_AMENDMENT_4_INACTIVE_RECEIPT_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_AMENDMENT_4_INACTIVE_RECEIPT.py"
  cp -- "${repo_root}/${M4_RUN003_GATE_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN003_ACTIVATION_GATE.py"
  cp -- "${repo_root}/${M4_RUN003_WRAPPER_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN003_WRAPPER.py"
  cp -- "${repo_root}/${M4_RUN003_POST_ACTIVATION_FOCUSED_SUITE_TEST_RELATIVE}" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN003_POST_ACTIVATION_FOCUSED_SUITE.py"
  printf '%s\n' \
    "${RUN002_TERMINAL_CLOSURE_SHA256}  ${RUN002_TERMINAL_CLOSURE_NAME}" \
    "${RUN002_TERMINAL_VERIFIER_SHA256}  ${RUN002_TERMINAL_VERIFIER_NAME}" \
    "${RUN002_TERMINAL_ARCHIVE_SHA256}  ${RUN002_TERMINAL_ARCHIVE_NAME}" \
    > "${invocation_root}/RUN002_ATTEMPT004_TERMINAL_EVIDENCE.sha256"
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
    "${invocation_root}/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_4.md" \
    "${invocation_root}/M4_AMENDMENT_4_ACTIVE_RECEIPT.json" \
    "${invocation_root}/M4_AMENDMENT_4_INACTIVE_FIXTURE.json" \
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
    "${invocation_root}/M4_RUN003_PREACTIVATION_QUALIFICATION.json" \
    "${invocation_root}/M4_RUN003_ACTIVATION_GATE.py" \
    "${invocation_root}/COMMANDS_M4_SPARSE_MULTICAST_RUN003.sh" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_AMENDMENT_4_INACTIVE_RECEIPT.py" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN003_ACTIVATION_GATE.py" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN003_WRAPPER.py" \
    "${invocation_root}/TEST_EXPERIMENT006_M4_RUN003_POST_ACTIVATION_FOCUSED_SUITE.py" \
    "${invocation_root}/RUN002_ATTEMPT004_TERMINAL_EVIDENCE.sha256" \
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
