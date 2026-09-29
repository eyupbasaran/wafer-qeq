#!/bin/bash

# Compiler-free Q7 attempt-011 qualification for the exact G14 governance commit.
# This script must never invoke the run-002 wrapper, cslc, sdk_debug_shell,
# a Cerebras simulator/runtime, timing, or physical WSE-3 execution.
# REQUIRED LAUNCH PREFIX (no substitutions):
# /usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin /usr/bin/bash --noprofile --norc

set -Eeuo pipefail
set -o noclobber
umask 077

if [[ -n "$(declare -F)" ]]; then
  builtin printf '%s\n' 'QUALIFICATION_ERROR: Imported shell functions are forbidden.' >&2
  exit 2
fi

die() {
  printf 'QUALIFICATION_ERROR: %s\n' "$*" >&2
  exit 1
}

usage() {
  printf 'usage: %s <absolute-builder-path> <expected-builder-sha256> <expected-builder-bytes>\n' "$0" >&2
  printf 'required prefix: /usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin /usr/bin/bash --noprofile --norc\n' >&2
  exit 64
}

[[ "$#" -eq 3 ]] || usage
[[ "${IFS}" == $' \t\n' ]] || die 'Initial IFS differs from the frozen shell contract.'
[[ "${HOME-}" == '/home/ubuntu' ]] || die 'Initial HOME differs from the frozen env-i contract.'
[[ "${USER-}" == 'ubuntu' ]] || die 'Initial USER differs from the frozen env-i contract.'
[[ "${LOGNAME-}" == 'ubuntu' ]] || die 'Initial LOGNAME differs from the frozen env-i contract.'
[[ "${PATH-}" == '/usr/bin:/bin' ]] || die 'Initial PATH differs from the frozen env-i contract.'

for inherited_name in \
  BASH_ENV ENV CDPATH GLOBIGNORE \
  PYTHONPATH PYTHONHOME PYTHONSTARTUP PYTHONINSPECT PYTHONUSERBASE \
  PYTHONOPTIMIZE PYTEST_ADDOPTS PYTEST_PLUGINS \
  PYTEST_DISABLE_PLUGIN_AUTOLOAD \
  GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY \
  GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_CONFIG_SYSTEM GIT_CONFIG_GLOBAL \
  GIT_CONFIG_NOSYSTEM GIT_CONFIG_COUNT GIT_CONFIG_PARAMETERS \
  GIT_EXEC_PATH GIT_COMMON_DIR GIT_TEMPLATE_DIR GIT_GRAFT_FILE \
  GIT_SHALLOW_FILE GIT_ALLOW_PROTOCOL GIT_TERMINAL_PROMPT \
  LD_PRELOAD LD_LIBRARY_PATH LD_AUDIT; do
  [[ ! -v "${inherited_name}" ]] \
    || die "Refusing inherited environment variable: ${inherited_name}"
done
while IFS= read -r inherited_name; do
  case "${inherited_name}" in
    APPTAINER*|SINGULARITY*|BASH_FUNC_*|GIT_*|PYTHON*|PYTEST*|LD_*|SHELLOPTS|BASHOPTS|BASH_XTRACEFD|PS4|PROMPT_COMMAND)
      die "Refusing inherited environment variable: ${inherited_name}" ;;
  esac
done < <(compgen -e)

readonly PATH='/usr/bin:/bin'
readonly LC_ALL='C'
readonly LANG='C'
export PATH LC_ALL LANG
export PYTHONDONTWRITEBYTECODE=1
export PYTHONNOUSERSITE=1
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
export GIT_CONFIG_NOSYSTEM=1
export GIT_CONFIG_GLOBAL=/dev/null
export GIT_ALLOW_PROTOCOL=file
export GIT_TERMINAL_PROMPT=0
export GIT_OPTIONAL_LOCKS=0

readonly F='c24ec9955f330a81c912a9005d00d938fe83898a'
readonly R='aac03152703fc91c3d9af7e5cb2ff291289f10a6'
readonly G3='33deff448d313e99e7e443aa8ea8cdb60d823c2a'
readonly G4='508d5e5b5cc7264e90717f93d4123779162a56e9'
readonly G4R='3d3a78f4c6442e4e9c3479360d0d942b81941041'
readonly G5='98b8805bd69ecd588287b9cb98d563383a1f245a'
readonly G6='72a56bd5a3769204818ae01c756d0da516e59c04'
readonly G7='75a03b23d26fa5cbd401eac94be3d6c846bbe579'
readonly G8='77131ff68d2aa59c7b2532a6c7e20fc645f5867e'
readonly G8_TREE='903743767c5c89b113dac04d3abdcad411bacbc3'
readonly G9='dc5edbaebec3151d7119dafee37e8c8fcf335d0f'
readonly G9_TREE='89e3ebad092b509197b215990c93182b3f744f03'
readonly G10='9c9208687b6f377d855f7837e2ad085b07461769'
readonly G10_TREE='ca6685817ce2ba527221c1241eeaca5e53fc3f2b'
readonly Q6='94c00328a26a76a4ec13343b7e7492a39ca18208'
readonly Q6_TREE='fb56d56538cf221dc2e8c9af18aac7707d9098ba'
readonly A='128bb33412f4cc786632f992ce5e0edcda8d742d'
readonly A_TREE='080db3ad22bb2f9af8aebe58a4beda7b8644ce8b'
readonly G11='46a24df40d176eef849b004d0426399073ddb784'
readonly G11_TREE='9149fcb9cf515e478b255a7f848991e97d71522b'
readonly G12='4082134d8c6b6a0137ae0dfb898d2bf026eb7d5e'
readonly G12_TREE='b5205b43444c042836e550c5dd0378aaaa954ea5'
readonly G13='63b7b66052e047fbe867e852560dc030b9d99f19'
readonly G13_TREE='8812358521583a564222f47cc2614fce0b659ae8'
readonly G14='dcddfd803a2a4a79b2e5f34eba4057dc243fb36f'
readonly G14_TREE='3880bea4697b3eee88aec33a632a01f5bc4544aa'
readonly RUN001_ACTIVATION='478a8079a58af174afd9df70656c5badb7a4f3de'
readonly BRANCH='agent/m4-sparse-multicast-v2'
readonly REMOTE='https://github.com/eyupbasaran/wafer-qeq.git'
readonly EXPECTED_PRIVATE_IPV4='172.31.47.234'
readonly EXPECTED_UNLAUNCHED_ATTEMPT010_ABSENCE_SHA256='efc0231a7a22558db677da41d72136c6bf46c9859547925ac2e63f92c984d3a4'

readonly PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-011'
readonly QUALIFIER_NAME='m4-run002-q7-qualify-dcddfd803a2a-attempt-011-v7.sh'
readonly BUILDER_NAME='m4-run002-q7-build-dcddfd803a2a-v7.py'
readonly BUNDLE="${PACKAGE}/wafer-qeq-m4-g14-dcddfd803a2a.bundle"
readonly BUNDLE_NAME='wafer-qeq-m4-g14-dcddfd803a2a.bundle'
readonly EXPECTED_BUNDLE_SHA256='8fdda32a892dfd06c0f888cc1b852b6cd8506949d509f073d31c2623c21aabf3'
readonly EXPECTED_BUNDLE_BYTES='3698059'
readonly PRIOR_G12_BUNDLE='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b.bundle'
readonly ATTEMPT002_PACKAGE_CLOSURE="${PACKAGE}/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json"
readonly ATTEMPT002_PACKAGE_VERIFIER_V2="${PACKAGE}/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py"
readonly ATTEMPT003_PACKAGE_CLOSURE="${PACKAGE}/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json"
readonly ATTEMPT003_PACKAGE_VERIFIER="${PACKAGE}/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py"
readonly ATTEMPT004_PACKAGE_CLOSURE="${PACKAGE}/m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json"
readonly ATTEMPT004_PACKAGE_VERIFIER="${PACKAGE}/verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py"
readonly ATTEMPT005_PACKAGE_CLOSURE="${PACKAGE}/m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json"
readonly ATTEMPT005_PACKAGE_VERIFIER="${PACKAGE}/verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py"
readonly ATTEMPT006_PACKAGE_CLOSURE="${PACKAGE}/m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json"
readonly ATTEMPT006_PACKAGE_VERIFIER="${PACKAGE}/verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py"
readonly ATTEMPT008_PACKAGE_CLOSURE="${PACKAGE}/m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure_v1.json"
readonly ATTEMPT008_PACKAGE_VERIFIER="${PACKAGE}/verify_m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure.py"
readonly ATTEMPT009_PACKAGE_CLOSURE="${PACKAGE}/m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure_v1.json"
readonly ATTEMPT009_PACKAGE_VERIFIER="${PACKAGE}/verify_m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure.py"
readonly PRIOR_ATTEMPT002_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-3d3a78f4-attempt-002'
readonly PRIOR_ATTEMPT002_QUALIFIER='/home/ubuntu/wafer-qeq-m4-q4-package-3d3a78f4-attempt-002/m4-run002-q4-qualify-3d3a78f4-attempt-002-v2.sh'
readonly ATTEMPT001_FAILURE_CLOSURE='/home/ubuntu/wafer-qeq-m4-q4-package-3d3a78f4-attempt-002/wafer-qeq-m4-q4-attempt001-failure-closure-v1.json'
readonly ATTEMPT001_FAILURE_VERIFIER='/home/ubuntu/wafer-qeq-m4-q4-package-3d3a78f4-attempt-002/verify-wafer-qeq-m4-q4-attempt001-failure-closure-v1.py'
readonly PRIOR_ATTEMPT001_ROOT='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4'
readonly PRIOR_ATTEMPT001_SCRATCH='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-scratch'
readonly PRIOR_ATTEMPT002_ROOT='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-attempt-002'
readonly PRIOR_ATTEMPT002_SCRATCH='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-attempt-002-scratch'
readonly PRIOR_UNBOUND_CONTROL='/home/ubuntu/waferqeq-q4-unbound-control-3d3a78f4.txt'
readonly PRIOR_ATTEMPT003_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-98b8805b-attempt-003'
readonly PRIOR_ATTEMPT003_QUALIFIER='/home/ubuntu/wafer-qeq-m4-q4-package-98b8805b-attempt-003/m4-run002-q4-qualify-98b8805b-attempt-003.sh'
readonly PRIOR_ATTEMPT003_BUILDER='/home/ubuntu/wafer-qeq-m4-q4-package-98b8805b-attempt-003/m4-run002-q4-build-98b8805b-v4.py'
readonly PRIOR_ATTEMPT003_PACKAGE_CLOSURE='/home/ubuntu/wafer-qeq-m4-q4-package-98b8805b-attempt-003/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json'
readonly PRIOR_ATTEMPT003_PACKAGE_VERIFIER='/home/ubuntu/wafer-qeq-m4-q4-package-98b8805b-attempt-003/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py'
readonly PRIOR_ATTEMPT003_ROOT='/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003'
readonly PRIOR_ATTEMPT003_EVIDENCE='/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003/results/m4-run002-q4-preactivation-98b8805b-attempt-003'
readonly PRIOR_ATTEMPT003_SCRATCH='/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003-scratch'
readonly PRIOR_ATTEMPT003_UNBOUND_CONTROL='/home/ubuntu/waferqeq-q4-unbound-control-98b8805b-attempt-003.txt'
readonly PRIOR_ATTEMPT004_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-72a56bd5-attempt-004'
readonly PRIOR_ATTEMPT004_QUALIFIER="${PRIOR_ATTEMPT004_PACKAGE}/m4-run002-q4-qualify-72a56bd5-attempt-004.sh"
readonly PRIOR_ATTEMPT004_BUILDER="${PRIOR_ATTEMPT004_PACKAGE}/m4-run002-q4-build-72a56bd5-v5.py"
readonly PRIOR_ATTEMPT004_ROOT='/home/ubuntu/wafer-qeq-m4-g6-72a56bd5-q4-attempt-004'
readonly PRIOR_ATTEMPT004_EVIDENCE="${PRIOR_ATTEMPT004_ROOT}/results/m4-run002-q4-preactivation-72a56bd5-attempt-004"
readonly PRIOR_ATTEMPT004_SCRATCH='/home/ubuntu/wafer-qeq-m4-g6-72a56bd5-q4-attempt-004-scratch'
readonly PRIOR_ATTEMPT004_UNBOUND_CONTROL='/home/ubuntu/waferqeq-q4-unbound-control-72a56bd5-attempt-004.txt'
readonly PRIOR_ATTEMPT005_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-75a03b23-attempt-005'
readonly PRIOR_ATTEMPT005_QUALIFIER="${PRIOR_ATTEMPT005_PACKAGE}/m4-run002-q4-qualify-75a03b23-attempt-005-v2.sh"
readonly PRIOR_ATTEMPT005_BUILDER="${PRIOR_ATTEMPT005_PACKAGE}/m4-run002-q4-build-75a03b23-v6.py"
readonly PRIOR_ATTEMPT005_ROOT='/home/ubuntu/wafer-qeq-m4-g7-75a03b23-q4-attempt-005'
readonly PRIOR_ATTEMPT005_EVIDENCE="${PRIOR_ATTEMPT005_ROOT}/results/m4-run002-q4-preactivation-75a03b23-attempt-005"
readonly PRIOR_ATTEMPT005_SCRATCH='/home/ubuntu/wafer-qeq-m4-g7-75a03b23-q4-attempt-005-scratch'
readonly PRIOR_ATTEMPT005_UNBOUND_CONTROL='/home/ubuntu/waferqeq-q4-unbound-control-75a03b23-attempt-005.txt'
readonly PRIOR_ATTEMPT006_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-77131ff6-attempt-006'
readonly PRIOR_ATTEMPT006_QUALIFIER="${PRIOR_ATTEMPT006_PACKAGE}/m4-run002-q4-qualify-77131ff6-attempt-006.sh"
readonly PRIOR_ATTEMPT006_BUILDER="${PRIOR_ATTEMPT006_PACKAGE}/m4-run002-q4-build-77131ff6-v7.py"
readonly PRIOR_ATTEMPT006_ROOT='/home/ubuntu/wafer-qeq-m4-g8-77131ff6-q4-attempt-006'
readonly PRIOR_ATTEMPT006_EVIDENCE="${PRIOR_ATTEMPT006_ROOT}/results/m4-run002-q4-preactivation-77131ff6-attempt-006"
readonly PRIOR_ATTEMPT006_SCRATCH='/home/ubuntu/wafer-qeq-m4-g8-77131ff6-q4-attempt-006-scratch'
readonly PRIOR_ATTEMPT006_UNBOUND_CONTROL='/home/ubuntu/waferqeq-q4-unbound-control-77131ff6-attempt-006.txt'
readonly SUPERSEDED_ATTEMPT007_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-dc5edbae-attempt-007'
readonly SUPERSEDED_ATTEMPT007_ROOT='/home/ubuntu/wafer-qeq-m4-g9-dc5edbae-q4-attempt-007'
readonly SUPERSEDED_ATTEMPT007_SCRATCH='/home/ubuntu/wafer-qeq-m4-g9-dc5edbae-q4-attempt-007-scratch'
readonly SUPERSEDED_ATTEMPT007_UNBOUND_CONTROL='/home/ubuntu/waferqeq-q4-unbound-control-dc5edbae-attempt-007.txt'
readonly ABANDONED_G11_ATTEMPT008_PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-46a24df4-attempt-008'
readonly ABANDONED_G11_ATTEMPT008_BUNDLE='/home/ubuntu/wafer-qeq-m4-g11-46a24df40d17.bundle'
readonly ABANDONED_G11_ATTEMPT008_ROOT='/home/ubuntu/wafer-qeq-m4-g11-46a24df4-q7-attempt-008'
readonly ABANDONED_G11_ATTEMPT008_EVIDENCE='/home/ubuntu/wafer-qeq-m4-g11-46a24df4-q7-attempt-008/results/m4-run002-q7-preactivation-46a24df4-attempt-008'
readonly ABANDONED_G11_ATTEMPT008_SCRATCH='/home/ubuntu/wafer-qeq-m4-g11-46a24df4-q7-attempt-008-scratch'
readonly ABANDONED_G11_ATTEMPT008_UNBOUND_CONTROL='/home/ubuntu/waferqeq-q7-unbound-control-46a24df4-attempt-008.txt'
readonly PRIOR_ATTEMPT007_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-9c920868-attempt-007'
readonly PRIOR_ATTEMPT007_QUALIFIER='/home/ubuntu/wafer-qeq-m4-q4-package-9c920868-attempt-007/m4-run002-q4-qualify-9c920868-attempt-007.sh'
readonly PRIOR_ATTEMPT007_BUILDER='/home/ubuntu/wafer-qeq-m4-q4-package-9c920868-attempt-007/m4-run002-q4-build-9c920868-v9.py'
readonly PRIOR_ATTEMPT007_ROOT='/home/ubuntu/wafer-qeq-m4-g10-9c920868-q4-attempt-007'
readonly PRIOR_ATTEMPT007_EVIDENCE='/home/ubuntu/wafer-qeq-m4-g10-9c920868-q4-attempt-007/results/m4-run002-q4-preactivation-9c920868-attempt-007'
readonly PRIOR_ATTEMPT007_SCRATCH='/home/ubuntu/wafer-qeq-m4-g10-9c920868-q4-attempt-007-scratch'
readonly PRIOR_ATTEMPT007_UNBOUND_CONTROL='/home/ubuntu/waferqeq-q4-unbound-control-9c920868-attempt-007.txt'
readonly PRIOR_ATTEMPT008_PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-4082134d8c6b-attempt-008'
readonly PRIOR_ATTEMPT008_QUALIFIER="${PRIOR_ATTEMPT008_PACKAGE}/m4-run002-q7-qualify-4082134d8c6b-attempt-008-v1.sh"
readonly PRIOR_ATTEMPT008_BUILDER="${PRIOR_ATTEMPT008_PACKAGE}/m4-run002-q7-build-4082134d8c6b-v1.py"
readonly PRIOR_ATTEMPT008_ROOT='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-008'
readonly PRIOR_ATTEMPT008_EVIDENCE="${PRIOR_ATTEMPT008_ROOT}/results/m4-run002-q7-preactivation-4082134d8c6b-attempt-008"
readonly PRIOR_ATTEMPT008_SCRATCH='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-008-scratch'
readonly PRIOR_ATTEMPT008_UNBOUND_CONTROL='/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-008.txt'
readonly FAILED_ATTEMPT009_PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-4082134d8c6b-attempt-009'
readonly FAILED_ATTEMPT009_ROOT='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-009'
readonly FAILED_ATTEMPT009_EVIDENCE="${FAILED_ATTEMPT009_ROOT}/results/m4-run002-q7-preactivation-4082134d8c6b-attempt-009"
readonly FAILED_ATTEMPT009_SCRATCH='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-009-scratch'
readonly FAILED_ATTEMPT009_UNBOUND_CONTROL='/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-009.txt'
readonly UNLAUNCHED_ATTEMPT010_PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-4082134d8c6b-attempt-010'
readonly UNLAUNCHED_ATTEMPT010_ROOT='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010'
readonly UNLAUNCHED_ATTEMPT010_EVIDENCE="${UNLAUNCHED_ATTEMPT010_ROOT}/results/m4-run002-q7-preactivation-4082134d8c6b-attempt-010"
readonly UNLAUNCHED_ATTEMPT010_SCRATCH='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010-scratch'
readonly UNLAUNCHED_ATTEMPT010_UNBOUND_CONTROL='/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-010.txt'
readonly UNLAUNCHED_ATTEMPT010_Q7="${UNLAUNCHED_ATTEMPT010_ROOT}/${Q4_REL}"
readonly UNLAUNCHED_ATTEMPT010_RUN002_RESULTS="${UNLAUNCHED_ATTEMPT010_ROOT}/results/m4-v2-run-002"
readonly CANONICAL_SOURCE_ROOT='/home/ubuntu/wafer-qeq'
readonly ROOT='/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011'
readonly EVIDENCE_REL='results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011'
readonly EVIDENCE="${ROOT}/${EVIDENCE_REL}"
readonly MOUNT_RECORD_REL="${EVIDENCE_REL}/records/mount-probe.json"
readonly SCRATCH='/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011-scratch'
readonly UNBOUND_CONTROL='/home/ubuntu/waferqeq-q7-unbound-control-dcddfd803a2a-attempt-011.txt'
readonly UNBOUND_CONTROL_SHA256='c10297e2423583124ba092c0c26e9b613e2c2bf38fcd46d8b6234739b2c6e6ee'
readonly HOST_MACHINE_ID_PATH='/etc/machine-id'
readonly HOST_MACHINE_ID_BYTES='33'
readonly HOST_MACHINE_ID_SHA256='b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968'
readonly HOST_PYTHON_LINK='/usr/bin/python3'
readonly EXTERNAL_ARCHIVE='/home/ubuntu/wafer-qeq-m4-run-001-compile-failure-478a8079.tar'
readonly RUN001_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-001.claim'
readonly RUN002_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-002.claim'
readonly LOCK='/tmp/waferqeq-wse3-fabric-simulator.lock'

readonly SDK_DIR='/home/ubuntu/software/cerebras/sdk/cs_sdk'
readonly SIF="${SDK_DIR}/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
readonly CS_PYTHON="${SDK_DIR}/cs_python"
readonly CSLC="${SDK_DIR}/cslc"
readonly SDK_DEBUG_SHELL="${SDK_DIR}/sdk_debug_shell"
readonly CS_PYTHON_BINDPATH="${EXTERNAL_ARCHIVE}:${EXTERNAL_ARCHIVE}:ro,${RUN001_CLAIM}:${RUN001_CLAIM}:ro,${SDK_DIR}:${SDK_DIR}:ro"
readonly CS_PYTHON_LAUNCHER_STDERR_PREFIX=$'\033[34m[INFO]\033[0m === Calling container-hosted python ===\n\033[34m[INFO]\033[0m Using SIF: /home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif\n'
readonly CS_PYTHON_LAUNCHER_STDERR_BYTES='175'
readonly CS_PYTHON_LAUNCHER_STDERR_SHA256='e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e'

readonly BUILDER_INPUT="$1"
readonly BUILDER_SHA256="$2"
readonly BUILDER_BYTES="$3"
readonly EXPECTED_BUILDER_SHA256='82519565f0c11557bd22d6e6782fc1a1e869bca163d0a04087307068780b5480'
readonly EXPECTED_BUILDER_BYTES='117525'
readonly EXPECTED_BUILDER_RECORD_COUNT='10'
readonly EXPECTED_BUILDER_LOG_COUNT='50'
readonly EXPECTED_BUILDER_TMP_COUNT='27'
readonly EXPECTED_BUILDER_LAUNCH_COUNT='1'
readonly EXPECTED_FINAL_LOG_COUNT='51'
readonly EXPECTED_ATTEMPT008_REPLAY_RESULT='RESULT_JSON={"additional_remote_inventory_deltas_excluded":false,"bytes":14847,"compiler_executed":false,"failure_class":"preserved-attempt007-scratch-inventory-contract-mismatch","governance_commit":"4082134d8c6b6a0137ae0dfb898d2bf026eb7d5e","physical_wse3_executed":false,"q7_record_created":false,"retained_timing_executed":false,"run002_claim_created":false,"run002_wrapper_executed":false,"schema":"waferqeq.m4-run002-q7-attempt008-prior-attempt007-scratch-inventory-failure-closure-verification.v1","sha256":"0db64175b108c8c59929c58ed08a59424ca5d2e1c97e46ade000d62fc0a578ee","simulator_or_runtime_executed":false,"status":"verified-consumed-terminal-compiler-free-q7-preserved-scratch-inventory-failure","version":1}'
readonly EXPECTED_ATTEMPT009_REPLAY_RESULT='{"causal_source_files_reauthenticated":false,"closure_bytes":14874,"closure_sha256":"2724b03783661267ccf90df556cc88a2457c8fa3cc44df8db968f80996f04975","failure_observed_date_utc":"2026-08-20","schema":"waferqeq.m4-run002-q7-attempt009-prior-attempt007-post-builder-record-canonicalization-failure-closure.v1","status":"verified-consumed-terminal-compiler-free-q7-historical-record-canonicalization-failure","version":1}'

readonly SCRIPT_DIR_REL='experiments/006_cho105_sparse_wse'
readonly AMENDMENT_REL="${SCRIPT_DIR_REL}/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_3.md"
readonly ADDENDUM_REL="${SCRIPT_DIR_REL}/M4_RUN002_CONTAINER_BIND_REPAIR_ADDENDUM_2026-08-17.md"
readonly ERRATUM_REL='experiments/006_cho105_sparse_wse/M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_2026-08-17.md'
readonly PYTHON_ISOLATION_ERRATUM_REL='experiments/006_cho105_sparse_wse/M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_2026-08-17.md'
readonly HOME_CONTAINMENT_ERRATUM_REL='experiments/006_cho105_sparse_wse/M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_2026-08-17.md'
readonly RUN001_REPLAY_ISOLATION_ERRATUM_REL='experiments/006_cho105_sparse_wse/M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_2026-08-18.md'
readonly CONTAINER_MACHINE_ID_ERRATUM_REL='experiments/006_cho105_sparse_wse/M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_2026-08-18.md'
readonly ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_REL='experiments/006_cho105_sparse_wse/M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_2026-08-19.md'
readonly Q7_QUALIFICATION_NAMESPACE_ERRATUM_REL='experiments/006_cho105_sparse_wse/M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM_2026-08-19.md'
readonly ENDPOINT_AND_Q7_WINDOW_ERRATUM_REL='experiments/006_cho105_sparse_wse/M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM_2026-09-02.md'
readonly POST_ACTIVATION_TEST_FIXTURE_ERRATUM_REL='experiments/006_cho105_sparse_wse/M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_2026-09-02.md'
readonly HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_REL='tests/fixtures/m4_run002_activation_repair_g13_63b7b66052e0_inactive_v1.json'
readonly WRAPPER_REL="${SCRIPT_DIR_REL}/commands_m4_sparse_multicast_run002.sh"
readonly HISTORICAL_WRAPPER_REL="${SCRIPT_DIR_REL}/commands_m4_sparse_multicast.sh"
readonly GATE_REL="${SCRIPT_DIR_REL}/m4_run002_activation_gate.py"
readonly PE_REL="${SCRIPT_DIR_REL}/pe_m4_sparse_multicast_v2.csl"
readonly LAYOUT_REL="${SCRIPT_DIR_REL}/layout_m4_sparse_multicast_v2.csl"
readonly SCHEDULE_REL="${SCRIPT_DIR_REL}/m4_sparse_schedule.py"
readonly DEVICE_REL="${SCRIPT_DIR_REL}/m4_device_contract.py"
readonly AUDIT_REL="${SCRIPT_DIR_REL}/m4_compiled_v2_audit.py"
readonly RUNNER_REL="${SCRIPT_DIR_REL}/run_m4_sparse_multicast.py"
readonly AMENDMENT3_RECEIPT_REL='provenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json'
readonly REPAIR_RECEIPT_REL='provenance/protocol_freezes/m4_sparse_multicast_run002_activation_repair_v1.json'
readonly A2_RECEIPT_REL='provenance/protocol_freezes/m4_sparse_multicast_amendment_2_freeze_v1.json'
readonly CLOSURE_REL='provenance/m4/m4_v2_run001_failure_closure_v1.json'
readonly Q3_CLOSURE_REL='provenance/m4/m4_run002_q3_attempt001_failure_closure_v1.json'
readonly Q4_ATTEMPT002_CLOSURE_REL='provenance/m4/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json'
readonly Q4_ATTEMPT003_CLOSURE_REL='provenance/m4/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json'
readonly Q4_ATTEMPT004_CLOSURE_REL='provenance/m4/m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json'
readonly Q4_ATTEMPT005_CLOSURE_REL='provenance/m4/m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json'
readonly Q4_ATTEMPT006_CLOSURE_REL='provenance/m4/m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json'
readonly ARCHIVE_MANIFEST_REL='provenance/m4/run001-evidence/m4_v2_run001_failure_archive_manifest_v1.json'
readonly FAILURE_VERIFIER_REL='tools/verify_m4_v2_run001_failure_closure.py'
readonly FAILURE_VERIFIER_V2_REL='tools/verify_m4_v2_run001_failure_closure_v2.py'
readonly Q4_ATTEMPT002_VERIFIER_V1_REL='tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py'
readonly Q4_ATTEMPT002_VERIFIER_V2_REL='tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py'
readonly Q4_ATTEMPT003_VERIFIER_REL='tools/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py'
readonly Q4_ATTEMPT004_VERIFIER_REL='tools/verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py'
readonly Q4_ATTEMPT005_VERIFIER_REL='tools/verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py'
readonly Q4_ATTEMPT006_VERIFIER_REL='tools/verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py'
readonly Q4_V2_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v2.json'
readonly Q4_V3_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v3.json'
readonly Q4_V4_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v4.json'
readonly Q4_V5_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v5.json'
readonly Q6_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v6.json'
readonly Q4_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json'
readonly DATASET_REL='data/generated/lammps-reaxff-cho105-exact-v1'
readonly GATE_E_REL='evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz'

readonly Q4_OUTPUT="${ROOT}/${Q4_REL}"
readonly DATASET_SOURCE='/home/ubuntu/wafer-qeq/data/generated/lammps-reaxff-cho105-exact-v1'
readonly DATASET_DEST="${ROOT}/${DATASET_REL}"
readonly GATE_E_SOURCE='/home/ubuntu/wafer-qeq/results/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz'
readonly GATE_E_DEST="${ROOT}/${GATE_E_REL}"
readonly RUN002_RESULTS="${ROOT}/results/m4-v2-run-002"
readonly STAGED_BUILDER="${EVIDENCE}/launch/${BUILDER_NAME}"
readonly JUNIT="${EVIDENCE}/records/focused-tests.junit.xml"
readonly HOST_ONLY_RECORD="${EVIDENCE}/records/host-only.json"
readonly MOUNT_RECORD="${EVIDENCE}/records/mount-probe.json"
readonly HOME_CONTAINMENT_HOST_RECORD="${EVIDENCE}/records/home-containment-host.json"
readonly QUALIFIED_OUTPUT="${EVIDENCE}/records/qualified-output-probe.json"
readonly HOST_PARITY="${EVIDENCE}/records/host-parity.json"
readonly ONE_SHOT_RECORD="${EVIDENCE}/records/one-shot-state-host.json"
readonly HOST_MACHINE_IDENTITY_RECORD="${EVIDENCE}/records/host-machine-identity.json"

sha256_file() {
  /usr/bin/sha256sum -- "$1" | /usr/bin/awk '{print $1}'
}

size_file() {
  /usr/bin/stat -c '%s' -- "$1"
}

mode_file() {
  /usr/bin/stat -c '%a' -- "$1"
}

verify_directory_mode() {
  local path="$1"
  local expected_mode="$2"
  [[ -d "${path}" && ! -L "${path}" ]] || die "Expected real directory: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] || die "Directory path is not canonical: ${path}"
  [[ "$(mode_file "${path}")" == "${expected_mode}" ]] || die "Directory mode mismatch: ${path}"
}

assert_absent() {
  [[ ! -e "$1" && ! -L "$1" ]] || die "Path must be absent: $1"
}

assert_regular_nonsymlink() {
  [[ -f "$1" && ! -L "$1" ]] || die "Expected regular non-symlink file: $1"
}

verify_file() {
  local path="$1"
  local expected_bytes="$2"
  local expected_sha="$3"
  assert_regular_nonsymlink "${path}"
  [[ "$(size_file "${path}")" == "${expected_bytes}" ]] \
    || die "Byte-size mismatch: ${path}"
  [[ "$(sha256_file "${path}")" == "${expected_sha}" ]] \
    || die "SHA-256 mismatch: ${path}"
}

verify_sha_only() {
  local path="$1"
  local expected_sha="$2"
  assert_regular_nonsymlink "${path}"
  [[ "$(sha256_file "${path}")" == "${expected_sha}" ]] \
    || die "SHA-256 mismatch: ${path}"
}

verify_host_python() {
  [[ "$(/usr/bin/readlink -f -- "${HOST_PYTHON_LINK}")" == "${HOST_PYTHON}" ]] \
    || die 'Host Python symlink target changed.'
  assert_regular_nonsymlink "${HOST_PYTHON}"
  [[ -x "${HOST_PYTHON}" ]] || die 'Canonical host Python is not executable.'
  [[ "$(/usr/bin/stat -Lc '%d:%i:%s:%a:%U:%G' -- "${HOST_PYTHON}")" == "${HOST_PYTHON_IDENTITY}" ]] \
    || die 'Canonical host Python metadata identity changed.'
  [[ "$(sha256_file "${HOST_PYTHON}")" == "${HOST_PYTHON_SHA256}" ]] \
    || die 'Canonical host Python bytes changed.'
}

verify_prior_attempt007_post_builder_record() {
  local record_path="${PRIOR_ATTEMPT007_SCRATCH}/post-builder-one-shot-state.json"
  verify_host_python
  /usr/bin/env -i \
    HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin \
    LC_ALL=C LANG=C PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 \
    "${HOST_PYTHON}" -I -B -c '
import json
import os
import re
import stat
import sys

path = sys.argv[1]


def fail(message):
    raise SystemExit(f"prior attempt-007 post-builder record error: {message}")


def reject_duplicates(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            fail(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def reject_float(value):
    fail(f"floating-point JSON value is forbidden: {value}")


def reject_constant(value):
    fail(f"non-finite JSON constant is forbidden: {value}")


def metadata(value):
    return (
        value.st_dev,
        value.st_ino,
        value.st_mode,
        value.st_uid,
        value.st_gid,
        value.st_nlink,
        value.st_size,
        value.st_mtime_ns,
        value.st_ctime_ns,
    )


if os.path.abspath(path) != path or os.path.realpath(path) != path:
    fail("path is not canonical")
pre = os.lstat(path)
if stat.S_ISLNK(pre.st_mode) or not stat.S_ISREG(pre.st_mode):
    fail("path is not a regular non-symlink file")
if (
    stat.S_IMODE(pre.st_mode) != 0o600
    or pre.st_uid != os.getuid()
    or pre.st_gid != os.getgid()
    or pre.st_nlink != 1
    or pre.st_size < 1
    or pre.st_size > 1_000_000
):
    fail("file custody differs")
flags = os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
descriptor = os.open(path, flags)
try:
    before = os.fstat(descriptor)
    chunks = []
    remaining = before.st_size + 1
    while remaining:
        chunk = os.read(descriptor, min(1024 * 1024, remaining))
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    data = b"".join(chunks)
    after = os.fstat(descriptor)
finally:
    os.close(descriptor)
post = os.lstat(path)
if not (metadata(pre) == metadata(before) == metadata(after) == metadata(post)):
    fail("metadata changed across stable read")
if len(data) != before.st_size:
    fail("byte count differs from stable metadata")
def validate_prior007_record_bytes(data):
    try:
        text = data.decode("ascii", errors="strict")
        record = json.loads(
            text,
            object_pairs_hook=reject_duplicates,
            parse_float=reject_float,
            parse_constant=reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"record is not strict ASCII JSON: {exc}")
    if type(record) is not dict or set(record) != {"observation", "scope"}:
        fail("top-level key set differs")
    if record["scope"] != "post-Q4-builder retained host closure; outside the Q4 record":
        fail("scope differs")
    observation = record["observation"]
    if type(observation) is not dict or set(observation) != {
        "observed_date_utc",
        "observation_scope",
        "run001_claim",
        "run002_claim",
        "run002_results_root",
    }:
        fail("observation key set differs")
    if (
        type(observation["observed_date_utc"]) is not str
        or
        re.fullmatch(
            r"2026-08-(?:1[7-9]|2[0-9]|3[01])T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z",
            observation["observed_date_utc"],
        )
        is None
    ):
        fail("observation UTC differs")
    if observation["observation_scope"] != (
        "Read-only point-in-time filesystem observation on the authorized host; "
        "not a global or future-state proof."
    ):
        fail("observation scope differs")
    run001 = observation["run001_claim"]
    if type(run001) is not dict or set(run001) != {
        "members",
        "mode",
        "path",
        "present",
        "symlink",
    }:
        fail("run-001 claim key set differs")
    if (
        run001["mode"] != "0500"
        or run001["path"] != "/home/ubuntu/.waferqeq-m4-v2-run-001.claim"
        or run001["present"] is not True
        or run001["symlink"] is not False
    ):
        fail("run-001 claim binding differs")
    expected_members = [
        {
            "bytes": 2653,
            "mode": "0400",
            "name": "activation-gate-initial.json",
            "sha256": "3e658c34489750a19863b3ab23cb954361eaad04b230f99f24e8e2f20a727992",
            "symlink": False,
            "type": "regular",
        },
        {
            "bytes": 196,
            "mode": "0400",
            "name": "claim.txt",
            "sha256": "6e05d336f8408dded17182d38b6287953a559347db5893e0accdbc4cd3e45346",
            "symlink": False,
            "type": "regular",
        },
    ]
    if type(run001["members"]) is not list or run001["members"] != expected_members:
        fail("run-001 claim member ledger differs")
    for member in run001["members"]:
        if type(member["bytes"]) is not int or type(member["symlink"]) is not bool:
            fail("run-001 claim member type differs")
    run002_claim = observation["run002_claim"]
    if type(run002_claim) is not dict or set(run002_claim) != {"exists", "path", "symlink"}:
        fail("run-002 claim key set differs")
    if (
        run002_claim["exists"] is not False
        or run002_claim["path"] != "/home/ubuntu/.waferqeq-m4-v2-run-002.claim"
        or run002_claim["symlink"] is not False
    ):
        fail("run-002 claim absence binding differs")
    run002_results = observation["run002_results_root"]
    if type(run002_results) is not dict or set(run002_results) != {
        "exists",
        "path",
        "symlink",
    }:
        fail("run-002 results key set differs")
    if (
        run002_results["exists"] is not False
        or run002_results["path"] != "results/m4-v2-run-002"
        or run002_results["symlink"] is not False
    ):
        fail("run-002 results absence binding differs")
    expected_record = {
        "observation": {
            "observed_date_utc": observation["observed_date_utc"],
            "observation_scope": (
                "Read-only point-in-time filesystem observation on the authorized host; "
                "not a global or future-state proof."
            ),
            "run001_claim": {
                "members": expected_members,
                "mode": "0500",
                "path": "/home/ubuntu/.waferqeq-m4-v2-run-001.claim",
                "present": True,
                "symlink": False,
            },
            "run002_claim": {
                "exists": False,
                "path": "/home/ubuntu/.waferqeq-m4-v2-run-002.claim",
                "symlink": False,
            },
            "run002_results_root": {
                "exists": False,
                "path": "results/m4-v2-run-002",
                "symlink": False,
            },
        },
        "scope": "post-Q4-builder retained host closure; outside the Q4 record",
    }
    expected_text = json.dumps(
        expected_record,
        sort_keys=False,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ) + "\n"
    if text != expected_text:
        fail("record is not exact historical producer-ordered compact ASCII JSON plus LF")


validate_prior007_record_bytes(data)
' "${record_path}"
}

copy_new_file() {
  local source="$1"
  local destination="$2"
  local final_mode="$3"
  local output_fd
  assert_regular_nonsymlink "${source}"
  assert_absent "${destination}"
  if ! exec {output_fd}>"${destination}"; then
    die "Could not exclusively create destination: ${destination}"
  fi
  if ! /usr/bin/cat -- "${source}" >&${output_fd}; then
    exec {output_fd}>&-
    die "Could not copy source bytes into exclusive destination: ${destination}"
  fi
  exec {output_fd}>&-
  /usr/bin/chmod "${final_mode}" -- "${destination}" || die "Could not freeze destination mode: ${destination}"
}

# This helper runs only in the host namespace. It never uses cs_python and its
# contained interpreter never observes /etc/machine-id. The returned canonical
# custody line deliberately carries metadata that the nine-key evidence schema
# cannot carry, so exact shell equality can bracket the sole Q7 builder call.
host_machine_identity_evidence() {
  local operation="$1"
  local observed_utc="${2-}"
  verify_host_python
  /usr/bin/env -i \
    HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin \
    LC_ALL=C LANG=C PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 \
    "${HOST_PYTHON}" -I -B - \
    "${operation}" "${HOST_MACHINE_ID_PATH}" "${HOST_MACHINE_IDENTITY_RECORD}" \
    "${G14}" "${EVIDENCE_REL}" "${observed_utc}" <<'PY'
import hashlib
import json
import os
import re
import stat
import sys
from datetime import datetime, timezone

operation, machine_path, record_path, governance_commit, evidence_relative, observed = (
    sys.argv[1:]
)
expected_machine_bytes = 33
expected_machine_sha256 = (
    "b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968"
)


def fail(message: str) -> None:
    raise SystemExit(f"host machine-identity evidence error: {message}")


def metadata(value: os.stat_result) -> tuple[int, ...]:
    return (
        value.st_dev,
        value.st_ino,
        value.st_mode,
        value.st_uid,
        value.st_gid,
        value.st_nlink,
        value.st_size,
        value.st_mtime_ns,
        value.st_ctime_ns,
    )


def stable_read(path: str, label: str) -> tuple[bytes, os.stat_result]:
    if os.path.abspath(path) != path or os.path.realpath(path) != path:
        fail(f"{label} path is not canonical")
    pre = os.lstat(path)
    if stat.S_ISLNK(pre.st_mode) or not stat.S_ISREG(pre.st_mode):
        fail(f"{label} is not a regular non-symlink file")
    flags = os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
    descriptor = os.open(path, flags)
    try:
        before = os.fstat(descriptor)
        chunks: list[bytes] = []
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            chunks.append(chunk)
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    post = os.lstat(path)
    if not (metadata(pre) == metadata(before) == metadata(after) == metadata(post)):
        fail(f"{label} metadata changed across the stable read")
    data = b"".join(chunks)
    if len(data) != before.st_size:
        fail(f"{label} byte count differs from stable metadata")
    return data, post


machine_data, machine_meta = stable_read(machine_path, "host machine-id")
machine_sha256 = hashlib.sha256(machine_data).hexdigest()
if (
    len(machine_data) != expected_machine_bytes
    or machine_sha256 != expected_machine_sha256
):
    fail("host machine-id identity differs")

parent = os.path.dirname(record_path)
if os.path.abspath(record_path) != record_path or os.path.realpath(parent) != parent:
    fail("evidence path or parent is not canonical")
parent_meta = os.lstat(parent)
if stat.S_ISLNK(parent_meta.st_mode) or not stat.S_ISDIR(parent_meta.st_mode):
    fail("evidence parent is not a real directory")
if stat.S_IMODE(parent_meta.st_mode) != 0o700 or parent_meta.st_uid != os.getuid():
    fail("evidence parent custody differs")

if operation == "create":
    if observed:
        fail("create operation received an externally supplied timestamp")
    observed = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if (
        re.fullmatch(
            r"2026-09-(?:0[2-4])T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z",
            observed,
        )
        is None
    ):
        fail("observation timestamp is outside the frozen window")
    record = {
        "authority": {
            "compile_authorized": False,
            "fabric_simulator_execution_authorized": False,
            "materialization_authorized": False,
            "outcome_access_authorized": False,
            "physical_wse3_execution_authorized": False,
            "retained_timing_authorized": False,
        },
        "claim_boundary": (
            "Host-only machine-identity evidence for compiler-free Q4 qualification; "
            "the contained /etc/machine-id path is not treated as host-equivalent and "
            "no compilation, simulator/runtime, timing, claim, or physical-WSE "
            "authority is granted."
        ),
        "governance_commit": governance_commit,
        "host_machine_identity": {
            "bytes": expected_machine_bytes,
            "container_path_equivalence_assumed": False,
            "path": machine_path,
            "regular_non_symlink": True,
            "sha256": expected_machine_sha256,
            "symlink": False,
        },
        "observation_scope": (
            "Read-only point-in-time filesystem observation on the authorized host; "
            "not a global or future-state proof."
        ),
        "observed_date_utc": observed,
        "schema": "waferqeq.m4-run002-q4-host-machine-identity-evidence-v1",
        "status": "host-machine-identity-authenticated",
        "version": 1,
    }
    rendered = (
        json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode("ascii")
    flags = (
        os.O_WRONLY
        | os.O_CREAT
        | os.O_EXCL
        | os.O_NOFOLLOW
        | getattr(os, "O_CLOEXEC", 0)
    )
    descriptor = os.open(record_path, flags, 0o600)
    try:
        created = os.fstat(descriptor)
        if (
            not stat.S_ISREG(created.st_mode)
            or stat.S_IMODE(created.st_mode) != 0o600
            or created.st_uid != os.getuid()
            or created.st_nlink != 1
        ):
            fail("new evidence file custody differs")
        view = memoryview(rendered)
        offset = 0
        while offset < len(view):
            written = os.write(descriptor, view[offset:])
            if written <= 0:
                fail("short write while creating evidence")
            offset += written
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    directory_flags = (
        os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
    )
    directory_descriptor = os.open(parent, directory_flags)
    try:
        os.fsync(directory_descriptor)
    finally:
        os.close(directory_descriptor)
elif operation == "verify":
    if observed:
        fail("verify operation received an unexpected timestamp")
else:
    fail("unsupported operation")

record_data, record_meta = stable_read(record_path, "host machine-identity evidence")
if (
    stat.S_IMODE(record_meta.st_mode) != 0o600
    or record_meta.st_uid != os.getuid()
    or record_meta.st_nlink != 1
):
    fail("retained evidence custody differs")
try:
    decoded = record_data.decode("ascii", errors="strict")
    parsed = json.loads(decoded)
except (UnicodeDecodeError, json.JSONDecodeError) as exc:
    fail(f"retained evidence is not strict ASCII JSON: {exc}")
if decoded != json.dumps(parsed, sort_keys=True, separators=(",", ":")) + "\n":
    fail("retained evidence is not canonical ASCII JSON plus LF")
expected_relative = f"{evidence_relative}/records/host-machine-identity.json"
if (
    expected_relative
    != "results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011/records/host-machine-identity.json"
):
    fail("host evidence relative path differs")

custody = {
    "evidence_bytes": len(record_data),
    "evidence_ctime_ns": record_meta.st_ctime_ns,
    "evidence_dev": record_meta.st_dev,
    "evidence_gid": record_meta.st_gid,
    "evidence_ino": record_meta.st_ino,
    "evidence_mode": stat.S_IMODE(record_meta.st_mode),
    "evidence_mtime_ns": record_meta.st_mtime_ns,
    "evidence_nlink": record_meta.st_nlink,
    "evidence_sha256": hashlib.sha256(record_data).hexdigest(),
    "evidence_uid": record_meta.st_uid,
    "machine_bytes": len(machine_data),
    "machine_ctime_ns": machine_meta.st_ctime_ns,
    "machine_dev": machine_meta.st_dev,
    "machine_gid": machine_meta.st_gid,
    "machine_ino": machine_meta.st_ino,
    "machine_mode": stat.S_IMODE(machine_meta.st_mode),
    "machine_mtime_ns": machine_meta.st_mtime_ns,
    "machine_nlink": machine_meta.st_nlink,
    "machine_sha256": machine_sha256,
    "machine_uid": machine_meta.st_uid,
}
sys.stdout.write(json.dumps(custody, sort_keys=True, separators=(",", ":")) + "\n")
PY
}

attempt001_to003_state_digest() {
  local namespace path
  {
    for namespace in \
      "${PRIOR_ATTEMPT002_PACKAGE}" \
      "${PRIOR_ATTEMPT001_ROOT}" "${PRIOR_ATTEMPT001_SCRATCH}" \
      "${PRIOR_ATTEMPT002_ROOT}" "${PRIOR_ATTEMPT002_SCRATCH}" \
      "${PRIOR_ATTEMPT003_PACKAGE}" "${PRIOR_ATTEMPT003_ROOT}" "${PRIOR_ATTEMPT003_SCRATCH}"; do
      /usr/bin/find "${namespace}" \
        -printf '%y|%m|%U|%G|%n|%s|%D:%i|%T@|%C@|%p\n' | /usr/bin/sort
      while IFS= read -r -d '' path; do
        printf 'sha256|%s|%s\n' "$(sha256_file "${path}")" "${path}"
      done < <(/usr/bin/find "${namespace}" -type f -print0 | /usr/bin/sort -z)
    done
    /usr/bin/stat -c 'control|%F|%a|%U|%G|%s|%d:%i|%n' -- "${PRIOR_UNBOUND_CONTROL}"
    printf 'control-sha256|%s\n' "$(sha256_file "${PRIOR_UNBOUND_CONTROL}")"
    printf 'attempt003-control-absent|%s\n' "$([[ ! -e "${PRIOR_ATTEMPT003_UNBOUND_CONTROL}" && ! -L "${PRIOR_ATTEMPT003_UNBOUND_CONTROL}" ]] && printf true || printf false)"
  } | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
}

attempt004_state_digest() {
  local namespace path
  {
    for namespace in "${PRIOR_ATTEMPT004_PACKAGE}" "${PRIOR_ATTEMPT004_ROOT}" "${PRIOR_ATTEMPT004_SCRATCH}"; do
      /usr/bin/find "${namespace}" -printf '%y|%m|%U|%G|%s|%D:%i|%p\n' | /usr/bin/sort
      while IFS= read -r -d '' path; do
        printf 'sha256|%s|%s\n' "$(sha256_file "${path}")" "${path}"
      done < <(/usr/bin/find "${namespace}" -type f -print0 | /usr/bin/sort -z)
    done
    /usr/bin/stat -c 'control|%F|%a|%U|%G|%s|%d:%i|%n' -- "${PRIOR_ATTEMPT004_UNBOUND_CONTROL}"
    printf 'control-sha256|%s\n' "$(sha256_file "${PRIOR_ATTEMPT004_UNBOUND_CONTROL}")"
  } | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
}

attempt005_state_digest() {
  local namespace path
  {
    for namespace in "${PRIOR_ATTEMPT005_PACKAGE}" "${PRIOR_ATTEMPT005_ROOT}" "${PRIOR_ATTEMPT005_SCRATCH}"; do
      /usr/bin/find "${namespace}" -printf '%y|%m|%U|%G|%s|%D:%i|%p\n' | /usr/bin/sort
      while IFS= read -r -d '' path; do
        printf 'sha256|%s|%s\n' "$(sha256_file "${path}")" "${path}"
      done < <(/usr/bin/find "${namespace}" -type f -print0 | /usr/bin/sort -z)
    done
    /usr/bin/stat -c 'control|%F|%a|%U|%G|%s|%d:%i|%n' -- "${PRIOR_ATTEMPT005_UNBOUND_CONTROL}"
    printf 'control-sha256|%s\n' "$(sha256_file "${PRIOR_ATTEMPT005_UNBOUND_CONTROL}")"
  } | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
}

attempt006_state_digest() {
  local namespace path
  {
    for namespace in "${PRIOR_ATTEMPT006_PACKAGE}" "${PRIOR_ATTEMPT006_ROOT}" "${PRIOR_ATTEMPT006_SCRATCH}"; do
      /usr/bin/find "${namespace}" -printf '%y|%m|%U|%G|%s|%D:%i|%p\n' | /usr/bin/sort
      while IFS= read -r -d '' path; do
        printf 'sha256|%s|%s\n' "$(sha256_file "${path}")" "${path}"
      done < <(/usr/bin/find "${namespace}" -type f -print0 | /usr/bin/sort -z)
    done
    /usr/bin/stat -c 'control|%F|%a|%U|%G|%s|%d:%i|%n' -- "${PRIOR_ATTEMPT006_UNBOUND_CONTROL}"
    printf 'control-sha256|%s\n' "$(sha256_file "${PRIOR_ATTEMPT006_UNBOUND_CONTROL}")"
  } | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
}

attempt007_state_digest() {
  local namespace path
  {
    for namespace in "${PRIOR_ATTEMPT007_PACKAGE}" "${PRIOR_ATTEMPT007_ROOT}" "${PRIOR_ATTEMPT007_SCRATCH}"; do
      /usr/bin/find "${namespace}" \
        -printf '%y|%m|%U|%G|%n|%s|%D:%i|%T@|%C@|%p\n' | /usr/bin/sort
      while IFS= read -r -d '' path; do
        printf 'sha256|%s|%s\n' "$(sha256_file "${path}")" "${path}"
      done < <(/usr/bin/find "${namespace}" -type f -print0 | /usr/bin/sort -z)
    done
    /usr/bin/stat -c 'control|%F|%a|%U|%G|%h|%s|%d:%i|%Y|%Z|%n' -- "${PRIOR_ATTEMPT007_UNBOUND_CONTROL}"
    printf 'control-sha256|%s\n' "$(sha256_file "${PRIOR_ATTEMPT007_UNBOUND_CONTROL}")"
  } | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
}

attempt008_state_digest() {
  local path
  {
    /usr/bin/find "${PRIOR_ATTEMPT008_PACKAGE}" \
      -printf '%y|%m|%U|%G|%n|%s|%D:%i|%T@|%C@|%p\n' | /usr/bin/sort
    while IFS= read -r -d '' path; do
      printf 'sha256|%s|%s\n' "$(sha256_file "${path}")" "${path}"
    done < <(/usr/bin/find "${PRIOR_ATTEMPT008_PACKAGE}" -type f -print0 | /usr/bin/sort -z)
    /usr/bin/stat -c 'bundle|%F|%a|%U|%G|%h|%s|%d:%i|%Y|%Z|%n' -- "${PRIOR_G12_BUNDLE}"
    printf 'bundle-sha256|%s\n' "$(sha256_file "${PRIOR_G12_BUNDLE}")"
    for path in \
      "${PRIOR_ATTEMPT008_ROOT}" "${PRIOR_ATTEMPT008_EVIDENCE}" \
      "${PRIOR_ATTEMPT008_SCRATCH}" "${PRIOR_ATTEMPT008_UNBOUND_CONTROL}" \
      "${PRIOR_ATTEMPT008_ROOT}/${Q4_REL}" \
      "${PRIOR_ATTEMPT008_ROOT}/results/m4-v2-run-002" "${RUN002_CLAIM}"; do
      printf 'absent|%s|%s\n' \
        "$([[ ! -e "${path}" && ! -L "${path}" ]] && printf true || printf false)" \
        "${path}"
    done
  } | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
}

failed_attempt009_absence_digest() {
  local path
  {
    for path in \
      "${FAILED_ATTEMPT009_PACKAGE}" "${FAILED_ATTEMPT009_ROOT}" \
      "${FAILED_ATTEMPT009_EVIDENCE}" "${FAILED_ATTEMPT009_SCRATCH}" \
      "${FAILED_ATTEMPT009_UNBOUND_CONTROL}" \
      "${FAILED_ATTEMPT009_ROOT}/${Q4_REL}" \
      "${FAILED_ATTEMPT009_ROOT}/results/m4-v2-run-002"; do
      printf 'absent|%s|%s\n' \
        "$([[ ! -e "${path}" && ! -L "${path}" ]] && printf true || printf false)" \
        "${path}"
    done
  } | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
}

unlaunched_attempt010_absence_digest() {
  local path
  {
    for path in \
      "${UNLAUNCHED_ATTEMPT010_PACKAGE}" "${UNLAUNCHED_ATTEMPT010_ROOT}" \
      "${UNLAUNCHED_ATTEMPT010_EVIDENCE}" "${UNLAUNCHED_ATTEMPT010_SCRATCH}" \
      "${UNLAUNCHED_ATTEMPT010_UNBOUND_CONTROL}" "${UNLAUNCHED_ATTEMPT010_Q7}" \
      "${UNLAUNCHED_ATTEMPT010_RUN002_RESULTS}"; do
      printf 'absent|%s|%s\n' \
        "$([[ ! -e "${path}" && ! -L "${path}" ]] && printf true || printf false)" \
        "${path}"
    done
  } | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
}

assert_unlaunched_attempt010_absent() {
  local path
  for path in \
    "${UNLAUNCHED_ATTEMPT010_PACKAGE}" "${UNLAUNCHED_ATTEMPT010_ROOT}" \
    "${UNLAUNCHED_ATTEMPT010_EVIDENCE}" "${UNLAUNCHED_ATTEMPT010_SCRATCH}" \
    "${UNLAUNCHED_ATTEMPT010_UNBOUND_CONTROL}" "${UNLAUNCHED_ATTEMPT010_Q7}" \
    "${UNLAUNCHED_ATTEMPT010_RUN002_RESULTS}"; do
    assert_absent "${path}"
  done
}

utc_now() {
  local observed
  observed="$(/usr/bin/date -u '+%Y-%m-%dT%H:%M:%SZ')"
  [[ "${observed}" =~ ^2026-09-(0[2-4])T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$ ]] \
    || die "Actual UTC is outside the frozen Q7 acceptance window: ${observed}"
  printf '%s\n' "${observed}"
}

run_scratch_logged() {
  local label="$1"
  local expected_status="$2"
  shift 2
  local stdout_path="${SCRATCH}/logs/${label}.stdout"
  local stderr_path="${SCRATCH}/logs/${label}.stderr"
  local status_path="${SCRATCH}/logs/${label}.exit-status"
  local status
  assert_absent "${stdout_path}"
  assert_absent "${stderr_path}"
  assert_absent "${status_path}"
  if "$@" >"${stdout_path}" 2>"${stderr_path}"; then status=0; else status=$?; fi
  printf '%s\n' "${status}" >"${status_path}"
  [[ "${status}" -eq "${expected_status}" ]] \
    || die "${label} exited ${status}; expected ${expected_status}"
}

run_logged() {
  local label="$1"
  local expected_status="$2"
  shift 2
  local stdout_path="${EVIDENCE}/logs/${label}.stdout"
  local stderr_path="${EVIDENCE}/logs/${label}.stderr"
  local status_path="${EVIDENCE}/logs/${label}.exit-status"
  local status
  assert_absent "${stdout_path}"
  assert_absent "${stderr_path}"
  assert_absent "${status_path}"
  if "$@" >"${stdout_path}" 2>"${stderr_path}"; then status=0; else status=$?; fi
  printf '%s\n' "${status}" >"${status_path}"
  [[ "${status}" -eq "${expected_status}" ]] \
    || die "${label} exited ${status}; expected ${expected_status}"
}

run_cs_python() {
  (
    cd -- "${ROOT}"
    /usr/bin/env -i \
      HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin \
      LC_ALL=C LANG=C TMPDIR=/tmp \
      PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 \
      PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
      APPTAINER_BINDPATH="${CS_PYTHON_BINDPATH}" \
      APPTAINERENV_PYTHONDONTWRITEBYTECODE=1 \
      APPTAINERENV_PYTHONNOUSERSITE=1 \
      APPTAINERENV_PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
      "${CS_PYTHON}" "$@"
  )
}

run_cs_logged() {
  local label="$1"
  local expected_status="$2"
  shift 2
  local stdout_path="${EVIDENCE}/logs/${label}.stdout"
  local launcher_stderr_path="${EVIDENCE}/logs/${label}.launcher-stderr"
  local stderr_path="${EVIDENCE}/logs/${label}.stderr"
  local status_path="${EVIDENCE}/logs/${label}.exit-status"
  local stdout_fd launcher_stderr_fd stderr_fd
  local stdout_identity launcher_stderr_identity stderr_identity
  local observed_prefix_sha status

  assert_absent "${stdout_path}"
  assert_absent "${launcher_stderr_path}"
  assert_absent "${stderr_path}"
  assert_absent "${status_path}"
  exec {stdout_fd}>"${stdout_path}"
  exec {launcher_stderr_fd}>"${launcher_stderr_path}"
  exec {stderr_fd}>"${stderr_path}"
  stdout_identity="$(/usr/bin/stat -Lc '%d:%i' "/proc/$$/fd/${stdout_fd}")" \
    || die "Could not identify ${label} stdout descriptor."
  launcher_stderr_identity="$(/usr/bin/stat -Lc '%d:%i' "/proc/$$/fd/${launcher_stderr_fd}")" \
    || die "Could not identify ${label} launcher-stderr descriptor."
  stderr_identity="$(/usr/bin/stat -Lc '%d:%i' "/proc/$$/fd/${stderr_fd}")" \
    || die "Could not identify ${label} stderr descriptor."
  [[ "${stdout_identity}" == "$(/usr/bin/stat -Lc '%d:%i' -- "${stdout_path}")" \
      && "${launcher_stderr_identity}" == "$(/usr/bin/stat -Lc '%d:%i' -- "${launcher_stderr_path}")" \
      && "${stderr_identity}" == "$(/usr/bin/stat -Lc '%d:%i' -- "${stderr_path}")" ]] \
    || die "${label} log descriptor/path identity differs before launch."

  if run_cs_python "$@" >&${stdout_fd} 2>&${launcher_stderr_fd}; then status=0; else status=$?; fi
  exec {stdout_fd}>&-
  exec {launcher_stderr_fd}>&-
  printf '%s\n' "${status}" >"${status_path}"
  assert_regular_nonsymlink "${stdout_path}"
  assert_regular_nonsymlink "${launcher_stderr_path}"
  assert_regular_nonsymlink "${stderr_path}"
  [[ "${stdout_identity}" == "$(/usr/bin/stat -Lc '%d:%i' -- "${stdout_path}")" \
      && "${launcher_stderr_identity}" == "$(/usr/bin/stat -Lc '%d:%i' -- "${launcher_stderr_path}")" \
      && "${stderr_identity}" == "$(/usr/bin/stat -Lc '%d:%i' -- "${stderr_path}")" ]] \
    || die "${label} log descriptor/path identity differs after launch."
  [[ "$(size_file "${launcher_stderr_path}")" -ge "${CS_PYTHON_LAUNCHER_STDERR_BYTES}" ]] \
    || die "${label} raw launcher stderr is shorter than the frozen banner."
  observed_prefix_sha="$(/usr/bin/head -c "${CS_PYTHON_LAUNCHER_STDERR_BYTES}" -- "${launcher_stderr_path}" | /usr/bin/sha256sum | /usr/bin/awk '{print $1}')" \
    || die "Could not authenticate ${label} launcher stderr prefix."
  [[ "${observed_prefix_sha}" == "${CS_PYTHON_LAUNCHER_STDERR_SHA256}" ]] \
    || die "${label} launcher stderr prefix differs from frozen cs_python."
  /usr/bin/tail -c "+$((CS_PYTHON_LAUNCHER_STDERR_BYTES + 1))" -- "${launcher_stderr_path}" >&${stderr_fd}
  exec {stderr_fd}>&-
  [[ "${status}" -eq "${expected_status}" ]] \
    || die "${label} exited ${status}; expected ${expected_status}"
}

verify_claim_state() {
  [[ -d "${RUN001_CLAIM}" && ! -L "${RUN001_CLAIM}" ]] \
    || die 'Consumed run-001 claim is missing or is a symlink.'
  [[ "$(mode_file "${RUN001_CLAIM}")" == '500' ]] \
    || die 'Run-001 claim directory mode differs.'
  local claim_entries=()
  mapfile -t claim_entries < <(/usr/bin/find "${RUN001_CLAIM}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)
  [[ "${#claim_entries[@]}" -eq 2 \
      && "${claim_entries[0]}" == 'activation-gate-initial.json' \
      && "${claim_entries[1]}" == 'claim.txt' ]] \
    || die 'Run-001 claim member set differs.'
  verify_file "${RUN001_CLAIM}/activation-gate-initial.json" 2653 \
    '3e658c34489750a19863b3ab23cb954361eaad04b230f99f24e8e2f20a727992'
  [[ "$(mode_file "${RUN001_CLAIM}/activation-gate-initial.json")" == '400' ]] \
    || die 'Run-001 activation claim member mode differs.'
  verify_file "${RUN001_CLAIM}/claim.txt" 196 \
    '6e05d336f8408dded17182d38b6287953a559347db5893e0accdbc4cd3e45346'
  [[ "$(mode_file "${RUN001_CLAIM}/claim.txt")" == '400' ]] \
    || die 'Run-001 claim.txt mode differs.'
  assert_absent "${RUN002_CLAIM}"
  assert_absent "${RUN002_RESULTS}"
}

assert_git_clean() {
  local status_text
  status_text="$(/usr/bin/git -C "${ROOT}" status --porcelain=v1 --untracked-files=all)" \
    || die 'Could not inspect Git worktree status.'
  [[ -z "${status_text}" ]] || die 'G14 worktree has a visible change.'
  /usr/bin/git -C "${ROOT}" diff --quiet -- || die 'G14 worktree has an unstaged tracked change.'
  /usr/bin/git -C "${ROOT}" diff --cached --quiet -- || die 'G14 worktree has a staged tracked change.'
}

readonly PROCESS_SCOPE='Read-only point-in-time process-list observation on the authorized host; not a global or future-state proof.'
readonly -a PROCESS_CLASSES=(
  run002-wrapper legacy-m4-wrapper run002-activation-gate m4-runner cslc
  cs-python sdk-debug-shell cerebras-sdk-sif cerebras-simulator apptainer
)
readonly -a PROCESS_PATTERNS=(
  'commands_m4_sparse_multicast_run002[.]sh'
  'commands_m4_sparse_multicast[.]sh'
  'm4_run002_activation_gate[.]py'
  'run_m4_sparse_multicast[.]py'
  '(^|[[:space:]/])cslc([[:space:]]|$)'
  '(^|[[:space:]/])cs_python([[:space:]]|$)'
  '(^|[[:space:]/])sdk_debug_shell([[:space:]]|$)'
  'sdk-cbcore-[^[:space:]]*[.]sif'
  '(^|[[:space:]/])(cs_sim|simfab|fabric_simulator)([[:space:]]|$)'
  '(^|[[:space:]/])apptainer([[:space:]]|$)'
)
[[ "${#PROCESS_CLASSES[@]}" -eq "${#PROCESS_PATTERNS[@]}" ]] \
  || die 'Process class/pattern ledger lengths differ.'

readonly -a PRE_SCRATCH_PROCESS_CLASSES=(
  "${PROCESS_CLASSES[@]}" q4-or-q7-qualifier q4-or-q7-builder
)
readonly -a PRE_SCRATCH_PROCESS_PATTERNS=(
  "${PROCESS_PATTERNS[@]}"
  'm4-run002-(q4|q7)-qualify-[^[:space:]]+[.]sh'
  'm4-run002-(q4|q7)-build-[^[:space:]]+[.]py'
)
[[ "${#PRE_SCRATCH_PROCESS_CLASSES[@]}" -eq "${#PRE_SCRATCH_PROCESS_PATTERNS[@]}" ]] \
  || die 'Pre-SCRATCH process class/pattern ledger lengths differ.'

verify_no_prohibited_processes_before_scratch() {
  local process_snapshot line pid ppid args index
  local valid_rows=0
  local -a relevant=()
  process_snapshot="$(/usr/bin/ps -ww -eo pid=,ppid=,args=)" \
    || die 'Could not obtain the pre-SCRATCH process snapshot.'
  while IFS= read -r line; do
    [[ -n "${line}" ]] || continue
    [[ "${line}" =~ ^[[:space:]]*([0-9]+)[[:space:]]+([0-9]+)[[:space:]]+(.+[^[:space:]])[[:space:]]*$ ]] \
      || die 'Malformed row in the pre-SCRATCH process snapshot.'
    pid="${BASH_REMATCH[1]}"
    ppid="${BASH_REMATCH[2]}"
    args="${BASH_REMATCH[3]}"
    [[ "${pid}" =~ ^[0-9]+$ && "${ppid}" =~ ^[0-9]+$ ]] \
      || die 'Malformed PID metadata in the pre-SCRATCH process snapshot.'
    [[ -n "${args//[[:space:]]/}" ]] \
      || die 'Empty process argv in the pre-SCRATCH process snapshot.'
    valid_rows=$((valid_rows + 1))
    [[ "${pid}" == "$$" ]] && continue
    for index in "${!PRE_SCRATCH_PROCESS_PATTERNS[@]}"; do
      if [[ "${args}" =~ ${PRE_SCRATCH_PROCESS_PATTERNS[index]} ]]; then
        relevant+=("${PRE_SCRATCH_PROCESS_CLASSES[index]}|${pid}|${ppid}|${args}")
        break
      fi
    done
  done <<<"${process_snapshot}"
  [[ "${valid_rows}" -gt 0 ]] || die 'Pre-SCRATCH process snapshot is empty.'
  if [[ "${#relevant[@]}" -ne 0 ]]; then
    printf 'QUALIFICATION_PROCESS_CONFLICT: %s\n' "${relevant[@]}" >&2
    die 'A prohibited process exists immediately before the attempt-011 SCRATCH reservation.'
  fi
}

process_census() {
  local phase="$1" record observed process_snapshot line index args
  local valid_rows=0
  local -a relevant=()
  record="${EVIDENCE}/records/process-census-${phase}.json"
  assert_absent "${record}"
  process_snapshot="$(/usr/bin/ps -ww -eo pid=,ppid=,args=)" \
    || die "Could not obtain ${phase} process census."
  while IFS= read -r line; do
    [[ -n "${line}" ]] || continue
    [[ "${line}" =~ ^[[:space:]]*([0-9]+)[[:space:]]+([0-9]+)[[:space:]]+(.+[^[:space:]])[[:space:]]*$ ]] \
      || die "Malformed process-census row at ${phase}."
    args="${BASH_REMATCH[3]}"
    [[ -n "${args//[[:space:]]/}" ]] || die "Empty process argv at ${phase}."
    valid_rows=$((valid_rows + 1))
    for index in "${!PROCESS_PATTERNS[@]}"; do
      if [[ "${args}" =~ ${PROCESS_PATTERNS[index]} ]]; then
        relevant+=("${PROCESS_CLASSES[index]}|${line}")
        break
      fi
    done
  done <<<"${process_snapshot}"
  [[ "${valid_rows}" -gt 0 ]] || die "Process census is empty at ${phase}."
  if [[ "${#relevant[@]}" -ne 0 ]]; then
    printf '%s\n' "${relevant[@]}" >"${EVIDENCE}/tmp/process-census-${phase}.relevant"
    die "Relevant process census is nonzero at ${phase}; evidence retained."
  fi
  observed="$(utc_now)" || die "Could not timestamp ${phase} process census."
  printf '{"observed_date_utc":"%s","observation_scope":"%s","command":"ps -ww -eo pid=,ppid=,args=","relevant_process_count":0,"relevant_processes":[]}\n' \
    "${observed}" "${PROCESS_SCOPE}" >"${record}"
}

readonly -a FOCUSED_TESTS=(
  'tests/test_experiment016_compiler_facts_v2.py'
  'tests/test_experiment006_m4_sparse_multicast.py'
  'tests/test_experiment006_m4_device_contract.py'
  'tests/test_experiment006_m4_csl_source.py'
  'tests/test_experiment006_m4_runner.py'
  'tests/test_experiment006_m4_wrapper.py'
  'tests/test_experiment006_m4_compile_audit.py'
  'tests/test_experiment006_m4_preregistration_amendment_1.py'
  'tests/test_experiment006_m4_preregistration_amendment_2.py'
  'tests/test_experiment006_m4_activation_gate.py'
  'tests/test_experiment006_m4_run001_failure_closure.py'
  'tests/test_experiment006_m4_preregistration_amendment_3.py'
  'tests/test_experiment006_m4_run002_activation_gate.py'
  'tests/test_experiment006_m4_run002_container_bind_repair_addendum.py'
  'tests/test_experiment006_m4_run002_q4_attempt002_failure_closure.py'
  'tests/test_experiment006_m4_run002_mount_denial_semantics_erratum.py'
  'tests/test_experiment006_m4_run002_q4_attempt003_failure_closure.py'
  'tests/test_experiment006_m4_run002_python_isolation_semantics_erratum.py'
  'tests/test_experiment006_m4_run002_q4_attempt004_failure_closure.py'
  'tests/test_experiment006_m4_run002_home_containment_semantics_erratum.py'
  'tests/test_experiment006_m4_run002_q4_attempt005_failure_closure.py'
  'tests/test_experiment006_m4_run002_run001_replay_isolation_semantics_erratum.py'
  'tests/test_experiment006_m4_run002_q4_attempt006_failure_closure.py'
  'tests/test_experiment006_m4_run002_container_machine_id_semantics_erratum.py'
  'tests/test_experiment006_m4_run002_activation_receipt_provenance_erratum.py'
  'tests/test_experiment006_m4_run002_wrapper.py'
)
[[ "${#FOCUSED_TESTS[@]}" -eq 26 ]] || die 'Focused test-module inventory is not exactly 26.'

# Refuse backdating before creating any qualification state.
STARTED_UTC="$(utc_now)" || die 'Could not observe an accepted UTC timestamp.'
readonly STARTED_UTC

[[ "$(/usr/bin/id -un)" == 'ubuntu' ]] || die 'Qualifier must run as ubuntu.'
[[ "$(/usr/bin/hostname)" == 'ip-172-31-47-234' ]] || die 'Authorized hostname differs.'
HOST_PRIVATE_IPV4S="$(/usr/bin/hostname -I)" \
  || die 'Could not inspect host interface IPv4 identities.'
readonly HOST_PRIVATE_IPV4S
PRIVATE_IPV4_MATCHES="$(/usr/bin/printf '%s\n' "${HOST_PRIVATE_IPV4S}" | \
  /usr/bin/awk -v expected="${EXPECTED_PRIVATE_IPV4}" \
    '{ for (i = 1; i <= NF; i++) if ($i == expected) matches++ } END { print matches + 0 }')" \
  || die 'Could not count the authorized private IPv4 identity.'
readonly PRIVATE_IPV4_MATCHES
[[ "${PRIVATE_IPV4_MATCHES}" == '1' ]] \
  || die "Authorized private IPv4 is not present exactly once: ${HOST_PRIVATE_IPV4S}"
verify_file '/etc/machine-id' 33 \
  'b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968'
HOST_PYTHON="$(/usr/bin/readlink -f -- "${HOST_PYTHON_LINK}")" \
  || die 'Could not resolve the host Python symlink.'
readonly HOST_PYTHON
[[ "${HOST_PYTHON}" == /usr/bin/python3.* ]] \
  || die 'Canonical host Python target is outside the expected /usr/bin/python3.* family.'
assert_regular_nonsymlink "${HOST_PYTHON}"
[[ -x "${HOST_PYTHON}" ]] || die 'Canonical host Python target is not executable.'
HOST_PYTHON_IDENTITY="$(/usr/bin/stat -Lc '%d:%i:%s:%a:%U:%G' -- "${HOST_PYTHON}")" \
  || die 'Could not bind canonical host Python metadata.'
HOST_PYTHON_SHA256="$(sha256_file "${HOST_PYTHON}")" \
  || die 'Could not bind canonical host Python bytes.'
readonly HOST_PYTHON_IDENTITY HOST_PYTHON_SHA256
[[ "${HOST_PYTHON_IDENTITY}" =~ ^[0-9]+:[0-9]+:[0-9]+:[0-7]+:[^:]+:[^:]+$ \
    && "${HOST_PYTHON_SHA256}" =~ ^[0-9a-f]{64}$ ]] \
  || die 'Canonical host Python custody identity is malformed.'
verify_host_python
[[ "${#CS_PYTHON_LAUNCHER_STDERR_PREFIX}" -eq "${CS_PYTHON_LAUNCHER_STDERR_BYTES}" ]] \
  || die 'Frozen cs_python launcher stderr prefix byte count differs.'
[[ "$(printf '%s' "${CS_PYTHON_LAUNCHER_STDERR_PREFIX}" | /usr/bin/sha256sum | /usr/bin/awk '{print $1}')" == \
    "${CS_PYTHON_LAUNCHER_STDERR_SHA256}" ]] \
  || die 'Frozen cs_python launcher stderr prefix SHA-256 differs.'

verify_directory_mode "${PACKAGE}" 700
PACKAGE_MEMBER_LIST="$(/usr/bin/find "${PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate the attempt-011 package.'
readonly PACKAGE_MEMBER_LIST
[[ "${PACKAGE_MEMBER_LIST}" == $'m4-run002-q7-build-dcddfd803a2a-v7.py\nm4-run002-q7-qualify-dcddfd803a2a-attempt-011-v7.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nm4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json\nm4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json\nm4_run002_q4_attempt005_run001_replay_failure_closure_v1.json\nm4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json\nm4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure_v1.json\nm4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py\nverify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py\nverify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py\nverify_m4_run002_q4_attempt005_run001_replay_failure_closure.py\nverify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py\nverify_m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure.py\nverify_m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure.py\nwafer-qeq-m4-g14-dcddfd803a2a.bundle' ]] || die 'Attempt-011 package inventory differs from the exact seventeen-file contract.'
while IFS= read -r package_member; do
  package_member_path="${PACKAGE}/${package_member}"
  assert_regular_nonsymlink "${package_member_path}"
  [[ "$(mode_file "${package_member_path}")" == '400' \
      && "$(/usr/bin/stat -c '%U:%G:%h' -- "${package_member_path}")" == 'ubuntu:ubuntu:1' \
      && "$(/usr/bin/readlink -f -- "${package_member_path}")" == "${package_member_path}" ]] \
    || die "Attempt-011 package member custody differs: ${package_member}"
done <<<"${PACKAGE_MEMBER_LIST}"
assert_regular_nonsymlink "${PACKAGE}/${QUALIFIER_NAME}"
SELF_CANON="$(/usr/bin/readlink -f -- "$0")" || die 'Could not resolve qualifier path.'
readonly SELF_CANON
[[ "${SELF_CANON}" == "${PACKAGE}/${QUALIFIER_NAME}" ]] || die 'Qualifier path is not the canonical attempt-011 package member.'
[[ "$(mode_file "${SELF_CANON}")" == '400' ]] || die 'Qualifier mode differs from 0400.'

[[ "${BUILDER_INPUT}" == /* ]] || die 'Builder path must be absolute.'
[[ "${BUILDER_SHA256}" =~ ^[0-9a-f]{64}$ ]] || die 'Builder SHA-256 argument is malformed.'
[[ "${BUILDER_BYTES}" =~ ^[1-9][0-9]*$ ]] || die 'Builder byte-size argument is malformed.'
[[ "${BUILDER_SHA256}" == "${EXPECTED_BUILDER_SHA256}" \
    && "${BUILDER_BYTES}" == "${EXPECTED_BUILDER_BYTES}" ]] \
  || die 'Builder argv identity is not the qualifier-frozen builder identity.'
assert_regular_nonsymlink "${BUILDER_INPUT}"
BUILDER_CANON="$(/usr/bin/readlink -f -- "${BUILDER_INPUT}")" \
  || die 'Could not resolve builder path.'
readonly BUILDER_CANON
[[ "${BUILDER_CANON}" == "${BUILDER_INPUT}" ]] \
  || die 'Builder path must already be canonical and contain no symlink.'
[[ "${BUILDER_CANON}" == "${PACKAGE}/${BUILDER_NAME}" ]] || die 'Builder is not the canonical attempt-011 package member.'
verify_file "${BUILDER_CANON}" "${EXPECTED_BUILDER_BYTES}" "${EXPECTED_BUILDER_SHA256}"
[[ "$(mode_file "${BUILDER_CANON}")" == '400' ]] || die 'Builder mode differs from 0400.'

verify_file "${ATTEMPT002_PACKAGE_CLOSURE}" 26816 '133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48'
[[ "$(mode_file "${ATTEMPT002_PACKAGE_CLOSURE}")" == '400' ]] || die 'Standalone attempt-002 failure closure mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT002_PACKAGE_CLOSURE}")" == "${ATTEMPT002_PACKAGE_CLOSURE}" ]] || die 'Standalone attempt-002 failure closure path is not canonical.'
verify_file "${ATTEMPT002_PACKAGE_VERIFIER_V2}" 6400 '086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e'
[[ "$(mode_file "${ATTEMPT002_PACKAGE_VERIFIER_V2}")" == '400' ]] || die 'Standalone attempt-002 failure verifier-v2 mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT002_PACKAGE_VERIFIER_V2}")" == "${ATTEMPT002_PACKAGE_VERIFIER_V2}" ]] || die 'Standalone attempt-002 failure verifier-v2 path is not canonical.'
verify_file "${ATTEMPT003_PACKAGE_CLOSURE}" 17802 '68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1'
[[ "$(mode_file "${ATTEMPT003_PACKAGE_CLOSURE}")" == '400' ]] || die 'Standalone attempt-003 failure closure mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT003_PACKAGE_CLOSURE}")" == "${ATTEMPT003_PACKAGE_CLOSURE}" ]] || die 'Standalone attempt-003 failure closure path is not canonical.'
verify_file "${ATTEMPT003_PACKAGE_VERIFIER}" 16408 '095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0'
[[ "$(mode_file "${ATTEMPT003_PACKAGE_VERIFIER}")" == '400' ]] || die 'Standalone attempt-003 failure verifier mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT003_PACKAGE_VERIFIER}")" == "${ATTEMPT003_PACKAGE_VERIFIER}" ]] || die 'Standalone attempt-003 failure verifier path is not canonical.'
verify_file "${ATTEMPT004_PACKAGE_CLOSURE}" 18933 '53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b'
[[ "$(mode_file "${ATTEMPT004_PACKAGE_CLOSURE}")" == '400' ]] || die 'Standalone attempt-004 failure closure mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT004_PACKAGE_CLOSURE}")" == "${ATTEMPT004_PACKAGE_CLOSURE}" ]] || die 'Standalone attempt-004 failure closure path is not canonical.'
verify_file "${ATTEMPT004_PACKAGE_VERIFIER}" 21189 '8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9'
[[ "$(mode_file "${ATTEMPT004_PACKAGE_VERIFIER}")" == '400' ]] || die 'Standalone attempt-004 failure verifier mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT004_PACKAGE_VERIFIER}")" == "${ATTEMPT004_PACKAGE_VERIFIER}" ]] || die 'Standalone attempt-004 failure verifier path is not canonical.'
verify_file "${ATTEMPT005_PACKAGE_CLOSURE}" 29339 'e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a'
[[ "$(mode_file "${ATTEMPT005_PACKAGE_CLOSURE}")" == '400' ]] || die 'Standalone attempt-005 failure closure mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT005_PACKAGE_CLOSURE}")" == "${ATTEMPT005_PACKAGE_CLOSURE}" ]] || die 'Standalone attempt-005 failure closure path is not canonical.'
verify_file "${ATTEMPT005_PACKAGE_VERIFIER}" 32906 '04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3'
[[ "$(mode_file "${ATTEMPT005_PACKAGE_VERIFIER}")" == '400' ]] || die 'Standalone attempt-005 failure verifier mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT005_PACKAGE_VERIFIER}")" == "${ATTEMPT005_PACKAGE_VERIFIER}" ]] || die 'Standalone attempt-005 failure verifier path is not canonical.'
verify_file "${ATTEMPT006_PACKAGE_CLOSURE}" 14582 '38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8'
[[ "$(mode_file "${ATTEMPT006_PACKAGE_CLOSURE}")" == '400' ]] || die 'Standalone attempt-006 failure closure mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT006_PACKAGE_CLOSURE}")" == "${ATTEMPT006_PACKAGE_CLOSURE}" ]] || die 'Standalone attempt-006 failure closure path is not canonical.'
verify_file "${ATTEMPT006_PACKAGE_VERIFIER}" 26620 '416cda26dd181ce772a11269ea6d8a5fee0e083766e6f25875acf9b8bbd9bd10'
[[ "$(mode_file "${ATTEMPT006_PACKAGE_VERIFIER}")" == '400' ]] || die 'Standalone attempt-006 failure verifier mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT006_PACKAGE_VERIFIER}")" == "${ATTEMPT006_PACKAGE_VERIFIER}" ]] || die 'Standalone attempt-006 failure verifier path is not canonical.'
verify_file "${ATTEMPT008_PACKAGE_CLOSURE}" 14847 '0db64175b108c8c59929c58ed08a59424ca5d2e1c97e46ade000d62fc0a578ee'
[[ "$(mode_file "${ATTEMPT008_PACKAGE_CLOSURE}")" == '400' ]] || die 'Standalone attempt-008 failure closure mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT008_PACKAGE_CLOSURE}")" == "${ATTEMPT008_PACKAGE_CLOSURE}" ]] || die 'Standalone attempt-008 failure closure path is not canonical.'
verify_file "${ATTEMPT008_PACKAGE_VERIFIER}" 22464 'ffe75fb48237c87a429863a10462dd836c8cf7ae77913401c8134ea1c865ac06'
[[ "$(mode_file "${ATTEMPT008_PACKAGE_VERIFIER}")" == '400' ]] || die 'Standalone attempt-008 failure verifier mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT008_PACKAGE_VERIFIER}")" == "${ATTEMPT008_PACKAGE_VERIFIER}" ]] || die 'Standalone attempt-008 failure verifier path is not canonical.'
[[ "$(/usr/bin/stat -c '%h' -- "${ATTEMPT008_PACKAGE_CLOSURE}")" == '1' \
    && "$(/usr/bin/stat -c '%h' -- "${ATTEMPT008_PACKAGE_VERIFIER}")" == '1' ]] \
  || die 'Standalone attempt-008 closure replay inputs must each have link count one.'
verify_file "${ATTEMPT009_PACKAGE_CLOSURE}" 14874 '2724b03783661267ccf90df556cc88a2457c8fa3cc44df8db968f80996f04975'
[[ "$(mode_file "${ATTEMPT009_PACKAGE_CLOSURE}")" == '400' ]] || die 'Standalone attempt-009 failure closure mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT009_PACKAGE_CLOSURE}")" == "${ATTEMPT009_PACKAGE_CLOSURE}" ]] || die 'Standalone attempt-009 failure closure path is not canonical.'
verify_file "${ATTEMPT009_PACKAGE_VERIFIER}" 29497 '6b3e8568bf16e8515248d6dd1e393a8bfe5b440db58bc7e4d4ce334c1272db87'
verify_file "${BUNDLE}" 3698059 '8fdda32a892dfd06c0f888cc1b852b6cd8506949d509f073d31c2623c21aabf3'
[[ "$(mode_file "${ATTEMPT009_PACKAGE_VERIFIER}")" == '400' ]] || die 'Standalone attempt-009 failure verifier mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT009_PACKAGE_VERIFIER}")" == "${ATTEMPT009_PACKAGE_VERIFIER}" ]] || die 'Standalone attempt-009 failure verifier path is not canonical.'
[[ "$(/usr/bin/stat -c '%h' -- "${ATTEMPT009_PACKAGE_CLOSURE}")" == '1' \
    && "$(/usr/bin/stat -c '%h' -- "${ATTEMPT009_PACKAGE_VERIFIER}")" == '1' ]] \
  || die 'Standalone attempt-009 closure replay inputs must each have link count one.'

verify_directory_mode "${PRIOR_ATTEMPT008_PACKAGE}" 700
[[ "$(/usr/bin/stat -c '%U:%G' -- "${PRIOR_ATTEMPT008_PACKAGE}")" == 'ubuntu:ubuntu' ]] \
  || die 'Preserved attempt-008 package ownership differs.'
PRIOR_ATTEMPT008_PACKAGE_MEMBER_LIST="$(/usr/bin/find "${PRIOR_ATTEMPT008_PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
  || die 'Could not enumerate preserved attempt-008 package.'
readonly PRIOR_ATTEMPT008_PACKAGE_MEMBER_LIST
[[ "${PRIOR_ATTEMPT008_PACKAGE_MEMBER_LIST}" == $'m4-run002-q7-build-4082134d8c6b-v1.py\nm4-run002-q7-qualify-4082134d8c6b-attempt-008-v1.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nm4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json\nm4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json\nm4_run002_q4_attempt005_run001_replay_failure_closure_v1.json\nm4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py\nverify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py\nverify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py\nverify_m4_run002_q4_attempt005_run001_replay_failure_closure.py\nverify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py' ]] \
  || die 'Preserved attempt-008 package inventory differs from the original exact twelve-file contract.'
while IFS= read -r prior008_package_member; do
  prior008_package_member_path="${PRIOR_ATTEMPT008_PACKAGE}/${prior008_package_member}"
  assert_regular_nonsymlink "${prior008_package_member_path}"
  [[ "$(mode_file "${prior008_package_member_path}")" == '400' \
      && "$(/usr/bin/stat -c '%U:%G:%h' -- "${prior008_package_member_path}")" == 'ubuntu:ubuntu:1' \
      && "$(/usr/bin/readlink -f -- "${prior008_package_member_path}")" == "${prior008_package_member_path}" ]] \
    || die "Preserved attempt-008 package member custody differs: ${prior008_package_member}"
done <<<"${PRIOR_ATTEMPT008_PACKAGE_MEMBER_LIST}"
verify_file "${PRIOR_ATTEMPT008_BUILDER}" 113869 'b4efa4d299e6df96566b6924bcf2a8e1b13c977ecc4fc71aeb5600681bdfe6de'
verify_file "${PRIOR_ATTEMPT008_QUALIFIER}" 166440 'b957a8bf3ecddedb813ab31115b5b310dce7bc12ccfcccf7b87321fc4002f464'
verify_file "${PRIOR_ATTEMPT008_PACKAGE}/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json" 26816 '133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48'
verify_file "${PRIOR_ATTEMPT008_PACKAGE}/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json" 17802 '68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1'
verify_file "${PRIOR_ATTEMPT008_PACKAGE}/m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json" 18933 '53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b'
verify_file "${PRIOR_ATTEMPT008_PACKAGE}/m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json" 29339 'e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a'
verify_file "${PRIOR_ATTEMPT008_PACKAGE}/m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json" 14582 '38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8'
verify_file "${PRIOR_ATTEMPT008_PACKAGE}/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py" 6400 '086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e'
verify_file "${PRIOR_ATTEMPT008_PACKAGE}/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py" 16408 '095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0'
verify_file "${PRIOR_ATTEMPT008_PACKAGE}/verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py" 21189 '8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9'
verify_file "${PRIOR_ATTEMPT008_PACKAGE}/verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py" 32906 '04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3'
verify_file "${PRIOR_ATTEMPT008_PACKAGE}/verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py" 26620 '416cda26dd181ce772a11269ea6d8a5fee0e083766e6f25875acf9b8bbd9bd10'

assert_absent "${PRIOR_ATTEMPT008_ROOT}"
assert_absent "${PRIOR_ATTEMPT008_EVIDENCE}"
assert_absent "${PRIOR_ATTEMPT008_SCRATCH}"
assert_absent "${PRIOR_ATTEMPT008_UNBOUND_CONTROL}"
assert_absent "${PRIOR_ATTEMPT008_ROOT}/${Q4_REL}"
assert_absent "${PRIOR_ATTEMPT008_ROOT}/results/m4-v2-run-002"
assert_absent "${FAILED_ATTEMPT009_PACKAGE}"
assert_absent "${FAILED_ATTEMPT009_ROOT}"
assert_absent "${FAILED_ATTEMPT009_EVIDENCE}"
assert_absent "${FAILED_ATTEMPT009_SCRATCH}"
assert_absent "${FAILED_ATTEMPT009_UNBOUND_CONTROL}"
assert_absent "${FAILED_ATTEMPT009_ROOT}/${Q4_REL}"
assert_absent "${FAILED_ATTEMPT009_ROOT}/results/m4-v2-run-002"

assert_absent "${ROOT}"
assert_absent "${SCRATCH}"
assert_absent "${UNBOUND_CONTROL}"
assert_absent "${SUPERSEDED_ATTEMPT007_PACKAGE}"
assert_absent "${SUPERSEDED_ATTEMPT007_ROOT}"
assert_absent "${SUPERSEDED_ATTEMPT007_SCRATCH}"
assert_absent "${SUPERSEDED_ATTEMPT007_UNBOUND_CONTROL}"
assert_absent "${ABANDONED_G11_ATTEMPT008_PACKAGE}"
assert_absent "${ABANDONED_G11_ATTEMPT008_BUNDLE}"
assert_absent "${ABANDONED_G11_ATTEMPT008_ROOT}"
assert_absent "${ABANDONED_G11_ATTEMPT008_EVIDENCE}"
assert_absent "${ABANDONED_G11_ATTEMPT008_SCRATCH}"
assert_absent "${ABANDONED_G11_ATTEMPT008_UNBOUND_CONTROL}"
assert_absent "${Q4_OUTPUT}"
assert_absent "${RUN002_CLAIM}"
assert_absent "${RUN002_RESULTS}"

# Authenticate and preserve all prior Q4 attempt state before creating any
# attempt-011 namespace.
verify_directory_mode "${PRIOR_ATTEMPT002_PACKAGE}" 700
PRIOR_PACKAGE_MEMBER_LIST="$(/usr/bin/find "${PRIOR_ATTEMPT002_PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-002 package.'
readonly PRIOR_PACKAGE_MEMBER_LIST
[[ "${PRIOR_PACKAGE_MEMBER_LIST}" == $'m4-run002-q4-qualify-3d3a78f4-attempt-002-v2.sh\nverify-wafer-qeq-m4-q4-attempt001-failure-closure-v1.py\nwafer-qeq-m4-q4-attempt001-failure-closure-v1.json' ]] || die 'Preserved attempt-002 package inventory differs.'
verify_file "${PRIOR_ATTEMPT002_QUALIFIER}" 48012 '1eb3666d8d0468901abea9aa0595e3bc7a832665847256b4df92cf08c4c19756'
[[ "$(mode_file "${PRIOR_ATTEMPT002_QUALIFIER}")" == '400' ]] || die 'Preserved attempt-002 qualifier mode differs from 0400.'
verify_file "${ATTEMPT001_FAILURE_CLOSURE}" 10395 \
  '25c2a08daad3052a1874b8e96ff3b73ff38c825b040c97154894b1a36780671a'
[[ "$(mode_file "${ATTEMPT001_FAILURE_CLOSURE}")" == '400' ]] \
  || die 'Attempt-001 failure closure mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT001_FAILURE_CLOSURE}")" == "${ATTEMPT001_FAILURE_CLOSURE}" ]] \
  || die 'Attempt-001 failure closure path is not canonical.'

verify_file "${ATTEMPT001_FAILURE_VERIFIER}" 4208 \
  '6baedbaa351a583a2e93b6e4c779a58d262720b0ed0af3a252b1e3a10754bb5e'
[[ "$(mode_file "${ATTEMPT001_FAILURE_VERIFIER}")" == '400' ]] \
  || die 'Attempt-001 failure-closure verifier mode differs from 0400.'
[[ "$(/usr/bin/readlink -f -- "${ATTEMPT001_FAILURE_VERIFIER}")" == "${ATTEMPT001_FAILURE_VERIFIER}" ]] \
  || die 'Attempt-001 failure-closure verifier path is not canonical.'
verify_directory_mode "${PRIOR_ATTEMPT003_PACKAGE}" 700
PRIOR_ATTEMPT003_PACKAGE_MEMBER_LIST="$(/usr/bin/find "${PRIOR_ATTEMPT003_PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-003 package.'
readonly PRIOR_ATTEMPT003_PACKAGE_MEMBER_LIST
[[ "${PRIOR_ATTEMPT003_PACKAGE_MEMBER_LIST}" == $'m4-run002-q4-build-98b8805b-v4.py\nm4-run002-q4-qualify-98b8805b-attempt-003.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure.py' ]] || die 'Preserved attempt-003 package inventory differs.'
verify_file "${PRIOR_ATTEMPT003_QUALIFIER}" 57876 '863b3a4efb5c0cfa151f2f7276e19d94be02b61bd4097d7f907afcae84c9163b'
verify_file "${PRIOR_ATTEMPT003_BUILDER}" 70408 '512f3fefd5d52947f62f60282c5fc7abf37aa516c73d18acf830cdace762aefd'
verify_file "${PRIOR_ATTEMPT003_PACKAGE_CLOSURE}" 26816 '133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48'
verify_file "${PRIOR_ATTEMPT003_PACKAGE_VERIFIER}" 33541 'a17b9c28e8b7d92ab1d34994d5374b28d2d444485f219a59ef76f9a9acd55e2e'
for preserved_attempt003_member in \
  "${PRIOR_ATTEMPT003_QUALIFIER}" "${PRIOR_ATTEMPT003_BUILDER}" \
  "${PRIOR_ATTEMPT003_PACKAGE_CLOSURE}" "${PRIOR_ATTEMPT003_PACKAGE_VERIFIER}"; do
  [[ "$(mode_file "${preserved_attempt003_member}")" == '400' ]] \
    || die "Preserved attempt-003 package member mode differs from 0400: ${preserved_attempt003_member}"
done
verify_directory_mode "${PRIOR_ATTEMPT004_PACKAGE}" 700
PRIOR_ATTEMPT004_PACKAGE_MEMBER_LIST="$(/usr/bin/find "${PRIOR_ATTEMPT004_PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-004 package.'
readonly PRIOR_ATTEMPT004_PACKAGE_MEMBER_LIST
[[ "${PRIOR_ATTEMPT004_PACKAGE_MEMBER_LIST}" == $'m4-run002-q4-build-72a56bd5-v5.py\nm4-run002-q4-qualify-72a56bd5-attempt-004.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nm4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py\nverify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py' ]] || die 'Preserved attempt-004 package inventory differs.'
verify_file "${PRIOR_ATTEMPT004_QUALIFIER}" 67511 'fea5dcd67f0c54372a0a7a0f6d9a53795d6e28389680f7b1f2161f961a16fe78'
verify_file "${PRIOR_ATTEMPT004_BUILDER}" 77740 '41d2f830c8e7653959c7465430f0391e61d65711e324677782d7cef925e74f97'
verify_file "${PRIOR_ATTEMPT004_PACKAGE}/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json" 26816 '133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48'
verify_file "${PRIOR_ATTEMPT004_PACKAGE}/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py" 6400 '086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e'
verify_file "${PRIOR_ATTEMPT004_PACKAGE}/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json" 17802 '68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1'
verify_file "${PRIOR_ATTEMPT004_PACKAGE}/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py" 16408 '095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0'
while IFS= read -r preserved_attempt004_member; do
  [[ "$(mode_file "${PRIOR_ATTEMPT004_PACKAGE}/${preserved_attempt004_member}")" == '400' ]] || die "Preserved attempt-004 package member mode differs from 0400: ${preserved_attempt004_member}"
done <<<"${PRIOR_ATTEMPT004_PACKAGE_MEMBER_LIST}"

verify_directory_mode "${PRIOR_ATTEMPT005_PACKAGE}" 700
PRIOR_ATTEMPT005_PACKAGE_MEMBER_LIST="$(/usr/bin/find "${PRIOR_ATTEMPT005_PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-005 package.'
readonly PRIOR_ATTEMPT005_PACKAGE_MEMBER_LIST
[[ "${PRIOR_ATTEMPT005_PACKAGE_MEMBER_LIST}" == $'m4-run002-q4-build-75a03b23-v6.py\nm4-run002-q4-qualify-75a03b23-attempt-005-v2.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nm4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json\nm4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py\nverify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py\nverify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py' ]] || die 'Preserved attempt-005 package inventory differs.'
verify_file "${PRIOR_ATTEMPT005_QUALIFIER}" 90119 'b21b9026df54e9b093126246f5bd160d711d329c0a95b2aa735f3044dc97d1ad'
verify_file "${PRIOR_ATTEMPT005_BUILDER}" 90827 '144783fa9ce4e5a3685c47aa8f707e247879667538bdcfdccd91d25cfd5add46'
verify_file "${PRIOR_ATTEMPT005_PACKAGE}/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json" 26816 '133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48'
verify_file "${PRIOR_ATTEMPT005_PACKAGE}/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py" 6400 '086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e'
verify_file "${PRIOR_ATTEMPT005_PACKAGE}/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json" 17802 '68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1'
verify_file "${PRIOR_ATTEMPT005_PACKAGE}/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py" 16408 '095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0'
verify_file "${PRIOR_ATTEMPT005_PACKAGE}/m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json" 18933 '53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b'
verify_file "${PRIOR_ATTEMPT005_PACKAGE}/verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py" 21189 '8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9'
while IFS= read -r preserved_attempt005_member; do
  [[ "$(mode_file "${PRIOR_ATTEMPT005_PACKAGE}/${preserved_attempt005_member}")" == '400' ]] || die "Preserved attempt-005 package member mode differs from 0400: ${preserved_attempt005_member}"
done <<<"${PRIOR_ATTEMPT005_PACKAGE_MEMBER_LIST}"

verify_directory_mode "${PRIOR_ATTEMPT006_PACKAGE}" 700
PRIOR_ATTEMPT006_PACKAGE_MEMBER_LIST="$(/usr/bin/find "${PRIOR_ATTEMPT006_PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-006 package.'
readonly PRIOR_ATTEMPT006_PACKAGE_MEMBER_LIST
[[ "${PRIOR_ATTEMPT006_PACKAGE_MEMBER_LIST}" == $'m4-run002-q4-build-77131ff6-v7.py\nm4-run002-q4-qualify-77131ff6-attempt-006.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nm4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json\nm4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json\nm4_run002_q4_attempt005_run001_replay_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py\nverify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py\nverify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py\nverify_m4_run002_q4_attempt005_run001_replay_failure_closure.py' ]] || die 'Preserved attempt-006 package inventory differs.'
verify_file "${PRIOR_ATTEMPT006_QUALIFIER}" 111469 'd8b8899617add2c8d2e46338c64c4a615000165cdd65e02af05d07e9caf9bcaf'
verify_file "${PRIOR_ATTEMPT006_BUILDER}" 98146 '94ed7903d661c8d7f0d9b5f8af2ebf6386bedb4d2154923a9199fe52d6940dd2'
verify_file "${PRIOR_ATTEMPT006_PACKAGE}/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json" 26816 '133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48'
verify_file "${PRIOR_ATTEMPT006_PACKAGE}/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py" 6400 '086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e'
verify_file "${PRIOR_ATTEMPT006_PACKAGE}/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json" 17802 '68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1'
verify_file "${PRIOR_ATTEMPT006_PACKAGE}/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py" 16408 '095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0'
verify_file "${PRIOR_ATTEMPT006_PACKAGE}/m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json" 18933 '53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b'
verify_file "${PRIOR_ATTEMPT006_PACKAGE}/verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py" 21189 '8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9'
verify_file "${PRIOR_ATTEMPT006_PACKAGE}/m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json" 29339 'e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a'
verify_file "${PRIOR_ATTEMPT006_PACKAGE}/verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py" 32906 '04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3'
while IFS= read -r preserved_attempt006_member; do
  [[ "$(mode_file "${PRIOR_ATTEMPT006_PACKAGE}/${preserved_attempt006_member}")" == '400' ]] || die "Preserved attempt-006 package member mode differs from 0400: ${preserved_attempt006_member}"
done <<<"${PRIOR_ATTEMPT006_PACKAGE_MEMBER_LIST}"

verify_directory_mode "${PRIOR_ATTEMPT007_PACKAGE}" 700
PRIOR_ATTEMPT007_PACKAGE_MEMBER_LIST="$(/usr/bin/find "${PRIOR_ATTEMPT007_PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved successful attempt-007 package.'
readonly PRIOR_ATTEMPT007_PACKAGE_MEMBER_LIST
[[ "${PRIOR_ATTEMPT007_PACKAGE_MEMBER_LIST}" == $'m4-run002-q4-build-9c920868-v9.py\nm4-run002-q4-qualify-9c920868-attempt-007.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nm4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json\nm4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json\nm4_run002_q4_attempt005_run001_replay_failure_closure_v1.json\nm4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py\nverify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py\nverify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py\nverify_m4_run002_q4_attempt005_run001_replay_failure_closure.py\nverify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py' ]] || die 'Preserved successful attempt-007 package inventory differs.'
verify_file "${PRIOR_ATTEMPT007_QUALIFIER}" 146266 'cb5a6fa7f9e9d5977c77740d30bddde2dc2e6a59083c586da6e47b26def1635d'
verify_file "${PRIOR_ATTEMPT007_BUILDER}" 107000 '98153cdc311526a02ec715df316dd1226363faf39c9ef1800755c3946e7b1e94'
verify_file "${PRIOR_ATTEMPT007_PACKAGE}/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json" 26816 '133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48'
verify_file "${PRIOR_ATTEMPT007_PACKAGE}/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py" 6400 '086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e'
verify_file "${PRIOR_ATTEMPT007_PACKAGE}/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json" 17802 '68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1'
verify_file "${PRIOR_ATTEMPT007_PACKAGE}/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py" 16408 '095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0'
verify_file "${PRIOR_ATTEMPT007_PACKAGE}/m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json" 18933 '53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b'
verify_file "${PRIOR_ATTEMPT007_PACKAGE}/verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py" 21189 '8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9'
verify_file "${PRIOR_ATTEMPT007_PACKAGE}/m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json" 29339 'e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a'
verify_file "${PRIOR_ATTEMPT007_PACKAGE}/verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py" 32906 '04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3'
verify_file "${PRIOR_ATTEMPT007_PACKAGE}/m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json" 14582 '38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8'
verify_file "${PRIOR_ATTEMPT007_PACKAGE}/verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py" 26620 '416cda26dd181ce772a11269ea6d8a5fee0e083766e6f25875acf9b8bbd9bd10'
while IFS= read -r preserved_attempt007_member; do
  [[ "$(mode_file "${PRIOR_ATTEMPT007_PACKAGE}/${preserved_attempt007_member}")" == '400' ]] || die "Preserved successful attempt-007 package member mode differs from 0400: ${preserved_attempt007_member}"
done <<<"${PRIOR_ATTEMPT007_PACKAGE_MEMBER_LIST}"

verify_directory_mode "${PRIOR_ATTEMPT001_ROOT}" 700
verify_directory_mode "${PRIOR_ATTEMPT001_SCRATCH}" 700
verify_directory_mode "${PRIOR_ATTEMPT002_ROOT}" 700
verify_directory_mode "${PRIOR_ATTEMPT002_SCRATCH}" 700
verify_directory_mode "${PRIOR_ATTEMPT003_ROOT}" 700
verify_directory_mode "${PRIOR_ATTEMPT003_SCRATCH}" 700
verify_directory_mode "${PRIOR_ATTEMPT003_EVIDENCE}" 700
verify_directory_mode "${PRIOR_ATTEMPT004_ROOT}" 700
verify_directory_mode "${PRIOR_ATTEMPT004_SCRATCH}" 700
verify_directory_mode "${PRIOR_ATTEMPT004_EVIDENCE}" 700
verify_directory_mode "${PRIOR_ATTEMPT005_ROOT}" 700
verify_directory_mode "${PRIOR_ATTEMPT005_SCRATCH}" 700
verify_directory_mode "${PRIOR_ATTEMPT005_EVIDENCE}" 700
verify_directory_mode "${PRIOR_ATTEMPT006_ROOT}" 700
verify_directory_mode "${PRIOR_ATTEMPT006_SCRATCH}" 700
verify_directory_mode "${PRIOR_ATTEMPT006_EVIDENCE}" 700
verify_directory_mode "${PRIOR_ATTEMPT007_ROOT}" 700
verify_directory_mode "${PRIOR_ATTEMPT007_SCRATCH}" 700
verify_directory_mode "${PRIOR_ATTEMPT007_EVIDENCE}" 700
[[ "$(/usr/bin/git -C "${PRIOR_ATTEMPT004_ROOT}" rev-parse HEAD)" == "${G6}" ]] || die 'Preserved attempt-004 ROOT HEAD is not G6.'
[[ "$(/usr/bin/git -C "${PRIOR_ATTEMPT004_ROOT}" rev-parse 'HEAD^{tree}')" == 'e7ac3eb1d16a63fbc6500f384fa2e69435459da1' ]] || die 'Preserved attempt-004 ROOT tree differs.'
[[ -z "$(/usr/bin/git -C "${PRIOR_ATTEMPT004_ROOT}" status --porcelain=v1 --untracked-files=all)" ]] || die 'Preserved attempt-004 ROOT has a visible Git change.'
PRIOR_ATTEMPT004_SCRATCH_MEMBERS="$(/usr/bin/find "${PRIOR_ATTEMPT004_SCRATCH}" -mindepth 1 -printf '%P\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-004 SCRATCH.'
readonly PRIOR_ATTEMPT004_SCRATCH_MEMBERS
[[ "${PRIOR_ATTEMPT004_SCRATCH_MEMBERS}" == $'logs\nlogs/bundle-verify.exit-status\nlogs/bundle-verify.stderr\nlogs/bundle-verify.stdout\nlogs/clone.exit-status\nlogs/clone.stderr\nlogs/clone.stdout' ]] || die 'Preserved attempt-004 SCRATCH inventory differs.'
PRIOR_ATTEMPT004_EVIDENCE_CHILDREN="$(/usr/bin/find "${PRIOR_ATTEMPT004_EVIDENCE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-004 EVIDENCE.'
readonly PRIOR_ATTEMPT004_EVIDENCE_CHILDREN
[[ "${PRIOR_ATTEMPT004_EVIDENCE_CHILDREN}" == $'launch\nlogs\nrecords\ntmp' ]] || die 'Preserved attempt-004 EVIDENCE top-level inventory differs.'
PRIOR_ATTEMPT004_RECORD_MEMBERS="$(/usr/bin/find "${PRIOR_ATTEMPT004_EVIDENCE}/records" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-004 records.'
readonly PRIOR_ATTEMPT004_RECORD_MEMBERS
[[ "${PRIOR_ATTEMPT004_RECORD_MEMBERS}" == 'process-census-pre.json' ]] || die 'Preserved attempt-004 record inventory differs.'
PRIOR_ATTEMPT004_LOG_MEMBERS="$(/usr/bin/find "${PRIOR_ATTEMPT004_EVIDENCE}/logs" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-004 logs.'
readonly PRIOR_ATTEMPT004_LOG_MEMBERS
[[ "${PRIOR_ATTEMPT004_LOG_MEMBERS}" == $'bash-syntax.exit-status\nbash-syntax.stderr\nbash-syntax.stdout\nmount-probe.exit-status\nmount-probe.launcher-stderr\nmount-probe.stderr\nmount-probe.stdout\nq4-attempt002-failure-replay.exit-status\nq4-attempt002-failure-replay.launcher-stderr\nq4-attempt002-failure-replay.stderr\nq4-attempt002-failure-replay.stdout\nq4-attempt003-failure-replay.exit-status\nq4-attempt003-failure-replay.launcher-stderr\nq4-attempt003-failure-replay.stderr\nq4-attempt003-failure-replay.stdout' ]] || die 'Preserved attempt-004 log inventory differs.'
PRIOR_ATTEMPT004_TMP_MEMBERS="$(/usr/bin/find "${PRIOR_ATTEMPT004_EVIDENCE}/tmp" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-004 tmp evidence.'
readonly PRIOR_ATTEMPT004_TMP_MEMBERS
[[ "${PRIOR_ATTEMPT004_TMP_MEMBERS}" == $'g4-changes.actual\ng4-changes.expected\ng4r-changes.actual\ng4r-changes.expected\ng5-changes.actual\ng5-changes.expected\ng6-changes.actual\ng6-changes.expected\npe-before.csl\npe-reverse-normalized.csl' ]] || die 'Preserved attempt-004 tmp inventory differs.'
PRIOR_ATTEMPT004_LAUNCH_MEMBERS="$(/usr/bin/find "${PRIOR_ATTEMPT004_EVIDENCE}/launch" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-004 launch evidence.'
readonly PRIOR_ATTEMPT004_LAUNCH_MEMBERS
[[ "${PRIOR_ATTEMPT004_LAUNCH_MEMBERS}" == 'm4-run002-q4-build-72a56bd5-v5.py' ]] || die 'Preserved attempt-004 launch inventory differs.'
[[ "$(/usr/bin/find "${PRIOR_ATTEMPT004_EVIDENCE}" -print | /usr/bin/wc -l)" == '32' ]] || die 'Preserved attempt-004 EVIDENCE entry count differs.'
for prior004_directory in "${PRIOR_ATTEMPT004_EVIDENCE}/logs" "${PRIOR_ATTEMPT004_EVIDENCE}/records" "${PRIOR_ATTEMPT004_EVIDENCE}/tmp" "${PRIOR_ATTEMPT004_EVIDENCE}/launch"; do
  verify_directory_mode "${prior004_directory}" 700
done
[[ -z "$(/usr/bin/find "${PRIOR_ATTEMPT004_EVIDENCE}/logs" "${PRIOR_ATTEMPT004_EVIDENCE}/records" "${PRIOR_ATTEMPT004_EVIDENCE}/tmp" -type f ! -perm 0600 -print -quit)" ]] || die 'Preserved attempt-004 evidence file mode differs from 0600.'
[[ "$(mode_file "${PRIOR_ATTEMPT004_EVIDENCE}/launch/m4-run002-q4-build-72a56bd5-v5.py")" == '400' ]] || die 'Preserved attempt-004 staged builder mode differs from 0400.'
assert_absent "${PRIOR_ATTEMPT004_EVIDENCE}/records/mount-probe.json"
assert_absent "${PRIOR_ATTEMPT004_EVIDENCE}/records/qualified-output-probe.json"

[[ "$(/usr/bin/git -C "${PRIOR_ATTEMPT005_ROOT}" rev-parse HEAD)" == "${G7}" ]] || die 'Preserved attempt-005 ROOT HEAD is not G7.'
[[ "$(/usr/bin/git -C "${PRIOR_ATTEMPT005_ROOT}" rev-parse 'HEAD^{tree}')" == '5ff3496a7e2c150d4914a22637298b6978a96cb3' ]] || die 'Preserved attempt-005 ROOT tree differs.'
[[ -z "$(/usr/bin/git -C "${PRIOR_ATTEMPT005_ROOT}" status --porcelain=v1 --untracked-files=all)" ]] || die 'Preserved attempt-005 ROOT has a visible Git change.'
PRIOR_ATTEMPT005_SCRATCH_MEMBERS="$(/usr/bin/find "${PRIOR_ATTEMPT005_SCRATCH}" -mindepth 1 -printf '%P\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-005 SCRATCH.'
readonly PRIOR_ATTEMPT005_SCRATCH_MEMBERS
[[ "${PRIOR_ATTEMPT005_SCRATCH_MEMBERS}" == $'logs\nlogs/bundle-verify.exit-status\nlogs/bundle-verify.stderr\nlogs/bundle-verify.stdout\nlogs/clone.exit-status\nlogs/clone.stderr\nlogs/clone.stdout' ]] || die 'Preserved attempt-005 SCRATCH inventory differs.'
PRIOR_ATTEMPT005_EVIDENCE_CHILDREN="$(/usr/bin/find "${PRIOR_ATTEMPT005_EVIDENCE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-005 EVIDENCE.'
readonly PRIOR_ATTEMPT005_EVIDENCE_CHILDREN
[[ "${PRIOR_ATTEMPT005_EVIDENCE_CHILDREN}" == $'launch\nlogs\nrecords\ntmp' ]] || die 'Preserved attempt-005 EVIDENCE top-level inventory differs.'
PRIOR_ATTEMPT005_LOG_MEMBERS="$(/usr/bin/find "${PRIOR_ATTEMPT005_EVIDENCE}/logs" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-005 logs.'
readonly PRIOR_ATTEMPT005_LOG_MEMBERS
[[ "${PRIOR_ATTEMPT005_LOG_MEMBERS}" == $'bash-syntax.exit-status\nbash-syntax.stderr\nbash-syntax.stdout\nfailure-replay.exit-status\nfailure-replay.launcher-stderr\nfailure-replay.stderr\nfailure-replay.stdout\njunit-verify.exit-status\njunit-verify.launcher-stderr\njunit-verify.stderr\njunit-verify.stdout\nmount-probe.exit-status\nmount-probe.launcher-stderr\nmount-probe.stderr\nmount-probe.stdout\npytest.exit-status\npytest.launcher-stderr\npytest.stderr\npytest.stdout\nq4-attempt002-failure-replay.exit-status\nq4-attempt002-failure-replay.launcher-stderr\nq4-attempt002-failure-replay.stderr\nq4-attempt002-failure-replay.stdout\nq4-attempt003-failure-replay.exit-status\nq4-attempt003-failure-replay.launcher-stderr\nq4-attempt003-failure-replay.stderr\nq4-attempt003-failure-replay.stdout\nq4-attempt004-failure-replay.exit-status\nq4-attempt004-failure-replay.launcher-stderr\nq4-attempt004-failure-replay.stderr\nq4-attempt004-failure-replay.stdout' ]] || die 'Preserved attempt-005 log inventory differs.'
PRIOR_ATTEMPT005_RECORD_MEMBERS="$(/usr/bin/find "${PRIOR_ATTEMPT005_EVIDENCE}/records" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-005 records.'
readonly PRIOR_ATTEMPT005_RECORD_MEMBERS
[[ "${PRIOR_ATTEMPT005_RECORD_MEMBERS}" == $'focused-tests.junit.xml\nhome-containment-host.json\nmount-probe.json\nprocess-census-pre.json\nqualified-output-probe.json' ]] || die 'Preserved attempt-005 record inventory differs.'
PRIOR_ATTEMPT005_TMP_MEMBERS="$(/usr/bin/find "${PRIOR_ATTEMPT005_EVIDENCE}/tmp" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-005 tmp evidence.'
readonly PRIOR_ATTEMPT005_TMP_MEMBERS
[[ "${PRIOR_ATTEMPT005_TMP_MEMBERS}" == $'g4-changes.actual\ng4-changes.expected\ng4r-changes.actual\ng4r-changes.expected\ng5-changes.actual\ng5-changes.expected\ng6-changes.actual\ng6-changes.expected\ng7-changes.actual\ng7-changes.expected\npe-before.csl\npe-reverse-normalized.csl' ]] || die 'Preserved attempt-005 tmp inventory differs.'
PRIOR_ATTEMPT005_LAUNCH_MEMBERS="$(/usr/bin/find "${PRIOR_ATTEMPT005_EVIDENCE}/launch" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-005 launch evidence.'
readonly PRIOR_ATTEMPT005_LAUNCH_MEMBERS
[[ "${PRIOR_ATTEMPT005_LAUNCH_MEMBERS}" == 'm4-run002-q4-build-75a03b23-v6.py' ]] || die 'Preserved attempt-005 launch inventory differs.'
[[ "$(/usr/bin/find "${PRIOR_ATTEMPT005_EVIDENCE}" -print | /usr/bin/wc -l)" == '54' ]] || die 'Preserved attempt-005 EVIDENCE entry count differs.'
for prior005_directory in "${PRIOR_ATTEMPT005_EVIDENCE}/logs" "${PRIOR_ATTEMPT005_EVIDENCE}/records" "${PRIOR_ATTEMPT005_EVIDENCE}/tmp" "${PRIOR_ATTEMPT005_EVIDENCE}/launch"; do
  verify_directory_mode "${prior005_directory}" 700
done
[[ -z "$(/usr/bin/find "${PRIOR_ATTEMPT005_EVIDENCE}/logs" "${PRIOR_ATTEMPT005_EVIDENCE}/records" "${PRIOR_ATTEMPT005_EVIDENCE}/tmp" -type f ! -perm 0600 -print -quit)" ]] || die 'Preserved attempt-005 evidence file mode differs from 0600.'
[[ "$(mode_file "${PRIOR_ATTEMPT005_EVIDENCE}/launch/m4-run002-q4-build-75a03b23-v6.py")" == '400' ]] || die 'Preserved attempt-005 staged builder mode differs from 0400.'

[[ "$(/usr/bin/git -C "${PRIOR_ATTEMPT006_ROOT}" rev-parse HEAD)" == "${G8}" ]] || die 'Preserved attempt-006 ROOT HEAD is not G8.'
[[ "$(/usr/bin/git -C "${PRIOR_ATTEMPT006_ROOT}" rev-parse 'HEAD^{tree}')" == "${G8_TREE}" ]] || die 'Preserved attempt-006 ROOT tree differs.'
[[ -z "$(/usr/bin/git -C "${PRIOR_ATTEMPT006_ROOT}" status --porcelain=v1 --untracked-files=all)" ]] || die 'Preserved attempt-006 ROOT has a visible Git change.'
PRIOR_ATTEMPT006_SCRATCH_MEMBERS="$(/usr/bin/find "${PRIOR_ATTEMPT006_SCRATCH}" -mindepth 1 -printf '%P\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-006 SCRATCH.'
readonly PRIOR_ATTEMPT006_SCRATCH_MEMBERS
[[ "${PRIOR_ATTEMPT006_SCRATCH_MEMBERS}" == $'logs\nlogs/bundle-verify.exit-status\nlogs/bundle-verify.stderr\nlogs/bundle-verify.stdout\nlogs/clone.exit-status\nlogs/clone.stderr\nlogs/clone.stdout' ]] || die 'Preserved attempt-006 SCRATCH inventory differs.'
PRIOR_ATTEMPT006_EVIDENCE_CHILDREN="$(/usr/bin/find "${PRIOR_ATTEMPT006_EVIDENCE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-006 EVIDENCE.'
readonly PRIOR_ATTEMPT006_EVIDENCE_CHILDREN
[[ "${PRIOR_ATTEMPT006_EVIDENCE_CHILDREN}" == $'launch\nlogs\nrecords\ntmp' ]] || die 'Preserved attempt-006 EVIDENCE top-level inventory differs.'
PRIOR_ATTEMPT006_RECORD_MEMBERS="$(/usr/bin/find "${PRIOR_ATTEMPT006_EVIDENCE}/records" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-006 records.'
readonly PRIOR_ATTEMPT006_RECORD_MEMBERS
[[ "${PRIOR_ATTEMPT006_RECORD_MEMBERS}" == $'focused-tests.junit.xml\nhome-containment-host.json\nhost-only.json\nhost-parity.json\nmount-probe.json\none-shot-state-host.json\nprocess-census-post.json\nprocess-census-pre.json\nqualified-output-probe.json' ]] || die 'Preserved attempt-006 record inventory differs.'
readonly -a PRIOR_ATTEMPT006_LOG_BASES=(
  bash-syntax q4-attempt002-failure-replay q4-attempt003-failure-replay
  q4-attempt004-failure-replay q4-attempt005-failure-replay mount-probe pytest
  junit-verify failure-replay host-only inactive-gate q4-builder
)
for prior006_stage in "${PRIOR_ATTEMPT006_LOG_BASES[@]}"; do
  for prior006_suffix in stdout stderr exit-status; do
    assert_regular_nonsymlink "${PRIOR_ATTEMPT006_EVIDENCE}/logs/${prior006_stage}.${prior006_suffix}"
  done
  if [[ "${prior006_stage}" != 'bash-syntax' ]]; then
    assert_regular_nonsymlink "${PRIOR_ATTEMPT006_EVIDENCE}/logs/${prior006_stage}.launcher-stderr"
  fi
done
[[ "$(/usr/bin/find "${PRIOR_ATTEMPT006_EVIDENCE}/logs" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '47' ]] || die 'Preserved attempt-006 log inventory differs from 47 exact stage artifacts.'
PRIOR_ATTEMPT006_TMP_MEMBERS="$(/usr/bin/find "${PRIOR_ATTEMPT006_EVIDENCE}/tmp" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved attempt-006 tmp evidence.'
readonly PRIOR_ATTEMPT006_TMP_MEMBERS
[[ "${PRIOR_ATTEMPT006_TMP_MEMBERS}" == $'g4-changes.actual\ng4-changes.expected\ng4r-changes.actual\ng4r-changes.expected\ng5-changes.actual\ng5-changes.expected\ng6-changes.actual\ng6-changes.expected\ng7-changes.actual\ng7-changes.expected\ng8-changes.actual\ng8-changes.expected\npe-before.csl\npe-reverse-normalized.csl\npre-builder-utc.txt' ]] || die 'Preserved attempt-006 tmp inventory differs.'
[[ "$(/usr/bin/find "${PRIOR_ATTEMPT006_EVIDENCE}/launch" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" == 'm4-run002-q4-build-77131ff6-v7.py' ]] || die 'Preserved attempt-006 launch inventory differs.'
for prior006_directory in "${PRIOR_ATTEMPT006_EVIDENCE}/logs" "${PRIOR_ATTEMPT006_EVIDENCE}/records" "${PRIOR_ATTEMPT006_EVIDENCE}/tmp" "${PRIOR_ATTEMPT006_EVIDENCE}/launch"; do
  verify_directory_mode "${prior006_directory}" 700
done
[[ -z "$(/usr/bin/find "${PRIOR_ATTEMPT006_EVIDENCE}/logs" "${PRIOR_ATTEMPT006_EVIDENCE}/records" "${PRIOR_ATTEMPT006_EVIDENCE}/tmp" -type f ! -perm 0600 -print -quit)" ]] || die 'Preserved attempt-006 evidence file mode differs from 0600.'
[[ "$(mode_file "${PRIOR_ATTEMPT006_EVIDENCE}/launch/m4-run002-q4-build-77131ff6-v7.py")" == '400' ]] || die 'Preserved attempt-006 staged builder mode differs from 0400.'
verify_file "${PRIOR_ATTEMPT006_EVIDENCE}/logs/q4-builder.stdout" 0 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
verify_file "${PRIOR_ATTEMPT006_EVIDENCE}/logs/q4-builder.stderr" 48 'e8c26346426e584db3aed10097d35530835aa9361b092cc398acaea8d454d437'
verify_file "${PRIOR_ATTEMPT006_EVIDENCE}/logs/q4-builder.launcher-stderr" 223 '7e2d012506c55cc2b5e216e12cc91db22f1adf13292283a0c1161d240a8722ac'
verify_file "${PRIOR_ATTEMPT006_EVIDENCE}/logs/q4-builder.exit-status" 2 '4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865'

[[ "$(/usr/bin/git -C "${PRIOR_ATTEMPT007_ROOT}" symbolic-ref -q HEAD)" == "refs/heads/${BRANCH}" ]] || die 'Preserved successful attempt-007 ROOT symbolic HEAD differs.'
[[ "$(/usr/bin/git -C "${PRIOR_ATTEMPT007_ROOT}" rev-parse HEAD)" == "${G10}" ]] || die 'Preserved successful attempt-007 ROOT HEAD is not G10.'
[[ "$(/usr/bin/git -C "${PRIOR_ATTEMPT007_ROOT}" rev-parse 'HEAD^{tree}')" == "${G10_TREE}" ]] || die 'Preserved successful attempt-007 ROOT tree differs.'
[[ "$(/usr/bin/git -C "${PRIOR_ATTEMPT007_ROOT}" status --porcelain=v1 --untracked-files=all)" == "?? ${Q6_REL}" ]] || die 'Preserved successful attempt-007 ROOT status differs from sole Q6 output.'
verify_file "${PRIOR_ATTEMPT007_ROOT}/${Q6_REL}" 29374 '9816e7c4901a176e05d6ea680e4728f02c31f0136a7fedd58135c7f734b51212'
[[ "$(mode_file "${PRIOR_ATTEMPT007_ROOT}/${Q6_REL}")" == '600' ]] || die 'Preserved Q6 output mode differs from 0600.'

verify_directory_mode "${PRIOR_ATTEMPT007_SCRATCH}" 700
[[ "$(/usr/bin/stat -c '%U:%G' -- "${PRIOR_ATTEMPT007_SCRATCH}")" == 'ubuntu:ubuntu' ]] \
  || die 'Preserved successful attempt-007 SCRATCH ownership differs.'
PRIOR_ATTEMPT007_SCRATCH_MEMBERS="$(/usr/bin/find "${PRIOR_ATTEMPT007_SCRATCH}" -mindepth 1 -printf '%P\n' | /usr/bin/sort)" || die 'Could not enumerate preserved successful attempt-007 SCRATCH.'
readonly PRIOR_ATTEMPT007_SCRATCH_MEMBERS
[[ "${PRIOR_ATTEMPT007_SCRATCH_MEMBERS}" == $'logs\nlogs/bundle-verify.exit-status\nlogs/bundle-verify.stderr\nlogs/bundle-verify.stdout\nlogs/clone.exit-status\nlogs/clone.stderr\nlogs/clone.stdout\npost-builder-one-shot-state.json' ]] || die 'Preserved successful attempt-007 SCRATCH inventory differs from the canonical exact eight-entry tree.'
verify_directory_mode "${PRIOR_ATTEMPT007_SCRATCH}/logs" 700
[[ "$(/usr/bin/stat -c '%U:%G' -- "${PRIOR_ATTEMPT007_SCRATCH}/logs")" == 'ubuntu:ubuntu' ]] \
  || die 'Preserved successful attempt-007 SCRATCH/logs ownership differs.'
for prior007_scratch_relative in \
  logs/bundle-verify.exit-status logs/bundle-verify.stderr logs/bundle-verify.stdout \
  logs/clone.exit-status logs/clone.stderr logs/clone.stdout \
  post-builder-one-shot-state.json; do
  prior007_scratch_file="${PRIOR_ATTEMPT007_SCRATCH}/${prior007_scratch_relative}"
  assert_regular_nonsymlink "${prior007_scratch_file}"
  [[ "$(mode_file "${prior007_scratch_file}")" == '600' \
      && "$(/usr/bin/stat -c '%U:%G:%h' -- "${prior007_scratch_file}")" == 'ubuntu:ubuntu:1' ]] \
    || die "Preserved successful attempt-007 SCRATCH file custody differs: ${prior007_scratch_relative}"
done
verify_file "${PRIOR_ATTEMPT007_SCRATCH}/logs/clone.exit-status" 2 \
  '9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa'
verify_file "${PRIOR_ATTEMPT007_SCRATCH}/logs/bundle-verify.exit-status" 2 \
  '9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa'
verify_prior_attempt007_post_builder_record

PRIOR_ATTEMPT007_EVIDENCE_CHILDREN="$(/usr/bin/find "${PRIOR_ATTEMPT007_EVIDENCE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved successful attempt-007 EVIDENCE.'
readonly PRIOR_ATTEMPT007_EVIDENCE_CHILDREN
[[ "${PRIOR_ATTEMPT007_EVIDENCE_CHILDREN}" == $'launch\nlogs\nrecords\ntmp' ]] || die 'Preserved successful attempt-007 EVIDENCE top-level inventory differs.'
PRIOR_ATTEMPT007_RECORD_MEMBERS="$(/usr/bin/find "${PRIOR_ATTEMPT007_EVIDENCE}/records" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved successful attempt-007 records.'
readonly PRIOR_ATTEMPT007_RECORD_MEMBERS
[[ "${PRIOR_ATTEMPT007_RECORD_MEMBERS}" == $'focused-tests.junit.xml\nhome-containment-host.json\nhost-machine-identity.json\nhost-only.json\nhost-parity.json\nmount-probe.json\none-shot-state-host.json\nprocess-census-post.json\nprocess-census-pre.json\nqualified-output-probe.json' ]] || die 'Preserved successful attempt-007 record inventory differs.'
readonly -a PRIOR_ATTEMPT007_LOG_BASES=(
  bash-syntax failure-replay host-only inactive-gate junit-verify mount-probe pytest
  q4-attempt002-failure-replay q4-attempt003-failure-replay
  q4-attempt004-failure-replay q4-attempt005-failure-replay
  q4-attempt006-failure-replay q4-builder
)
for prior007_stage in "${PRIOR_ATTEMPT007_LOG_BASES[@]}"; do
  for prior007_suffix in stdout stderr exit-status; do
    assert_regular_nonsymlink "${PRIOR_ATTEMPT007_EVIDENCE}/logs/${prior007_stage}.${prior007_suffix}"
  done
  if [[ "${prior007_stage}" != 'bash-syntax' ]]; then
    assert_regular_nonsymlink "${PRIOR_ATTEMPT007_EVIDENCE}/logs/${prior007_stage}.launcher-stderr"
  fi
done
[[ "$(/usr/bin/find "${PRIOR_ATTEMPT007_EVIDENCE}/logs" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '51' ]] || die 'Preserved successful attempt-007 log inventory differs from 51 exact artifacts.'
PRIOR_ATTEMPT007_TMP_MEMBERS="$(/usr/bin/find "${PRIOR_ATTEMPT007_EVIDENCE}/tmp" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" || die 'Could not enumerate preserved successful attempt-007 tmp evidence.'
readonly PRIOR_ATTEMPT007_TMP_MEMBERS
[[ "${PRIOR_ATTEMPT007_TMP_MEMBERS}" == $'g10-changes.actual\ng10-changes.expected\ng4-changes.actual\ng4-changes.expected\ng4r-changes.actual\ng4r-changes.expected\ng5-changes.actual\ng5-changes.expected\ng6-changes.actual\ng6-changes.expected\ng7-changes.actual\ng7-changes.expected\ng8-changes.actual\ng8-changes.expected\ng9-changes.actual\ng9-changes.expected\npe-before.csl\npe-reverse-normalized.csl\npre-builder-utc.txt' ]] || die 'Preserved successful attempt-007 tmp inventory differs.'
[[ "$(/usr/bin/find "${PRIOR_ATTEMPT007_EVIDENCE}/launch" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" == 'm4-run002-q4-build-9c920868-v9.py' ]] || die 'Preserved successful attempt-007 launch inventory differs.'
[[ "$(/usr/bin/find "${PRIOR_ATTEMPT007_EVIDENCE}" -print | /usr/bin/wc -l)" == '86' ]] || die 'Preserved successful attempt-007 EVIDENCE entry count differs.'
for prior007_directory in "${PRIOR_ATTEMPT007_EVIDENCE}/logs" "${PRIOR_ATTEMPT007_EVIDENCE}/records" "${PRIOR_ATTEMPT007_EVIDENCE}/tmp" "${PRIOR_ATTEMPT007_EVIDENCE}/launch"; do
  verify_directory_mode "${prior007_directory}" 700
done
[[ -z "$(/usr/bin/find "${PRIOR_ATTEMPT007_EVIDENCE}/logs" "${PRIOR_ATTEMPT007_EVIDENCE}/records" "${PRIOR_ATTEMPT007_EVIDENCE}/tmp" -type f ! -perm 0600 -print -quit)" ]] || die 'Preserved successful attempt-007 evidence file mode differs from 0600.'
[[ "$(mode_file "${PRIOR_ATTEMPT007_EVIDENCE}/launch/m4-run002-q4-build-9c920868-v9.py")" == '400' ]] || die 'Preserved successful attempt-007 staged builder mode differs from 0400.'
verify_file "${PRIOR_ATTEMPT007_UNBOUND_CONTROL}" 37 '54585aefa9bbab91f14886510799ab06d2f814c645c8201f2be805764367ebc6'
[[ "$(mode_file "${PRIOR_ATTEMPT007_UNBOUND_CONTROL}")" == '400' ]] || die 'Preserved successful attempt-007 unbound-control mode differs from 0400.'

for preserved_root in "${PRIOR_ATTEMPT001_ROOT}" "${PRIOR_ATTEMPT002_ROOT}" "${PRIOR_ATTEMPT003_ROOT}" "${PRIOR_ATTEMPT004_ROOT}" "${PRIOR_ATTEMPT005_ROOT}" "${PRIOR_ATTEMPT006_ROOT}" "${PRIOR_ATTEMPT007_ROOT}" "${CANONICAL_SOURCE_ROOT}"; do
  assert_absent "${preserved_root}/${Q4_V2_REL}"
  assert_absent "${preserved_root}/${Q4_V3_REL}"
  assert_absent "${preserved_root}/${Q4_V4_REL}"
  assert_absent "${preserved_root}/${Q4_V5_REL}"
  assert_absent "${preserved_root}/${Q4_REL}"
  assert_absent "${preserved_root}/results/m4-v2-run-002"
done
for pre_q6_root in "${PRIOR_ATTEMPT001_ROOT}" "${PRIOR_ATTEMPT002_ROOT}" "${PRIOR_ATTEMPT003_ROOT}" "${PRIOR_ATTEMPT004_ROOT}" "${PRIOR_ATTEMPT005_ROOT}" "${PRIOR_ATTEMPT006_ROOT}" "${CANONICAL_SOURCE_ROOT}"; do
  assert_absent "${pre_q6_root}/${Q6_REL}"
done
assert_absent "${PRIOR_ATTEMPT003_UNBOUND_CONTROL}"
verify_file "${PRIOR_UNBOUND_CONTROL}" 37 'fc5caf87f2672458ec28f452cee8247ab52abd1235dc365ad22267836ddf646f'
[[ "$(mode_file "${PRIOR_UNBOUND_CONTROL}")" == '600' ]] || die 'Preserved prior unbound-control mode differs from 0600.'
verify_file "${PRIOR_ATTEMPT004_UNBOUND_CONTROL}" 37 'c42773c34277209279f94264d7517e9f3ba1dec815732e8f32faacbcef6cb112'
[[ "$(mode_file "${PRIOR_ATTEMPT004_UNBOUND_CONTROL}")" == '600' ]] || die 'Preserved attempt-004 unbound-control mode differs from 0600.'
verify_file "${PRIOR_ATTEMPT005_UNBOUND_CONTROL}" 37 '68694cee35defbc8dc8899e8af0128f9fb3f648cc005b23127313879fae6be06'
[[ "$(mode_file "${PRIOR_ATTEMPT005_UNBOUND_CONTROL}")" == '400' ]] || die 'Preserved attempt-005 unbound-control mode differs from 0400.'
verify_file "${PRIOR_ATTEMPT006_UNBOUND_CONTROL}" 37 '319b577efe63b4a5e6cfb273b8914e16e301f322bb95c621a1294b7e177a77e6'
[[ "$(mode_file "${PRIOR_ATTEMPT006_UNBOUND_CONTROL}")" == '400' ]] || die 'Preserved attempt-006 unbound-control mode differs from 0400.'
PRIOR_ATTEMPT001_TO_003_STATE_BEFORE="$(attempt001_to003_state_digest)" || die 'Could not hash preserved attempt-001 through attempt-003 state before attempt-011.'
readonly PRIOR_ATTEMPT001_TO_003_STATE_BEFORE
[[ "${PRIOR_ATTEMPT001_TO_003_STATE_BEFORE}" =~ ^[0-9a-f]{64}$ ]] || die 'Preserved attempt-001 through attempt-003 state digest is malformed.'
PRIOR_ATTEMPT004_STATE_BEFORE="$(attempt004_state_digest)" || die 'Could not hash preserved attempt-004 state before attempt-011.'
readonly PRIOR_ATTEMPT004_STATE_BEFORE
[[ "${PRIOR_ATTEMPT004_STATE_BEFORE}" =~ ^[0-9a-f]{64}$ ]] || die 'Preserved attempt-004 state digest is malformed.'
PRIOR_ATTEMPT005_STATE_BEFORE="$(attempt005_state_digest)" || die 'Could not hash preserved attempt-005 state before attempt-011.'
readonly PRIOR_ATTEMPT005_STATE_BEFORE
[[ "${PRIOR_ATTEMPT005_STATE_BEFORE}" =~ ^[0-9a-f]{64}$ ]] || die 'Preserved attempt-005 state digest is malformed.'
PRIOR_ATTEMPT006_STATE_BEFORE="$(attempt006_state_digest)" || die 'Could not hash preserved attempt-006 state before attempt-011.'
readonly PRIOR_ATTEMPT006_STATE_BEFORE
[[ "${PRIOR_ATTEMPT006_STATE_BEFORE}" =~ ^[0-9a-f]{64}$ ]] || die 'Preserved attempt-006 state digest is malformed.'
PRIOR_ATTEMPT007_STATE_BEFORE="$(attempt007_state_digest)" || die 'Could not hash preserved successful attempt-007 state before attempt-011.'
readonly PRIOR_ATTEMPT007_STATE_BEFORE
[[ "${PRIOR_ATTEMPT007_STATE_BEFORE}" =~ ^[0-9a-f]{64}$ ]] || die 'Preserved successful attempt-007 state digest is malformed.'
PRIOR_ATTEMPT008_STATE_BEFORE="$(attempt008_state_digest)" || die 'Could not capture the preserved attempt-008 full-hash state manifest before attempt-011.'
readonly PRIOR_ATTEMPT008_STATE_BEFORE
[[ "${PRIOR_ATTEMPT008_STATE_BEFORE}" =~ ^[0-9a-f]{64}$ ]] || die 'Preserved attempt-008 state digest is malformed.'
assert_unlaunched_attempt010_absent
UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE="$(unlaunched_attempt010_absence_digest)"
readonly UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE
[[ "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" =~ ^[0-9a-f]{64}$ ]] || die 'Unlaunched attempt-010 absence digest is malformed.'
[[ "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" == "${EXPECTED_UNLAUNCHED_ATTEMPT010_ABSENCE_SHA256}" ]] \
  || die 'Unlaunched attempt-010 seven-path absence digest differs from the frozen contract.'
FAILED_ATTEMPT009_ABSENCE_BEFORE="$(failed_attempt009_absence_digest)" || die 'Could not hash failed attempt-009 namespace absences before attempt-011.'
readonly FAILED_ATTEMPT009_ABSENCE_BEFORE
[[ "${FAILED_ATTEMPT009_ABSENCE_BEFORE}" =~ ^[0-9a-f]{64}$ ]] || die 'Failed attempt-009 absence digest is malformed.'

[[ ! -L "${LOCK}" ]] || die 'Simulator lock path is a symlink.'
if [[ ! -e "${LOCK}" ]]; then : >"${LOCK}" || die 'Could not exclusively create simulator lock file.'; fi
[[ -f "${LOCK}" && ! -L "${LOCK}" ]] || die 'Simulator lock is not a regular non-symlink file.'
exec 9>>"${LOCK}"
[[ "$(/usr/bin/stat -Lc '%d:%i' /proc/$$/fd/9)" == "$(/usr/bin/stat -Lc '%d:%i' -- "${LOCK}")" ]] \
  || die 'Simulator lock descriptor/path identity differs.'
/usr/bin/flock -n 9 || die 'Simulator lock is already held.'

verify_sha_only "${SIF}" '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
verify_sha_only "${CS_PYTHON}" '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
verify_sha_only "${CSLC}" 'e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3'
verify_sha_only "${SDK_DEBUG_SHELL}" 'd6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9'
[[ -x "${CS_PYTHON}" ]] || die 'Authenticated cs_python is not executable.'

verify_file "${BUNDLE}" "${EXPECTED_BUNDLE_BYTES}" "${EXPECTED_BUNDLE_SHA256}"
[[ "$(/usr/bin/readlink -f -- "${BUNDLE}")" == "${BUNDLE}" ]] || die 'Bundle path is not canonical.'
[[ "$(mode_file "${BUNDLE}")" == '400' ]] || die 'G14 bundle mode differs from 0400.'
[[ "$(/usr/bin/stat -c '%U:%G:%h' -- "${BUNDLE}")" == 'ubuntu:ubuntu:1' ]] \
  || die 'G14 bundle owner or link count differs.'
BUNDLE_HEADS="$(/usr/bin/git bundle list-heads "${BUNDLE}")" \
  || die 'Could not enumerate G14 bundle heads.'
readonly BUNDLE_HEADS
[[ "${BUNDLE_HEADS}" == "${G14} HEAD" ]] \
  || die 'G14 bundle does not contain exactly the sole frozen HEAD ref.'
verify_file "${EXTERNAL_ARCHIVE}" 133120 \
  'e2ca2fe06d25cd78f8f3a507749c82eed14a72b4bdb7b6c34ba478dcbcc813c3'
verify_claim_state

verify_file "${DATASET_SOURCE}/manifest.json" 7098 \
  '2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b'
verify_file "${DATASET_SOURCE}/arrays.npz" 1485578 \
  '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83'
verify_file "${DATASET_SOURCE}/source-evidence.npz" 1746382 \
  '9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74'
DATASET_MEMBER_LIST="$(/usr/bin/find "${DATASET_SOURCE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
  || die 'Could not enumerate canonical dataset.'
readonly DATASET_MEMBER_LIST
[[ "${DATASET_MEMBER_LIST}" == $'arrays.npz\nmanifest.json\nsource-evidence.npz' ]] \
  || die 'Canonical dataset member set differs.'
verify_file "${GATE_E_SOURCE}" 30082067 \
  'd0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f'

verify_no_prohibited_processes_before_scratch
/usr/bin/mkdir -m 700 -- "${SCRATCH}"
/usr/bin/mkdir -m 700 -- "${SCRATCH}/logs"
verify_directory_mode "${SCRATCH}" 700
verify_directory_mode "${SCRATCH}/logs" 700
[[ "$(/usr/bin/stat -c '%U:%G' -- "${SCRATCH}")" == 'ubuntu:ubuntu' \
    && "$(/usr/bin/stat -c '%U:%G' -- "${SCRATCH}/logs")" == 'ubuntu:ubuntu' ]] \
  || die 'Fresh attempt-011 SCRATCH directory ownership differs.'
run_scratch_logged q7-attempt008-failure-replay 0 \
  /usr/bin/env -i \
    HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin \
    LC_ALL=C LANG=C PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 \
    "${HOST_PYTHON}" -I -B "${ATTEMPT008_PACKAGE_VERIFIER}" \
      --closure "${ATTEMPT008_PACKAGE_CLOSURE}"
verify_file "${SCRATCH}/logs/q7-attempt008-failure-replay.stdout" 723 \
  'e413dda75929207fb4429c5e5d1465a82f257ae7e17f74000114307850f5e831'
verify_file "${SCRATCH}/logs/q7-attempt008-failure-replay.stderr" 0 \
  'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
verify_file "${SCRATCH}/logs/q7-attempt008-failure-replay.exit-status" 2 \
  '9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa'
[[ "$(<"${SCRATCH}/logs/q7-attempt008-failure-replay.stdout")" == \
    "${EXPECTED_ATTEMPT008_REPLAY_RESULT}" ]] \
  || die 'Standalone attempt-008 failure closure replay output differs.'
run_scratch_logged q7-attempt009-failure-replay 0 \
  /usr/bin/env -i \
    HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin \
    LC_ALL=C LANG=C PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 \
    "${HOST_PYTHON}" -I -B "${ATTEMPT009_PACKAGE_VERIFIER}" \
      --closure "${ATTEMPT009_PACKAGE_CLOSURE}"
verify_file "${SCRATCH}/logs/q7-attempt009-failure-replay.stdout" 420 \
  '324e80a6f4f1e2f2b4160c093c6e961c3691b12112b4b9263f4fee03472a30a9'
verify_file "${SCRATCH}/logs/q7-attempt009-failure-replay.stderr" 0 \
  'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
verify_file "${SCRATCH}/logs/q7-attempt009-failure-replay.exit-status" 2 \
  '9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa'
[[ "$(<"${SCRATCH}/logs/q7-attempt009-failure-replay.stdout")" == \
    "${EXPECTED_ATTEMPT009_REPLAY_RESULT}" ]] \
  || die 'Standalone attempt-009 failure closure replay output differs.'
FAILED_ATTEMPT009_ABSENCE_PRECHECKOUT="$(failed_attempt009_absence_digest)" || die 'Could not rehash failed attempt-009 namespace absences before source checkout.'
readonly FAILED_ATTEMPT009_ABSENCE_PRECHECKOUT
[[ "${FAILED_ATTEMPT009_ABSENCE_PRECHECKOUT}" == "${FAILED_ATTEMPT009_ABSENCE_BEFORE}" ]] \
  || die 'Failed attempt-009 namespace absences changed before source checkout.'
readonly TMPDIR="${SCRATCH}"
export TMPDIR

# Atomically reserve the fresh ROOT so git clone cannot silently accept a raced
# pre-existing empty destination. Bind the directory identity across clone.
/usr/bin/mkdir -m 700 -- "${ROOT}" || die 'Could not exclusively reserve fresh clone root.'
verify_directory_mode "${ROOT}" 700
[[ "$(/usr/bin/stat -c '%U' -- "${ROOT}")" == 'ubuntu' ]] \
  || die 'Reserved clone root is not owned by ubuntu.'
ROOT_RESERVED_DEVICE_INODE="$(/usr/bin/stat -Lc '%d:%i' -- "${ROOT}")" \
  || die 'Could not identify reserved clone root.'
readonly ROOT_RESERVED_DEVICE_INODE
[[ "${ROOT_RESERVED_DEVICE_INODE}" =~ ^[0-9]+:[0-9]+$ ]] \
  || die 'Reserved clone root device:inode is malformed.'
[[ -z "$(/usr/bin/find "${ROOT}" -mindepth 1 -print -quit)" ]] \
  || die 'Reserved clone root is not exactly empty.'
run_scratch_logged clone 0 \
  /usr/bin/git clone --no-checkout --no-local -- "${BUNDLE}" "${ROOT}"
verify_directory_mode "${ROOT}" 700
[[ "$(/usr/bin/stat -c '%U' -- "${ROOT}")" == 'ubuntu' ]] \
  || die 'Clone root is not owned by ubuntu after clone.'
[[ "$(/usr/bin/stat -Lc '%d:%i' -- "${ROOT}")" == "${ROOT_RESERVED_DEVICE_INODE}" ]] \
  || die 'Clone replaced the exclusively reserved root directory.'
run_scratch_logged bundle-verify 0 /usr/bin/git -C "${ROOT}" bundle verify "${BUNDLE}"
verify_file "${BUNDLE}" "${EXPECTED_BUNDLE_BYTES}" "${EXPECTED_BUNDLE_SHA256}"
verify_file "${BUILDER_CANON}" "${EXPECTED_BUILDER_BYTES}" "${EXPECTED_BUILDER_SHA256}"
verify_file "${ATTEMPT002_PACKAGE_CLOSURE}" 26816 '133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48'
verify_file "${ATTEMPT002_PACKAGE_VERIFIER_V2}" 6400 '086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e'
verify_file "${ATTEMPT003_PACKAGE_CLOSURE}" 17802 '68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1'
verify_file "${ATTEMPT003_PACKAGE_VERIFIER}" 16408 '095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0'
verify_file "${ATTEMPT004_PACKAGE_CLOSURE}" 18933 '53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b'
verify_file "${ATTEMPT004_PACKAGE_VERIFIER}" 21189 '8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9'
verify_file "${ATTEMPT005_PACKAGE_CLOSURE}" 29339 'e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a'
verify_file "${ATTEMPT005_PACKAGE_VERIFIER}" 32906 '04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3'
verify_file "${ATTEMPT006_PACKAGE_CLOSURE}" 14582 '38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8'
verify_file "${ATTEMPT006_PACKAGE_VERIFIER}" 26620 '416cda26dd181ce772a11269ea6d8a5fee0e083766e6f25875acf9b8bbd9bd10'
verify_file "${ATTEMPT008_PACKAGE_CLOSURE}" 14847 '0db64175b108c8c59929c58ed08a59424ca5d2e1c97e46ade000d62fc0a578ee'
verify_file "${ATTEMPT008_PACKAGE_VERIFIER}" 22464 'ffe75fb48237c87a429863a10462dd836c8cf7ae77913401c8134ea1c865ac06'
verify_file "${ATTEMPT009_PACKAGE_CLOSURE}" 14874 '2724b03783661267ccf90df556cc88a2457c8fa3cc44df8db968f80996f04975'
verify_file "${ATTEMPT009_PACKAGE_VERIFIER}" 29497 '6b3e8568bf16e8515248d6dd1e393a8bfe5b440db58bc7e4d4ce334c1272db87'
verify_file "${BUNDLE}" 3698059 '8fdda32a892dfd06c0f888cc1b852b6cd8506949d509f073d31c2623c21aabf3'
PRIOR_ATTEMPT008_STATE_PRELAUNCH="$(attempt008_state_digest)" \
  || die 'Could not reauthenticate the preserved attempt-008 full-hash state manifest before source checkout.'
readonly PRIOR_ATTEMPT008_STATE_PRELAUNCH
[[ "${PRIOR_ATTEMPT008_STATE_PRELAUNCH}" == "${PRIOR_ATTEMPT008_STATE_BEFORE}" ]] \
  || die 'Preserved attempt-008 package, shared G12 bundle, or downstream-absence state changed before source checkout.'

/usr/bin/git -C "${ROOT}" config --local core.hooksPath /dev/null
/usr/bin/git -C "${ROOT}" config --local core.fsmonitor false
/usr/bin/git -C "${ROOT}" remote set-url origin "${REMOTE}"
/usr/bin/git -C "${ROOT}" checkout -b "${BRANCH}" "${G14}"
[[ "$(/usr/bin/git -C "${ROOT}" symbolic-ref -q HEAD)" == "refs/heads/${BRANCH}" ]] \
  || die 'Local branch symbolic HEAD differs.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD)" == "${G14}" ]] || die 'Local branch HEAD is not G14.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^{tree}')" == "${G14_TREE}" ]] || die 'G14 source tree differs.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD^)" == "${G13}" ]] || die 'G14 parent is not G13.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse "${G13}^{tree}")" == "${G13_TREE}" ]] || die 'G13 tree differs.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^')" == "${G12}" ]] || die 'G14 lineage does not contain G12 at depth two.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse "${G12}^{tree}")" == "${G12_TREE}" ]] || die 'G12 tree differs.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^')" == "${G11}" ]] || die 'G14 lineage does not contain G11 at depth three.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^')" == "${A}" ]] || die 'G14 lineage does not contain A at depth four.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^')" == "${Q6}" ]] || die 'G14 lineage does not contain Q6 at depth five.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^')" == "${G10}" ]] || die 'G14 lineage does not contain G10 at depth six.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^')" == "${G9}" ]] || die 'G14 lineage does not contain G9 at depth seven.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^')" == "${G8}" ]] || die 'G14 lineage does not contain G8 at depth eight.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^')" == "${G7}" ]] || die 'G14 lineage does not contain G7 at depth nine.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^^')" == "${G6}" ]] || die 'G14 lineage does not contain G6 at depth ten.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^^^')" == "${G5}" ]] || die 'G14 lineage does not contain G5 at depth eleven.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^^^^')" == "${G4R}" ]] || die 'G14 lineage does not contain G4R at depth twelve.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^^^^^')" == "${G4}" ]] || die 'G14 lineage does not contain G4 at depth thirteen.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^^^^^^')" == "${G3}" ]] || die 'G14 lineage does not contain G3 at depth fourteen.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^^^^^^^')" == "${R}" ]] || die 'G14 lineage does not contain R at depth fifteen.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^^^^^^^^')" == "${F}" ]] || die 'G14 lineage does not contain F at depth sixteen.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse "${G11}^{tree}")" == "${G11_TREE}" ]] || die 'G11 tree differs.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse "${A}^{tree}")" == "${A_TREE}" ]] || die 'A tree differs.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse "${Q6}^{tree}")" == "${Q6_TREE}" ]] || die 'Q6 tree differs.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse "${G10}^{tree}")" == "${G10_TREE}" ]] || die 'G10 tree differs.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse "${G9}^{tree}")" == "${G9_TREE}" ]] || die 'G9 tree differs.'
POST_CLONE_BUNDLE_HEADS="$(/usr/bin/git bundle list-heads "${BUNDLE}")" \
  || die 'Could not re-enumerate G14 bundle heads after local branch creation.'
readonly POST_CLONE_BUNDLE_HEADS
[[ "${POST_CLONE_BUNDLE_HEADS}" == "${BUNDLE_HEADS}" \
    && "${POST_CLONE_BUNDLE_HEADS}" == "${G14} HEAD" ]] \
  || die 'G14 sole-HEAD bundle identity changed during clone.'
SOURCE_REF_INVENTORY="$(/usr/bin/git -C "${ROOT}" show-ref)" \
  || die 'Could not enumerate source refs after local branch creation.'
readonly SOURCE_REF_INVENTORY
[[ "${SOURCE_REF_INVENTORY}" == "${G14} refs/heads/${BRANCH}" ]] \
  || die 'Source ref inventory is not exactly the authenticated local G14 branch.'
[[ "$(/usr/bin/git -C "${ROOT}" config --get remote.origin.url)" == "${REMOTE}" ]] \
  || die 'Repository remote identity differs.'
assert_absent "${ROOT}/${Q4_V2_REL}"
assert_absent "${ROOT}/${Q4_V3_REL}"
assert_absent "${ROOT}/${Q4_V4_REL}"
assert_absent "${ROOT}/${Q4_V5_REL}"
assert_absent "${ROOT}/${Q4_REL}"

verify_file "${ROOT}/${Q4_ATTEMPT002_CLOSURE_REL}" 26816 '133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48'
verify_file "${ROOT}/${Q4_ATTEMPT002_VERIFIER_V2_REL}" 6400 '086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e'
verify_file "${ROOT}/${Q4_ATTEMPT003_CLOSURE_REL}" 17802 '68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1'
verify_file "${ROOT}/${Q4_ATTEMPT003_VERIFIER_REL}" 16408 '095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0'
verify_file "${ROOT}/${Q4_ATTEMPT004_CLOSURE_REL}" 18933 '53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b'
verify_file "${ROOT}/${Q4_ATTEMPT004_VERIFIER_REL}" 21189 '8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9'
verify_file "${ROOT}/${Q4_ATTEMPT005_CLOSURE_REL}" 29339 'e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a'
verify_file "${ROOT}/${Q4_ATTEMPT005_VERIFIER_REL}" 32906 '04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3'
verify_file "${ROOT}/${Q4_ATTEMPT006_CLOSURE_REL}" 14582 '38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8'
verify_file "${ROOT}/${Q4_ATTEMPT006_VERIFIER_REL}" 26620 '416cda26dd181ce772a11269ea6d8a5fee0e083766e6f25875acf9b8bbd9bd10'
/usr/bin/cmp -s -- "${ATTEMPT002_PACKAGE_CLOSURE}" "${ROOT}/${Q4_ATTEMPT002_CLOSURE_REL}" || die 'Standalone and tracked attempt-002 closures differ.'
/usr/bin/cmp -s -- "${ATTEMPT002_PACKAGE_VERIFIER_V2}" "${ROOT}/${Q4_ATTEMPT002_VERIFIER_V2_REL}" || die 'Standalone and tracked attempt-002 verifier-v2 files differ.'
/usr/bin/cmp -s -- "${ATTEMPT003_PACKAGE_CLOSURE}" "${ROOT}/${Q4_ATTEMPT003_CLOSURE_REL}" || die 'Standalone and tracked attempt-003 closures differ.'
/usr/bin/cmp -s -- "${ATTEMPT003_PACKAGE_VERIFIER}" "${ROOT}/${Q4_ATTEMPT003_VERIFIER_REL}" || die 'Standalone and tracked attempt-003 verifiers differ.'
/usr/bin/cmp -s -- "${ATTEMPT004_PACKAGE_CLOSURE}" "${ROOT}/${Q4_ATTEMPT004_CLOSURE_REL}" || die 'Standalone and tracked attempt-004 closures differ.'
/usr/bin/cmp -s -- "${ATTEMPT004_PACKAGE_VERIFIER}" "${ROOT}/${Q4_ATTEMPT004_VERIFIER_REL}" || die 'Standalone and tracked attempt-004 verifiers differ.'
/usr/bin/cmp -s -- "${ATTEMPT005_PACKAGE_CLOSURE}" "${ROOT}/${Q4_ATTEMPT005_CLOSURE_REL}" || die 'Standalone and tracked attempt-005 closures differ.'
/usr/bin/cmp -s -- "${ATTEMPT005_PACKAGE_VERIFIER}" "${ROOT}/${Q4_ATTEMPT005_VERIFIER_REL}" || die 'Standalone and tracked attempt-005 verifiers differ.'
/usr/bin/cmp -s -- "${ATTEMPT006_PACKAGE_CLOSURE}" "${ROOT}/${Q4_ATTEMPT006_CLOSURE_REL}" || die 'Standalone and tracked attempt-006 closures differ.'
/usr/bin/cmp -s -- "${ATTEMPT006_PACKAGE_VERIFIER}" "${ROOT}/${Q4_ATTEMPT006_VERIFIER_REL}" || die 'Standalone and tracked attempt-006 verifiers differ.'

assert_absent "${ROOT}/results"
assert_absent "${EVIDENCE}"
/usr/bin/mkdir -m 700 -- "${ROOT}/results"
[[ -d "${ROOT}/results" && ! -L "${ROOT}/results" \
    && "$(/usr/bin/readlink -f -- "${ROOT}/results")" == "${ROOT}/results" ]] \
  || die 'Fresh results parent identity differs.'
[[ "$(mode_file "${ROOT}/results")" == '700' ]] \
  || die 'Fresh results parent mode differs from 0700.'
/usr/bin/mkdir -m 700 -- "${EVIDENCE}"
/usr/bin/mkdir -m 700 -- "${EVIDENCE}/logs" "${EVIDENCE}/records" "${EVIDENCE}/tmp" "${EVIDENCE}/launch"
assert_absent "${HOST_MACHINE_IDENTITY_RECORD}"
HOST_MACHINE_IDENTITY_CUSTODY_CREATED="$(host_machine_identity_evidence create)" \
  || die 'Could not create exact host machine-identity evidence.'
readonly HOST_MACHINE_IDENTITY_CUSTODY_CREATED
[[ "${HOST_MACHINE_IDENTITY_CUSTODY_CREATED}" == '{'*'}' ]] \
  || die 'Created host machine-identity custody line is malformed.'
assert_regular_nonsymlink "${HOST_MACHINE_IDENTITY_RECORD}"
[[ "$(mode_file "${HOST_MACHINE_IDENTITY_RECORD}")" == '600' ]] \
  || die 'Host machine-identity evidence mode differs from 0600.'

# Consume all five tracked terminal closures exactly once, in order, before the
# mount probe or any other substantive qualification stage. The package copies
# were authenticated before namespace creation and compared byte-for-byte with
# these tracked G14 members above.
run_cs_logged q4-attempt002-failure-replay 0 \
  -I -B "${ROOT}/${Q4_ATTEMPT002_VERIFIER_V2_REL}" \
  --closure "${ROOT}/${Q4_ATTEMPT002_CLOSURE_REL}"
verify_file "${EVIDENCE}/logs/q4-attempt002-failure-replay.stdout" 506 '567bda62874d488ec63e649bff3d1983788bd5dd3f2df04f020a8b4d750c8ad3'
verify_file "${EVIDENCE}/logs/q4-attempt002-failure-replay.stderr" 0 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
verify_file "${EVIDENCE}/logs/q4-attempt002-failure-replay.launcher-stderr" 175 'e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e'
verify_file "${EVIDENCE}/logs/q4-attempt002-failure-replay.exit-status" 2 '9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa'
run_cs_logged q4-attempt003-failure-replay 0 \
  -I -B "${ROOT}/${Q4_ATTEMPT003_VERIFIER_REL}" \
  --closure "${ROOT}/${Q4_ATTEMPT003_CLOSURE_REL}"
verify_file "${EVIDENCE}/logs/q4-attempt003-failure-replay.stdout" 586 '39499b22352d1ef77fd89d3e64f416cb1df830b729afdd02695368580c8aa0c1'
verify_file "${EVIDENCE}/logs/q4-attempt003-failure-replay.stderr" 0 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
verify_file "${EVIDENCE}/logs/q4-attempt003-failure-replay.launcher-stderr" 175 'e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e'
verify_file "${EVIDENCE}/logs/q4-attempt003-failure-replay.exit-status" 2 '9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa'
run_cs_logged q4-attempt004-failure-replay 0 \
  -I -B "${ROOT}/${Q4_ATTEMPT004_VERIFIER_REL}" \
  --closure "${ROOT}/${Q4_ATTEMPT004_CLOSURE_REL}"
verify_file "${EVIDENCE}/logs/q4-attempt004-failure-replay.stdout" 679 '5071761f0082dd23ffd1d9a6c0d015c3fda75934a8e4d8be31ff2f01f7a76966'
verify_file "${EVIDENCE}/logs/q4-attempt004-failure-replay.stderr" 0 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
verify_file "${EVIDENCE}/logs/q4-attempt004-failure-replay.launcher-stderr" 175 'e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e'
verify_file "${EVIDENCE}/logs/q4-attempt004-failure-replay.exit-status" 2 '9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa'
run_cs_logged q4-attempt005-failure-replay 0 \
  -I -B "${ROOT}/${Q4_ATTEMPT005_VERIFIER_REL}" \
  --closure "${ROOT}/${Q4_ATTEMPT005_CLOSURE_REL}"
verify_file "${EVIDENCE}/logs/q4-attempt005-failure-replay.stdout" 600 '0959124d8afbd6adfbe7225dd853e12278ae4e20ecc6b57af3bf5c25c85d0515'
verify_file "${EVIDENCE}/logs/q4-attempt005-failure-replay.stderr" 0 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
verify_file "${EVIDENCE}/logs/q4-attempt005-failure-replay.launcher-stderr" 175 'e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e'
verify_file "${EVIDENCE}/logs/q4-attempt005-failure-replay.exit-status" 2 '9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa'
run_cs_logged q4-attempt006-failure-replay 0 \
  -I -B "${ROOT}/${Q4_ATTEMPT006_VERIFIER_REL}" \
  --closure "${ROOT}/${Q4_ATTEMPT006_CLOSURE_REL}"
verify_file "${EVIDENCE}/logs/q4-attempt006-failure-replay.stdout" 726 'b5774e84e88e351371f8b59f2bf25d44e03a0e8caf3b61cd28eb4fe9553092b3'
verify_file "${EVIDENCE}/logs/q4-attempt006-failure-replay.stderr" 0 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
verify_file "${EVIDENCE}/logs/q4-attempt006-failure-replay.launcher-stderr" 175 'e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e'
verify_file "${EVIDENCE}/logs/q4-attempt006-failure-replay.exit-status" 2 '9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa'

assert_absent "${UNBOUND_CONTROL}"
printf '%s\n' 'waferqeq-q7-unbound-control-dcddfd803a2a' >"${UNBOUND_CONTROL}"
/usr/bin/chmod 400 -- "${UNBOUND_CONTROL}"
verify_file "${UNBOUND_CONTROL}" 41 "${UNBOUND_CONTROL_SHA256}"
[[ "$(mode_file "${UNBOUND_CONTROL}")" == '400' ]] || die 'Attempt-011 unbound control mode differs from 0400.'
CONTROL_BEFORE_DEVICE_INODE="$(/usr/bin/stat -Lc '%d:%i' -- "${UNBOUND_CONTROL}")" || die 'Could not identify attempt-011 unbound control before probe.'
readonly CONTROL_BEFORE_DEVICE_INODE
[[ "${CONTROL_BEFORE_DEVICE_INODE}" =~ ^[0-9]+:[0-9]+$ ]] || die 'Attempt-011 unbound control device:inode is malformed.'

copy_new_file "${BUILDER_CANON}" "${STAGED_BUILDER}" 400
verify_file "${STAGED_BUILDER}" "${EXPECTED_BUILDER_BYTES}" "${EXPECTED_BUILDER_SHA256}"
[[ "$(mode_file "${STAGED_BUILDER}")" == '400' ]] || die 'Staged builder mode differs.'

/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status --no-renames -r "${G13}" "${G14}" >"${EVIDENCE}/tmp/g14-changes.actual"
printf '%s' $'A\texperiments/006_cho105_sparse_wse/M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_2026-09-02.md\nM\texperiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh\nM\texperiments/006_cho105_sparse_wse/m4_run002_activation_gate.py\nA\ttests/fixtures/m4_run002_activation_repair_g13_63b7b66052e0_inactive_v1.json\nM\ttests/test_experiment006_m4_run002_activation_gate.py\nM\ttests/test_experiment006_m4_run002_activation_receipt_provenance_erratum.py\nA\ttests/test_experiment006_m4_run002_post_activation_focused_suite.py\nM\ttests/test_experiment006_m4_run002_wrapper.py\n' >"${EVIDENCE}/tmp/g14-changes.expected"
/usr/bin/cmp -s -- "${EVIDENCE}/tmp/g14-changes.expected" "${EVIDENCE}/tmp/g14-changes.actual" || die 'G14 diff is not the exact eight-path post-activation test-fixture repair allowlist.'

/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status --no-renames -r "${G12}" "${G13}" >"${EVIDENCE}/tmp/g13-changes.actual"
printf '%s' $'A\texperiments/006_cho105_sparse_wse/M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM_2026-09-02.md\nM\texperiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh\nM\texperiments/006_cho105_sparse_wse/m4_run002_activation_gate.py\nM\ttests/test_experiment006_m4_run002_activation_gate.py\nM\ttests/test_experiment006_m4_run002_wrapper.py\n' >"${EVIDENCE}/tmp/g13-changes.expected"
/usr/bin/cmp -s -- "${EVIDENCE}/tmp/g13-changes.expected" "${EVIDENCE}/tmp/g13-changes.actual" || die 'G13 diff is not the exact five-path endpoint/window repair allowlist.'

/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status --no-renames -r "${G11}" "${G12}" >"${EVIDENCE}/tmp/g12-changes.actual"
printf '%s' $'A\texperiments/006_cho105_sparse_wse/M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM_2026-08-19.md\nM\texperiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh\nM\texperiments/006_cho105_sparse_wse/m4_run002_activation_gate.py\nM\ttests/test_experiment006_m4_run002_activation_gate.py\nM\ttests/test_experiment006_m4_run002_wrapper.py\n' >"${EVIDENCE}/tmp/g12-changes.expected"
/usr/bin/cmp -s -- "${EVIDENCE}/tmp/g12-changes.expected" "${EVIDENCE}/tmp/g12-changes.actual" || die 'G12 diff is not the exact five-path qualification-namespace repair allowlist.'

/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status --no-renames -r "${A}" "${G11}" >"${EVIDENCE}/tmp/g11-changes.actual"
printf '%s' $'A\texperiments/006_cho105_sparse_wse/M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_2026-08-19.md\nM\texperiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh\nM\texperiments/006_cho105_sparse_wse/m4_run002_activation_gate.py\nA\tprovenance/protocol_freezes/m4_sparse_multicast_run002_activation_repair_v1.json\nM\ttests/test_experiment006_m4_preregistration_amendment_3.py\nM\ttests/test_experiment006_m4_run002_activation_gate.py\nA\ttests/test_experiment006_m4_run002_activation_receipt_provenance_erratum.py\nM\ttests/test_experiment006_m4_run002_container_bind_repair_addendum.py\nM\ttests/test_experiment006_m4_run002_wrapper.py\n' >"${EVIDENCE}/tmp/g11-changes.expected"
/usr/bin/cmp -s -- "${EVIDENCE}/tmp/g11-changes.expected" "${EVIDENCE}/tmp/g11-changes.actual" || die 'G11 diff is not the exact nine-path activation-receipt provenance repair allowlist.'

A_CHANGE_ACTUAL="$(/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status --no-renames -r "${Q6}" "${A}")" || die 'Could not inspect the one-path A ledger.'
readonly A_CHANGE_ACTUAL
[[ "${A_CHANGE_ACTUAL}" == $'M\tprovenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json' ]] || die 'A diff is not the exact one-path active Amendment 3 receipt ledger.'
Q6_CHANGE_ACTUAL="$(/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status --no-renames -r "${G10}" "${Q6}")" || die 'Could not inspect the one-path Q6 ledger.'
readonly Q6_CHANGE_ACTUAL
[[ "${Q6_CHANGE_ACTUAL}" == $'A\tprovenance/qualifications/m4_sparse_multicast_run002_preactivation_v6.json' ]] || die 'Q6 diff is not the exact one-path qualification custody ledger.'

/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status --no-renames -r "${G9}" "${G10}" \
  >"${EVIDENCE}/tmp/g10-changes.actual"
printf '%s\n' \
  $'M\texperiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh' \
  $'M\texperiments/006_cho105_sparse_wse/m4_run002_activation_gate.py' \
  $'M\ttests/test_experiment006_m4_run002_activation_gate.py' \
  $'M\ttests/test_experiment006_m4_run002_wrapper.py' \
  >"${EVIDENCE}/tmp/g10-changes.expected"
/usr/bin/cmp -s -- "${EVIDENCE}/tmp/g10-changes.expected" "${EVIDENCE}/tmp/g10-changes.actual" || die 'G10 diff is not the exact four-file governance repair allowlist.'

/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status --no-renames -r "${G8}" "${G9}" \
  >"${EVIDENCE}/tmp/g9-changes.actual"
printf '%s\n' \
  $'A\texperiments/006_cho105_sparse_wse/M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_2026-08-18.md' \
  $'M\texperiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh' \
  $'M\texperiments/006_cho105_sparse_wse/m4_run002_activation_gate.py' \
  $'A\tprovenance/m4/m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json' \
  $'M\ttests/test_experiment006_m4_run002_activation_gate.py' \
  $'A\ttests/test_experiment006_m4_run002_container_machine_id_semantics_erratum.py' \
  $'A\ttests/test_experiment006_m4_run002_q4_attempt006_failure_closure.py' \
  $'M\ttests/test_experiment006_m4_run002_wrapper.py' \
  $'A\ttools/verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py' \
  >"${EVIDENCE}/tmp/g9-changes.expected"
/usr/bin/cmp -s -- "${EVIDENCE}/tmp/g9-changes.expected" "${EVIDENCE}/tmp/g9-changes.actual" || die 'G9 diff is not the exact nine-file governance allowlist.'

/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status --no-renames -r "${G7}" "${G8}" \
  >"${EVIDENCE}/tmp/g8-changes.actual"
printf '%s\n' \
  $'A\texperiments/006_cho105_sparse_wse/M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_2026-08-18.md' \
  $'M\texperiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh' \
  $'M\texperiments/006_cho105_sparse_wse/m4_run002_activation_gate.py' \
  $'A\tprovenance/m4/m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json' \
  $'M\ttests/test_experiment006_m4_run002_activation_gate.py' \
  $'A\ttests/test_experiment006_m4_run002_q4_attempt005_failure_closure.py' \
  $'A\ttests/test_experiment006_m4_run002_run001_replay_isolation_semantics_erratum.py' \
  $'M\ttests/test_experiment006_m4_run002_wrapper.py' \
  $'A\ttools/verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py' \
  $'A\ttools/verify_m4_v2_run001_failure_closure_v2.py' \
  >"${EVIDENCE}/tmp/g8-changes.expected"
/usr/bin/cmp -s -- "${EVIDENCE}/tmp/g8-changes.expected" "${EVIDENCE}/tmp/g8-changes.actual" || die 'G8 diff is not the exact ten-file governance allowlist.'

/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status --no-renames -r "${G6}" "${G7}" \
  >"${EVIDENCE}/tmp/g7-changes.actual"
printf '%s\n' \
  $'A\texperiments/006_cho105_sparse_wse/M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_2026-08-17.md' \
  $'M\texperiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh' \
  $'M\texperiments/006_cho105_sparse_wse/m4_run002_activation_gate.py' \
  $'A\tprovenance/m4/m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json' \
  $'M\ttests/test_experiment006_m4_run002_activation_gate.py' \
  $'A\ttests/test_experiment006_m4_run002_home_containment_semantics_erratum.py' \
  $'A\ttests/test_experiment006_m4_run002_q4_attempt004_failure_closure.py' \
  $'M\ttests/test_experiment006_m4_run002_wrapper.py' \
  $'A\ttools/verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py' \
  >"${EVIDENCE}/tmp/g7-changes.expected"
/usr/bin/cmp -s -- "${EVIDENCE}/tmp/g7-changes.expected" "${EVIDENCE}/tmp/g7-changes.actual" || die 'G7 diff is not the exact nine-file governance allowlist.'

/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status --no-renames -r "${G5}" "${G6}" \
  >"${EVIDENCE}/tmp/g6-changes.actual"
printf '%s\n' \
  $'A\texperiments/006_cho105_sparse_wse/M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_2026-08-17.md' \
  $'M\texperiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh' \
  $'M\texperiments/006_cho105_sparse_wse/m4_run002_activation_gate.py' \
  $'A\tprovenance/m4/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json' \
  $'M\ttests/test_experiment006_m4_run002_activation_gate.py' \
  $'A\ttests/test_experiment006_m4_run002_python_isolation_semantics_erratum.py' \
  $'M\ttests/test_experiment006_m4_run002_q4_attempt002_failure_closure.py' \
  $'A\ttests/test_experiment006_m4_run002_q4_attempt003_failure_closure.py' \
  $'M\ttests/test_experiment006_m4_run002_wrapper.py' \
  $'A\ttools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py' \
  $'A\ttools/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py' \
  >"${EVIDENCE}/tmp/g6-changes.expected"
/usr/bin/cmp -s -- "${EVIDENCE}/tmp/g6-changes.expected" "${EVIDENCE}/tmp/g6-changes.actual" || die 'G6 diff is not the exact eleven-file governance allowlist.'

/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status --no-renames -r "${G4R}" "${G5}" \
  >"${EVIDENCE}/tmp/g5-changes.actual"
printf '%s\n' \
  $'A\texperiments/006_cho105_sparse_wse/M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_2026-08-17.md' \
  $'M\texperiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh' \
  $'M\texperiments/006_cho105_sparse_wse/m4_run002_activation_gate.py' \
  $'A\tprovenance/m4/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json' \
  $'M\ttests/test_experiment006_m4_run002_activation_gate.py' \
  $'A\ttests/test_experiment006_m4_run002_mount_denial_semantics_erratum.py' \
  $'A\ttests/test_experiment006_m4_run002_q4_attempt002_failure_closure.py' \
  $'M\ttests/test_experiment006_m4_run002_wrapper.py' \
  $'A\ttools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py' \
  >"${EVIDENCE}/tmp/g5-changes.expected"
/usr/bin/cmp -s -- "${EVIDENCE}/tmp/g5-changes.expected" "${EVIDENCE}/tmp/g5-changes.actual" || die 'G5 diff is not the exact nine-file governance allowlist.'

/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status --no-renames -r "${G4}" "${G4R}" \
  >"${EVIDENCE}/tmp/g4r-changes.actual"
printf '%s\n' \
  $'M\texperiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh' \
  $'M\texperiments/006_cho105_sparse_wse/m4_run002_activation_gate.py' \
  $'M\ttests/test_experiment006_m4_run002_activation_gate.py' \
  $'M\ttests/test_experiment006_m4_run002_wrapper.py' \
  >"${EVIDENCE}/tmp/g4r-changes.expected"
/usr/bin/cmp -s -- "${EVIDENCE}/tmp/g4r-changes.expected" "${EVIDENCE}/tmp/g4r-changes.actual" \
  || die 'G4R diff is not the exact four-file modification allowlist.'

/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status --no-renames -r "${G3}" "${G4}" \
  >"${EVIDENCE}/tmp/g4-changes.actual"
printf '%s\n' \
  $'A\texperiments/006_cho105_sparse_wse/M4_RUN002_CONTAINER_BIND_REPAIR_ADDENDUM_2026-08-17.md' \
  $'M\texperiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh' \
  $'M\texperiments/006_cho105_sparse_wse/m4_run002_activation_gate.py' \
  $'A\tprovenance/m4/m4_run002_q3_attempt001_failure_closure_v1.json' \
  $'M\ttests/test_experiment006_m4_run002_activation_gate.py' \
  $'A\ttests/test_experiment006_m4_run002_container_bind_repair_addendum.py' \
  $'M\ttests/test_experiment006_m4_run002_wrapper.py' \
  >"${EVIDENCE}/tmp/g4-changes.expected"
/usr/bin/cmp -s -- "${EVIDENCE}/tmp/g4-changes.expected" "${EVIDENCE}/tmp/g4-changes.actual" \
  || die 'G4 diff is not the exact seven-file repair allowlist.'

verify_file "${ROOT}/${AMENDMENT_REL}" 8468 \
  '29b8daccb1bc9ea9883016402b51aaa0362c36a0ae909bab5bbbed79b3a3f327'
verify_file "${ROOT}/${AMENDMENT3_RECEIPT_REL}" 5329 \
  '6df08c80c370e9320520ad2fa257e1c1862c4da4a068501788e12c81d60d9e2e'
verify_file "${ROOT}/${REPAIR_RECEIPT_REL}" 9511 \
  '2c219412acb02d5e8e2bb155e773fd930ae828c6891427f06d4b2ad19f0045ec'
verify_file "${ROOT}/${ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_REL}" 4102 \
  '2fb1f90fb6d6aa1430a6a56991933ca74ad871643a6aee5e556908a07e13328e'
verify_file "${ROOT}/${Q7_QUALIFICATION_NAMESPACE_ERRATUM_REL}" 3121 \
  '216acf3aaead3c99449568d254628d13d58ffb49ec49b7390ad914f46d6a1a37'
verify_file "${ROOT}/${ENDPOINT_AND_Q7_WINDOW_ERRATUM_REL}" 2256 \
  '4bacbb1585064d4a59d57b0d83cad26e7554ab855f0bb5a69fd633bfab1c3b33'
verify_file "${ROOT}/${POST_ACTIVATION_TEST_FIXTURE_ERRATUM_REL}" 3877 \
  'e2866465e926a731e2bc620fc3003053d519fe3b82e35117724e8804ea6d045d'
verify_file "${ROOT}/${HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_REL}" 9511 \
  '2c219412acb02d5e8e2bb155e773fd930ae828c6891427f06d4b2ad19f0045ec'
verify_file "${ROOT}/${Q6_REL}" 29374 \
  '9816e7c4901a176e05d6ea680e4728f02c31f0136a7fedd58135c7f734b51212'
verify_file "${ROOT}/${A2_RECEIPT_REL}" 3393 \
  '93e579793a39d7fb49d89ade73caf9b6029db49c75c2e48273d25c0116d2be5b'
verify_file "${ROOT}/${CLOSURE_REL}" 11482 \
  '881587d63b9992c04e4d7f8c51e12d78a595c1cb110cd56462556fc5eddc60c2'
verify_file "${ROOT}/${ARCHIVE_MANIFEST_REL}" 9179 \
  'fc18d9ac472bd15c23d020f5780aa1e3c91e793dd912627dc93e56e511930c9f'
verify_file "${ROOT}/${FAILURE_VERIFIER_REL}" 37580 \
  '974f9e6d096bf70f54ec023a1bc528d9bd27fbfaeb0fce788aad7c50f69976e2'
verify_file "${ROOT}/${FAILURE_VERIFIER_V2_REL}" 7505 \
  'b2d675544294a602ebe46ceb8d9bdd54400b6ac7a0691945623be358da4a83e8'
verify_file "${ROOT}/${ADDENDUM_REL}" 9912 \
  '9b4d04e98791089009b71361709f9ee55e0a463b9e885acc5f100c05e5e5eac9'
verify_file "${ROOT}/${ERRATUM_REL}" 7581 \
  'e4f5c4a33668b297fc9e6b593408b78ef159a2ce92f43380342afc148e689570'
verify_file "${ROOT}/${PYTHON_ISOLATION_ERRATUM_REL}" 7197 \
  '1ef81accbdb6dfd5d3f6fc0c41b10f8fd8064583697c34edefedf7412c977b15'
verify_file "${ROOT}/${HOME_CONTAINMENT_ERRATUM_REL}" 9031 \
  '161cc0c1d641930e05c36fb0d2f063f7d2a5a48ba6e7bfe41fe28a65ac630460'
verify_file "${ROOT}/${RUN001_REPLAY_ISOLATION_ERRATUM_REL}" 7471 \
  '614d1dcc867413361fdb9141029640984ba5ce953e88b2d4c2a12721513a5da1'
verify_file "${ROOT}/${CONTAINER_MACHINE_ID_ERRATUM_REL}" 8042 \
  '3f69d17845bbec040a561284f2e62c0096c613e70751a61eaf63241a4d1ec40b'
verify_file "${ROOT}/${Q3_CLOSURE_REL}" 9609 \
  'a23a399a7a5a57428455c0ea466e6d4c0e5a023cd010d0a057c797a44837d247'
verify_file "${ROOT}/${Q4_ATTEMPT002_CLOSURE_REL}" 26816 \
  '133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48'
verify_file "${ROOT}/${Q4_ATTEMPT002_VERIFIER_V1_REL}" 33541 \
  'a17b9c28e8b7d92ab1d34994d5374b28d2d444485f219a59ef76f9a9acd55e2e'
verify_file "${ROOT}/${Q4_ATTEMPT002_VERIFIER_V2_REL}" 6400 \
  '086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e'
verify_file "${ROOT}/${Q4_ATTEMPT003_CLOSURE_REL}" 17802 \
  '68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1'
verify_file "${ROOT}/${Q4_ATTEMPT003_VERIFIER_REL}" 16408 \
  '095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0'
verify_file "${ROOT}/${Q4_ATTEMPT004_CLOSURE_REL}" 18933 \
  '53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b'
verify_file "${ROOT}/${Q4_ATTEMPT004_VERIFIER_REL}" 21189 \
  '8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9'
verify_file "${ROOT}/${Q4_ATTEMPT005_CLOSURE_REL}" 29339 \
  'e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a'
verify_file "${ROOT}/${Q4_ATTEMPT005_VERIFIER_REL}" 32906 \
  '04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3'
verify_file "${ROOT}/${Q4_ATTEMPT006_CLOSURE_REL}" 14582 \
  '38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8'
verify_file "${ROOT}/${Q4_ATTEMPT006_VERIFIER_REL}" 26620 \
  '416cda26dd181ce772a11269ea6d8a5fee0e083766e6f25875acf9b8bbd9bd10'
verify_file "${ROOT}/${WRAPPER_REL}" 121648 \
  '768f7e2656fca80abcbe29c60c6f921b0a51f9ee598466ce07691b7566673283'
verify_file "${ROOT}/${GATE_REL}" 128557 \
  '553d4df909422c6b9099f0ab3121e8e39a09ee3095a2171ac69966a900dcc3e8'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_activation_gate.py" 70441 \
  '008993024949364e14fb3186c819e12facab7faa42c8b544f776fdf47766ecd1'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_wrapper.py" 48046 \
  '4d2fcc96d3dc6d2dd6bd7dc6b62a6bd8e57c358ccfd053eb266d26165e16d059'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_container_bind_repair_addendum.py" 12496 \
  '9289e4e0a8d2a6ca0da253693884f4f8b5853113c985d26eb22e43eb218d8a12'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_mount_denial_semantics_erratum.py" 7561 \
  '27234a740d4cd1b3702fdd23ed9526b30345f4397d61dea90c03c839d0d5368d'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_q4_attempt002_failure_closure.py" 17082 \
  'cd6800b53ca208b2ac1e3db13b1b998b28e171a74272cdcac3e337b215f57c05'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_q4_attempt003_failure_closure.py" 19014 \
  '392138b9baf4b2e30f1c3e792fd25fd20cd390070ad526a62d3b60e09cc2145e'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_python_isolation_semantics_erratum.py" 9463 \
  '2dda18a916be567abd68684786ca4e207e9831b5b1d8966a43c6a8052f237081'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_q4_attempt004_failure_closure.py" 18873 \
  '28e806466c02ee9ba2ba02bd4545892e434009f8ed0105da6b49154f772ca1cc'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_home_containment_semantics_erratum.py" 8435 \
  '32e23eb20a6337b77a88c185ad339475b5c70c81a49f263195b1720cddc2b39e'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_q4_attempt005_failure_closure.py" 17810 \
  'a6fedf06e1d02b2defb757ddb8aaee05d8f02c6fc265f3673d52929f49add8de'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_run001_replay_isolation_semantics_erratum.py" 9113 \
  '53253ee53857c7626a84f01121d121708bcf5c6e5f4f9381cf016a7938c392a5'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_container_machine_id_semantics_erratum.py" 7228 \
  '23866390c894c129b499765be6cc12773aba4a020f0da59f1421fc44d34eb547'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_q4_attempt006_failure_closure.py" 15582 \
  '2309edddc93ee32ee6dcf6231cbd23550a1ec5bc30b8566c1626f58be4e0f3ce'
verify_file "${ROOT}/tests/test_experiment006_m4_preregistration_amendment_3.py" 15433 \
  '2f5617d9a520ccabc201658e37269f10d4cc1b529371ef5de0955551fec29568'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_activation_receipt_provenance_erratum.py" 5016 \
  'bfbad4d4205947a0502fcd1ee030601a21c57efa1a6bad73ba4e829b7883d509'
verify_file "${ROOT}/tests/test_experiment006_m4_run002_post_activation_focused_suite.py" 5845 \
  '7e48270246fb69628ab0ae31aedf9caa6a56ab3653a0706c832486d3ff9c99fb'

verify_file "${ROOT}/${PE_REL}" 30800 \
  'c1b3459769d9c957c50512870174596e82235eb233b93c0bc5c4468d4541a2b2'
verify_file "${ROOT}/${LAYOUT_REL}" 4514 \
  'a825887cf87d51b223c9d55121822b899eeebfe4921d173c12e5e0996307e701'
verify_file "${ROOT}/${SCHEDULE_REL}" 32411 \
  '4134b11320440d42d345d795a17a2c145cf6e81930ac50633d7ef6c8c4851ac3'
verify_file "${ROOT}/${DEVICE_REL}" 14545 \
  '815f8872c1c3d26fe43e35ff665e4d861c30c8f03967e4439a87d3d5ff708d40'
verify_file "${ROOT}/${AUDIT_REL}" 32289 \
  'a5bc0f1c027c2bada987f1456240ce505854e8e0fe287edd43130811385f05a6'
verify_file "${ROOT}/${RUNNER_REL}" 54771 \
  'bd40980d4da2e767c9344878ef2b4b04bb96847b6325e11b389c3bd9d1b4878f'
verify_sha_only "${ROOT}/${HISTORICAL_WRAPPER_REL}" \
  'cbb4ea1ff148faa4c6733253137fb3655d89db325b0ecfb8e81a8dccaa4f15e5'

for revision in "${G3}" "${G4}" "${G4R}" "${G5}" "${G6}" "${G7}" "${G8}" "${G9}" "${G10}" "${Q6}"; do
  [[ "$(/usr/bin/git -C "${ROOT}" rev-parse "${revision}:${AMENDMENT3_RECEIPT_REL}")" == '53fbf5b72ed2a59c083010937c8f1f99844d4b5b' ]] || die "Historical inactive Amendment-3 receipt blob changed at ${revision}."
  [[ "$(/usr/bin/git -C "${ROOT}" cat-file -s "${revision}:${AMENDMENT3_RECEIPT_REL}")" == '5986' ]] || die "Historical inactive Amendment-3 receipt blob size differs at ${revision}."
  [[ "$(/usr/bin/git -C "${ROOT}" show "${revision}:${AMENDMENT3_RECEIPT_REL}" | /usr/bin/sha256sum | /usr/bin/awk '{print $1}')" == 'e01a2e59b828294a5ffd72eef956bc2831d8a171a347775df48e358f7c27eb08' ]] || die "Historical inactive Amendment-3 receipt changed at ${revision}."
  [[ "$(/usr/bin/git -C "${ROOT}" show "${revision}:${AMENDMENT_REL}" | /usr/bin/sha256sum | /usr/bin/awk '{print $1}')" == '29b8daccb1bc9ea9883016402b51aaa0362c36a0ae909bab5bbbed79b3a3f327' ]] || die "Amendment 3 changed at ${revision}."
done
for revision in "${A}" "${G11}" "${G12}" "${G13}" "${G14}"; do
  [[ "$(/usr/bin/git -C "${ROOT}" cat-file -s "${revision}:${AMENDMENT3_RECEIPT_REL}")" == '5329' ]] || die "Prior active Amendment-3 receipt blob size differs at ${revision}."
  [[ "$(/usr/bin/git -C "${ROOT}" show "${revision}:${AMENDMENT3_RECEIPT_REL}" | /usr/bin/sha256sum | /usr/bin/awk '{print $1}')" == '6df08c80c370e9320520ad2fa257e1c1862c4da4a068501788e12c81d60d9e2e' ]] || die "Prior active Amendment-3 receipt changed at ${revision}."
  [[ "$(/usr/bin/git -C "${ROOT}" show "${revision}:${AMENDMENT_REL}" | /usr/bin/sha256sum | /usr/bin/awk '{print $1}')" == '29b8daccb1bc9ea9883016402b51aaa0362c36a0ae909bab5bbbed79b3a3f327' ]] || die "Amendment 3 changed at ${revision}."
done
for revision in "${G4}" "${G4R}" "${G5}" "${G6}" "${G7}" "${G8}" "${G9}" "${G10}" "${Q6}" "${A}" "${G11}" "${G12}" "${G13}" "${G14}"; do
  [[ "$(/usr/bin/git -C "${ROOT}" show "${revision}:${ADDENDUM_REL}" | /usr/bin/sha256sum | /usr/bin/awk '{print $1}')" == '9b4d04e98791089009b71361709f9ee55e0a463b9e885acc5f100c05e5e5eac9' ]] || die "Container-bind repair addendum changed at ${revision}."
done

/usr/bin/git -C "${ROOT}" show "${F}:${PE_REL}" >"${EVIDENCE}/tmp/pe-before.csl"
verify_file "${EVIDENCE}/tmp/pe-before.csl" 30728 \
  '5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012'
PACKED_INDEX_COUNT="$(/usr/bin/awk '{ count += gsub(/packed_index/, "&") } END { print count + 0 }' "${ROOT}/${PE_REL}")" \
  || die 'Could not count repaired identifiers.'
readonly PACKED_INDEX_COUNT
[[ "${PACKED_INDEX_COUNT}" == '12' ]] || die 'Repaired identifier count is not exactly 12.'
/usr/bin/sed 's/packed_index/packed/g' "${ROOT}/${PE_REL}" >"${EVIDENCE}/tmp/pe-reverse-normalized.csl"
verify_file "${EVIDENCE}/tmp/pe-reverse-normalized.csl" 30728 \
  '5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012'
/usr/bin/cmp -s -- "${EVIDENCE}/tmp/pe-before.csl" "${EVIDENCE}/tmp/pe-reverse-normalized.csl" \
  || die 'Reverse normalization does not reconstruct frozen pre-repair bytes.'

assert_git_clean

assert_absent "${DATASET_DEST}"
assert_absent "${GATE_E_DEST}"
/usr/bin/git -C "${ROOT}" check-ignore -q -- "${DATASET_REL}/manifest.json" \
  || die 'Dataset destination is not ignored by frozen G14.'
/usr/bin/git -C "${ROOT}" check-ignore -q -- "${GATE_E_REL}" \
  || die 'Gate-E destination is not ignored by frozen G14.'
/usr/bin/git -C "${ROOT}" check-ignore -q -- "${EVIDENCE_REL}/records/mount-probe.json" \
  || die 'Attempt-011 Q7 evidence destination is not ignored by frozen G14.'
assert_absent "${ROOT}/data"
assert_absent "${ROOT}/evidence/gate-e"
verify_directory_mode "${ROOT}/evidence" 700
/usr/bin/mkdir -m 700 -- "${ROOT}/data"
/usr/bin/mkdir -m 700 -- "${ROOT}/data/generated"
/usr/bin/mkdir -m 700 -- "${DATASET_DEST}"
/usr/bin/mkdir -m 700 -- "${ROOT}/evidence/gate-e"
/usr/bin/mkdir -m 700 -- "$(/usr/bin/dirname -- "${GATE_E_DEST}")"
verify_directory_mode "${ROOT}/data" 700
verify_directory_mode "${ROOT}/data/generated" 700
verify_directory_mode "${DATASET_DEST}" 700
verify_directory_mode "${ROOT}/evidence/gate-e" 700
verify_directory_mode "$(/usr/bin/dirname -- "${GATE_E_DEST}")" 700
assert_absent "${DATASET_DEST}/manifest.json"
assert_absent "${DATASET_DEST}/arrays.npz"
assert_absent "${DATASET_DEST}/source-evidence.npz"
copy_new_file "${DATASET_SOURCE}/manifest.json" "${DATASET_DEST}/manifest.json" 600
copy_new_file "${DATASET_SOURCE}/arrays.npz" "${DATASET_DEST}/arrays.npz" 600
copy_new_file "${DATASET_SOURCE}/source-evidence.npz" "${DATASET_DEST}/source-evidence.npz" 600
copy_new_file "${GATE_E_SOURCE}" "${GATE_E_DEST}" 600
verify_file "${DATASET_DEST}/manifest.json" 7098 \
  '2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b'
verify_file "${DATASET_DEST}/arrays.npz" 1485578 \
  '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83'
verify_file "${DATASET_DEST}/source-evidence.npz" 1746382 \
  '9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74'
verify_file "${GATE_E_DEST}" 30082067 \
  'd0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f'
assert_git_clean

one_shot_observation() {
  local observed
  verify_claim_state
  observed="$(utc_now)" || die 'Could not timestamp one-shot state.'
  printf '{"observed_date_utc":"%s","observation_scope":"Read-only point-in-time filesystem observation on the authorized host; not a global or future-state proof.","run001_claim":{"members":[{"bytes":2653,"mode":"0400","name":"activation-gate-initial.json","sha256":"3e658c34489750a19863b3ab23cb954361eaad04b230f99f24e8e2f20a727992","symlink":false,"type":"regular"},{"bytes":196,"mode":"0400","name":"claim.txt","sha256":"6e05d336f8408dded17182d38b6287953a559347db5893e0accdbc4cd3e45346","symlink":false,"type":"regular"}],"mode":"0500","path":"/home/ubuntu/.waferqeq-m4-v2-run-001.claim","present":true,"symlink":false},"run002_claim":{"exists":false,"path":"/home/ubuntu/.waferqeq-m4-v2-run-002.claim","symlink":false},"run002_results_root":{"exists":false,"path":"results/m4-v2-run-002","symlink":false}}' "${observed}"
}

PRE_ONE_SHOT="$(one_shot_observation)" || die 'Could not capture pre-qualification one-shot state.'
readonly PRE_ONE_SHOT
process_census pre

cd -- "${ROOT}"
run_logged bash-syntax 0 /usr/bin/bash -n "${ROOT}/${WRAPPER_REL}"
[[ ! -s "${EVIDENCE}/logs/bash-syntax.stdout" && ! -s "${EVIDENCE}/logs/bash-syntax.stderr" ]] \
  || die 'Bash syntax qualification produced unexpected output.'

# Run the least-privilege bind probe before focused pytest, run-001 replay, or
# host-oracle work. All five terminal-closure replays already passed once.
run_cs_logged mount-probe 0 \
  -I -B "${STAGED_BUILDER}" probe \
  --repo-root "${ROOT}" \
  --evidence-root "${EVIDENCE}" \
  --external-archive "${EXTERNAL_ARCHIVE}" \
  --run001-claim "${RUN001_CLAIM}" \
  --sdk-directory "${SDK_DIR}" \
  --unbound-control "${UNBOUND_CONTROL}" \
  --governance-commit "${G14}"
assert_regular_nonsymlink "${MOUNT_RECORD}"
assert_regular_nonsymlink "${QUALIFIED_OUTPUT}"
[[ "$(mode_file "${MOUNT_RECORD}")" == '600' \
    && "$(mode_file "${QUALIFIED_OUTPUT}")" == '600' ]] \
  || die 'Probe output modes differ from 0600.'
[[ ! -s "${EVIDENCE}/logs/mount-probe.stderr" ]] || die 'Mount probe wrote program stderr.'
MOUNT_BYTES="$(size_file "${MOUNT_RECORD}")" || die 'Could not size mount record.'
MOUNT_SHA="$(sha256_file "${MOUNT_RECORD}")" || die 'Could not hash mount record.'
PROBE_Q_BYTES="$(size_file "${QUALIFIED_OUTPUT}")" || die 'Could not size probe output.'
PROBE_Q_SHA="$(sha256_file "${QUALIFIED_OUTPUT}")" || die 'Could not hash probe output.'
readonly MOUNT_BYTES MOUNT_SHA PROBE_Q_BYTES PROBE_Q_SHA
printf -v EXPECTED_MOUNT_RESULT \
  'RESULT_JSON={"governance_bundle_bytes":%s,"governance_bundle_name":"%s","governance_bundle_sha256":"%s","governance_commit":"%s","governance_tree":"%s","mount_record_bytes":%s,"mount_record_sha256":"%s","qualified_output_bytes":%s,"qualified_output_sha256":"%s","status":"mount-probe-created"}' \
  "${EXPECTED_BUNDLE_BYTES}" "${BUNDLE_NAME}" "${EXPECTED_BUNDLE_SHA256}" "${G14}" "${G14_TREE}" \
  "${MOUNT_BYTES}" "${MOUNT_SHA}" "${PROBE_Q_BYTES}" "${PROBE_Q_SHA}"
readonly EXPECTED_MOUNT_RESULT
[[ "$(<"${EVIDENCE}/logs/mount-probe.stdout")" == "${EXPECTED_MOUNT_RESULT}" ]] \
  || die 'Mount probe RESULT_JSON differs from its exact frozen summary.'
/usr/bin/grep -Fq -- '"status":"container-bind-probe-passed-awaiting-host-control"' "${MOUNT_RECORD}" \
  || die 'Mount record did not report the exact pre-host-control pass status.'
/usr/bin/grep -Fq -- '"schema":"waferqeq.m4-run002-q4-mount-evidence-v3"' "${MOUNT_RECORD}" || die 'Mount record schema is not ledger v3.'
/usr/bin/grep -Fq -- '"version":3' "${MOUNT_RECORD}" || die 'Mount record version is not 3.'
/usr/bin/grep -Fq -- '"container_bind_contract":{' "${MOUNT_RECORD}" || die 'Mount record lacks the exact container-bind ledger.'

verify_file "${UNBOUND_CONTROL}" 41 "${UNBOUND_CONTROL_SHA256}"
[[ "$(mode_file "${UNBOUND_CONTROL}")" == '400' ]] || die 'Attempt-011 unbound control mode changed during probe.'
CONTROL_AFTER_DEVICE_INODE="$(/usr/bin/stat -Lc '%d:%i' -- "${UNBOUND_CONTROL}")" || die 'Could not identify attempt-011 unbound control after probe.'
readonly CONTROL_AFTER_DEVICE_INODE
[[ "${CONTROL_AFTER_DEVICE_INODE}" == "${CONTROL_BEFORE_DEVICE_INODE}" ]] || die 'Attempt-011 unbound control device:inode changed during probe.'
MOUNT_DEVICE_INODE="$(/usr/bin/stat -Lc '%d:%i' -- "${MOUNT_RECORD}")" || die 'Could not identify mount record before host evidence.'
readonly MOUNT_DEVICE_INODE
[[ "${MOUNT_DEVICE_INODE}" =~ ^[0-9]+:[0-9]+$ ]] || die 'Mount record device:inode is malformed.'
HOME_CONTROL_RECORDED_UTC="$(utc_now)" || die 'Could not timestamp home-containment host evidence.'
readonly HOME_CONTROL_RECORDED_UTC
assert_absent "${HOME_CONTAINMENT_HOST_RECORD}"
printf '{"authority":{"compile_authorized":false,"fabric_simulator_execution_authorized":false,"materialization_authorized":false,"outcome_access_authorized":false,"physical_wse3_execution_authorized":false,"retained_timing_authorized":false},"claim_boundary":"Compiler-free qualification of repaired run-002 governance only; no CSL compile, simulator/runtime execution, timing, chemistry outcome, performance result, or physical WSE-3 observation.","explicit_apptainer_bindpath":{"entries":[{"destination":"/home/ubuntu/wafer-qeq-m4-run-001-compile-failure-478a8079.tar","mode":"ro","path_role":"external-run001-archive","source":"/home/ubuntu/wafer-qeq-m4-run-001-compile-failure-478a8079.tar"},{"destination":"/home/ubuntu/.waferqeq-m4-v2-run-001.claim","mode":"ro","path_role":"run001-claim","source":"/home/ubuntu/.waferqeq-m4-v2-run-001.claim"},{"destination":"/home/ubuntu/software/cerebras/sdk/cs_sdk","mode":"ro","path_role":"frozen-sdk-directory","source":"/home/ubuntu/software/cerebras/sdk/cs_sdk"}],"exact_allowlist":true,"host_home_root_entry_present":false,"sha256":"144fccaf3c96b9b1dede03b948bd16f4c9d45229b357b723fc9b2c2ac13e1f94","value":"%s"},"governance_commit":"%s","host_home_control":{"after":{"bytes":41,"device_inode":"%s","mode":"0400","present":true,"sha256":"c10297e2423583124ba092c0c26e9b613e2c2bf38fcd46d8b6234739b2c6e6ee","symlink":false,"type":"regular"},"before":{"bytes":41,"device_inode":"%s","mode":"0400","present":true,"sha256":"c10297e2423583124ba092c0c26e9b613e2c2bf38fcd46d8b6234739b2c6e6ee","symlink":false,"type":"regular"},"host_unchanged_after_probe":true,"inside_visible":false,"path":"%s"},"mount_record":{"bytes":%s,"host_rehashed":true,"path":"%s","sha256":"%s"},"recorded_date_utc":"%s","schema":"waferqeq.m4-run002-q4-home-containment-host-evidence-v1","status":"host-home-control-authenticated-after-container-probe","version":1}\n' \
  "${CS_PYTHON_BINDPATH}" "${G14}" "${CONTROL_AFTER_DEVICE_INODE}" "${CONTROL_BEFORE_DEVICE_INODE}" \
  "${UNBOUND_CONTROL}" "${MOUNT_BYTES}" "${MOUNT_RECORD_REL}" "${MOUNT_SHA}" "${HOME_CONTROL_RECORDED_UTC}" \
  >"${HOME_CONTAINMENT_HOST_RECORD}"
assert_regular_nonsymlink "${HOME_CONTAINMENT_HOST_RECORD}"
[[ "$(mode_file "${HOME_CONTAINMENT_HOST_RECORD}")" == '600' ]] || die 'Home-containment host evidence mode differs from 0600.'
HOME_HOST_BYTES="$(size_file "${HOME_CONTAINMENT_HOST_RECORD}")" || die 'Could not size home-containment host evidence.'
HOME_HOST_SHA="$(sha256_file "${HOME_CONTAINMENT_HOST_RECORD}")" || die 'Could not hash home-containment host evidence.'
HOME_HOST_DEVICE_INODE="$(/usr/bin/stat -Lc '%d:%i' -- "${HOME_CONTAINMENT_HOST_RECORD}")" || die 'Could not identify home-containment host evidence.'
readonly HOME_HOST_BYTES HOME_HOST_SHA HOME_HOST_DEVICE_INODE
[[ "${HOME_HOST_DEVICE_INODE}" =~ ^[0-9]+:[0-9]+$ ]] || die 'Home-containment host evidence device:inode is malformed.'
/usr/bin/grep -Fq -- '"status":"host-home-control-authenticated-after-container-probe"' "${HOME_CONTAINMENT_HOST_RECORD}" || die 'Home-containment host evidence status differs.'
/usr/bin/grep -Fq -- '"schema":"waferqeq.m4-run002-q4-home-containment-host-evidence-v1"' "${HOME_CONTAINMENT_HOST_RECORD}" || die 'Home-containment host evidence schema differs.'
verify_file "${MOUNT_RECORD}" "${MOUNT_BYTES}" "${MOUNT_SHA}"
[[ "$(/usr/bin/stat -Lc '%d:%i' -- "${MOUNT_RECORD}")" == "${MOUNT_DEVICE_INODE}" ]] || die 'Mount record device:inode changed after host evidence creation.'
verify_file "${UNBOUND_CONTROL}" 41 "${UNBOUND_CONTROL_SHA256}"
[[ "$(mode_file "${UNBOUND_CONTROL}")" == '400' && "$(/usr/bin/stat -Lc '%d:%i' -- "${UNBOUND_CONTROL}")" == "${CONTROL_BEFORE_DEVICE_INODE}" ]] || die 'Attempt-011 unbound control changed after host evidence creation.'

pytest_argv=(-B -m pytest -q -p no:cacheprovider)
for test_relative in "${FOCUSED_TESTS[@]}"; do
  pytest_argv+=("${ROOT}/${test_relative}")
done
pytest_argv+=("--junitxml=${JUNIT}")
run_cs_logged pytest 0 "${pytest_argv[@]}"
assert_regular_nonsymlink "${JUNIT}"
[[ "$(mode_file "${JUNIT}")" == '600' ]] || die 'Focused JUnit mode differs from 0600.'

run_cs_logged junit-verify 0 \
  -B "${ROOT}/${AUDIT_REL}" --verify-junit "${JUNIT}"
[[ "$(<"${EVIDENCE}/logs/junit-verify.stdout")" == \
   'RESULT_JSON={"errors":0,"failures":0,"skipped":0,"tests":583}' ]] \
  || die 'Focused JUnit is not exactly 583/583 all-pass with zero skips.'
[[ ! -s "${EVIDENCE}/logs/junit-verify.stderr" ]] || die 'JUnit verifier wrote program stderr.'

run_cs_logged failure-replay 0 \
  -I -B "${ROOT}/${FAILURE_VERIFIER_V2_REL}" \
  --closure "${ROOT}/${CLOSURE_REL}" \
  --manifest "${ROOT}/${ARCHIVE_MANIFEST_REL}" \
  --archive "${EXTERNAL_ARCHIVE}"
verify_file "${EVIDENCE}/logs/failure-replay.stdout" 613 \
  '60e1b613dfee17842c7de4acabd76fe36a7950de4098d5c968016c1a6bef6692'
verify_file "${EVIDENCE}/logs/failure-replay.stderr" 0 \
  'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'

run_cs_logged host-only 0 \
  -B "${ROOT}/${RUNNER_REL}" \
  --host-only --dataset-dir "${DATASET_DEST}" --timestep 0 \
  --output "${HOST_ONLY_RECORD}"
verify_file "${HOST_ONLY_RECORD}" 5994 \
  'aebba852a6abfe66feda7d845a207da0a217186cae2e7d3795481ddec3dabfce'
[[ ! -s "${EVIDENCE}/logs/host-only.stderr" ]] || die 'Host-only oracle wrote program stderr.'

run_cs_logged inactive-gate 1 \
  -I -B "${ROOT}/${GATE_REL}" \
  --receipt "${ROOT}/${REPAIR_RECEIPT_REL}" \
  --prior-active-amendment-3-receipt "${ROOT}/${AMENDMENT3_RECEIPT_REL}" \
  --amendment "${ROOT}/${AMENDMENT_REL}" \
  --amendment-2-receipt "${ROOT}/${A2_RECEIPT_REL}" \
  --failure-closure "${ROOT}/${CLOSURE_REL}" \
  --archive-manifest "${ROOT}/${ARCHIVE_MANIFEST_REL}" \
  --run001-failure-verifier-v2 "${ROOT}/${FAILURE_VERIFIER_V2_REL}" \
  --preactivation-qualification "${Q4_OUTPUT}" \
  --repaired-pe "${ROOT}/${PE_REL}" \
  --container-bind-repair-addendum "${ROOT}/${ADDENDUM_REL}" \
  --q3-attempt001-failure-closure "${ROOT}/${Q3_CLOSURE_REL}" \
  --q4-attempt002-failure-closure "${ROOT}/${Q4_ATTEMPT002_CLOSURE_REL}" \
  --q4-attempt002-failure-verifier-v1 "${ROOT}/${Q4_ATTEMPT002_VERIFIER_V1_REL}" \
  --q4-attempt002-failure-verifier-v2 "${ROOT}/${Q4_ATTEMPT002_VERIFIER_V2_REL}" \
  --q4-attempt003-failure-closure "${ROOT}/${Q4_ATTEMPT003_CLOSURE_REL}" \
  --q4-attempt003-failure-verifier "${ROOT}/${Q4_ATTEMPT003_VERIFIER_REL}" \
  --q4-attempt004-failure-closure "${ROOT}/${Q4_ATTEMPT004_CLOSURE_REL}" \
  --q4-attempt004-failure-verifier "${ROOT}/${Q4_ATTEMPT004_VERIFIER_REL}" \
  --q4-attempt005-failure-closure "${ROOT}/${Q4_ATTEMPT005_CLOSURE_REL}" \
  --q4-attempt005-failure-verifier "${ROOT}/${Q4_ATTEMPT005_VERIFIER_REL}" \
  --q4-attempt006-failure-closure "${ROOT}/${Q4_ATTEMPT006_CLOSURE_REL}" \
  --q4-attempt006-failure-verifier "${ROOT}/${Q4_ATTEMPT006_VERIFIER_REL}" \
  --mount-denial-semantics-erratum "${ROOT}/${ERRATUM_REL}" \
  --python-isolation-semantics-erratum "${ROOT}/${PYTHON_ISOLATION_ERRATUM_REL}" \
  --home-containment-semantics-erratum "${ROOT}/${HOME_CONTAINMENT_ERRATUM_REL}" \
  --run001-replay-isolation-semantics-erratum "${ROOT}/${RUN001_REPLAY_ISOLATION_ERRATUM_REL}" \
  --container-machine-id-semantics-erratum "${ROOT}/${CONTAINER_MACHINE_ID_ERRATUM_REL}" \
  --activation-receipt-provenance-erratum "${ROOT}/${ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_REL}" \
  --q7-qualification-namespace-erratum "${ROOT}/${Q7_QUALIFICATION_NAMESPACE_ERRATUM_REL}" \
  --endpoint-and-q7-window-erratum "${ROOT}/${ENDPOINT_AND_Q7_WINDOW_ERRATUM_REL}"
[[ ! -s "${EVIDENCE}/logs/inactive-gate.stdout" ]] \
  || die 'Inactive activation gate unexpectedly wrote stdout.'
[[ "$(/usr/bin/grep -Fc -- 'ValueError: activation repair receipt is inactive' "${EVIDENCE}/logs/inactive-gate.stderr")" == '1' ]] \
  || die 'Inactive repair gate did not reject exactly once for the canonical reason.'

Q_BYTES="$(size_file "${QUALIFIED_OUTPUT}")" || die 'Could not size qualified-output probe.'
Q_SHA="$(sha256_file "${QUALIFIED_OUTPUT}")" || die 'Could not hash qualified-output probe.'
J_BYTES="$(size_file "${JUNIT}")" || die 'Could not size focused JUnit.'
J_SHA="$(sha256_file "${JUNIT}")" || die 'Could not hash focused JUnit.'
readonly Q_BYTES Q_SHA J_BYTES J_SHA
[[ "${Q_BYTES}" -gt 0 && "${J_BYTES}" -gt 0 ]] || die 'Persistence artifact is empty.'
assert_absent "${HOST_PARITY}"
printf '{"artifacts":{"focused_tests_junit":{"host_bytes":%s,"host_rehashed":true,"host_sha256":"%s","inside_bytes":%s,"inside_sha256":"%s","path":"results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011/records/focused-tests.junit.xml","persisted":true},"qualified_output":{"host_bytes":%s,"host_rehashed":true,"host_sha256":"%s","inside_bytes":%s,"inside_sha256":"%s","path":"results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011/records/qualified-output-probe.json","persisted":true}},"authority":{"compile_authorized":false,"fabric_simulator_execution_authorized":false,"materialization_authorized":false,"outcome_access_authorized":false,"physical_wse3_execution_authorized":false,"retained_timing_authorized":false},"both_persisted_and_host_rehashed":true,"claim_boundary":"Compiler-free qualification of repaired run-002 governance only; no CSL compile, simulator/runtime execution, timing, chemistry outcome, performance result, or physical WSE-3 observation.","governance_commit":"%s","schema":"waferqeq.m4-run002-q4-host-parity-v1","status":"repository-root-host-rehash-passed","version":1}\n' \
  "${J_BYTES}" "${J_SHA}" "${J_BYTES}" "${J_SHA}" \
  "${Q_BYTES}" "${Q_SHA}" "${Q_BYTES}" "${Q_SHA}" "${G14}" >"${HOST_PARITY}"
[[ "$(mode_file "${HOST_PARITY}")" == '600' ]] || die 'Host-parity record mode differs from 0600.'

# Re-authenticate every mutable host-side prerequisite before the post census
# and one-shot state capture. No Q7 record or run-002 state exists yet.
assert_absent "${Q4_OUTPUT}"
assert_git_clean
verify_claim_state
verify_file "${EXTERNAL_ARCHIVE}" 133120 \
  'e2ca2fe06d25cd78f8f3a507749c82eed14a72b4bdb7b6c34ba478dcbcc813c3'
verify_file "${DATASET_DEST}/manifest.json" 7098 \
  '2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b'
verify_file "${DATASET_DEST}/arrays.npz" 1485578 \
  '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83'
verify_file "${DATASET_DEST}/source-evidence.npz" 1746382 \
  '9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74'
verify_file "${GATE_E_DEST}" 30082067 \
  'd0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f'
verify_sha_only "${SIF}" '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
verify_sha_only "${CS_PYTHON}" '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
verify_sha_only "${CSLC}" 'e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3'
verify_sha_only "${SDK_DEBUG_SHELL}" 'd6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9'
verify_file "${BUNDLE}" "${EXPECTED_BUNDLE_BYTES}" "${EXPECTED_BUNDLE_SHA256}"
verify_file "${BUILDER_CANON}" "${EXPECTED_BUILDER_BYTES}" "${EXPECTED_BUILDER_SHA256}"
verify_file "${STAGED_BUILDER}" "${EXPECTED_BUILDER_BYTES}" "${EXPECTED_BUILDER_SHA256}"
verify_file "${ATTEMPT002_PACKAGE_CLOSURE}" 26816 '133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48'
verify_file "${ATTEMPT002_PACKAGE_VERIFIER_V2}" 6400 '086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e'
verify_file "${ATTEMPT003_PACKAGE_CLOSURE}" 17802 '68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1'
verify_file "${ATTEMPT003_PACKAGE_VERIFIER}" 16408 '095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0'
verify_file "${ATTEMPT004_PACKAGE_CLOSURE}" 18933 '53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b'
verify_file "${ATTEMPT004_PACKAGE_VERIFIER}" 21189 '8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9'
verify_file "${ATTEMPT005_PACKAGE_CLOSURE}" 29339 'e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a'
verify_file "${ATTEMPT005_PACKAGE_VERIFIER}" 32906 '04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3'
verify_file "${ATTEMPT006_PACKAGE_CLOSURE}" 14582 '38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8'
verify_file "${ATTEMPT006_PACKAGE_VERIFIER}" 26620 '416cda26dd181ce772a11269ea6d8a5fee0e083766e6f25875acf9b8bbd9bd10'
/usr/bin/cmp -s -- "${ATTEMPT002_PACKAGE_CLOSURE}" "${ROOT}/${Q4_ATTEMPT002_CLOSURE_REL}" || die 'Standalone and tracked attempt-002 closures changed.'
/usr/bin/cmp -s -- "${ATTEMPT002_PACKAGE_VERIFIER_V2}" "${ROOT}/${Q4_ATTEMPT002_VERIFIER_V2_REL}" || die 'Standalone and tracked attempt-002 verifier-v2 files changed.'
/usr/bin/cmp -s -- "${ATTEMPT003_PACKAGE_CLOSURE}" "${ROOT}/${Q4_ATTEMPT003_CLOSURE_REL}" || die 'Standalone and tracked attempt-003 closures changed.'
/usr/bin/cmp -s -- "${ATTEMPT003_PACKAGE_VERIFIER}" "${ROOT}/${Q4_ATTEMPT003_VERIFIER_REL}" || die 'Standalone and tracked attempt-003 verifiers changed.'
/usr/bin/cmp -s -- "${ATTEMPT004_PACKAGE_CLOSURE}" "${ROOT}/${Q4_ATTEMPT004_CLOSURE_REL}" || die 'Standalone and tracked attempt-004 closures changed.'
/usr/bin/cmp -s -- "${ATTEMPT004_PACKAGE_VERIFIER}" "${ROOT}/${Q4_ATTEMPT004_VERIFIER_REL}" || die 'Standalone and tracked attempt-004 verifiers changed.'
/usr/bin/cmp -s -- "${ATTEMPT005_PACKAGE_CLOSURE}" "${ROOT}/${Q4_ATTEMPT005_CLOSURE_REL}" || die 'Standalone and tracked attempt-005 closures changed.'
/usr/bin/cmp -s -- "${ATTEMPT005_PACKAGE_VERIFIER}" "${ROOT}/${Q4_ATTEMPT005_VERIFIER_REL}" || die 'Standalone and tracked attempt-005 verifiers changed.'
/usr/bin/cmp -s -- "${ATTEMPT006_PACKAGE_CLOSURE}" "${ROOT}/${Q4_ATTEMPT006_CLOSURE_REL}" || die 'Standalone and tracked attempt-006 closures changed.'
/usr/bin/cmp -s -- "${ATTEMPT006_PACKAGE_VERIFIER}" "${ROOT}/${Q4_ATTEMPT006_VERIFIER_REL}" || die 'Standalone and tracked attempt-006 verifiers changed.'
verify_file "${UNBOUND_CONTROL}" 41 "${UNBOUND_CONTROL_SHA256}"
[[ "$(mode_file "${UNBOUND_CONTROL}")" == '400' && "$(/usr/bin/stat -Lc '%d:%i' -- "${UNBOUND_CONTROL}")" == "${CONTROL_BEFORE_DEVICE_INODE}" ]] || die 'Attempt-011 unbound control differs before final evidence capture.'
verify_file "${MOUNT_RECORD}" "${MOUNT_BYTES}" "${MOUNT_SHA}"
[[ "$(/usr/bin/stat -Lc '%d:%i' -- "${MOUNT_RECORD}")" == "${MOUNT_DEVICE_INODE}" ]] || die 'Mount record differs before final evidence capture.'
verify_file "${HOME_CONTAINMENT_HOST_RECORD}" "${HOME_HOST_BYTES}" "${HOME_HOST_SHA}"
[[ "$(mode_file "${HOME_CONTAINMENT_HOST_RECORD}")" == '600' && "$(/usr/bin/stat -Lc '%d:%i' -- "${HOME_CONTAINMENT_HOST_RECORD}")" == "${HOME_HOST_DEVICE_INODE}" ]] || die 'Home-containment host evidence differs before final evidence capture.'

CACHE_ENTRY="$(/usr/bin/find "${ROOT}" -type d -name __pycache__ -print -quit)" \
  || die 'Could not inspect Python cache state.'
readonly CACHE_ENTRY
[[ -z "${CACHE_ENTRY}" ]] || die "Python cache directory unexpectedly exists: ${CACHE_ENTRY}"
utc_now >"${EVIDENCE}/tmp/pre-builder-utc.txt"
process_census post
POST_ONE_SHOT="$(one_shot_observation)" || die 'Could not capture post-qualification one-shot state.'
readonly POST_ONE_SHOT

assert_absent "${ONE_SHOT_RECORD}"
printf '{"authority":{"compile_authorized":false,"fabric_simulator_execution_authorized":false,"materialization_authorized":false,"outcome_access_authorized":false,"physical_wse3_execution_authorized":false,"retained_timing_authorized":false},"claim_boundary":"Compiler-free qualification of repaired run-002 governance only; no CSL compile, simulator/runtime execution, timing, chemistry outcome, performance result, or physical WSE-3 observation.","governance_commit":"%s","observations":{"post":%s,"pre":%s},"schema":"waferqeq.m4-run002-q4-host-one-shot-state-v1","simulator_lock":{"held_exclusively":true,"path":"/tmp/waferqeq-wse3-fabric-simulator.lock"},"status":"host-one-shot-state-passed","version":1}\n' \
  "${G14}" "${POST_ONE_SHOT}" "${PRE_ONE_SHOT}" >"${ONE_SHOT_RECORD}"
[[ "$(mode_file "${ONE_SHOT_RECORD}")" == '600' ]] || die 'Host one-shot record mode differs from 0600.'

EVIDENCE_TMP_INVENTORY="$(/usr/bin/find "${EVIDENCE}/tmp" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
  || die 'Could not inspect evidence/tmp inventory.'
readonly EVIDENCE_TMP_INVENTORY
[[ "${EVIDENCE_TMP_INVENTORY}" == \
   $'g10-changes.actual\ng10-changes.expected\ng11-changes.actual\ng11-changes.expected\ng12-changes.actual\ng12-changes.expected\ng13-changes.actual\ng13-changes.expected\ng14-changes.actual\ng14-changes.expected\ng4-changes.actual\ng4-changes.expected\ng4r-changes.actual\ng4r-changes.expected\ng5-changes.actual\ng5-changes.expected\ng6-changes.actual\ng6-changes.expected\ng7-changes.actual\ng7-changes.expected\ng8-changes.actual\ng8-changes.expected\ng9-changes.actual\ng9-changes.expected\npe-before.csl\npe-reverse-normalized.csl\npre-builder-utc.txt' ]] \
  || die 'Evidence tmp inventory differs from the exact twenty-seven-file contract.'
[[ "$(/usr/bin/find "${EVIDENCE}/records" -mindepth 1 -maxdepth 1 -printf . | /usr/bin/wc -c)" == \
    "${EXPECTED_BUILDER_RECORD_COUNT}" ]] || die 'Pre-builder record count differs from 10.'
[[ "$(/usr/bin/find "${EVIDENCE}/logs" -mindepth 1 -maxdepth 1 -printf . | /usr/bin/wc -c)" == \
    "$((EXPECTED_BUILDER_LOG_COUNT - 3))" ]] || die 'Pre-launch log count differs from the exact 47-file handoff.'
[[ "$(/usr/bin/find "${EVIDENCE}/tmp" -mindepth 1 -maxdepth 1 -printf . | /usr/bin/wc -c)" == \
    "${EXPECTED_BUILDER_TMP_COUNT}" ]] || die 'Pre-builder tmp count differs from 27.'
[[ "$(/usr/bin/find "${EVIDENCE}/launch" -mindepth 1 -maxdepth 1 -printf . | /usr/bin/wc -c)" == \
    "${EXPECTED_BUILDER_LAUNCH_COUNT}" ]] || die 'Pre-builder launch count differs from 1.'

# These checks bracket the only final builder invocation. The held lock,
# consumed run-001 claim, fresh run-002 claim, and fresh run-002 results state
# must remain unchanged immediately before and after it.
verify_claim_state
assert_absent "${ROOT}/${Q4_V2_REL}"
assert_absent "${ROOT}/${Q4_V3_REL}"
assert_absent "${ROOT}/${Q4_V4_REL}"
assert_absent "${ROOT}/${Q4_V5_REL}"
assert_absent "${Q4_OUTPUT}"
verify_file "${BUNDLE}" "${EXPECTED_BUNDLE_BYTES}" "${EXPECTED_BUNDLE_SHA256}"
HOST_MACHINE_IDENTITY_CUSTODY_BEFORE_BUILDER="$(host_machine_identity_evidence verify)" \
  || die 'Could not reauthenticate host machine-identity evidence before builder.'
readonly HOST_MACHINE_IDENTITY_CUSTODY_BEFORE_BUILDER
[[ "${HOST_MACHINE_IDENTITY_CUSTODY_BEFORE_BUILDER}" == "${HOST_MACHINE_IDENTITY_CUSTODY_CREATED}" ]] \
  || die 'Host machine-identity or evidence custody changed before builder.'
run_cs_logged q4-builder 0 \
  -I -B "${STAGED_BUILDER}" build \
  --repo-root "${ROOT}" \
  --evidence-root "${EVIDENCE}" \
  --output "${Q4_REL}" \
  --governance-commit "${G14}" \
  --host-machine-identity-evidence "${HOST_MACHINE_IDENTITY_RECORD}"
HOST_MACHINE_IDENTITY_CUSTODY_AFTER_BUILDER="$(host_machine_identity_evidence verify)" \
  || die 'Could not reauthenticate host machine-identity evidence after builder.'
readonly HOST_MACHINE_IDENTITY_CUSTODY_AFTER_BUILDER
[[ "${HOST_MACHINE_IDENTITY_CUSTODY_AFTER_BUILDER}" == "${HOST_MACHINE_IDENTITY_CUSTODY_CREATED}" ]] \
  || die 'Host machine-identity or evidence custody changed during builder.'
verify_claim_state
verify_file "${BUNDLE}" "${EXPECTED_BUNDLE_BYTES}" "${EXPECTED_BUNDLE_SHA256}"
verify_file "${BUILDER_CANON}" "${EXPECTED_BUILDER_BYTES}" "${EXPECTED_BUILDER_SHA256}"
verify_file "${STAGED_BUILDER}" "${EXPECTED_BUILDER_BYTES}" "${EXPECTED_BUILDER_SHA256}"
verify_file "${UNBOUND_CONTROL}" 41 "${UNBOUND_CONTROL_SHA256}"
[[ "$(mode_file "${UNBOUND_CONTROL}")" == '400' && "$(/usr/bin/stat -Lc '%d:%i' -- "${UNBOUND_CONTROL}")" == "${CONTROL_BEFORE_DEVICE_INODE}" ]] || die 'Attempt-011 unbound control changed during Q7 build.'
verify_file "${MOUNT_RECORD}" "${MOUNT_BYTES}" "${MOUNT_SHA}"
[[ "$(/usr/bin/stat -Lc '%d:%i' -- "${MOUNT_RECORD}")" == "${MOUNT_DEVICE_INODE}" ]] || die 'Mount record changed during Q4 build.'
verify_file "${HOME_CONTAINMENT_HOST_RECORD}" "${HOME_HOST_BYTES}" "${HOME_HOST_SHA}"
[[ "$(mode_file "${HOME_CONTAINMENT_HOST_RECORD}")" == '600' && "$(/usr/bin/stat -Lc '%d:%i' -- "${HOME_CONTAINMENT_HOST_RECORD}")" == "${HOME_HOST_DEVICE_INODE}" ]] || die 'Home-containment host evidence changed during Q4 build.'

assert_regular_nonsymlink "${Q4_OUTPUT}"
Q4_BYTES="$(size_file "${Q4_OUTPUT}")" || die 'Could not size Q7 output.'
Q4_SHA256="$(sha256_file "${Q4_OUTPUT}")" || die 'Could not hash Q7 output.'
readonly Q4_BYTES Q4_SHA256
[[ "$(mode_file "${Q4_OUTPUT}")" == '600' ]] || die 'Q7 output mode is not 0600.'
[[ "$(/usr/bin/readlink -f -- "${Q4_OUTPUT}")" == "${Q4_OUTPUT}" ]] || die 'Q7 output path is not canonical.'
/usr/bin/grep -Fq -- '"schema":"waferqeq.m4-sparse-multicast-run002-preactivation-qualification"' "${Q4_OUTPUT}" \
  || die 'Q7 output schema marker differs.'
/usr/bin/grep -Fq -- '"version":7' "${Q4_OUTPUT}" || die 'Q7 output version marker differs.'
/usr/bin/grep -Fq -- '"status":"compiler-free-run002-preactivation-passed"' "${Q4_OUTPUT}" \
  || die 'Q7 output status marker differs.'
[[ ! -s "${EVIDENCE}/logs/q4-builder.stderr" ]] || die 'Q7 builder wrote program stderr.'

printf -v EXPECTED_BUILDER_RESULT \
  'RESULT_JSON={"bytes":%s,"compiler_invoked":false,"governance_bundle_bytes":%s,"governance_bundle_name":"%s","governance_bundle_sha256":"%s","governance_commit":"%s","governance_tree":"%s","path":"%s","physical_wse3_invoked":false,"sha256":"%s","simulator_or_runtime_invoked":false,"status":"created","tests":583}' \
  "${Q4_BYTES}" "${EXPECTED_BUNDLE_BYTES}" "${BUNDLE_NAME}" "${EXPECTED_BUNDLE_SHA256}" \
  "${G14}" "${G14_TREE}" "${Q4_REL}" "${Q4_SHA256}"
readonly EXPECTED_BUILDER_RESULT
[[ "$(<"${EVIDENCE}/logs/q4-builder.stdout")" == "${EXPECTED_BUILDER_RESULT}" ]] \
  || die 'Q7 builder RESULT_JSON does not exactly bind the created Q7.'
verify_file "${EVIDENCE}/logs/q4-builder.exit-status" 2 \
  '9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa'

FINAL_EVIDENCE_TOP_INVENTORY="$(/usr/bin/find "${EVIDENCE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
  || die 'Could not enumerate final evidence root.'
readonly FINAL_EVIDENCE_TOP_INVENTORY
[[ "${FINAL_EVIDENCE_TOP_INVENTORY}" == $'launch\nlogs\nrecords\ntmp' ]] \
  || die 'Final evidence top-level inventory differs.'
FINAL_RECORD_INVENTORY="$(/usr/bin/find "${EVIDENCE}/records" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
  || die 'Could not enumerate final evidence records.'
readonly FINAL_RECORD_INVENTORY
[[ "${FINAL_RECORD_INVENTORY}" == $'focused-tests.junit.xml\nhome-containment-host.json\nhost-machine-identity.json\nhost-only.json\nhost-parity.json\nmount-probe.json\none-shot-state-host.json\nprocess-census-post.json\nprocess-census-pre.json\nqualified-output-probe.json' ]] \
  || die 'Final evidence record inventory differs from the exact ten-file contract.'
readonly -a FINAL_LOG_BASES=(
  bash-syntax failure-replay host-only inactive-gate junit-verify mount-probe pytest
  q4-attempt002-failure-replay q4-attempt003-failure-replay
  q4-attempt004-failure-replay q4-attempt005-failure-replay
  q4-attempt006-failure-replay q4-builder
)
EXPECTED_FINAL_LOG_INVENTORY="$(
  for final_log_base in "${FINAL_LOG_BASES[@]}"; do
    printf '%s.exit-status\n' "${final_log_base}"
    if [[ "${final_log_base}" != 'bash-syntax' ]]; then
      printf '%s.launcher-stderr\n' "${final_log_base}"
    fi
    printf '%s.stderr\n%s.stdout\n' "${final_log_base}" "${final_log_base}"
  done | /usr/bin/sort
)" || die 'Could not construct final log inventory contract.'
readonly EXPECTED_FINAL_LOG_INVENTORY
FINAL_LOG_INVENTORY="$(/usr/bin/find "${EVIDENCE}/logs" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
  || die 'Could not enumerate final evidence logs.'
readonly FINAL_LOG_INVENTORY
[[ "${FINAL_LOG_INVENTORY}" == "${EXPECTED_FINAL_LOG_INVENTORY}" ]] \
  || die 'Final evidence log inventory differs from the exact 51-file contract.'
[[ "$(/usr/bin/find "${EVIDENCE}/records" -mindepth 1 -maxdepth 1 -printf . | /usr/bin/wc -c)" == \
    "${EXPECTED_BUILDER_RECORD_COUNT}" ]] || die 'Final record count differs from 10.'
[[ "$(/usr/bin/find "${EVIDENCE}/logs" -mindepth 1 -maxdepth 1 -printf . | /usr/bin/wc -c)" == \
    "${EXPECTED_FINAL_LOG_COUNT}" ]] || die 'Final log count differs from 51.'
[[ "$(/usr/bin/find "${EVIDENCE}/tmp" -mindepth 1 -maxdepth 1 -printf . | /usr/bin/wc -c)" == \
    "${EXPECTED_BUILDER_TMP_COUNT}" ]] || die 'Final tmp count differs from 25.'
[[ "$(/usr/bin/find "${EVIDENCE}/launch" -mindepth 1 -maxdepth 1 -printf . | /usr/bin/wc -c)" == \
    "${EXPECTED_BUILDER_LAUNCH_COUNT}" ]] || die 'Final launch count differs from 1.'
[[ "$(/usr/bin/find "${EVIDENCE}/launch" -mindepth 1 -maxdepth 1 -printf '%f\n')" == "${BUILDER_NAME}" ]] \
  || die 'Final launch inventory differs from the exact Q7 builder basename.'
for final_evidence_directory in "${EVIDENCE}/logs" "${EVIDENCE}/records" "${EVIDENCE}/tmp" "${EVIDENCE}/launch"; do
  verify_directory_mode "${final_evidence_directory}" 700
done
[[ -z "$(/usr/bin/find "${EVIDENCE}/logs" "${EVIDENCE}/records" "${EVIDENCE}/tmp" -type f ! -perm 0600 -print -quit)" ]] \
  || die 'Final evidence data-file modes differ from 0600.'
[[ "$(mode_file "${STAGED_BUILDER}")" == '400' ]] || die 'Final staged builder mode differs from 0400.'

POST_STATUS="$(/usr/bin/git -C "${ROOT}" status --porcelain=v1 --untracked-files=all)" \
  || die 'Could not inspect final Git status.'
readonly POST_STATUS
[[ "${POST_STATUS}" == "?? ${Q4_REL}" ]] \
  || die 'Builder changed something other than the one untracked Q7 record.'
/usr/bin/git -C "${ROOT}" diff --quiet -- || die 'Builder changed tracked worktree bytes.'
/usr/bin/git -C "${ROOT}" diff --cached --quiet -- || die 'Builder staged a tracked change.'
POST_CACHE_ENTRY="$(/usr/bin/find "${ROOT}" -type d -name __pycache__ -print -quit)" \
  || die 'Could not inspect final Python cache state.'
readonly POST_CACHE_ENTRY
[[ -z "${POST_CACHE_ENTRY}" ]] || die "Builder created a Python cache directory: ${POST_CACHE_ENTRY}"

FINAL_ONE_SHOT="$(one_shot_observation)" || die 'Could not capture final host one-shot state.'
readonly FINAL_ONE_SHOT
assert_absent "${SCRATCH}/post-builder-one-shot-state.json"
printf '{"observation":%s,"scope":"post-Q7-builder retained host closure; outside the Q7 record"}\n' \
  "${FINAL_ONE_SHOT}" >"${SCRATCH}/post-builder-one-shot-state.json"

verify_directory_mode "${SCRATCH}" 700
verify_directory_mode "${SCRATCH}/logs" 700
[[ "$(/usr/bin/stat -c '%U:%G' -- "${SCRATCH}")" == 'ubuntu:ubuntu' \
    && "$(/usr/bin/stat -c '%U:%G' -- "${SCRATCH}/logs")" == 'ubuntu:ubuntu' ]] \
  || die 'Final attempt-011 SCRATCH directory ownership differs.'
FINAL_SCRATCH_TOP_INVENTORY="$(/usr/bin/find "${SCRATCH}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
  || die 'Could not enumerate final attempt-011 SCRATCH.'
readonly FINAL_SCRATCH_TOP_INVENTORY
[[ "${FINAL_SCRATCH_TOP_INVENTORY}" == $'logs\npost-builder-one-shot-state.json' ]] \
  || die 'Final attempt-011 SCRATCH top-level inventory differs.'
FINAL_SCRATCH_LOG_INVENTORY="$(/usr/bin/find "${SCRATCH}/logs" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
  || die 'Could not enumerate final attempt-011 SCRATCH logs.'
readonly FINAL_SCRATCH_LOG_INVENTORY
[[ "${FINAL_SCRATCH_LOG_INVENTORY}" == $'bundle-verify.exit-status\nbundle-verify.stderr\nbundle-verify.stdout\nclone.exit-status\nclone.stderr\nclone.stdout\nq7-attempt008-failure-replay.exit-status\nq7-attempt008-failure-replay.stderr\nq7-attempt008-failure-replay.stdout\nq7-attempt009-failure-replay.exit-status\nq7-attempt009-failure-replay.stderr\nq7-attempt009-failure-replay.stdout' ]] \
  || die 'Final attempt-011 SCRATCH log inventory differs from the exact twelve-file contract.'
while IFS= read -r final_scratch_log; do
  final_scratch_file="${SCRATCH}/logs/${final_scratch_log}"
  assert_regular_nonsymlink "${final_scratch_file}"
  [[ "$(mode_file "${final_scratch_file}")" == '600' \
      && "$(/usr/bin/stat -c '%U:%G:%h' -- "${final_scratch_file}")" == 'ubuntu:ubuntu:1' ]] \
    || die "Final attempt-011 SCRATCH log custody differs: ${final_scratch_log}"
done <<<"${FINAL_SCRATCH_LOG_INVENTORY}"
assert_regular_nonsymlink "${SCRATCH}/post-builder-one-shot-state.json"
[[ "$(mode_file "${SCRATCH}/post-builder-one-shot-state.json")" == '600' \
    && "$(/usr/bin/stat -c '%U:%G:%h' -- "${SCRATCH}/post-builder-one-shot-state.json")" == 'ubuntu:ubuntu:1' ]] \
  || die 'Final attempt-011 post-builder record custody differs.'
verify_file "${SCRATCH}/logs/q7-attempt008-failure-replay.stdout" 723 \
  'e413dda75929207fb4429c5e5d1465a82f257ae7e17f74000114307850f5e831'
verify_file "${SCRATCH}/logs/q7-attempt008-failure-replay.stderr" 0 \
  'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
verify_file "${SCRATCH}/logs/q7-attempt008-failure-replay.exit-status" 2 \
  '9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa'
verify_file "${SCRATCH}/logs/q7-attempt009-failure-replay.stdout" 420 \
  '324e80a6f4f1e2f2b4160c093c6e961c3691b12112b4b9263f4fee03472a30a9'
verify_file "${SCRATCH}/logs/q7-attempt009-failure-replay.stderr" 0 \
  'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
verify_file "${SCRATCH}/logs/q7-attempt009-failure-replay.exit-status" 2 \
  '9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa'

PRIOR_ATTEMPT004_STATE_AFTER="$(attempt004_state_digest)" || die 'Could not hash preserved attempt-004 state after attempt-011.'
readonly PRIOR_ATTEMPT004_STATE_AFTER
[[ "${PRIOR_ATTEMPT004_STATE_AFTER}" == "${PRIOR_ATTEMPT004_STATE_BEFORE}" ]] || die 'Preserved attempt-004 package, ROOT, SCRATCH, EVIDENCE, or control state changed.'
PRIOR_ATTEMPT005_STATE_AFTER="$(attempt005_state_digest)" || die 'Could not hash preserved attempt-005 state after attempt-011.'
readonly PRIOR_ATTEMPT005_STATE_AFTER
[[ "${PRIOR_ATTEMPT005_STATE_AFTER}" == "${PRIOR_ATTEMPT005_STATE_BEFORE}" ]] || die 'Preserved attempt-005 package, ROOT, SCRATCH, EVIDENCE, or control state changed.'
PRIOR_ATTEMPT001_TO_003_STATE_AFTER="$(attempt001_to003_state_digest)" || die 'Could not hash preserved attempt-001 through attempt-003 state after attempt-011.'
readonly PRIOR_ATTEMPT001_TO_003_STATE_AFTER
[[ "${PRIOR_ATTEMPT001_TO_003_STATE_AFTER}" == "${PRIOR_ATTEMPT001_TO_003_STATE_BEFORE}" ]] || die 'Preserved attempt-001 through attempt-003 package, ROOT, SCRATCH, EVIDENCE, or control state changed.'
PRIOR_ATTEMPT006_STATE_AFTER="$(attempt006_state_digest)" || die 'Could not hash preserved attempt-006 state after attempt-011.'
readonly PRIOR_ATTEMPT006_STATE_AFTER
[[ "${PRIOR_ATTEMPT006_STATE_AFTER}" == "${PRIOR_ATTEMPT006_STATE_BEFORE}" ]] || die 'Preserved attempt-006 package, ROOT, SCRATCH, EVIDENCE, or control state changed.'
PRIOR_ATTEMPT007_STATE_AFTER="$(attempt007_state_digest)" || die 'Could not hash preserved successful attempt-007 state after attempt-011.'
readonly PRIOR_ATTEMPT007_STATE_AFTER
[[ "${PRIOR_ATTEMPT007_STATE_AFTER}" == "${PRIOR_ATTEMPT007_STATE_BEFORE}" ]] || die 'Preserved successful attempt-007 package, ROOT, SCRATCH, EVIDENCE, or control state changed.'
verify_prior_attempt007_post_builder_record
PRIOR_ATTEMPT008_STATE_AFTER="$(attempt008_state_digest)" || die 'Could not capture the preserved attempt-008 full-hash state manifest after attempt-011.'
readonly PRIOR_ATTEMPT008_STATE_AFTER
[[ "${PRIOR_ATTEMPT008_STATE_AFTER}" == "${PRIOR_ATTEMPT008_STATE_BEFORE}" ]] \
  || die 'Preserved attempt-008 package, shared G12 bundle, or downstream-absence state changed.'
assert_unlaunched_attempt010_absent
UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER="$(unlaunched_attempt010_absence_digest)"
readonly UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER
[[ "${UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER}" == "${EXPECTED_UNLAUNCHED_ATTEMPT010_ABSENCE_SHA256}" \
    && "${UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER}" == "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" ]] \
  || die 'Unlaunched attempt-010 namespace absences changed during attempt-011.'
FAILED_ATTEMPT009_ABSENCE_AFTER="$(failed_attempt009_absence_digest)" || die 'Could not rehash failed attempt-009 namespace absences after attempt-011.'
readonly FAILED_ATTEMPT009_ABSENCE_AFTER
[[ "${FAILED_ATTEMPT009_ABSENCE_AFTER}" == "${FAILED_ATTEMPT009_ABSENCE_BEFORE}" ]] \
  || die 'Failed attempt-009 namespace absences changed during attempt-011.'
assert_absent "${PRIOR_ATTEMPT008_ROOT}"
assert_absent "${PRIOR_ATTEMPT008_EVIDENCE}"
assert_absent "${PRIOR_ATTEMPT008_SCRATCH}"
assert_absent "${PRIOR_ATTEMPT008_UNBOUND_CONTROL}"
assert_absent "${PRIOR_ATTEMPT008_ROOT}/${Q4_REL}"
assert_absent "${PRIOR_ATTEMPT008_ROOT}/results/m4-v2-run-002"
assert_absent "${FAILED_ATTEMPT009_PACKAGE}"
assert_absent "${FAILED_ATTEMPT009_ROOT}"
assert_absent "${FAILED_ATTEMPT009_EVIDENCE}"
assert_absent "${FAILED_ATTEMPT009_SCRATCH}"
assert_absent "${FAILED_ATTEMPT009_UNBOUND_CONTROL}"
assert_absent "${FAILED_ATTEMPT009_ROOT}/${Q4_REL}"
assert_absent "${FAILED_ATTEMPT009_ROOT}/results/m4-v2-run-002"
assert_absent "${SUPERSEDED_ATTEMPT007_PACKAGE}"
assert_absent "${SUPERSEDED_ATTEMPT007_ROOT}"
assert_absent "${SUPERSEDED_ATTEMPT007_SCRATCH}"
assert_absent "${SUPERSEDED_ATTEMPT007_UNBOUND_CONTROL}"
assert_absent "${ABANDONED_G11_ATTEMPT008_PACKAGE}"
assert_absent "${ABANDONED_G11_ATTEMPT008_BUNDLE}"
assert_absent "${ABANDONED_G11_ATTEMPT008_ROOT}"
assert_absent "${ABANDONED_G11_ATTEMPT008_EVIDENCE}"
assert_absent "${ABANDONED_G11_ATTEMPT008_SCRATCH}"
assert_absent "${ABANDONED_G11_ATTEMPT008_UNBOUND_CONTROL}"

printf 'QUALIFICATION_COMPLETE root=%s evidence=%s q7_bytes=%s q7_sha256=%s\n' \
  "${ROOT}" "${EVIDENCE}" "${Q4_BYTES}" "${Q4_SHA256}"
