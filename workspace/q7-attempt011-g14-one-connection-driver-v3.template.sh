#!/bin/bash

# Frozen Q7 attempt-011 remote body for exactly one SSH connection to
# ubuntu@13.60.31.131.
# The outer process must use:
#   -T -i C:\Users\eyupa\Desktop\crbrs.pem
#   -o IdentitiesOnly=yes -o BatchMode=yes -o ConnectionAttempts=1
# and this exact sterile remote command:
#   /usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin /usr/bin/bash --noprofile --norc -s
#
# Before use, replace each payload marker exactly once with GNU base64 output
# for the already-frozen artifact named by that marker. Materializing payloads
# and opening SSH are separate operations. This frozen template performs
# neither operation by itself.

set -Eeuo pipefail
set -o noclobber
umask 077
export LC_ALL=C

readonly EXPECTED_PUBLIC_IPV4='13.60.31.131'
readonly EXPECTED_PRIVATE_IPV4='172.31.47.234'
readonly EXPECTED_HOST='ip-172-31-47-234'
readonly EXPECTED_MACHINE_ID_BYTES='33'
readonly EXPECTED_MACHINE_ID_SHA256='b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968'
readonly EXPECTED_ATTEMPT010_ABSENCE_SHA256='efc0231a7a22558db677da41d72136c6bf46c9859547925ac2e63f92c984d3a4'
readonly EXPECTED_SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256='47398bfa9bc8bb86499afc78a199a99f9ff385575d81f82bf68986283db9a5c5'
readonly HOST_PYTHON_LINK='/usr/bin/python3'

readonly PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-011'
readonly QUALIFIER="${PACKAGE}/m4-run002-q7-qualify-dcddfd803a2a-attempt-011-v8.sh"
readonly BUILDER="${PACKAGE}/m4-run002-q7-build-dcddfd803a2a-v7.py"
readonly ATTEMPT002_CLOSURE="${PACKAGE}/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json"
readonly ATTEMPT002_VERIFIER_V2="${PACKAGE}/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py"
readonly ATTEMPT003_CLOSURE="${PACKAGE}/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json"
readonly ATTEMPT003_VERIFIER="${PACKAGE}/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py"
readonly ATTEMPT004_CLOSURE="${PACKAGE}/m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json"
readonly ATTEMPT004_VERIFIER="${PACKAGE}/verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py"
readonly ATTEMPT005_CLOSURE="${PACKAGE}/m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json"
readonly ATTEMPT005_VERIFIER="${PACKAGE}/verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py"
readonly ATTEMPT006_CLOSURE="${PACKAGE}/m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json"
readonly ATTEMPT006_VERIFIER="${PACKAGE}/verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py"
readonly ATTEMPT008_CLOSURE="${PACKAGE}/m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure_v1.json"
readonly ATTEMPT008_VERIFIER="${PACKAGE}/verify_m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure.py"
readonly ATTEMPT009_CLOSURE="${PACKAGE}/m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure_v1.json"
readonly ATTEMPT009_VERIFIER="${PACKAGE}/verify_m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure.py"
readonly PACKAGE_TAR_NAME='wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-011-v5.tar'
readonly PACKAGE_TAR_BYTES='4331520'
readonly PACKAGE_TAR_SHA256='0ded8bd71a9ed93e6b404c7c347556fe2bcc7e651a5465baacbe9d19bde19a14'

readonly BUNDLE="${PACKAGE}/wafer-qeq-m4-g14-dcddfd803a2a.bundle"
readonly BUNDLE_BYTES='3698059'
readonly BUNDLE_SHA256='8fdda32a892dfd06c0f888cc1b852b6cd8506949d509f073d31c2623c21aabf3'
readonly PRIOR_G12_BUNDLE='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b.bundle'
readonly PRIOR_G12_BUNDLE_BYTES='3704752'
readonly PRIOR_G12_BUNDLE_SHA256='535b9e56d33893730e11bbb86d7fe7ccda7172fe3946fa3ced6350147bbf4c90'

readonly G14='dcddfd803a2a4a79b2e5f34eba4057dc243fb36f'
readonly G14_TREE='3880bea4697b3eee88aec33a632a01f5bc4544aa'
readonly G13='63b7b66052e047fbe867e852560dc030b9d99f19'
readonly G13_TREE='8812358521583a564222f47cc2614fce0b659ae8'
readonly G12='4082134d8c6b6a0137ae0dfb898d2bf026eb7d5e'
readonly G12_TREE='b5205b43444c042836e550c5dd0378aaaa954ea5'
readonly G11='46a24df40d176eef849b004d0426399073ddb784'
readonly G11_TREE='9149fcb9cf515e478b255a7f848991e97d71522b'
readonly A='128bb33412f4cc786632f992ce5e0edcda8d742d'
readonly A_TREE='080db3ad22bb2f9af8aebe58a4beda7b8644ce8b'
readonly Q6='94c00328a26a76a4ec13343b7e7492a39ca18208'
readonly Q6_TREE='fb56d56538cf221dc2e8c9af18aac7707d9098ba'
readonly G10='9c9208687b6f377d855f7837e2ad085b07461769'
readonly G10_TREE='ca6685817ce2ba527221c1241eeaca5e53fc3f2b'
readonly G9='dc5edbaebec3151d7119dafee37e8c8fcf335d0f'
readonly G9_TREE='89e3ebad092b509197b215990c93182b3f744f03'
readonly G8='77131ff68d2aa59c7b2532a6c7e20fc645f5867e'
readonly G8_TREE='903743767c5c89b113dac04d3abdcad411bacbc3'
readonly G7='75a03b23d26fa5cbd401eac94be3d6c846bbe579'
readonly G7_TREE='5ff3496a7e2c150d4914a22637298b6978a96cb3'
readonly G6='72a56bd5a3769204818ae01c756d0da516e59c04'
readonly G5='98b8805bd69ecd588287b9cb98d563383a1f245a'
readonly BRANCH='agent/m4-sparse-multicast-v2'
readonly BRANCH_REF="refs/heads/${BRANCH}"
readonly ORIGIN='https://github.com/eyupbasaran/wafer-qeq.git'

readonly ROOT='/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011'
readonly SCRATCH='/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011-scratch'
readonly EVIDENCE="${ROOT}/results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011"
readonly Q4_V2_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v2.json'
readonly Q4_V3_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v3.json'
readonly Q4_V4_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v4.json'
readonly Q4_V5_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v5.json'
readonly Q6_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v6.json'
readonly Q4_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json'
readonly Q6_RECORD="${ROOT}/${Q6_REL}"
readonly Q4="${ROOT}/${Q4_REL}"
readonly UNBOUND='/home/ubuntu/waferqeq-q7-unbound-control-dcddfd803a2a-attempt-011.txt'
readonly RUN002_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-002.claim'
readonly RUN002_RESULTS="${ROOT}/results/m4-v2-run-002"

readonly PRIOR002_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-3d3a78f4-attempt-002'
readonly PRIOR002_QUALIFIER="${PRIOR002_PACKAGE}/m4-run002-q4-qualify-3d3a78f4-attempt-002-v2.sh"
readonly PRIOR001_CLOSURE="${PRIOR002_PACKAGE}/wafer-qeq-m4-q4-attempt001-failure-closure-v1.json"
readonly PRIOR001_VERIFIER="${PRIOR002_PACKAGE}/verify-wafer-qeq-m4-q4-attempt001-failure-closure-v1.py"
readonly PRIOR001_ROOT='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4'
readonly PRIOR001_SCRATCH='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-scratch'
readonly PRIOR002_ROOT='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-attempt-002'
readonly PRIOR002_SCRATCH='/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-attempt-002-scratch'
readonly PRIOR_UNBOUND='/home/ubuntu/waferqeq-q4-unbound-control-3d3a78f4.txt'

readonly PRIOR003_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-98b8805b-attempt-003'
readonly PRIOR003_QUALIFIER="${PRIOR003_PACKAGE}/m4-run002-q4-qualify-98b8805b-attempt-003.sh"
readonly PRIOR003_BUILDER="${PRIOR003_PACKAGE}/m4-run002-q4-build-98b8805b-v4.py"
readonly PRIOR003_CLOSURE="${PRIOR003_PACKAGE}/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json"
readonly PRIOR003_VERIFIER="${PRIOR003_PACKAGE}/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py"
readonly PRIOR003_BUNDLE='/home/ubuntu/wafer-qeq-m4-g5-98b8805bd69e.bundle'
readonly PRIOR003_ROOT='/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003'
readonly PRIOR003_SCRATCH='/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003-scratch'
readonly PRIOR003_EVIDENCE="${PRIOR003_ROOT}/results/m4-run002-q4-preactivation-98b8805b-attempt-003"
readonly PRIOR003_UNBOUND='/home/ubuntu/waferqeq-q4-unbound-control-98b8805b-attempt-003.txt'

readonly PRIOR004_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-72a56bd5-attempt-004'
readonly PRIOR004_QUALIFIER="${PRIOR004_PACKAGE}/m4-run002-q4-qualify-72a56bd5-attempt-004.sh"
readonly PRIOR004_BUILDER="${PRIOR004_PACKAGE}/m4-run002-q4-build-72a56bd5-v5.py"
readonly PRIOR004_ATTEMPT002_CLOSURE="${PRIOR004_PACKAGE}/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json"
readonly PRIOR004_ATTEMPT002_VERIFIER="${PRIOR004_PACKAGE}/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py"
readonly PRIOR004_ATTEMPT003_CLOSURE="${PRIOR004_PACKAGE}/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json"
readonly PRIOR004_ATTEMPT003_VERIFIER="${PRIOR004_PACKAGE}/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py"
readonly PRIOR004_BUNDLE='/home/ubuntu/wafer-qeq-m4-g6-72a56bd5a376.bundle'
readonly PRIOR004_ROOT='/home/ubuntu/wafer-qeq-m4-g6-72a56bd5-q4-attempt-004'
readonly PRIOR004_SCRATCH='/home/ubuntu/wafer-qeq-m4-g6-72a56bd5-q4-attempt-004-scratch'
readonly PRIOR004_EVIDENCE="${PRIOR004_ROOT}/results/m4-run002-q4-preactivation-72a56bd5-attempt-004"
readonly PRIOR004_UNBOUND='/home/ubuntu/waferqeq-q4-unbound-control-72a56bd5-attempt-004.txt'
readonly PRIOR004_DATASET="${PRIOR004_ROOT}/data/generated/lammps-reaxff-cho105-exact-v1"
readonly PRIOR004_GATE_E="${PRIOR004_ROOT}/evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"

readonly PRIOR005_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-75a03b23-attempt-005'
readonly PRIOR005_QUALIFIER="${PRIOR005_PACKAGE}/m4-run002-q4-qualify-75a03b23-attempt-005-v2.sh"
readonly PRIOR005_BUILDER="${PRIOR005_PACKAGE}/m4-run002-q4-build-75a03b23-v6.py"
readonly PRIOR005_ATTEMPT002_CLOSURE="${PRIOR005_PACKAGE}/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json"
readonly PRIOR005_ATTEMPT002_VERIFIER="${PRIOR005_PACKAGE}/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py"
readonly PRIOR005_ATTEMPT003_CLOSURE="${PRIOR005_PACKAGE}/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json"
readonly PRIOR005_ATTEMPT003_VERIFIER="${PRIOR005_PACKAGE}/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py"
readonly PRIOR005_ATTEMPT004_CLOSURE="${PRIOR005_PACKAGE}/m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json"
readonly PRIOR005_ATTEMPT004_VERIFIER="${PRIOR005_PACKAGE}/verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py"
readonly PRIOR005_BUNDLE='/home/ubuntu/wafer-qeq-m4-g7-75a03b23d26f.bundle'
readonly PRIOR005_ROOT='/home/ubuntu/wafer-qeq-m4-g7-75a03b23-q4-attempt-005'
readonly PRIOR005_SCRATCH='/home/ubuntu/wafer-qeq-m4-g7-75a03b23-q4-attempt-005-scratch'
readonly PRIOR005_EVIDENCE="${PRIOR005_ROOT}/results/m4-run002-q4-preactivation-75a03b23-attempt-005"
readonly PRIOR005_UNBOUND='/home/ubuntu/waferqeq-q4-unbound-control-75a03b23-attempt-005.txt'
readonly PRIOR005_DATASET="${PRIOR005_ROOT}/data/generated/lammps-reaxff-cho105-exact-v1"
readonly PRIOR005_GATE_E="${PRIOR005_ROOT}/evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
readonly PRIOR006_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-77131ff6-attempt-006'
readonly PRIOR006_QUALIFIER="${PRIOR006_PACKAGE}/m4-run002-q4-qualify-77131ff6-attempt-006.sh"
readonly PRIOR006_BUILDER="${PRIOR006_PACKAGE}/m4-run002-q4-build-77131ff6-v7.py"
readonly PRIOR006_BUNDLE='/home/ubuntu/wafer-qeq-m4-g8-77131ff68d2a.bundle'
readonly PRIOR006_ROOT='/home/ubuntu/wafer-qeq-m4-g8-77131ff6-q4-attempt-006'
readonly PRIOR006_SCRATCH='/home/ubuntu/wafer-qeq-m4-g8-77131ff6-q4-attempt-006-scratch'
readonly PRIOR006_EVIDENCE="${PRIOR006_ROOT}/results/m4-run002-q4-preactivation-77131ff6-attempt-006"
readonly PRIOR006_UNBOUND='/home/ubuntu/waferqeq-q4-unbound-control-77131ff6-attempt-006.txt'
readonly SUPERSEDED_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-dc5edbae-attempt-007'
readonly SUPERSEDED_BUNDLE='/home/ubuntu/wafer-qeq-m4-g9-dc5edbaebec3.bundle'
readonly SUPERSEDED_ROOT='/home/ubuntu/wafer-qeq-m4-g9-dc5edbae-q4-attempt-007'
readonly SUPERSEDED_SCRATCH='/home/ubuntu/wafer-qeq-m4-g9-dc5edbae-q4-attempt-007-scratch'
readonly SUPERSEDED_EVIDENCE="${SUPERSEDED_ROOT}/results/m4-run002-q4-preactivation-dc5edbae-attempt-007"
readonly SUPERSEDED_UNBOUND='/home/ubuntu/waferqeq-q4-unbound-control-dc5edbae-attempt-007.txt'
readonly ABANDONED_G11_PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-46a24df4-attempt-008'
readonly ABANDONED_G11_BUNDLE='/home/ubuntu/wafer-qeq-m4-g11-46a24df40d17.bundle'
readonly ABANDONED_G11_ROOT='/home/ubuntu/wafer-qeq-m4-g11-46a24df4-q7-attempt-008'
readonly ABANDONED_G11_SCRATCH='/home/ubuntu/wafer-qeq-m4-g11-46a24df4-q7-attempt-008-scratch'
readonly ABANDONED_G11_EVIDENCE="${ABANDONED_G11_ROOT}/results/m4-run002-q7-preactivation-46a24df4-attempt-008"
readonly ABANDONED_G11_UNBOUND='/home/ubuntu/waferqeq-q7-unbound-control-46a24df4-attempt-008.txt'
readonly PRIOR008_PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-4082134d8c6b-attempt-008'
readonly PRIOR008_QUALIFIER="${PRIOR008_PACKAGE}/m4-run002-q7-qualify-4082134d8c6b-attempt-008-v1.sh"
readonly PRIOR008_BUILDER="${PRIOR008_PACKAGE}/m4-run002-q7-build-4082134d8c6b-v1.py"
readonly PRIOR008_ROOT='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-008'
readonly PRIOR008_SCRATCH='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-008-scratch'
readonly PRIOR008_EVIDENCE="${PRIOR008_ROOT}/results/m4-run002-q7-preactivation-4082134d8c6b-attempt-008"
readonly PRIOR008_UNBOUND='/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-008.txt'
readonly PRIOR008_Q7="${PRIOR008_ROOT}/${Q4_REL}"
readonly PRIOR008_RUN002_RESULTS="${PRIOR008_ROOT}/results/m4-v2-run-002"
readonly FAILED_ATTEMPT009_PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-4082134d8c6b-attempt-009'
readonly FAILED_ATTEMPT009_ROOT='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-009'
readonly FAILED_ATTEMPT009_SCRATCH='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-009-scratch'
readonly FAILED_ATTEMPT009_EVIDENCE="${FAILED_ATTEMPT009_ROOT}/results/m4-run002-q7-preactivation-4082134d8c6b-attempt-009"
readonly FAILED_ATTEMPT009_UNBOUND='/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-009.txt'
readonly FAILED_ATTEMPT009_Q7="${FAILED_ATTEMPT009_ROOT}/${Q4_REL}"
readonly FAILED_ATTEMPT009_RUN002_RESULTS="${FAILED_ATTEMPT009_ROOT}/results/m4-v2-run-002"
readonly UNLAUNCHED_ATTEMPT010_PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-4082134d8c6b-attempt-010'
readonly UNLAUNCHED_ATTEMPT010_ROOT='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010'
readonly UNLAUNCHED_ATTEMPT010_EVIDENCE="${UNLAUNCHED_ATTEMPT010_ROOT}/results/m4-run002-q7-preactivation-4082134d8c6b-attempt-010"
readonly UNLAUNCHED_ATTEMPT010_SCRATCH='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010-scratch'
readonly UNLAUNCHED_ATTEMPT010_UNBOUND='/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-010.txt'
readonly UNLAUNCHED_ATTEMPT010_Q7="${UNLAUNCHED_ATTEMPT010_ROOT}/${Q4_REL}"
readonly UNLAUNCHED_ATTEMPT010_RUN002_RESULTS="${UNLAUNCHED_ATTEMPT010_ROOT}/results/m4-v2-run-002"
readonly SUPERSEDED_G13_ATTEMPT011_PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-63b7b66052e0-attempt-011'
readonly SUPERSEDED_G13_ATTEMPT011_ROOT='/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011'
readonly SUPERSEDED_G13_ATTEMPT011_EVIDENCE="${SUPERSEDED_G13_ATTEMPT011_ROOT}/results/m4-run002-q7-preactivation-63b7b66052e0-attempt-011"
readonly SUPERSEDED_G13_ATTEMPT011_SCRATCH='/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011-scratch'
readonly SUPERSEDED_G13_ATTEMPT011_UNBOUND='/home/ubuntu/waferqeq-q7-unbound-control-63b7b66052e0-attempt-011.txt'
readonly SUPERSEDED_G13_ATTEMPT011_Q7="${SUPERSEDED_G13_ATTEMPT011_ROOT}/${Q4_REL}"
readonly SUPERSEDED_G13_ATTEMPT011_RUN002_RESULTS="${SUPERSEDED_G13_ATTEMPT011_ROOT}/results/m4-v2-run-002"
readonly PRIOR007_PACKAGE='/home/ubuntu/wafer-qeq-m4-q4-package-9c920868-attempt-007'
readonly PRIOR007_QUALIFIER="${PRIOR007_PACKAGE}/m4-run002-q4-qualify-9c920868-attempt-007.sh"
readonly PRIOR007_BUILDER="${PRIOR007_PACKAGE}/m4-run002-q4-build-9c920868-v9.py"
readonly PRIOR007_ROOT='/home/ubuntu/wafer-qeq-m4-g10-9c920868-q4-attempt-007'
readonly PRIOR007_SCRATCH='/home/ubuntu/wafer-qeq-m4-g10-9c920868-q4-attempt-007-scratch'
readonly PRIOR007_EVIDENCE="${PRIOR007_ROOT}/results/m4-run002-q4-preactivation-9c920868-attempt-007"
readonly PRIOR007_UNBOUND='/home/ubuntu/waferqeq-q4-unbound-control-9c920868-attempt-007.txt'
readonly PRIOR007_Q6="${PRIOR007_ROOT}/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v6.json"
readonly PRIOR007_BUNDLE='/home/ubuntu/wafer-qeq-m4-g10-9c9208687b6f.bundle'
readonly CANONICAL_ROOT='/home/ubuntu/wafer-qeq'

die() {
  /usr/bin/printf 'ATTEMPT011_DRIVER_ERROR: %s\n' "$*" >&2
  exit 97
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

verify_bytes_sha() {
  local path="$1"
  local expected_bytes="$2"
  local expected_sha="$3"
  local observed_sha
  [[ -f "${path}" && ! -L "${path}" ]] \
    || die "not a regular non-symlink file: ${path}"
  [[ "$(/usr/bin/stat -c '%s' -- "${path}")" == "${expected_bytes}" ]] \
    || die "wrong file size: ${path}"
  observed_sha="$(/usr/bin/sha256sum -- "${path}")" \
    || die "could not hash file: ${path}"
  observed_sha="${observed_sha%% *}"
  [[ "${observed_sha}" == "${expected_sha}" ]] \
    || die "wrong file SHA-256: ${path}"
}

assert_file() {
  local path="$1"
  local expected_mode="$2"
  local expected_bytes="$3"
  local expected_sha="$4"
  verify_bytes_sha "${path}" "${expected_bytes}" "${expected_sha}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] \
    || die "noncanonical file: ${path}"
  [[ "$(/usr/bin/stat -c '%a' -- "${path}")" == "${expected_mode}" ]] \
    || die "wrong file mode: ${path}"
  [[ "$(/usr/bin/stat -c '%U:%G' -- "${path}")" == 'ubuntu:ubuntu' ]] \
    || die "wrong file owner: ${path}"
  [[ "$(/usr/bin/stat -c '%h' -- "${path}")" == '1' ]] \
    || die "wrong file link count: ${path}"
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
  [[ "$(/usr/bin/stat -c '%h' -- "${path}")" == '1' ]] \
    || die "wrong file link count: ${path}"
}

git_ro() {
  /usr/bin/env -i HOME=/home/ubuntu PATH=/usr/bin:/bin LC_ALL=C \
    GIT_OPTIONAL_LOCKS=0 GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null \
    /usr/bin/git -c core.fsmonitor=false -c core.hooksPath=/dev/null "$@"
}

verify_remote_host_identity() {
  local observed_addresses private_matches derived_hostname
  [[ "${EXPECTED_PUBLIC_IPV4}" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]]     || die 'frozen public endpoint is malformed'
  derived_hostname="ip-${EXPECTED_PRIVATE_IPV4//./-}"
  [[ "${derived_hostname}" == "${EXPECTED_HOST}" ]]     || die 'private IPv4 and hostname contract are not concordant'
  [[ "$(/usr/bin/hostname)" == "${EXPECTED_HOST}" ]]     || die 'wrong remote hostname'
  observed_addresses="$(/usr/bin/hostname -I)"     || die 'could not inspect remote interface addresses'
  private_matches="$(/usr/bin/printf '%s\n' "${observed_addresses}" |     /usr/bin/awk -v expected="${EXPECTED_PRIVATE_IPV4}"       '{ for (i = 1; i <= NF; i++) if ($i == expected) count++ } END { print count + 0 }')"     || die 'could not count expected private IPv4'
  [[ "${private_matches}" == '1' ]]     || die 'expected private IPv4 is not present exactly once'
  verify_bytes_sha /etc/machine-id     "${EXPECTED_MACHINE_ID_BYTES}" "${EXPECTED_MACHINE_ID_SHA256}"
}

verify_host_python() {
  [[ "$(/usr/bin/readlink -f -- "${HOST_PYTHON_LINK}")" == "${HOST_PYTHON}" ]] \
    || die 'host Python symlink target changed'
  [[ -f "${HOST_PYTHON}" && ! -L "${HOST_PYTHON}" && -x "${HOST_PYTHON}" ]] \
    || die 'canonical host Python is not an executable regular non-symlink file'
  [[ "$(/usr/bin/stat -Lc '%d:%i:%s:%a:%U:%G' -- "${HOST_PYTHON}")" == "${HOST_PYTHON_IDENTITY}" ]] \
    || die 'canonical host Python metadata identity changed'
  [[ "$(/usr/bin/sha256sum -- "${HOST_PYTHON}" | /usr/bin/awk '{print $1}')" == "${HOST_PYTHON_SHA256}" ]] \
    || die 'canonical host Python bytes changed'
}

verify_utc_window() {
  local observed
  observed="$(/usr/bin/date -u '+%Y-%m-%dT%H:%M:%SZ')" \
    || die 'could not obtain current UTC'
  [[ "${observed}" =~ ^2026-09-(0[2-4])T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$ ]] \
    || die "UTC is outside the frozen Q7 window: ${observed}"
  /usr/bin/printf 'ATTEMPT011_PREFLIGHT_UTC=%s\n' "${observed}"
}

verify_package() {
  local inventory
  assert_real_dir "${PACKAGE}" 700
  inventory="$(/usr/bin/find "${PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate attempt-011 package'
  [[ "${inventory}" == $'m4-run002-q7-build-dcddfd803a2a-v7.py\nm4-run002-q7-qualify-dcddfd803a2a-attempt-011-v8.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nm4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json\nm4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json\nm4_run002_q4_attempt005_run001_replay_failure_closure_v1.json\nm4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json\nm4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure_v1.json\nm4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py\nverify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py\nverify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py\nverify_m4_run002_q4_attempt005_run001_replay_failure_closure.py\nverify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py\nverify_m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure.py\nverify_m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure.py\nwafer-qeq-m4-g14-dcddfd803a2a.bundle' ]] \
    || die 'attempt-011 package inventory differs'
  [[ "$(/usr/bin/find "${PACKAGE}" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '17' ]] \
    || die 'attempt-011 package does not contain exactly seventeen regular files'
  [[ "$(/usr/bin/find "${PACKAGE}" -mindepth 1 -maxdepth 1 -type l -printf . | /usr/bin/wc -c)" == '0' ]] \
    || die 'attempt-011 package contains a symlink'
  [[ "$(/usr/bin/find "${PACKAGE}" -mindepth 1 -maxdepth 1 -type f ! -links 1 -printf . | /usr/bin/wc -c)" == '0' ]] \
    || die 'attempt-011 package contains a multiply-linked file'
  assert_file "${BUILDER}" 400 117525 \
    82519565f0c11557bd22d6e6782fc1a1e869bca163d0a04087307068780b5480
  assert_file "${QUALIFIER}" 400 205826 \
    6bec9833bc603c7f7d22a66bb73bd6e9a7ea7c62dadce176ca01edce761b186d
  assert_file "${ATTEMPT002_CLOSURE}" 400 26816 \
    133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48
  assert_file "${ATTEMPT002_VERIFIER_V2}" 400 6400 \
    086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e
  assert_file "${ATTEMPT003_CLOSURE}" 400 17802 \
    68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1
  assert_file "${ATTEMPT003_VERIFIER}" 400 16408 \
    095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0
  assert_file "${ATTEMPT004_CLOSURE}" 400 18933 \
    53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b
  assert_file "${ATTEMPT004_VERIFIER}" 400 21189 \
    8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9
  assert_file "${ATTEMPT005_CLOSURE}" 400 29339 \
    e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a
  assert_file "${ATTEMPT005_VERIFIER}" 400 32906 \
    04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3
  assert_file "${ATTEMPT006_CLOSURE}" 400 14582 \
    38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8
  assert_file "${ATTEMPT006_VERIFIER}" 400 26620 \
    416cda26dd181ce772a11269ea6d8a5fee0e083766e6f25875acf9b8bbd9bd10
  assert_file "${ATTEMPT008_CLOSURE}" 400 14847 \
    0db64175b108c8c59929c58ed08a59424ca5d2e1c97e46ade000d62fc0a578ee
  assert_file "${ATTEMPT008_VERIFIER}" 400 22464 \
    ffe75fb48237c87a429863a10462dd836c8cf7ae77913401c8134ea1c865ac06
  assert_file "${ATTEMPT009_CLOSURE}" 400 14874 \
    2724b03783661267ccf90df556cc88a2457c8fa3cc44df8db968f80996f04975
  assert_file "${ATTEMPT009_VERIFIER}" 400 29497 \
    6b3e8568bf16e8515248d6dd1e393a8bfe5b440db58bc7e4d4ce334c1272db87
  assert_file "${BUNDLE}" 400 3698059 \
    8fdda32a892dfd06c0f888cc1b852b6cd8506949d509f073d31c2623c21aabf3
}

verify_prior_g12_bundle() {
  local heads verify_output
  assert_file "${PRIOR_G12_BUNDLE}" 400 "${PRIOR_G12_BUNDLE_BYTES}" "${PRIOR_G12_BUNDLE_SHA256}"
  [[ "$(/usr/bin/stat -c '%h' -- "${PRIOR_G12_BUNDLE}")" == '1' ]]     || die 'preserved G12 bundle link count differs from one'
  heads="$(git_ro bundle list-heads "${PRIOR_G12_BUNDLE}")"     || die 'could not list preserved G12 bundle heads'
  [[ "${heads}" == "${G12} ${BRANCH_REF}" ]]     || die 'preserved G12 bundle does not contain its sole branch ref'
  verify_output="$(git_ro -C "${CANONICAL_ROOT}" bundle verify "${PRIOR_G12_BUNDLE}" 2>&1)"     || die 'preserved G12 bundle verification failed'
  [[ "${verify_output}" == *$'The bundle records a complete history.'*       && "${verify_output}" == *"${G12} ${BRANCH_REF}"*       && "${verify_output}" != *'prerequisite commit'* ]]     || die 'preserved G12 bundle is not complete and prerequisite-free'
}

verify_g14_bundle() {
  local heads verify_output
  assert_file "${BUNDLE}" 400 "${BUNDLE_BYTES}" "${BUNDLE_SHA256}"
  heads="$(git_ro bundle list-heads "${BUNDLE}")"     || die 'could not list G14 bundle heads'
  [[ "${heads}" == "${G14} HEAD" ]]     || die 'G14 bundle does not contain exactly the sole frozen HEAD ref'
  verify_output="$(git_ro -C "${CANONICAL_ROOT}" bundle verify "${BUNDLE}" 2>&1)"     || die 'G14 bundle verification failed'
  [[ "${verify_output}" == *$'The bundle records a complete history.'*       && "${verify_output}" == *"${G14} HEAD"*       && "${verify_output}" != *'prerequisite commit'* ]]     || die 'G14 bundle is not complete and prerequisite-free'
}

verify_preserved_state() {
  local inventory prior_status
  assert_real_dir "${PRIOR002_PACKAGE}" 700
  inventory="$(/usr/bin/find "${PRIOR002_PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-002 package'
  [[ "${inventory}" == $'m4-run002-q4-qualify-3d3a78f4-attempt-002-v2.sh\nverify-wafer-qeq-m4-q4-attempt001-failure-closure-v1.py\nwafer-qeq-m4-q4-attempt001-failure-closure-v1.json' ]] \
    || die 'preserved attempt-002 package inventory differs'
  assert_file "${PRIOR002_QUALIFIER}" 400 48012 \
    1eb3666d8d0468901abea9aa0595e3bc7a832665847256b4df92cf08c4c19756
  assert_file "${PRIOR001_CLOSURE}" 400 10395 \
    25c2a08daad3052a1874b8e96ff3b73ff38c825b040c97154894b1a36780671a
  assert_file "${PRIOR001_VERIFIER}" 400 4208 \
    6baedbaa351a583a2e93b6e4c779a58d262720b0ed0af3a252b1e3a10754bb5e

  assert_real_dir "${PRIOR003_PACKAGE}" 700
  inventory="$(/usr/bin/find "${PRIOR003_PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-003 package'
  [[ "${inventory}" == $'m4-run002-q4-build-98b8805b-v4.py\nm4-run002-q4-qualify-98b8805b-attempt-003.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure.py' ]] \
    || die 'preserved attempt-003 package inventory differs'
  assert_file "${PRIOR003_QUALIFIER}" 400 57876 \
    863b3a4efb5c0cfa151f2f7276e19d94be02b61bd4097d7f907afcae84c9163b
  assert_file "${PRIOR003_BUILDER}" 400 70408 \
    512f3fefd5d52947f62f60282c5fc7abf37aa516c73d18acf830cdace762aefd
  assert_file "${PRIOR003_CLOSURE}" 400 26816 \
    133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48
  assert_file "${PRIOR003_VERIFIER}" 400 33541 \
    a17b9c28e8b7d92ab1d34994d5374b28d2d444485f219a59ef76f9a9acd55e2e
  assert_file "${PRIOR003_BUNDLE}" 400 3525712 \
    8c14200953f5cedd37515735eeaadc45506c4295fa48b2207aabf6090f554810

  assert_real_dir "${PRIOR001_ROOT}" 700
  assert_real_dir "${PRIOR001_SCRATCH}" 700
  assert_real_dir "${PRIOR002_ROOT}" 700
  assert_real_dir "${PRIOR002_SCRATCH}" 700
  assert_real_dir "${PRIOR003_ROOT}" 700
  assert_real_dir "${PRIOR003_SCRATCH}" 700
  assert_real_dir "${PRIOR003_EVIDENCE}" 700

  [[ "$(git_ro -C "${PRIOR003_ROOT}" rev-parse HEAD)" == "${G5}" ]] \
    || die 'preserved attempt-003 HEAD differs'
  [[ "$(git_ro -C "${PRIOR003_ROOT}" symbolic-ref --quiet HEAD)" == "${BRANCH_REF}" ]] \
    || die 'preserved attempt-003 branch differs'
  [[ "$(git_ro -C "${PRIOR003_ROOT}" config --get remote.origin.url)" == "${ORIGIN}" ]] \
    || die 'preserved attempt-003 origin differs'
  prior_status="$(git_ro -C "${PRIOR003_ROOT}" status --porcelain=v1 --untracked-files=all)" \
    || die 'could not inspect preserved attempt-003 Git status'
  [[ -z "${prior_status}" ]] || die 'preserved attempt-003 worktree is not clean'
  git_ro -C "${PRIOR003_ROOT}" diff --quiet -- \
    || die 'preserved attempt-003 tracked worktree differs'
  git_ro -C "${PRIOR003_ROOT}" diff --cached --quiet -- \
    || die 'preserved attempt-003 index differs'

  assert_absent "${PRIOR001_ROOT}/${Q4_V2_REL}"
  assert_absent "${PRIOR002_ROOT}/${Q4_V2_REL}"
  assert_absent "${PRIOR003_ROOT}/${Q4_V2_REL}"
  assert_absent "${PRIOR001_ROOT}/${Q4_V3_REL}"
  assert_absent "${PRIOR002_ROOT}/${Q4_V3_REL}"
  assert_absent "${PRIOR003_ROOT}/${Q4_V3_REL}"
  assert_absent "${PRIOR001_ROOT}/${Q4_V4_REL}"
  assert_absent "${PRIOR002_ROOT}/${Q4_V4_REL}"
  assert_absent "${PRIOR003_ROOT}/${Q4_V4_REL}"
  assert_absent "${PRIOR001_ROOT}/${Q4_V5_REL}"
  assert_absent "${PRIOR002_ROOT}/${Q4_V5_REL}"
  assert_absent "${PRIOR003_ROOT}/${Q4_V5_REL}"
  assert_absent "${PRIOR001_ROOT}/${Q4_REL}"
  assert_absent "${PRIOR002_ROOT}/${Q4_REL}"
  assert_absent "${PRIOR003_ROOT}/${Q4_REL}"
  assert_absent "${PRIOR001_ROOT}/results/m4-v2-run-002"
  assert_absent "${PRIOR002_ROOT}/results/m4-v2-run-002"
  assert_absent "${PRIOR003_ROOT}/results/m4-v2-run-002"
  assert_absent "${CANONICAL_ROOT}/${Q4_V2_REL}"
  assert_absent "${CANONICAL_ROOT}/${Q4_V3_REL}"
  assert_absent "${CANONICAL_ROOT}/${Q4_V4_REL}"
  assert_absent "${CANONICAL_ROOT}/${Q4_V5_REL}"
  assert_absent "${CANONICAL_ROOT}/${Q4_REL}"
  assert_absent "${CANONICAL_ROOT}/results/m4-v2-run-002"
  assert_absent "${PRIOR003_UNBOUND}"
  assert_file "${PRIOR_UNBOUND}" 600 37 \
    fc5caf87f2672458ec28f452cee8247ab52abd1235dc365ad22267836ddf646f
  verify_preserved_attempt004
  verify_preserved_attempt005
  verify_preserved_attempt006
}

verify_preserved_attempt004() {
  local inventory status records_inventory record_name stage suffix
  assert_real_dir "${PRIOR004_PACKAGE}" 700
  inventory="$(/usr/bin/find "${PRIOR004_PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-004 package'
  [[ "${inventory}" == $'m4-run002-q4-build-72a56bd5-v5.py\nm4-run002-q4-qualify-72a56bd5-attempt-004.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nm4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py\nverify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py' ]] \
    || die 'preserved attempt-004 package inventory differs'
  [[ "$(/usr/bin/find "${PRIOR004_PACKAGE}" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '6' ]] \
    || die 'preserved attempt-004 package file count differs'
  [[ "$(/usr/bin/find "${PRIOR004_PACKAGE}" -mindepth 1 -maxdepth 1 -type l -printf . | /usr/bin/wc -c)" == '0' ]] \
    || die 'preserved attempt-004 package contains a symlink'
  assert_file "${PRIOR004_QUALIFIER}" 400 67511 \
    fea5dcd67f0c54372a0a7a0f6d9a53795d6e28389680f7b1f2161f961a16fe78
  assert_file "${PRIOR004_BUILDER}" 400 77740 \
    41d2f830c8e7653959c7465430f0391e61d65711e324677782d7cef925e74f97
  assert_file "${PRIOR004_ATTEMPT002_CLOSURE}" 400 26816 \
    133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48
  assert_file "${PRIOR004_ATTEMPT002_VERIFIER}" 400 6400 \
    086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e
  assert_file "${PRIOR004_ATTEMPT003_CLOSURE}" 400 17802 \
    68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1
  assert_file "${PRIOR004_ATTEMPT003_VERIFIER}" 400 16408 \
    095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0
  assert_file "${PRIOR004_BUNDLE}" 400 3561224 \
    601bd36371510355920214681945cc3816bcf4743a91ba1219d3773469212cac

  assert_real_dir "${PRIOR004_ROOT}" 700
  assert_real_dir "${PRIOR004_SCRATCH}" 700
  assert_real_dir "${PRIOR004_EVIDENCE}" 700
  [[ "$(git_ro -C "${PRIOR004_ROOT}" rev-parse HEAD)" == "${G6}" ]] \
    || die 'preserved attempt-004 HEAD differs'
  [[ "$(git_ro -C "${PRIOR004_ROOT}" rev-parse 'HEAD^{tree}')" == 'e7ac3eb1d16a63fbc6500f384fa2e69435459da1' ]] \
    || die 'preserved attempt-004 tree differs'
  [[ "$(git_ro -C "${PRIOR004_ROOT}" rev-parse HEAD^)" == "${G5}" ]] \
    || die 'preserved attempt-004 parent differs'
  [[ "$(git_ro -C "${PRIOR004_ROOT}" symbolic-ref --quiet HEAD)" == "${BRANCH_REF}" ]] \
    || die 'preserved attempt-004 branch differs'
  [[ "$(git_ro -C "${PRIOR004_ROOT}" config --get remote.origin.url)" == "${ORIGIN}" ]] \
    || die 'preserved attempt-004 origin differs'
  status="$(git_ro -C "${PRIOR004_ROOT}" status --porcelain=v1 --untracked-files=all)" \
    || die 'could not inspect preserved attempt-004 Git status'
  [[ -z "${status}" ]] || die 'preserved attempt-004 tracked worktree is not clean'
  git_ro -C "${PRIOR004_ROOT}" diff --quiet -- \
    || die 'preserved attempt-004 tracked worktree differs'
  git_ro -C "${PRIOR004_ROOT}" diff --cached --quiet -- \
    || die 'preserved attempt-004 index differs'

  assert_real_dir "${PRIOR004_DATASET}" 700
  inventory="$(/usr/bin/find "${PRIOR004_DATASET}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-004 dataset'
  [[ "${inventory}" == $'arrays.npz\nmanifest.json\nsource-evidence.npz' ]] \
    || die 'preserved attempt-004 dataset inventory differs'
  assert_file "${PRIOR004_DATASET}/manifest.json" 600 7098 \
    2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b
  assert_file "${PRIOR004_DATASET}/arrays.npz" 600 1485578 \
    1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83
  assert_file "${PRIOR004_DATASET}/source-evidence.npz" 600 1746382 \
    9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74
  assert_file "${PRIOR004_GATE_E}" 600 30082067 \
    d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f
  assert_file "${PRIOR004_UNBOUND}" 600 37 \
    c42773c34277209279f94264d7517e9f3ba1dec815732e8f32faacbcef6cb112

  inventory="$(/usr/bin/find "${PRIOR004_SCRATCH}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-004 scratch'
  [[ "${inventory}" == 'logs' ]] || die 'preserved attempt-004 scratch root differs'
  assert_real_dir "${PRIOR004_SCRATCH}/logs" 700
  inventory="$(/usr/bin/find "${PRIOR004_SCRATCH}/logs" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-004 scratch logs'
  [[ "${inventory}" == $'bundle-verify.exit-status\nbundle-verify.stderr\nbundle-verify.stdout\nclone.exit-status\nclone.stderr\nclone.stdout' ]] \
    || die 'preserved attempt-004 scratch logs differ'
  assert_file "${PRIOR004_SCRATCH}/logs/clone.exit-status" 600 2 \
    9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa
  assert_file "${PRIOR004_SCRATCH}/logs/bundle-verify.exit-status" 600 2 \
    9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa

  inventory="$(/usr/bin/find "${PRIOR004_EVIDENCE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-004 evidence'
  [[ "${inventory}" == $'launch\nlogs\nrecords\ntmp' ]] \
    || die 'preserved attempt-004 evidence root differs'
  for stage in launch logs records tmp; do
    assert_real_dir "${PRIOR004_EVIDENCE}/${stage}" 700
  done
  inventory="$(/usr/bin/find "${PRIOR004_EVIDENCE}/launch" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-004 launch'
  [[ "${inventory}" == 'm4-run002-q4-build-72a56bd5-v5.py' ]] \
    || die 'preserved attempt-004 launch differs'
  assert_file "${PRIOR004_EVIDENCE}/launch/m4-run002-q4-build-72a56bd5-v5.py" 400 77740 \
    41d2f830c8e7653959c7465430f0391e61d65711e324677782d7cef925e74f97

  inventory="$(/usr/bin/find "${PRIOR004_EVIDENCE}/logs" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-004 logs'
  [[ "${inventory}" == $'bash-syntax.exit-status\nbash-syntax.stderr\nbash-syntax.stdout\nmount-probe.exit-status\nmount-probe.launcher-stderr\nmount-probe.stderr\nmount-probe.stdout\nq4-attempt002-failure-replay.exit-status\nq4-attempt002-failure-replay.launcher-stderr\nq4-attempt002-failure-replay.stderr\nq4-attempt002-failure-replay.stdout\nq4-attempt003-failure-replay.exit-status\nq4-attempt003-failure-replay.launcher-stderr\nq4-attempt003-failure-replay.stderr\nq4-attempt003-failure-replay.stdout' ]] \
    || die 'preserved attempt-004 logs differ'
  assert_file "${PRIOR004_EVIDENCE}/logs/q4-attempt002-failure-replay.stdout" 600 506 \
    567bda62874d488ec63e649bff3d1983788bd5dd3f2df04f020a8b4d750c8ad3
  assert_file "${PRIOR004_EVIDENCE}/logs/q4-attempt003-failure-replay.stdout" 600 586 \
    39499b22352d1ef77fd89d3e64f416cb1df830b729afdd02695368580c8aa0c1
  for stage in q4-attempt002-failure-replay q4-attempt003-failure-replay; do
    assert_file "${PRIOR004_EVIDENCE}/logs/${stage}.launcher-stderr" 600 175 \
      e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e
    assert_file "${PRIOR004_EVIDENCE}/logs/${stage}.stderr" 600 0 \
      e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
    assert_file "${PRIOR004_EVIDENCE}/logs/${stage}.exit-status" 600 2 \
      9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa
  done
  assert_file "${PRIOR004_EVIDENCE}/logs/mount-probe.stdout" 600 0 \
    e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
  assert_file "${PRIOR004_EVIDENCE}/logs/mount-probe.launcher-stderr" 600 218 \
    c4fa033737a8ba29be21d118c1a7ca019e7cae5db0484dfdf07f4d5af7be47cf
  assert_file "${PRIOR004_EVIDENCE}/logs/mount-probe.stderr" 600 43 \
    9f839209ccfdd47cb52e94240e897dc0b65d84a52750b1292199dcbe34716ffe
  assert_file "${PRIOR004_EVIDENCE}/logs/mount-probe.exit-status" 600 2 \
    4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865

  inventory="$(/usr/bin/find "${PRIOR004_EVIDENCE}/tmp" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-004 tmp'
  [[ "${inventory}" == $'g4-changes.actual\ng4-changes.expected\ng4r-changes.actual\ng4r-changes.expected\ng5-changes.actual\ng5-changes.expected\ng6-changes.actual\ng6-changes.expected\npe-before.csl\npe-reverse-normalized.csl' ]] \
    || die 'preserved attempt-004 tmp differs'

  records_inventory="$(/usr/bin/find "${PRIOR004_EVIDENCE}/records" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-004 records'
  [[ "${records_inventory}" == 'process-census-pre.json' ]] \
    || die 'preserved attempt-004 records inventory differs'
  assert_observed_file "${PRIOR004_EVIDENCE}/records/process-census-pre.json" 600
  assert_absent "${PRIOR004_EVIDENCE}/records/mount-probe.json"
  assert_absent "${PRIOR004_EVIDENCE}/records/qualified-output-probe.json"
  /usr/bin/grep -Fq -- '"relevant_process_count":0' \
    "${PRIOR004_EVIDENCE}/records/process-census-pre.json" \
    || die 'preserved attempt-004 pre-census differs'

  for stage in pytest junit-verify failure-replay q4-attempt004-failure-replay host-only inactive-gate q4-builder; do
    for suffix in stdout launcher-stderr stderr exit-status; do
      assert_absent "${PRIOR004_EVIDENCE}/logs/${stage}.${suffix}"
    done
  done
  for stage in \
    focused-tests.junit.xml home-containment-host.json host-only.json host-parity.json \
    one-shot-state-host.json process-census-post.json; do
    assert_absent "${PRIOR004_EVIDENCE}/records/${stage}"
  done
  assert_absent "${PRIOR004_EVIDENCE}/tmp/pre-builder-utc.txt"
  assert_absent "${PRIOR004_SCRATCH}/post-builder-one-shot-state.json"
  assert_absent "${PRIOR004_ROOT}/${Q4_V2_REL}"
  assert_absent "${PRIOR004_ROOT}/${Q4_V3_REL}"
  assert_absent "${PRIOR004_ROOT}/${Q4_V4_REL}"
  assert_absent "${PRIOR004_ROOT}/${Q4_V5_REL}"
  assert_absent "${PRIOR004_ROOT}/${Q4_REL}"
  assert_absent "${PRIOR004_ROOT}/results/m4-v2-run-002"
}

verify_preserved_attempt005() {
  local inventory status path expected_mode stage
  assert_real_dir "${PRIOR005_PACKAGE}" 700
  inventory="$(/usr/bin/find "${PRIOR005_PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-005 package'
  [[ "${inventory}" == $'m4-run002-q4-build-75a03b23-v6.py\nm4-run002-q4-qualify-75a03b23-attempt-005-v2.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nm4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json\nm4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py\nverify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py\nverify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py' ]] \
    || die 'preserved attempt-005 package inventory differs'
  [[ "$(/usr/bin/find "${PRIOR005_PACKAGE}" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '8' ]] \
    || die 'preserved attempt-005 package file count differs'
  [[ "$(/usr/bin/find "${PRIOR005_PACKAGE}" -mindepth 1 -maxdepth 1 -type l -printf . | /usr/bin/wc -c)" == '0' ]] \
    || die 'preserved attempt-005 package contains a symlink'
  assert_file "${PRIOR005_QUALIFIER}" 400 90119 \
    b21b9026df54e9b093126246f5bd160d711d329c0a95b2aa735f3044dc97d1ad
  assert_file "${PRIOR005_BUILDER}" 400 90827 \
    144783fa9ce4e5a3685c47aa8f707e247879667538bdcfdccd91d25cfd5add46
  assert_file "${PRIOR005_ATTEMPT002_CLOSURE}" 400 26816 \
    133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48
  assert_file "${PRIOR005_ATTEMPT002_VERIFIER}" 400 6400 \
    086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e
  assert_file "${PRIOR005_ATTEMPT003_CLOSURE}" 400 17802 \
    68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1
  assert_file "${PRIOR005_ATTEMPT003_VERIFIER}" 400 16408 \
    095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0
  assert_file "${PRIOR005_ATTEMPT004_CLOSURE}" 400 18933 \
    53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b
  assert_file "${PRIOR005_ATTEMPT004_VERIFIER}" 400 21189 \
    8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9
  assert_file "${PRIOR005_BUNDLE}" 400 3576307 \
    9cc7acac242ca88320723f358bb039c1b183edd748a20782477d20b7cf3c7f84

  assert_real_dir "${PRIOR005_ROOT}" 700
  assert_real_dir "${PRIOR005_SCRATCH}" 700
  assert_real_dir "${PRIOR005_EVIDENCE}" 700
  [[ "$(git_ro -C "${PRIOR005_ROOT}" rev-parse HEAD)" == "${G7}" ]] \
    || die 'preserved attempt-005 HEAD differs'
  [[ "$(git_ro -C "${PRIOR005_ROOT}" rev-parse 'HEAD^{tree}')" == "${G7_TREE}" ]] \
    || die 'preserved attempt-005 tree differs'
  [[ "$(git_ro -C "${PRIOR005_ROOT}" rev-parse HEAD^)" == "${G6}" ]] \
    || die 'preserved attempt-005 parent differs'
  [[ "$(git_ro -C "${PRIOR005_ROOT}" symbolic-ref --quiet HEAD)" == "${BRANCH_REF}" ]] \
    || die 'preserved attempt-005 branch differs'
  [[ "$(git_ro -C "${PRIOR005_ROOT}" config --get remote.origin.url)" == "${ORIGIN}" ]] \
    || die 'preserved attempt-005 origin differs'
  status="$(git_ro -C "${PRIOR005_ROOT}" status --porcelain=v1 --untracked-files=all)" \
    || die 'could not inspect preserved attempt-005 Git status'
  [[ -z "${status}" ]] || die 'preserved attempt-005 worktree is not clean'
  git_ro -C "${PRIOR005_ROOT}" diff --quiet -- \
    || die 'preserved attempt-005 tracked worktree differs'
  git_ro -C "${PRIOR005_ROOT}" diff --cached --quiet -- \
    || die 'preserved attempt-005 index differs'

  assert_real_dir "${PRIOR005_DATASET}" 700
  inventory="$(/usr/bin/find "${PRIOR005_DATASET}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-005 dataset'
  [[ "${inventory}" == $'arrays.npz\nmanifest.json\nsource-evidence.npz' ]] \
    || die 'preserved attempt-005 dataset inventory differs'
  assert_file "${PRIOR005_DATASET}/manifest.json" 600 7098 \
    2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b
  assert_file "${PRIOR005_DATASET}/arrays.npz" 600 1485578 \
    1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83
  assert_file "${PRIOR005_DATASET}/source-evidence.npz" 600 1746382 \
    9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74
  assert_file "${PRIOR005_GATE_E}" 600 30082067 \
    d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f
  assert_file "${PRIOR005_UNBOUND}" 400 37 \
    68694cee35defbc8dc8899e8af0128f9fb3f648cc005b23127313879fae6be06

  inventory="$(/usr/bin/find "${PRIOR005_SCRATCH}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-005 scratch'
  [[ "${inventory}" == 'logs' ]] || die 'preserved attempt-005 scratch root differs'
  assert_real_dir "${PRIOR005_SCRATCH}/logs" 700
  inventory="$(/usr/bin/find "${PRIOR005_SCRATCH}/logs" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-005 scratch logs'
  [[ "${inventory}" == $'bundle-verify.exit-status\nbundle-verify.stderr\nbundle-verify.stdout\nclone.exit-status\nclone.stderr\nclone.stdout' ]] \
    || die 'preserved attempt-005 scratch logs differ'
  [[ "$(/usr/bin/find "${PRIOR005_SCRATCH}" -mindepth 1 -type l -printf . | /usr/bin/wc -c)" == '0' ]] \
    || die 'preserved attempt-005 scratch contains a symlink'
  while IFS= read -r -d '' path; do
    assert_observed_file "${path}" 600
  done < <(/usr/bin/find "${PRIOR005_SCRATCH}" -mindepth 1 -type f -print0)
  assert_file "${PRIOR005_SCRATCH}/logs/clone.exit-status" 600 2 \
    9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa
  assert_file "${PRIOR005_SCRATCH}/logs/bundle-verify.exit-status" 600 2 \
    9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa

  [[ "$(/usr/bin/find "${PRIOR005_EVIDENCE}" -mindepth 1 -printf . | /usr/bin/wc -c)" == '53' ]] \
    || die 'preserved attempt-005 evidence entry count differs'
  [[ "$(/usr/bin/find "${PRIOR005_EVIDENCE}" -mindepth 1 -type d -printf . | /usr/bin/wc -c)" == '4' ]] \
    || die 'preserved attempt-005 evidence directory count differs'
  [[ "$(/usr/bin/find "${PRIOR005_EVIDENCE}" -mindepth 1 -type f -printf . | /usr/bin/wc -c)" == '49' ]] \
    || die 'preserved attempt-005 evidence file count differs'
  [[ "$(/usr/bin/find "${PRIOR005_EVIDENCE}" -mindepth 1 -type l -printf . | /usr/bin/wc -c)" == '0' ]] \
    || die 'preserved attempt-005 evidence contains a symlink'
  inventory="$(/usr/bin/find "${PRIOR005_EVIDENCE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-005 evidence root'
  [[ "${inventory}" == $'launch\nlogs\nrecords\ntmp' ]] \
    || die 'preserved attempt-005 evidence root differs'
  for stage in launch logs records tmp; do
    assert_real_dir "${PRIOR005_EVIDENCE}/${stage}" 700
  done
  inventory="$(/usr/bin/find "${PRIOR005_EVIDENCE}/launch" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-005 launch'
  [[ "${inventory}" == 'm4-run002-q4-build-75a03b23-v6.py' ]] \
    || die 'preserved attempt-005 launch differs'
  assert_file "${PRIOR005_EVIDENCE}/launch/m4-run002-q4-build-75a03b23-v6.py" 400 90827 \
    144783fa9ce4e5a3685c47aa8f707e247879667538bdcfdccd91d25cfd5add46

  inventory="$(/usr/bin/find "${PRIOR005_EVIDENCE}/logs" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-005 logs'
  [[ "${inventory}" == $'bash-syntax.exit-status\nbash-syntax.stderr\nbash-syntax.stdout\nfailure-replay.exit-status\nfailure-replay.launcher-stderr\nfailure-replay.stderr\nfailure-replay.stdout\njunit-verify.exit-status\njunit-verify.launcher-stderr\njunit-verify.stderr\njunit-verify.stdout\nmount-probe.exit-status\nmount-probe.launcher-stderr\nmount-probe.stderr\nmount-probe.stdout\npytest.exit-status\npytest.launcher-stderr\npytest.stderr\npytest.stdout\nq4-attempt002-failure-replay.exit-status\nq4-attempt002-failure-replay.launcher-stderr\nq4-attempt002-failure-replay.stderr\nq4-attempt002-failure-replay.stdout\nq4-attempt003-failure-replay.exit-status\nq4-attempt003-failure-replay.launcher-stderr\nq4-attempt003-failure-replay.stderr\nq4-attempt003-failure-replay.stdout\nq4-attempt004-failure-replay.exit-status\nq4-attempt004-failure-replay.launcher-stderr\nq4-attempt004-failure-replay.stderr\nq4-attempt004-failure-replay.stdout' ]] \
    || die 'preserved attempt-005 logs differ'
  inventory="$(/usr/bin/find "${PRIOR005_EVIDENCE}/records" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-005 records'
  [[ "${inventory}" == $'focused-tests.junit.xml\nhome-containment-host.json\nmount-probe.json\nprocess-census-pre.json\nqualified-output-probe.json' ]] \
    || die 'preserved attempt-005 records differ'
  inventory="$(/usr/bin/find "${PRIOR005_EVIDENCE}/tmp" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-005 tmp'
  [[ "${inventory}" == $'g4-changes.actual\ng4-changes.expected\ng4r-changes.actual\ng4r-changes.expected\ng5-changes.actual\ng5-changes.expected\ng6-changes.actual\ng6-changes.expected\ng7-changes.actual\ng7-changes.expected\npe-before.csl\npe-reverse-normalized.csl' ]] \
    || die 'preserved attempt-005 tmp differs'
  while IFS= read -r -d '' path; do
    expected_mode=600
    [[ "${path}" != "${PRIOR005_EVIDENCE}/launch/m4-run002-q4-build-75a03b23-v6.py" ]] \
      || expected_mode=400
    assert_observed_file "${path}" "${expected_mode}"
  done < <(/usr/bin/find "${PRIOR005_EVIDENCE}" -mindepth 1 -type f -print0)

  assert_file "${PRIOR005_EVIDENCE}/records/focused-tests.junit.xml" 600 77702 \
    5b4e0d02b244e7614c8f765e33f9db95e840aad79dd23facee04333e8d11e53c
  assert_file "${PRIOR005_EVIDENCE}/records/mount-probe.json" 600 4630 \
    30c9d4f1fd7f2af9577f131b59c2f78dc7be2f3d1fbca241c0bfef1726f15042
  assert_file "${PRIOR005_EVIDENCE}/records/home-containment-host.json" 600 2457 \
    3a0089b7e04a3c0d139d89fb207865d37af90c005f1d96c889bec5b39b728d99
  assert_file "${PRIOR005_EVIDENCE}/records/qualified-output-probe.json" 600 471 \
    c5023ed822466e1591a9bf2768cf9352451763b6db61d0e03d3f9d3a964b66f1
  assert_file "${PRIOR005_EVIDENCE}/logs/pytest.stdout" 600 746 \
    cbdf538aa27972ef19174cbc2a9816d4c7d2104aa337dbc0569fd114adddbedf
  assert_file "${PRIOR005_EVIDENCE}/logs/junit-verify.stdout" 600 62 \
    4bf8ba5dc89d763f6e6d08a46e2de0a6109c722c1e80e3cb02a5755843638c1e
  assert_file "${PRIOR005_EVIDENCE}/logs/q4-attempt002-failure-replay.stdout" 600 506 \
    567bda62874d488ec63e649bff3d1983788bd5dd3f2df04f020a8b4d750c8ad3
  assert_file "${PRIOR005_EVIDENCE}/logs/q4-attempt003-failure-replay.stdout" 600 586 \
    39499b22352d1ef77fd89d3e64f416cb1df830b729afdd02695368580c8aa0c1
  assert_file "${PRIOR005_EVIDENCE}/logs/q4-attempt004-failure-replay.stdout" 600 679 \
    5071761f0082dd23ffd1d9a6c0d015c3fda75934a8e4d8be31ff2f01f7a76966
  for stage in q4-attempt002-failure-replay q4-attempt003-failure-replay q4-attempt004-failure-replay; do
    assert_file "${PRIOR005_EVIDENCE}/logs/${stage}.launcher-stderr" 600 175 \
      e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e
    assert_file "${PRIOR005_EVIDENCE}/logs/${stage}.stderr" 600 0 \
      e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
    assert_file "${PRIOR005_EVIDENCE}/logs/${stage}.exit-status" 600 2 \
      9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa
  done
  assert_file "${PRIOR005_EVIDENCE}/logs/failure-replay.stdout" 600 0 \
    e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
  assert_file "${PRIOR005_EVIDENCE}/logs/failure-replay.stderr" 600 647 \
    71db43f649717f9ea9d4c08e7035d67bad7fc35aa1b6e827546a0974e456ebff
  assert_file "${PRIOR005_EVIDENCE}/logs/failure-replay.launcher-stderr" 600 822 \
    66feedeeb0c07728073fa58a646a4da1c106105c5e8e61eea42691118e608ee6
  assert_file "${PRIOR005_EVIDENCE}/logs/failure-replay.exit-status" 600 2 \
    4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865
  /usr/bin/grep -Fq -- 'ClosureVerificationError: Python injection environment variable is forbidden: PYTHONPATH' \
    "${PRIOR005_EVIDENCE}/logs/failure-replay.stderr" \
    || die 'preserved attempt-005 terminal failure reason differs'

  for stage in host-only inactive-gate q4-builder q4-attempt005-failure-replay; do
    for suffix in stdout launcher-stderr stderr exit-status; do
      assert_absent "${PRIOR005_EVIDENCE}/logs/${stage}.${suffix}"
    done
  done
  for stage in host-only.json host-parity.json one-shot-state-host.json process-census-post.json; do
    assert_absent "${PRIOR005_EVIDENCE}/records/${stage}"
  done
  assert_absent "${PRIOR005_EVIDENCE}/tmp/pre-builder-utc.txt"
  assert_absent "${PRIOR005_SCRATCH}/post-builder-one-shot-state.json"
  assert_absent "${PRIOR005_ROOT}/${Q4_V2_REL}"
  assert_absent "${PRIOR005_ROOT}/${Q4_V3_REL}"
  assert_absent "${PRIOR005_ROOT}/${Q4_V4_REL}"
  assert_absent "${PRIOR005_ROOT}/${Q4_V5_REL}"
  assert_absent "${PRIOR005_ROOT}/${Q4_REL}"
  assert_absent "${PRIOR005_ROOT}/results/m4-v2-run-002"
}

verify_preserved_attempt006() {
  local inventory status path expected_mode stage suffix
  assert_real_dir "${PRIOR006_PACKAGE}" 700
  inventory="$(/usr/bin/find "${PRIOR006_PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-006 package'
  [[ "${inventory}" == $'m4-run002-q4-build-77131ff6-v7.py\nm4-run002-q4-qualify-77131ff6-attempt-006.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nm4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json\nm4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json\nm4_run002_q4_attempt005_run001_replay_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py\nverify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py\nverify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py\nverify_m4_run002_q4_attempt005_run001_replay_failure_closure.py' ]] \
    || die 'preserved attempt-006 package inventory differs'
  [[ "$(/usr/bin/find "${PRIOR006_PACKAGE}" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '10' ]] \
    || die 'preserved attempt-006 package file count differs'
  [[ "$(/usr/bin/find "${PRIOR006_PACKAGE}" -mindepth 1 -maxdepth 1 -type l -printf . | /usr/bin/wc -c)" == '0' ]] \
    || die 'preserved attempt-006 package contains a symlink'
  assert_file "${PRIOR006_QUALIFIER}" 400 111469 \
    d8b8899617add2c8d2e46338c64c4a615000165cdd65e02af05d07e9caf9bcaf
  assert_file "${PRIOR006_BUILDER}" 400 98146 \
    94ed7903d661c8d7f0d9b5f8af2ebf6386bedb4d2154923a9199fe52d6940dd2
  assert_file "${PRIOR006_PACKAGE}/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json" 400 26816 \
    133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48
  assert_file "${PRIOR006_PACKAGE}/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py" 400 6400 \
    086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e
  assert_file "${PRIOR006_PACKAGE}/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json" 400 17802 \
    68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1
  assert_file "${PRIOR006_PACKAGE}/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py" 400 16408 \
    095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0
  assert_file "${PRIOR006_PACKAGE}/m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json" 400 18933 \
    53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b
  assert_file "${PRIOR006_PACKAGE}/verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py" 400 21189 \
    8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9
  assert_file "${PRIOR006_PACKAGE}/m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json" 400 29339 \
    e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a
  assert_file "${PRIOR006_PACKAGE}/verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py" 400 32906 \
    04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3
  assert_file "${PRIOR006_BUNDLE}" 400 3603010 \
    29150ebee53270ab627a2bb2d679b3d235ecc26ad32c45dcc3a6ab56987a1b6a

  assert_real_dir "${PRIOR006_ROOT}" 700
  assert_real_dir "${PRIOR006_SCRATCH}" 700
  assert_real_dir "${PRIOR006_EVIDENCE}" 700
  [[ "$(git_ro -C "${PRIOR006_ROOT}" rev-parse HEAD)" == "${G8}" ]] \
    || die 'preserved attempt-006 HEAD differs'
  [[ "$(git_ro -C "${PRIOR006_ROOT}" rev-parse 'HEAD^{tree}')" == "${G8_TREE}" ]] \
    || die 'preserved attempt-006 tree differs'
  [[ "$(git_ro -C "${PRIOR006_ROOT}" rev-parse HEAD^)" == "${G7}" ]] \
    || die 'preserved attempt-006 parent differs'
  [[ "$(git_ro -C "${PRIOR006_ROOT}" symbolic-ref --quiet HEAD)" == "${BRANCH_REF}" ]] \
    || die 'preserved attempt-006 branch differs'
  [[ "$(git_ro -C "${PRIOR006_ROOT}" config --get remote.origin.url)" == "${ORIGIN}" ]] \
    || die 'preserved attempt-006 origin differs'
  status="$(git_ro -C "${PRIOR006_ROOT}" status --porcelain=v1 --untracked-files=all)" \
    || die 'could not inspect preserved attempt-006 Git status'
  [[ -z "${status}" ]] || die 'preserved attempt-006 worktree is not clean'
  git_ro -C "${PRIOR006_ROOT}" diff --quiet -- \
    || die 'preserved attempt-006 tracked worktree differs'
  git_ro -C "${PRIOR006_ROOT}" diff --cached --quiet -- \
    || die 'preserved attempt-006 index differs'

  inventory="$(/usr/bin/find "${PRIOR006_SCRATCH}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-006 scratch'
  [[ "${inventory}" == 'logs' ]] || die 'preserved attempt-006 scratch root differs'
  assert_real_dir "${PRIOR006_SCRATCH}/logs" 700
  inventory="$(/usr/bin/find "${PRIOR006_SCRATCH}/logs" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-006 scratch logs'
  [[ "${inventory}" == $'bundle-verify.exit-status\nbundle-verify.stderr\nbundle-verify.stdout\nclone.exit-status\nclone.stderr\nclone.stdout' ]] \
    || die 'preserved attempt-006 scratch logs differ'
  [[ "$(/usr/bin/find "${PRIOR006_SCRATCH}" -mindepth 1 -type l -printf . | /usr/bin/wc -c)" == '0' ]] \
    || die 'preserved attempt-006 scratch contains a symlink'
  while IFS= read -r -d '' path; do
    assert_observed_file "${path}" 600
  done < <(/usr/bin/find "${PRIOR006_SCRATCH}" -mindepth 1 -type f -print0)
  assert_file "${PRIOR006_SCRATCH}/logs/clone.exit-status" 600 2 \
    9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa
  assert_file "${PRIOR006_SCRATCH}/logs/bundle-verify.exit-status" 600 2 \
    9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa
  assert_absent "${PRIOR006_SCRATCH}/post-builder-one-shot-state.json"

  [[ "$(/usr/bin/find "${PRIOR006_EVIDENCE}" -mindepth 1 -printf . | /usr/bin/wc -c)" == '76' ]] \
    || die 'preserved attempt-006 evidence entry count differs'
  [[ "$(/usr/bin/find "${PRIOR006_EVIDENCE}" -mindepth 1 -type d -printf . | /usr/bin/wc -c)" == '4' ]] \
    || die 'preserved attempt-006 evidence directory count differs'
  [[ "$(/usr/bin/find "${PRIOR006_EVIDENCE}" -mindepth 1 -type f -printf . | /usr/bin/wc -c)" == '72' ]] \
    || die 'preserved attempt-006 evidence file count differs'
  [[ "$(/usr/bin/find "${PRIOR006_EVIDENCE}" -mindepth 1 -type l -printf . | /usr/bin/wc -c)" == '0' ]] \
    || die 'preserved attempt-006 evidence contains a symlink'
  inventory="$(/usr/bin/find "${PRIOR006_EVIDENCE}/records" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-006 records'
  [[ "${inventory}" == $'focused-tests.junit.xml\nhome-containment-host.json\nhost-only.json\nhost-parity.json\nmount-probe.json\none-shot-state-host.json\nprocess-census-post.json\nprocess-census-pre.json\nqualified-output-probe.json' ]] \
    || die 'preserved attempt-006 record inventory differs'
  inventory="$(/usr/bin/find "${PRIOR006_EVIDENCE}/tmp" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-006 tmp'
  [[ "${inventory}" == $'g4-changes.actual\ng4-changes.expected\ng4r-changes.actual\ng4r-changes.expected\ng5-changes.actual\ng5-changes.expected\ng6-changes.actual\ng6-changes.expected\ng7-changes.actual\ng7-changes.expected\ng8-changes.actual\ng8-changes.expected\npe-before.csl\npe-reverse-normalized.csl\npre-builder-utc.txt' ]] \
    || die 'preserved attempt-006 tmp inventory differs'
  [[ "$(/usr/bin/find "${PRIOR006_EVIDENCE}/launch" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" == 'm4-run002-q4-build-77131ff6-v7.py' ]] \
    || die 'preserved attempt-006 launch inventory differs'
  inventory="$(/usr/bin/find "${PRIOR006_EVIDENCE}/logs" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-006 logs'
  [[ "${inventory}" == $'bash-syntax.exit-status\nbash-syntax.stderr\nbash-syntax.stdout\nfailure-replay.exit-status\nfailure-replay.launcher-stderr\nfailure-replay.stderr\nfailure-replay.stdout\nhost-only.exit-status\nhost-only.launcher-stderr\nhost-only.stderr\nhost-only.stdout\ninactive-gate.exit-status\ninactive-gate.launcher-stderr\ninactive-gate.stderr\ninactive-gate.stdout\njunit-verify.exit-status\njunit-verify.launcher-stderr\njunit-verify.stderr\njunit-verify.stdout\nmount-probe.exit-status\nmount-probe.launcher-stderr\nmount-probe.stderr\nmount-probe.stdout\npytest.exit-status\npytest.launcher-stderr\npytest.stderr\npytest.stdout\nq4-attempt002-failure-replay.exit-status\nq4-attempt002-failure-replay.launcher-stderr\nq4-attempt002-failure-replay.stderr\nq4-attempt002-failure-replay.stdout\nq4-attempt003-failure-replay.exit-status\nq4-attempt003-failure-replay.launcher-stderr\nq4-attempt003-failure-replay.stderr\nq4-attempt003-failure-replay.stdout\nq4-attempt004-failure-replay.exit-status\nq4-attempt004-failure-replay.launcher-stderr\nq4-attempt004-failure-replay.stderr\nq4-attempt004-failure-replay.stdout\nq4-attempt005-failure-replay.exit-status\nq4-attempt005-failure-replay.launcher-stderr\nq4-attempt005-failure-replay.stderr\nq4-attempt005-failure-replay.stdout\nq4-builder.exit-status\nq4-builder.launcher-stderr\nq4-builder.stderr\nq4-builder.stdout' ]] \
    || die 'preserved attempt-006 log inventory differs'
  for stage in launch logs records tmp; do
    assert_real_dir "${PRIOR006_EVIDENCE}/${stage}" 700
  done
  while IFS= read -r -d '' path; do
    expected_mode=600
    [[ "${path}" != "${PRIOR006_EVIDENCE}/launch/m4-run002-q4-build-77131ff6-v7.py" ]] \
      || expected_mode=400
    assert_observed_file "${path}" "${expected_mode}"
  done < <(/usr/bin/find "${PRIOR006_EVIDENCE}" -mindepth 1 -type f -print0)
  assert_file "${PRIOR006_EVIDENCE}/launch/m4-run002-q4-build-77131ff6-v7.py" 400 98146 \
    94ed7903d661c8d7f0d9b5f8af2ebf6386bedb4d2154923a9199fe52d6940dd2
  assert_file "${PRIOR006_EVIDENCE}/logs/q4-builder.stdout" 600 0 \
    e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
  assert_file "${PRIOR006_EVIDENCE}/logs/q4-builder.stderr" 600 48 \
    e8c26346426e584db3aed10097d35530835aa9361b092cc398acaea8d454d437
  assert_file "${PRIOR006_EVIDENCE}/logs/q4-builder.launcher-stderr" 600 223 \
    7e2d012506c55cc2b5e216e12cc91db22f1adf13292283a0c1161d240a8722ac
  assert_file "${PRIOR006_EVIDENCE}/logs/q4-builder.exit-status" 600 2 \
    4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865
  assert_file "${PRIOR006_UNBOUND}" 400 37 \
    319b577efe63b4a5e6cfb273b8914e16e301f322bb95c621a1294b7e177a77e6
  assert_absent "${PRIOR006_ROOT}/${Q4_V2_REL}"
  assert_absent "${PRIOR006_ROOT}/${Q4_V3_REL}"
  assert_absent "${PRIOR006_ROOT}/${Q4_V4_REL}"
  assert_absent "${PRIOR006_ROOT}/${Q4_V5_REL}"
  assert_absent "${PRIOR006_ROOT}/${Q4_REL}"
  assert_absent "${PRIOR006_ROOT}/results/m4-v2-run-002"
}

prior007_state_digest() {
  local namespace path
  {
    for namespace in "${PRIOR007_PACKAGE}" "${PRIOR007_ROOT}" "${PRIOR007_SCRATCH}"; do
      /usr/bin/find "${namespace}" \
        -printf '%y|%m|%U|%G|%n|%s|%D:%i|%T@|%C@|%p\n' | /usr/bin/sort
      while IFS= read -r -d '' path; do
        /usr/bin/printf 'sha256|%s|%s\n' \
          "$(/usr/bin/sha256sum -- "${path}" | /usr/bin/awk '{print $1}')" "${path}"
      done < <(/usr/bin/find "${namespace}" -type f -print0 | /usr/bin/sort -z)
    done
    /usr/bin/stat -c 'control|%F|%a|%U|%G|%h|%s|%d:%i|%Y|%Z|%n' -- "${PRIOR007_UNBOUND}"
    /usr/bin/printf 'control-sha256|%s\n' \
      "$(/usr/bin/sha256sum -- "${PRIOR007_UNBOUND}" | /usr/bin/awk '{print $1}')"
    /usr/bin/stat -c 'bundle|%F|%a|%U|%G|%h|%s|%d:%i|%Y|%Z|%n' -- "${PRIOR007_BUNDLE}"
    /usr/bin/printf 'bundle-sha256|%s\n' \
      "$(/usr/bin/sha256sum -- "${PRIOR007_BUNDLE}" | /usr/bin/awk '{print $1}')"
  } | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
}

attempt008_state_digest() {
  local path
  {
    /usr/bin/find "${PRIOR008_PACKAGE}" \
      -printf '%y|%m|%U|%G|%n|%s|%D:%i|%T@|%C@|%p\n' | /usr/bin/sort
    while IFS= read -r -d '' path; do
      /usr/bin/printf 'sha256|%s|%s\n' \
        "$(/usr/bin/sha256sum -- "${path}" | /usr/bin/awk '{print $1}')" "${path}"
    done < <(/usr/bin/find "${PRIOR008_PACKAGE}" -type f -print0 | /usr/bin/sort -z)
    /usr/bin/stat -c 'bundle|%F|%a|%U|%G|%h|%s|%d:%i|%Y|%Z|%n' -- "${PRIOR_G12_BUNDLE}"
    /usr/bin/printf 'bundle-sha256|%s\n' \
      "$(/usr/bin/sha256sum -- "${PRIOR_G12_BUNDLE}" | /usr/bin/awk '{print $1}')"
    for path in \
      "${PRIOR008_ROOT}" "${PRIOR008_EVIDENCE}" "${PRIOR008_SCRATCH}" \
      "${PRIOR008_UNBOUND}" "${PRIOR008_Q7}" "${PRIOR008_RUN002_RESULTS}" \
      "${RUN002_CLAIM}"; do
      /usr/bin/printf 'absent|%s|%s\n' \
        "$([[ ! -e "${path}" && ! -L "${path}" ]] && /usr/bin/printf true || /usr/bin/printf false)" \
        "${path}"
    done
  } | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
}

unlaunched_attempt010_absence_digest() {
  local path
  {
    for path in       "${UNLAUNCHED_ATTEMPT010_PACKAGE}" "${UNLAUNCHED_ATTEMPT010_ROOT}"       "${UNLAUNCHED_ATTEMPT010_EVIDENCE}" "${UNLAUNCHED_ATTEMPT010_SCRATCH}"       "${UNLAUNCHED_ATTEMPT010_UNBOUND}" "${UNLAUNCHED_ATTEMPT010_Q7}"       "${UNLAUNCHED_ATTEMPT010_RUN002_RESULTS}"; do
      /usr/bin/printf 'absent|%s|%s\n'         "$([[ ! -e "${path}" && ! -L "${path}" ]] && /usr/bin/printf true || /usr/bin/printf false)"         "${path}"
    done
  } | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
}

verify_unlaunched_attempt010_absences() {
  local path
  for path in     "${UNLAUNCHED_ATTEMPT010_PACKAGE}" "${UNLAUNCHED_ATTEMPT010_ROOT}"     "${UNLAUNCHED_ATTEMPT010_EVIDENCE}" "${UNLAUNCHED_ATTEMPT010_SCRATCH}"     "${UNLAUNCHED_ATTEMPT010_UNBOUND}" "${UNLAUNCHED_ATTEMPT010_Q7}"     "${UNLAUNCHED_ATTEMPT010_RUN002_RESULTS}"; do
    assert_absent "${path}"
  done
}

superseded_g13_attempt011_absence_digest() {
  local path
  {
    for path in       "${SUPERSEDED_G13_ATTEMPT011_PACKAGE}" "${SUPERSEDED_G13_ATTEMPT011_ROOT}"       "${SUPERSEDED_G13_ATTEMPT011_EVIDENCE}" "${SUPERSEDED_G13_ATTEMPT011_SCRATCH}"       "${SUPERSEDED_G13_ATTEMPT011_UNBOUND}" "${SUPERSEDED_G13_ATTEMPT011_Q7}"       "${SUPERSEDED_G13_ATTEMPT011_RUN002_RESULTS}"; do
      /usr/bin/printf 'absent|%s|%s\n'         "$([[ ! -e "${path}" && ! -L "${path}" ]] && /usr/bin/printf true || /usr/bin/printf false)"         "${path}"
    done
  } | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
}

verify_superseded_g13_attempt011_absences() {
  local path
  for path in     "${SUPERSEDED_G13_ATTEMPT011_PACKAGE}" "${SUPERSEDED_G13_ATTEMPT011_ROOT}"     "${SUPERSEDED_G13_ATTEMPT011_EVIDENCE}" "${SUPERSEDED_G13_ATTEMPT011_SCRATCH}"     "${SUPERSEDED_G13_ATTEMPT011_UNBOUND}" "${SUPERSEDED_G13_ATTEMPT011_Q7}"     "${SUPERSEDED_G13_ATTEMPT011_RUN002_RESULTS}"; do
    assert_absent "${path}"
  done
}

failed_attempt009_absence_digest() {
  local path
  {
    for path in \
      "${FAILED_ATTEMPT009_PACKAGE}" "${FAILED_ATTEMPT009_ROOT}" \
      "${FAILED_ATTEMPT009_EVIDENCE}" "${FAILED_ATTEMPT009_SCRATCH}" \
      "${FAILED_ATTEMPT009_UNBOUND}" "${FAILED_ATTEMPT009_Q7}" \
      "${FAILED_ATTEMPT009_RUN002_RESULTS}"; do
      /usr/bin/printf 'absent|%s|%s\n' \
        "$([[ ! -e "${path}" && ! -L "${path}" ]] && /usr/bin/printf true || /usr/bin/printf false)" \
        "${path}"
    done
  } | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
}

verify_prior007_post_builder_record() {
  local record_path="${PRIOR007_SCRATCH}/post-builder-one-shot-state.json"
  verify_host_python
  /usr/bin/env -i \
    HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin \
    LC_ALL=C LANG=C PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 \
    "${HOST_PYTHON}" -I -B -c 'import json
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
    or re.fullmatch(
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
expected_text = (
    json.dumps(
        expected_record,
        sort_keys=False,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    )
    + "\n"
)
if text != expected_text:
    fail("record is not exact historical producer-ordered compact ASCII JSON plus LF")
' "${record_path}"
}
verify_preserved_attempt007() {
  local inventory status scratch_relative
  assert_real_dir "${PRIOR007_PACKAGE}" 700
  assert_real_dir "${PRIOR007_ROOT}" 700
  assert_real_dir "${PRIOR007_SCRATCH}" 700
  assert_real_dir "${PRIOR007_EVIDENCE}" 700
  inventory="$(/usr/bin/find "${PRIOR007_PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved successful attempt-007 package'
  [[ "${inventory}" == $'m4-run002-q4-build-9c920868-v9.py\nm4-run002-q4-qualify-9c920868-attempt-007.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nm4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json\nm4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json\nm4_run002_q4_attempt005_run001_replay_failure_closure_v1.json\nm4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py\nverify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py\nverify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py\nverify_m4_run002_q4_attempt005_run001_replay_failure_closure.py\nverify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py' ]] \
    || die 'preserved successful attempt-007 package inventory differs'
  assert_file "${PRIOR007_QUALIFIER}" 400 146266 \
    cb5a6fa7f9e9d5977c77740d30bddde2dc2e6a59083c586da6e47b26def1635d
  assert_file "${PRIOR007_BUILDER}" 400 107000 \
    98153cdc311526a02ec715df316dd1226363faf39c9ef1800755c3946e7b1e94
  assert_file "${PRIOR007_Q6}" 600 29374 \
    9816e7c4901a176e05d6ea680e4728f02c31f0136a7fedd58135c7f734b51212
  assert_file "${PRIOR007_UNBOUND}" 400 37 \
    54585aefa9bbab91f14886510799ab06d2f814c645c8201f2be805764367ebc6
  assert_file "${PRIOR007_BUNDLE}" 400 3627296 \
    896ac1c4fd66d3f71c0ace3766e35b712f5e09f3cf09df6e3eb133d92066474e
  inventory="$(/usr/bin/find "${PRIOR007_SCRATCH}" -mindepth 1 -printf '%P\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved successful attempt-007 SCRATCH'
  [[ "${inventory}" == $'logs\nlogs/bundle-verify.exit-status\nlogs/bundle-verify.stderr\nlogs/bundle-verify.stdout\nlogs/clone.exit-status\nlogs/clone.stderr\nlogs/clone.stdout\npost-builder-one-shot-state.json' ]] \
    || die 'preserved successful attempt-007 SCRATCH inventory differs from the canonical exact eight-entry tree'
  assert_real_dir "${PRIOR007_SCRATCH}/logs" 700
  for scratch_relative in \
    logs/bundle-verify.exit-status logs/bundle-verify.stderr logs/bundle-verify.stdout \
    logs/clone.exit-status logs/clone.stderr logs/clone.stdout \
    post-builder-one-shot-state.json; do
    assert_observed_file "${PRIOR007_SCRATCH}/${scratch_relative}" 600
  done
  assert_file "${PRIOR007_SCRATCH}/logs/clone.exit-status" 600 2 \
    9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa
  assert_file "${PRIOR007_SCRATCH}/logs/bundle-verify.exit-status" 600 2 \
    9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa
  verify_prior007_post_builder_record
  [[ "$(/usr/bin/find "${PRIOR007_EVIDENCE}/records" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '10' ]] \
    || die 'preserved successful attempt-007 record count differs'
  [[ "$(/usr/bin/find "${PRIOR007_EVIDENCE}/logs" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '51' ]] \
    || die 'preserved successful attempt-007 log count differs'
  [[ "$(/usr/bin/find "${PRIOR007_EVIDENCE}/tmp" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '19' ]] \
    || die 'preserved successful attempt-007 tmp count differs'
  [[ "$(/usr/bin/find "${PRIOR007_EVIDENCE}/launch" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '1' ]] \
    || die 'preserved successful attempt-007 launch count differs'
  [[ "$(git_ro -C "${PRIOR007_ROOT}" rev-parse HEAD)" == "${G10}" ]] \
    || die 'preserved successful attempt-007 HEAD differs'
  [[ "$(git_ro -C "${PRIOR007_ROOT}" rev-parse 'HEAD^{tree}')" == "${G10_TREE}" ]] \
    || die 'preserved successful attempt-007 tree differs'
  [[ "$(git_ro -C "${PRIOR007_ROOT}" symbolic-ref --quiet HEAD)" == "${BRANCH_REF}" ]] \
    || die 'preserved successful attempt-007 branch differs'
  [[ "$(git_ro -C "${PRIOR007_ROOT}" config --get remote.origin.url)" == "${ORIGIN}" ]] \
    || die 'preserved successful attempt-007 origin differs'
  status="$(git_ro -C "${PRIOR007_ROOT}" status --porcelain=v1 --untracked-files=all)" \
    || die 'could not inspect preserved successful attempt-007 Git status'
  [[ "${status}" == "?? ${Q6_REL}" ]] \
    || die 'preserved successful attempt-007 worktree differs'
  git_ro -C "${PRIOR007_ROOT}" diff --quiet -- \
    || die 'preserved successful attempt-007 tracked worktree differs'
  git_ro -C "${PRIOR007_ROOT}" diff --cached --quiet -- \
    || die 'preserved successful attempt-007 index differs'
  assert_absent "${PRIOR007_ROOT}/results/m4-v2-run-002"
}

verify_preserved_attempt008() {
  local inventory member member_path
  assert_real_dir "${PRIOR008_PACKAGE}" 700
  inventory="$(/usr/bin/find "${PRIOR008_PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate preserved attempt-008 package'
  [[ "${inventory}" == $'m4-run002-q7-build-4082134d8c6b-v1.py\nm4-run002-q7-qualify-4082134d8c6b-attempt-008-v1.sh\nm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json\nm4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json\nm4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json\nm4_run002_q4_attempt005_run001_replay_failure_closure_v1.json\nm4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json\nverify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py\nverify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py\nverify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py\nverify_m4_run002_q4_attempt005_run001_replay_failure_closure.py\nverify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py' ]] \
    || die 'preserved attempt-008 package inventory differs from the original exact twelve-file contract'
  [[ "$(/usr/bin/find "${PRIOR008_PACKAGE}" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '12' ]] \
    || die 'preserved attempt-008 package does not contain exactly twelve regular files'
  while IFS= read -r member; do
    member_path="${PRIOR008_PACKAGE}/${member}"
    assert_observed_file "${member_path}" 400
  done <<<"${inventory}"
  assert_file "${PRIOR008_BUILDER}" 400 113869 \
    b4efa4d299e6df96566b6924bcf2a8e1b13c977ecc4fc71aeb5600681bdfe6de
  assert_file "${PRIOR008_QUALIFIER}" 400 166440 \
    b957a8bf3ecddedb813ab31115b5b310dce7bc12ccfcccf7b87321fc4002f464
  assert_file "${PRIOR008_PACKAGE}/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json" 400 26816 \
    133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48
  assert_file "${PRIOR008_PACKAGE}/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json" 400 17802 \
    68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1
  assert_file "${PRIOR008_PACKAGE}/m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json" 400 18933 \
    53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b
  assert_file "${PRIOR008_PACKAGE}/m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json" 400 29339 \
    e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a
  assert_file "${PRIOR008_PACKAGE}/m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json" 400 14582 \
    38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8
  assert_file "${PRIOR008_PACKAGE}/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py" 400 6400 \
    086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e
  assert_file "${PRIOR008_PACKAGE}/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py" 400 16408 \
    095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0
  assert_file "${PRIOR008_PACKAGE}/verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py" 400 21189 \
    8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9
  assert_file "${PRIOR008_PACKAGE}/verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py" 400 32906 \
    04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3
  assert_file "${PRIOR008_PACKAGE}/verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py" 400 26620 \
    416cda26dd181ce772a11269ea6d8a5fee0e083766e6f25875acf9b8bbd9bd10
  assert_absent "${PRIOR008_ROOT}"
  assert_absent "${PRIOR008_SCRATCH}"
  assert_absent "${PRIOR008_EVIDENCE}"
  assert_absent "${PRIOR008_UNBOUND}"
  assert_absent "${PRIOR008_Q7}"
  assert_absent "${PRIOR008_RUN002_RESULTS}"
  assert_absent "${RUN002_CLAIM}"
}

verify_failed_attempt009_absences() {
  assert_absent "${FAILED_ATTEMPT009_PACKAGE}"
  assert_absent "${FAILED_ATTEMPT009_ROOT}"
  assert_absent "${FAILED_ATTEMPT009_EVIDENCE}"
  assert_absent "${FAILED_ATTEMPT009_SCRATCH}"
  assert_absent "${FAILED_ATTEMPT009_UNBOUND}"
  assert_absent "${FAILED_ATTEMPT009_Q7}"
  assert_absent "${FAILED_ATTEMPT009_RUN002_RESULTS}"
}

verify_qualification_absences() {
  assert_absent "${ROOT}"
  assert_absent "${SCRATCH}"
  assert_absent "${EVIDENCE}"
  assert_absent "${Q4}"
  assert_absent "${UNBOUND}"
  assert_absent "${RUN002_CLAIM}"
  assert_absent "${RUN002_RESULTS}"
  verify_failed_attempt009_absences
  verify_superseded_absences
}

verify_superseded_absences() {
  assert_absent "${SUPERSEDED_PACKAGE}"
  assert_absent "${SUPERSEDED_BUNDLE}"
  assert_absent "${SUPERSEDED_ROOT}"
  assert_absent "${SUPERSEDED_SCRATCH}"
  assert_absent "${SUPERSEDED_EVIDENCE}"
  assert_absent "${SUPERSEDED_UNBOUND}"
  assert_absent "${ABANDONED_G11_PACKAGE}"
  assert_absent "${ABANDONED_G11_BUNDLE}"
  assert_absent "${ABANDONED_G11_ROOT}"
  assert_absent "${ABANDONED_G11_SCRATCH}"
  assert_absent "${ABANDONED_G11_EVIDENCE}"
  assert_absent "${ABANDONED_G11_UNBOUND}"
}

verify_no_prohibited_processes() {
  local snapshot line pid ppid args
  local valid_rows=0
  snapshot="$(/usr/bin/ps -ww -eo pid=,ppid=,args=)" \
    || die 'could not obtain read-only process census'
  [[ -n "${snapshot}" ]] || die 'process census is empty'
  while IFS= read -r line; do
    [[ -n "${line}" ]] || continue
    [[ "${line}" =~ ^[[:space:]]*([1-9][0-9]*)[[:space:]]+([0-9]+)[[:space:]]+(.+[^[:space:]])[[:space:]]*$ ]] \
      || die "malformed read-only process-census row: ${line}"
    pid="${BASH_REMATCH[1]}"
    ppid="${BASH_REMATCH[2]}"
    args="${BASH_REMATCH[3]}"
    [[ -n "${args//[[:space:]]/}" ]] || die 'process-census argv is empty'
    valid_rows=$((valid_rows + 1))
    case "${args}" in
      *commands_m4_sparse_multicast_run002.sh*|\
      *commands_m4_sparse_multicast.sh*|\
      *m4_run002_activation_gate.py*|\
      *run_m4_sparse_multicast.py*|\
      *m4-run002-q4-qualify-*|\
      *m4-run002-q4-build-*|\
      *m4-run002-q7-qualify-*|\
      *m4-run002-q7-build-*|\
      *sdk-cbcore-*.sif*)
        die "prohibited process is active: ${pid}|${ppid}|${args}" ;;
    esac
    [[ ! "${args}" =~ (^|[[:space:]/])cslc([[:space:]]|$) ]] \
      || die "cslc process is active: ${pid}|${ppid}|${args}"
    [[ ! "${args}" =~ (^|[[:space:]/])cs_python([[:space:]]|$) ]] \
      || die "cs_python process is active: ${pid}|${ppid}|${args}"
    [[ ! "${args}" =~ (^|[[:space:]/])sdk_debug_shell([[:space:]]|$) ]] \
      || die "sdk_debug_shell process is active: ${pid}|${ppid}|${args}"
    [[ ! "${args}" =~ (^|[[:space:]/])(cs_sim|simfab|fabric_simulator)([[:space:]]|$) ]] \
      || die "simulator process is active: ${pid}|${ppid}|${args}"
    [[ ! "${args}" =~ (^|[[:space:]/])apptainer([[:space:]]|$) ]] \
      || die "apptainer process is active: ${pid}|${ppid}|${args}"
  done <<<"${snapshot}"
  [[ "${valid_rows}" -gt 0 ]] || die 'process census has no well-formed rows'
  LAST_PROCESS_CENSUS_RELEVANT_COUNT='0'
  LAST_PROCESS_CENSUS_SNAPSHOT_SHA256="$(/usr/bin/printf '%s\n' "${snapshot}" | /usr/bin/sha256sum | /usr/bin/awk '{print $1}')" \
    || die 'could not hash canonical process-census bytes'
  [[ "${LAST_PROCESS_CENSUS_SNAPSHOT_SHA256}" =~ ^[0-9a-f]{64}$ ]] \
    || die 'process-census SHA-256 is malformed'
}

verify_post_success() {
  local status inventory q4_sha mount_record mount_bytes mount_sha
  local home_record home_bytes home_sha host_machine_record host_machine_bytes host_machine_sha
  assert_real_dir "${ROOT}" 700
  assert_real_dir "${SCRATCH}" 700
  assert_real_dir "${EVIDENCE}" 700
  assert_file "${UNBOUND}" 400 41 \
    c10297e2423583124ba092c0c26e9b613e2c2bf38fcd46d8b6234739b2c6e6ee
  assert_file "${Q6_RECORD}" 644 29374 \
    9816e7c4901a176e05d6ea680e4728f02c31f0136a7fedd58135c7f734b51212
  [[ -f "${Q4}" && ! -L "${Q4}" ]] || die 'Q7 record is missing or not regular'
  [[ "$(/usr/bin/readlink -f -- "${Q4}")" == "${Q4}" ]] \
    || die 'Q7 record is noncanonical'
  [[ "$(/usr/bin/stat -c '%a' -- "${Q4}")" == '600' ]] \
    || die 'Q7 record mode differs from 0600'
  [[ "$(/usr/bin/stat -c '%U:%G' -- "${Q4}")" == 'ubuntu:ubuntu' ]] \
    || die 'Q7 record owner differs'
  [[ "$(/usr/bin/stat -c '%h' -- "${Q4}")" == '1' ]] \
    || die 'Q7 record link count differs from one'
  /usr/bin/grep -Fq -- '"schema":"waferqeq.m4-sparse-multicast-run002-preactivation-qualification"' "${Q4}" \
    || die 'Q7 record schema differs'
  /usr/bin/grep -Fq -- '"version":7' "${Q4}" \
    || die 'Q7 record version differs'
  /usr/bin/grep -Fq -- '"status":"compiler-free-run002-preactivation-passed"' "${Q4}" \
    || die 'Q7 record status differs'
  /usr/bin/grep -Fq -- '"governance_commit":"dcddfd803a2a4a79b2e5f34eba4057dc243fb36f"' "${Q4}" \
    || die 'Q7 record governance commit differs'
  /usr/bin/grep -Fq -- '"qualification_namespace":{"attempt":11,"series":"q7"}' "${Q4}" \
    || die 'Q7 qualification namespace differs'
  /usr/bin/grep -Fq -- '"tests":{"count":583,"errors":0,"failures":0,"skipped":0}' "${Q4}" \
    || die 'Q7 focused-test result differs from exact 583-pass contract'
  /usr/bin/grep -Fq -- '"run001_failure_closure_replay":' "${Q4}" \
    || die 'Q4 run-001 replay ledger is absent'
  /usr/bin/grep -Fq -- '60e1b613dfee17842c7de4acabd76fe36a7950de4098d5c968016c1a6bef6692' "${Q4}" \
    || die 'Q4 corrected run-001 v2 replay stdout identity is absent'
  /usr/bin/grep -Fq -- '"q4_attempt002_failure_closure_replay":' "${Q4}" \
    || die 'Q4 attempt-002 replay ledger is absent'
  /usr/bin/grep -Fq -- '"q4_attempt003_failure_closure_replay":' "${Q4}" \
    || die 'Q4 attempt-003 replay ledger is absent'
  /usr/bin/grep -Fq -- '567bda62874d488ec63e649bff3d1983788bd5dd3f2df04f020a8b4d750c8ad3' "${Q4}" \
    || die 'Q4 attempt-002 replay stdout identity is absent'
  /usr/bin/grep -Fq -- '39499b22352d1ef77fd89d3e64f416cb1df830b729afdd02695368580c8aa0c1' "${Q4}" \
    || die 'Q4 attempt-003 replay stdout identity is absent'
  /usr/bin/grep -Fq -- '"q4_attempt004_failure_closure_replay":' "${Q4}" \
    || die 'Q4 attempt-004 replay ledger is absent'
  /usr/bin/grep -Fq -- '5071761f0082dd23ffd1d9a6c0d015c3fda75934a8e4d8be31ff2f01f7a76966' "${Q4}" \
    || die 'Q4 attempt-004 replay stdout identity is absent'
  /usr/bin/grep -Fq -- '"q4_attempt005_failure_closure_replay":' "${Q4}" \
    || die 'Q4 attempt-005 replay ledger is absent'
  /usr/bin/grep -Fq -- '0959124d8afbd6adfbe7225dd853e12278ae4e20ecc6b57af3bf5c25c85d0515' "${Q4}" \
    || die 'Q4 attempt-005 replay stdout identity is absent'
  /usr/bin/grep -Fq -- '"q4_attempt006_failure_closure_replay":' "${Q4}" \
    || die 'Q4 attempt-006 replay ledger is absent'
  /usr/bin/grep -Fq -- 'b5774e84e88e351371f8b59f2bf25d44e03a0e8caf3b61cd28eb4fe9553092b3' "${Q4}" \
    || die 'Q4 attempt-006 replay stdout identity is absent'
  /usr/bin/grep -Fq -- '"run001_failure_verifier_v1":{"bytes":37580,"path":"tools/verify_m4_v2_run001_failure_closure.py","sha256":"974f9e6d096bf70f54ec023a1bc528d9bd27fbfaeb0fce788aad7c50f69976e2"}' "${Q4}" \
    || die 'Q4 historical run-001 verifier-v1 custody differs'
  /usr/bin/grep -Fq -- '"run001_failure_verifier_v2":{"bytes":7505,"path":"tools/verify_m4_v2_run001_failure_closure_v2.py","sha256":"b2d675544294a602ebe46ceb8d9bdd54400b6ac7a0691945623be358da4a83e8"}' "${Q4}" \
    || die 'Q4 corrected run-001 verifier-v2 custody differs'
  /usr/bin/grep -Fq -- '"schema":"waferqeq.m4-run002-container-bind-qualification-v3"' "${Q4}" \
    || die 'Q4 container-bind v3 schema is absent'
  /usr/bin/grep -Fq -- '"mount_evidence_schema":"waferqeq.m4-run002-q4-mount-evidence-v3"' "${Q4}" \
    || die 'Q4 mount-evidence v3 binding is absent'
  /usr/bin/grep -Fq -- '"host_home_exposed":false' "${Q4}" \
    || die 'Q4 host-home exposure boundary differs'
  /usr/bin/grep -Fq -- '"unbound_home_control_visible":false' "${Q4}" \
    || die 'Q4 unbound-home control visibility differs'
  /usr/bin/grep -Fq -- '"classification":"containall-private-home"' "${Q4}" \
    || die 'Q4 contained-home classification differs'
  /usr/bin/grep -Fq -- '"mountinfo_exact_target":true' "${Q4}" \
    || die 'Q4 exact-target mountinfo binding is absent'
  /usr/bin/grep -Fq -- '"raw_line_sha256":' "${Q4}" \
    || die 'Q4 raw mountinfo-line identity is absent'
  /usr/bin/grep -Fq -- '144fccaf3c96b9b1dede03b948bd16f4c9d45229b357b723fc9b2c2ac13e1f94' "${Q4}" \
    || die 'Q4 exact APPTAINER bindpath identity is absent'
  /usr/bin/grep -Fq -- '"host_unchanged_after_probe":true' "${Q4}" \
    || die 'Q4 host-control before/after identity differs'
  /usr/bin/grep -Fq -- '"inside_visible":false' "${Q4}" \
    || die 'Q4 contained-home sentinel visibility differs'
  assert_absent "${ROOT}/${Q4_V2_REL}"
  assert_absent "${ROOT}/${Q4_V3_REL}"
  assert_absent "${ROOT}/${Q4_V4_REL}"
  assert_absent "${ROOT}/${Q4_V5_REL}"

  mount_record="${EVIDENCE}/records/mount-probe.json"
  home_record="${EVIDENCE}/records/home-containment-host.json"
  host_machine_record="${EVIDENCE}/records/host-machine-identity.json"
  assert_observed_file "${mount_record}" 600
  assert_observed_file "${home_record}" 600
  assert_observed_file "${host_machine_record}" 600
  [[ "$(/usr/bin/stat -c '%h' -- "${host_machine_record}")" == '1' ]] \
    || die 'retained host-machine evidence link count differs from one'
  /usr/bin/grep -Fq -- '"schema":"waferqeq.m4-run002-q4-mount-evidence-v3"' "${mount_record}" \
    || die 'retained mount record schema differs'
  /usr/bin/grep -Fq -- '"status":"container-bind-probe-passed-awaiting-host-control"' "${mount_record}" \
    || die 'retained mount record status differs'
  /usr/bin/grep -Fq -- '"raw_line":' "${mount_record}" \
    || die 'retained mount record omits the raw mountinfo line'
  /usr/bin/grep -Fq -- '"raw_line_sha256":' "${mount_record}" \
    || die 'retained mount record omits the raw mountinfo identity'
  /usr/bin/grep -Fq -- '"schema":"waferqeq.m4-run002-q4-home-containment-host-evidence-v1"' "${home_record}" \
    || die 'retained home-containment host record schema differs'
  /usr/bin/grep -Fq -- '"status":"host-home-control-authenticated-after-container-probe"' "${home_record}" \
    || die 'retained home-containment host record status differs'
  /usr/bin/grep -Fq -- '"path":"results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011/records/mount-probe.json"' "${home_record}" \
    || die 'host record mount-record ROOT-relative path differs'
  /usr/bin/grep -Fq -- '"host_rehashed":true' "${home_record}" \
    || die 'host record does not bind a host-rehashed mount record'
  /usr/bin/grep -Fq -- '"path":"/home/ubuntu/waferqeq-q7-unbound-control-dcddfd803a2a-attempt-011.txt"' "${home_record}" \
    || die 'host record control path differs'
  /usr/bin/grep -Fq -- '"host_unchanged_after_probe":true' "${home_record}" \
    || die 'host record before/after identity differs'
  /usr/bin/grep -Fq -- '"inside_visible":false' "${home_record}" \
    || die 'host record container visibility differs'
  [[ "$(/usr/bin/grep -Fo -- 'c10297e2423583124ba092c0c26e9b613e2c2bf38fcd46d8b6234739b2c6e6ee' "${home_record}" | /usr/bin/wc -l)" == '2' ]] \
    || die 'host record does not bind the exact sentinel digest before and after'

  mount_bytes="$(/usr/bin/stat -c '%s' -- "${mount_record}")"
  mount_sha="$(/usr/bin/sha256sum -- "${mount_record}")" \
    || die 'could not hash retained mount record'
  mount_sha="${mount_sha%% *}"
  /usr/bin/grep -Fq -- "\"bytes\":${mount_bytes}" "${home_record}" \
    || die 'host record mount-record byte binding differs'
  /usr/bin/grep -Fq -- "\"sha256\":\"${mount_sha}\"" "${home_record}" \
    || die 'host record mount-record SHA-256 binding differs'
  home_bytes="$(/usr/bin/stat -c '%s' -- "${home_record}")"
  home_sha="$(/usr/bin/sha256sum -- "${home_record}")" \
    || die 'could not hash retained home-containment record'
  home_sha="${home_sha%% *}"
  /usr/bin/grep -Fq -- '"schema":"waferqeq.m4-run002-q4-host-machine-identity-evidence-v1"' "${host_machine_record}" \
    || die 'retained host-machine evidence schema differs'
  /usr/bin/grep -Fq -- '"status":"host-machine-identity-authenticated"' "${host_machine_record}" \
    || die 'retained host-machine evidence status differs'
  /usr/bin/grep -Fq -- '"governance_commit":"dcddfd803a2a4a79b2e5f34eba4057dc243fb36f"' "${host_machine_record}" \
    || die 'retained host-machine evidence governance differs'
  /usr/bin/grep -Fq -- '"bytes":33' "${host_machine_record}" \
    || die 'retained host-machine identity byte binding differs'
  /usr/bin/grep -Fq -- '"path":"/etc/machine-id"' "${host_machine_record}" \
    || die 'retained host-machine identity path differs'
  /usr/bin/grep -Fq -- '"sha256":"b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968"' "${host_machine_record}" \
    || die 'retained host-machine identity digest differs'
  /usr/bin/grep -Fq -- '"regular_non_symlink":true' "${host_machine_record}" \
    || die 'retained host-machine regular-file observation differs'
  /usr/bin/grep -Fq -- '"symlink":false' "${host_machine_record}" \
    || die 'retained host-machine symlink observation differs'
  /usr/bin/grep -Fq -- '"container_path_equivalence_assumed":false' "${host_machine_record}" \
    || die 'retained host-machine container-equivalence boundary differs'
  [[ "$(/usr/bin/wc -l <"${host_machine_record}")" == '1' ]] \
    || die 'retained host-machine evidence is not canonical one-line JSON'
  [[ "$(/usr/bin/tail -c 1 -- "${host_machine_record}" | /usr/bin/od -An -tuC | /usr/bin/tr -d ' ')" == '10' ]] \
    || die 'retained host-machine evidence lacks its canonical final LF'
  host_machine_bytes="$(/usr/bin/stat -c '%s' -- "${host_machine_record}")"
  host_machine_sha="$(/usr/bin/sha256sum -- "${host_machine_record}")" \
    || die 'could not hash retained host-machine evidence'
  host_machine_sha="${host_machine_sha%% *}"
  /usr/bin/grep -Fq -- '"path":"results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011/records/host-machine-identity.json"' "${Q4}" \
    || die 'Q7 host-machine evidence path binding differs'
  /usr/bin/grep -Fq -- "\"bytes\":${host_machine_bytes}" "${Q4}" \
    || die 'Q7 host-machine evidence byte binding differs'
  /usr/bin/grep -Fq -- "\"sha256\":\"${host_machine_sha}\"" "${Q4}" \
    || die 'Q7 host-machine evidence digest binding differs'
  /usr/bin/grep -Fq -- '"host_rehashed":true' "${Q4}" \
    || die 'Q7 host-machine evidence host-rehash binding differs'
  /usr/bin/printf 'MOUNT_RECORD_BYTES=%s\nMOUNT_RECORD_SHA256=%s\n' \
    "${mount_bytes}" "${mount_sha}"
  /usr/bin/printf 'MOUNT_RECORD_JSON_BEGIN\n'
  /usr/bin/cat -- "${mount_record}"
  /usr/bin/printf '\nMOUNT_RECORD_JSON_END\n'
  /usr/bin/printf 'HOME_CONTAINMENT_HOST_RECORD_BYTES=%s\nHOME_CONTAINMENT_HOST_RECORD_SHA256=%s\n' \
    "${home_bytes}" "${home_sha}"
  /usr/bin/printf 'HOME_CONTAINMENT_HOST_RECORD_JSON_BEGIN\n'
  /usr/bin/cat -- "${home_record}"
  /usr/bin/printf '\nHOME_CONTAINMENT_HOST_RECORD_JSON_END\n'
  /usr/bin/printf 'HOST_MACHINE_IDENTITY_RECORD_BYTES=%s\nHOST_MACHINE_IDENTITY_RECORD_SHA256=%s\n' \
    "${host_machine_bytes}" "${host_machine_sha}"
  /usr/bin/printf 'HOST_MACHINE_IDENTITY_RECORD_JSON_BEGIN\n'
  /usr/bin/cat -- "${host_machine_record}"
  /usr/bin/printf '\nHOST_MACHINE_IDENTITY_RECORD_JSON_END\n'

  assert_absent "${RUN002_CLAIM}"
  assert_absent "${RUN002_RESULTS}"
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD)" == "${G14}" ]]     || die 'post-success HEAD is not G14'
  [[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^{tree}')" == "${G14_TREE}" ]]     || die 'post-success tree is not the frozen G14 tree'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^)" == "${G13}" ]]     || die 'post-success G14 parent is not G13'
  [[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^^{tree}')" == "${G13_TREE}" ]]     || die 'post-success G13 tree differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^)" == "${G12}" ]]     || die 'post-success G13 parent is not G12'
  [[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^^^{tree}')" == "${G12_TREE}" ]]     || die 'post-success G12 tree differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^)" == "${G11}" ]]     || die 'post-success G12 parent is not G11'
  [[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^^^^{tree}')" == "${G11_TREE}" ]]     || die 'post-success G11 tree differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^^)" == "${A}" ]]     || die 'post-success G11 parent is not prior activation A'
  [[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^^^^^{tree}')" == "${A_TREE}" ]]     || die 'post-success prior activation tree differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^^^)" == "${Q6}" ]]     || die 'post-success prior activation parent is not Q6'
  [[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^^^^^^{tree}')" == "${Q6_TREE}" ]]     || die 'post-success Q6 tree differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^^^^)" == "${G10}" ]]     || die 'post-success Q6 parent is not G10'
  [[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^^^^^^^{tree}')" == "${G10_TREE}" ]]     || die 'post-success G10 tree differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^^^^^)" == "${G9}" ]]     || die 'post-success G10 parent is not G9'
  [[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^^^^^^^^{tree}')" == "${G9_TREE}" ]]     || die 'post-success G9 tree differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^^^^^^)" == "${G8}" ]]     || die 'post-success G9 parent is not G8'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^^^^^^^)" == "${G7}" ]]     || die 'post-success G8 parent is not G7'
  [[ "$(git_ro -C "${ROOT}" symbolic-ref --quiet HEAD)" == "${BRANCH_REF}" ]] \
    || die 'post-success branch differs'
  [[ "$(git_ro -C "${ROOT}" config --get remote.origin.url)" == "${ORIGIN}" ]] \
    || die 'post-success origin differs'
  status="$(git_ro -C "${ROOT}" status --porcelain=v1 --untracked-files=all)" \
    || die 'could not inspect post-success Git status'
  [[ "${status}" == "?? ${Q4_REL}" ]] \
    || die 'post-success worktree differs from the one-record contract'
  git_ro -C "${ROOT}" diff --quiet -- \
    || die 'post-success tracked worktree differs'
  git_ro -C "${ROOT}" diff --cached --quiet -- \
    || die 'post-success index differs'
  inventory="$(/usr/bin/find "${EVIDENCE}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate retained evidence root'
  [[ "${inventory}" == $'launch\nlogs\nrecords\ntmp' ]] \
    || die 'retained evidence top-level inventory differs'
}

verify_retained_inventories() {
  local inventory path expected_mode
  [[ "$(/usr/bin/find "${EVIDENCE}" -mindepth 1 -printf . | /usr/bin/wc -c)" == '93' ]] \
    || die 'retained evidence does not contain exactly 93 entries'
  [[ "$(/usr/bin/find "${EVIDENCE}" -mindepth 1 -type d -printf . | /usr/bin/wc -c)" == '4' ]] \
    || die 'retained evidence does not contain exactly four directories'
  [[ "$(/usr/bin/find "${EVIDENCE}" -mindepth 1 -type f -printf . | /usr/bin/wc -c)" == '89' ]] \
    || die 'retained evidence does not contain exactly 89 regular files'
  [[ "$(/usr/bin/find "${EVIDENCE}" -mindepth 1 -type l -printf . | /usr/bin/wc -c)" == '0' ]] \
    || die 'retained evidence contains a symlink'
  [[ "$(/usr/bin/find "${EVIDENCE}/logs" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '51' ]] \
    || die 'retained evidence logs count differs from 51'
  [[ "$(/usr/bin/find "${EVIDENCE}/records" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '10' ]] \
    || die 'retained evidence records count differs from ten'
  [[ "$(/usr/bin/find "${EVIDENCE}/tmp" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '27' ]] \
    || die 'retained evidence tmp count differs from twenty-seven'
  [[ "$(/usr/bin/find "${EVIDENCE}/launch" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '1' ]] \
    || die 'retained evidence launch count differs from one'

  inventory="$(/usr/bin/find "${EVIDENCE}/records" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate retained evidence records'
  [[ "${inventory}" == $'focused-tests.junit.xml\nhome-containment-host.json\nhost-machine-identity.json\nhost-only.json\nhost-parity.json\nmount-probe.json\none-shot-state-host.json\nprocess-census-post.json\nprocess-census-pre.json\nqualified-output-probe.json' ]] \
    || die 'retained evidence record inventory differs'

  inventory="$(/usr/bin/find "${EVIDENCE}/tmp" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate retained evidence tmp'
  [[ "${inventory}" == $'g10-changes.actual\ng10-changes.expected\ng11-changes.actual\ng11-changes.expected\ng12-changes.actual\ng12-changes.expected\ng13-changes.actual\ng13-changes.expected\ng14-changes.actual\ng14-changes.expected\ng4-changes.actual\ng4-changes.expected\ng4r-changes.actual\ng4r-changes.expected\ng5-changes.actual\ng5-changes.expected\ng6-changes.actual\ng6-changes.expected\ng7-changes.actual\ng7-changes.expected\ng8-changes.actual\ng8-changes.expected\ng9-changes.actual\ng9-changes.expected\npe-before.csl\npe-reverse-normalized.csl\npre-builder-utc.txt' ]] \
    || die 'retained evidence tmp inventory differs'

  inventory="$(/usr/bin/find "${EVIDENCE}/launch" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate retained evidence launch'
  [[ "${inventory}" == 'm4-run002-q7-build-dcddfd803a2a-v7.py' ]] \
    || die 'retained evidence launch inventory differs'

  inventory="$(/usr/bin/find "${EVIDENCE}/logs" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate retained evidence logs'
  [[ "${inventory}" == $'bash-syntax.exit-status\nbash-syntax.stderr\nbash-syntax.stdout\nfailure-replay.exit-status\nfailure-replay.launcher-stderr\nfailure-replay.stderr\nfailure-replay.stdout\nhost-only.exit-status\nhost-only.launcher-stderr\nhost-only.stderr\nhost-only.stdout\ninactive-gate.exit-status\ninactive-gate.launcher-stderr\ninactive-gate.stderr\ninactive-gate.stdout\njunit-verify.exit-status\njunit-verify.launcher-stderr\njunit-verify.stderr\njunit-verify.stdout\nmount-probe.exit-status\nmount-probe.launcher-stderr\nmount-probe.stderr\nmount-probe.stdout\npytest.exit-status\npytest.launcher-stderr\npytest.stderr\npytest.stdout\nq4-attempt002-failure-replay.exit-status\nq4-attempt002-failure-replay.launcher-stderr\nq4-attempt002-failure-replay.stderr\nq4-attempt002-failure-replay.stdout\nq4-attempt003-failure-replay.exit-status\nq4-attempt003-failure-replay.launcher-stderr\nq4-attempt003-failure-replay.stderr\nq4-attempt003-failure-replay.stdout\nq4-attempt004-failure-replay.exit-status\nq4-attempt004-failure-replay.launcher-stderr\nq4-attempt004-failure-replay.stderr\nq4-attempt004-failure-replay.stdout\nq4-attempt005-failure-replay.exit-status\nq4-attempt005-failure-replay.launcher-stderr\nq4-attempt005-failure-replay.stderr\nq4-attempt005-failure-replay.stdout\nq4-attempt006-failure-replay.exit-status\nq4-attempt006-failure-replay.launcher-stderr\nq4-attempt006-failure-replay.stderr\nq4-attempt006-failure-replay.stdout\nq4-builder.exit-status\nq4-builder.launcher-stderr\nq4-builder.stderr\nq4-builder.stdout' ]] \
    || die 'retained evidence log inventory differs'

  while IFS= read -r -d '' path; do
    assert_real_dir "${path}" 700
  done < <(/usr/bin/find "${EVIDENCE}" -mindepth 1 -type d -print0)

  while IFS= read -r -d '' path; do
    [[ "$(/usr/bin/stat -c '%U:%G' -- "${path}")" == 'ubuntu:ubuntu' ]] \
      || die "wrong retained evidence file owner: ${path}"
    expected_mode=600
    [[ "${path}" != "${EVIDENCE}/launch/m4-run002-q7-build-dcddfd803a2a-v7.py" ]] \
      || expected_mode=400
    [[ "$(/usr/bin/stat -c '%a' -- "${path}")" == "${expected_mode}" ]] \
      || die "wrong retained evidence file mode: ${path}"
  done < <(/usr/bin/find "${EVIDENCE}" -mindepth 1 -type f -print0)

  assert_file "${EVIDENCE}/launch/m4-run002-q7-build-dcddfd803a2a-v7.py" 400 117525 \
    82519565f0c11557bd22d6e6782fc1a1e869bca163d0a04087307068780b5480
  assert_file "${EVIDENCE}/logs/q4-attempt006-failure-replay.stdout" 600 726 \
    b5774e84e88e351371f8b59f2bf25d44e03a0e8caf3b61cd28eb4fe9553092b3
  assert_file "${EVIDENCE}/logs/q4-attempt006-failure-replay.stderr" 600 0 \
    e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
  assert_file "${EVIDENCE}/logs/q4-attempt006-failure-replay.launcher-stderr" 600 175 \
    e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e
  assert_file "${EVIDENCE}/logs/q4-attempt006-failure-replay.exit-status" 600 2 \
    9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa
  assert_file "${EVIDENCE}/logs/q4-builder.exit-status" 600 2 \
    9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa

  inventory="$(/usr/bin/find "${SCRATCH}" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate attempt-011 scratch'
  [[ "${inventory}" == $'logs\npost-builder-one-shot-state.json' ]] \
    || die 'attempt-011 scratch top-level inventory differs'
  assert_real_dir "${SCRATCH}/logs" 700
  inventory="$(/usr/bin/find "${SCRATCH}/logs" -mindepth 1 -maxdepth 1 -printf '%f\n' | /usr/bin/sort)" \
    || die 'could not enumerate attempt-011 scratch logs'
  [[ "${inventory}" == $'bundle-verify.exit-status\nbundle-verify.stderr\nbundle-verify.stdout\nclone.exit-status\nclone.stderr\nclone.stdout\nq7-attempt008-failure-replay.exit-status\nq7-attempt008-failure-replay.stderr\nq7-attempt008-failure-replay.stdout\nq7-attempt009-failure-replay.exit-status\nq7-attempt009-failure-replay.stderr\nq7-attempt009-failure-replay.stdout' ]] \
    || die 'attempt-011 scratch log inventory differs from the exact twelve-file contract'
  [[ "$(/usr/bin/find "${SCRATCH}" -mindepth 1 -type l -printf . | /usr/bin/wc -c)" == '0' ]] \
    || die 'attempt-011 scratch contains a symlink'
  while IFS= read -r -d '' path; do
    [[ -f "${path}" && ! -L "${path}" ]] \
      || die "attempt-011 scratch contains a special entry: ${path}"
    [[ "$(/usr/bin/stat -c '%a' -- "${path}")" == '600' ]] \
      || die "wrong attempt-011 scratch file mode: ${path}"
    [[ "$(/usr/bin/stat -c '%U:%G:%h' -- "${path}")" == 'ubuntu:ubuntu:1' ]] \
      || die "wrong attempt-011 scratch file owner or link count: ${path}"
  done < <(/usr/bin/find "${SCRATCH}" -mindepth 1 -type f -print0)
  assert_file "${SCRATCH}/logs/q7-attempt008-failure-replay.stdout" 600 723 \
    e413dda75929207fb4429c5e5d1465a82f257ae7e17f74000114307850f5e831
  assert_file "${SCRATCH}/logs/q7-attempt008-failure-replay.stderr" 600 0 \
    e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
  assert_file "${SCRATCH}/logs/q7-attempt008-failure-replay.exit-status" 600 2 \
    9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa
  assert_file "${SCRATCH}/logs/q7-attempt009-failure-replay.stdout" 600 420 \
    324e80a6f4f1e2f2b4160c093c6e961c3691b12112b4b9263f4fee03472a30a9
  assert_file "${SCRATCH}/logs/q7-attempt009-failure-replay.stderr" 600 0 \
    e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
  assert_file "${SCRATCH}/logs/q7-attempt009-failure-replay.exit-status" 600 2 \
    9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa
}

verify_post_builder_state() {
  local record="${SCRATCH}/post-builder-one-shot-state.json"
  [[ -f "${record}" && ! -L "${record}" ]] \
    || die 'post-builder one-shot state is missing or not regular'
  [[ "$(/usr/bin/readlink -f -- "${record}")" == "${record}" ]] \
    || die 'post-builder one-shot state is noncanonical'
  [[ "$(/usr/bin/stat -c '%a' -- "${record}")" == '600' ]] \
    || die 'post-builder one-shot state mode differs from 0600'
  [[ "$(/usr/bin/stat -c '%U:%G' -- "${record}")" == 'ubuntu:ubuntu' ]] \
    || die 'post-builder one-shot state owner differs'
  /usr/bin/grep -Fq -- '"scope":"post-Q7-builder retained host closure; outside the Q7 record"' "${record}" \
    || die 'post-builder one-shot state scope differs'
  /usr/bin/grep -Fq -- '"run002_claim":{"exists":false,"path":"/home/ubuntu/.waferqeq-m4-v2-run-002.claim","symlink":false}' "${record}" \
    || die 'post-builder one-shot state run-002 claim boundary differs'
  /usr/bin/grep -Fq -- '"run002_results_root":{"exists":false,"path":"results/m4-v2-run-002","symlink":false}' "${record}" \
    || die 'post-builder one-shot state run-002 results boundary differs'
  /usr/bin/printf 'POST_BUILDER_ONE_SHOT_STATE_JSON_BEGIN\n'
  /usr/bin/cat -- "${record}"
  /usr/bin/printf '\nPOST_BUILDER_ONE_SHOT_STATE_JSON_END\n'
}

print_retained_evidence_manifest() {
  local path rel mode bytes digest
  /usr/bin/printf 'ATTEMPT011_EVIDENCE_MANIFEST_BEGIN\n'
  while IFS= read -r -d '' path; do
    rel="${path#${EVIDENCE}/}"
    if [[ -d "${path}" && ! -L "${path}" ]]; then
      mode="$(/usr/bin/stat -c '%a' -- "${path}")"
      /usr/bin/printf 'DIR\t%s\t%s\n' "${mode}" "${rel}"
    elif [[ -f "${path}" && ! -L "${path}" ]]; then
      mode="$(/usr/bin/stat -c '%a' -- "${path}")"
      bytes="$(/usr/bin/stat -c '%s' -- "${path}")"
      digest="$(/usr/bin/sha256sum -- "${path}")" \
        || die "could not hash retained evidence: ${path}"
      digest="${digest%% *}"
      /usr/bin/printf 'FILE\t%s\t%s\t%s\t%s\n' \
        "${mode}" "${bytes}" "${digest}" "${rel}"
    else
      die "retained evidence contains symlink or special entry: ${path}"
    fi
  done < <(/usr/bin/find "${EVIDENCE}" -mindepth 1 -print0 | /usr/bin/sort -z)
  /usr/bin/printf 'ATTEMPT011_EVIDENCE_MANIFEST_END\n'
}

build_prewrite_diagnostic_frame() {
  verify_host_python
  /usr/bin/env -i \
    HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin \
    LC_ALL=C LANG=C PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 \
    "${HOST_PYTHON}" -I -B -c 'import base64
import hashlib
import json
import os
import re
import stat
import sys
from datetime import datetime, timezone

(
    prior007_scratch,
    package008,
    bundle,
    prior007_full_state_digest,
    attempt008_full_state_digest,
    failed_attempt009_absence_digest,
    unlaunched_attempt010_absence_digest,
    expected_unlaunched_attempt010_absence_digest,
    superseded_g13_attempt011_absence_digest,
    expected_superseded_g13_attempt011_absence_digest,
    prior_bundle_commit,
    governance_commit,
    governance_tree,
    relevant_process_count_text,
    process_snapshot_sha256,
    *absence_arguments,
) = sys.argv[1:]


def fail(message):
    raise SystemExit(f"attempt-011 prewrite diagnostic error: {message}")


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


def common_entry(relative_path, value, digest):
    entry = {
        "size": value.st_size,
        "ctime_ns": str(value.st_ctime_ns),
        "device_inode": f"{value.st_dev}:{value.st_ino}",
        "gid": value.st_gid,
        "mode": f"{stat.S_IMODE(value.st_mode):04o}",
        "mtime_ns": str(value.st_mtime_ns),
        "nlink": value.st_nlink,
        "relative_path": relative_path,
        "type": "directory" if stat.S_ISDIR(value.st_mode) else "regular",
        "uid": value.st_uid,
    }
    if digest is not None:
        entry["sha256"] = digest
    return entry


def directory_entry(path, relative_path):
    if os.path.abspath(path) != path or os.path.realpath(path) != path:
        fail(f"noncanonical directory: {path}")
    before = os.lstat(path)
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISDIR(before.st_mode):
        fail(f"not a real directory: {path}")
    after = os.lstat(path)
    if metadata(before) != metadata(after):
        fail(f"directory metadata changed: {path}")
    return common_entry(relative_path, before, None)


def stable_file(path, relative_path, maximum_bytes=8_000_000):
    if os.path.abspath(path) != path or os.path.realpath(path) != path:
        fail(f"noncanonical file: {path}")
    pre = os.lstat(path)
    if stat.S_ISLNK(pre.st_mode) or not stat.S_ISREG(pre.st_mode):
        fail(f"not a regular non-symlink file: {path}")
    if pre.st_nlink != 1 or pre.st_size < 0 or pre.st_size > maximum_bytes:
        fail(f"file custody or size bound differs: {path}")
    required_flags = ("O_CLOEXEC", "O_NOATIME", "O_NOFOLLOW")
    if any(not hasattr(os, name) for name in required_flags):
        fail("required O_NOFOLLOW/O_CLOEXEC/O_NOATIME flags are unavailable")
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NOATIME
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
        payload = b"".join(chunks)
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    post = os.lstat(path)
    if not (metadata(pre) == metadata(before) == metadata(after) == metadata(post)):
        fail(f"file metadata changed across stable read: {path}")
    if len(payload) != before.st_size:
        fail(f"file byte count differs from metadata: {path}")
    return common_entry(
        relative_path, before, hashlib.sha256(payload).hexdigest()
    ), payload


def file_entry(path, relative_path, maximum_bytes=8_000_000):
    return stable_file(path, relative_path, maximum_bytes)[0]


def exact_manifest(root, expected_paths):
    root_entry = directory_entry(root, ".")
    if expected_paths != sorted(set(expected_paths)):
        fail(f"expected manifest paths are not unique and C-sorted: {root}")
    actual = []
    for current_root, directory_names, file_names in os.walk(
        root, topdown=True, followlinks=False
    ):
        directory_names.sort()
        file_names.sort()
        for name in directory_names + file_names:
            path = os.path.join(current_root, name)
            actual.append(os.path.relpath(path, root).replace(os.sep, "/"))
    actual.sort()
    if actual != expected_paths:
        fail(f"manifest path inventory differs: {root}: {actual!r}")
    directory_snapshots = {}
    for relative_path in expected_paths:
        path = os.path.join(root, *relative_path.split("/"))
        value = os.lstat(path)
        if stat.S_ISDIR(value.st_mode):
            directory_snapshots[relative_path] = directory_entry(path, relative_path)
    manifest = []
    payloads = {}
    for relative_path in expected_paths:
        path = os.path.join(root, *relative_path.split("/"))
        value = os.lstat(path)
        if stat.S_ISDIR(value.st_mode):
            manifest.append(directory_snapshots[relative_path])
        else:
            entry, payload = stable_file(path, relative_path)
            manifest.append(entry)
            payloads[relative_path] = payload
    for relative_path, expected in directory_snapshots.items():
        path = os.path.join(root, *relative_path.split("/"))
        if directory_entry(path, relative_path) != expected:
            fail(f"nested directory metadata changed: {path}")
    if directory_entry(root, ".") != root_entry:
        fail(f"manifest root metadata changed: {root}")
    return manifest, payloads, root_entry


scratch_paths = [
    "logs",
    "logs/bundle-verify.exit-status",
    "logs/bundle-verify.stderr",
    "logs/bundle-verify.stdout",
    "logs/clone.exit-status",
    "logs/clone.stderr",
    "logs/clone.stdout",
    "post-builder-one-shot-state.json",
]
package_paths = [
    "m4-run002-q7-build-4082134d8c6b-v1.py",
    "m4-run002-q7-qualify-4082134d8c6b-attempt-008-v1.sh",
    "m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json",
    "m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json",
    "m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json",
    "m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json",
    "m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json",
    "verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py",
    "verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py",
    "verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py",
    "verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py",
    "verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py",
]
scratch_manifest, scratch_payloads, scratch_root_entry = exact_manifest(
    prior007_scratch, scratch_paths
)
package_manifest, _, package_root_entry = exact_manifest(package008, package_paths)
bundle_entry, bundle_payload = stable_file(bundle, os.path.basename(bundle))
bundle_entry["path"] = bundle
del bundle_entry["relative_path"]

current_uid = os.getuid()
current_gid = os.getgid()
for label, root_entry in (
    ("prior007 scratch", scratch_root_entry),
    ("package008", package_root_entry),
):
    if (
        root_entry["type"] != "directory"
        or root_entry["mode"] != "0700"
        or root_entry["uid"] != current_uid
        or root_entry["gid"] != current_gid
        or root_entry["nlink"] < 2
    ):
        fail(f"{label} root custody differs")

expected_package_identities = {
    "m4-run002-q7-build-4082134d8c6b-v1.py": (
        113869,
        "b4efa4d299e6df96566b6924bcf2a8e1b13c977ecc4fc71aeb5600681bdfe6de",
    ),
    "m4-run002-q7-qualify-4082134d8c6b-attempt-008-v1.sh": (
        166440,
        "b957a8bf3ecddedb813ab31115b5b310dce7bc12ccfcccf7b87321fc4002f464",
    ),
    "m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json": (
        26816,
        "133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48",
    ),
    "m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json": (
        17802,
        "68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1",
    ),
    "m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json": (
        18933,
        "53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b",
    ),
    "m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json": (
        29339,
        "e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a",
    ),
    "m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json": (
        14582,
        "38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8",
    ),
    "verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py": (
        6400,
        "086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e",
    ),
    "verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py": (
        16408,
        "095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0",
    ),
    "verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py": (
        21189,
        "8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9",
    ),
    "verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py": (
        32906,
        "04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3",
    ),
    "verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py": (
        26620,
        "416cda26dd181ce772a11269ea6d8a5fee0e083766e6f25875acf9b8bbd9bd10",
    ),
}
for entry in package_manifest:
    relative_path = entry["relative_path"]
    expected_size, expected_sha256 = expected_package_identities[relative_path]
    if (
        entry["type"] != "regular"
        or entry["mode"] != "0400"
        or entry["uid"] != current_uid
        or entry["gid"] != current_gid
        or entry["nlink"] != 1
        or entry["size"] != expected_size
        or entry["sha256"] != expected_sha256
    ):
        fail(f"package008 exact member identity differs: {relative_path}")

expected_scratch_fixed = {
    "logs/bundle-verify.exit-status": (
        2,
        "9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa",
    ),
    "logs/clone.exit-status": (
        2,
        "9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa",
    ),
}
for entry in scratch_manifest:
    relative_path = entry["relative_path"]
    if relative_path == "logs":
        if (
            entry["type"] != "directory"
            or entry["mode"] != "0700"
            or entry["uid"] != current_uid
            or entry["gid"] != current_gid
            or entry["nlink"] < 2
            or "sha256" in entry
        ):
            fail("prior007 SCRATCH/logs custody differs")
        continue
    if (
        entry["type"] != "regular"
        or entry["mode"] != "0600"
        or entry["uid"] != current_uid
        or entry["gid"] != current_gid
        or entry["nlink"] != 1
        or not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"])
    ):
        fail(f"prior007 SCRATCH file custody differs: {relative_path}")
    if relative_path in expected_scratch_fixed:
        expected_size, expected_sha256 = expected_scratch_fixed[relative_path]
        if entry["size"] != expected_size or entry["sha256"] != expected_sha256:
            fail(f"prior007 fixed SCRATCH identity differs: {relative_path}")

if (
    bundle_entry["type"] != "regular"
    or bundle_entry["mode"] != "0400"
    or bundle_entry["uid"] != current_uid
    or bundle_entry["gid"] != current_gid
    or bundle_entry["nlink"] != 1
    or bundle_entry["size"] != 3704752
    or bundle_entry["sha256"]
    != "535b9e56d33893730e11bbb86d7fe7ccda7172fe3946fa3ced6350147bbf4c90"
):
    fail("shared G12 bundle exact identity differs")
bundle_header_end = bundle_payload.find(b"\n\n")
if bundle_header_end < 0:
    fail("shared G12 bundle header terminator is absent")
expected_bundle_header = (
    b"# v2 git bundle\n"
    + prior_bundle_commit.encode("ascii")
    + b" refs/heads/agent/m4-sparse-multicast-v2"
)
if bundle_payload[:bundle_header_end] != expected_bundle_header:
    fail("shared G12 bundle is not the exact sole-ref prerequisite-free v2 bundle")


def reject_duplicates(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            fail(f"duplicate post-builder JSON key: {key}")
        value[key] = item
    return value


def reject_post_builder_float(value):
    fail(f"floating-point post-builder JSON value is forbidden: {value}")


def reject_post_builder_constant(value):
    fail(f"non-finite post-builder JSON constant is forbidden: {value}")


post_builder_payload = scratch_payloads["post-builder-one-shot-state.json"]
try:
    post_builder_text = post_builder_payload.decode("ascii", errors="strict")
    post_builder_record = json.loads(
        post_builder_text,
        object_pairs_hook=reject_duplicates,
        parse_float=reject_post_builder_float,
        parse_constant=reject_post_builder_constant,
    )
except (UnicodeDecodeError, json.JSONDecodeError) as exc:
    fail(f"post-builder record is not strict ASCII JSON: {exc}")
if type(post_builder_record) is not dict or set(post_builder_record) != {
    "observation",
    "scope",
}:
    fail("post-builder top-level key set differs")
if post_builder_record["scope"] != (
    "post-Q4-builder retained host closure; outside the Q4 record"
):
    fail("post-builder scope differs")
observation = post_builder_record["observation"]
if type(observation) is not dict or set(observation) != {
    "observed_date_utc",
    "observation_scope",
    "run001_claim",
    "run002_claim",
    "run002_results_root",
}:
    fail("post-builder observation key set differs")
if (
    type(observation["observed_date_utc"]) is not str
    or re.fullmatch(
        r"2026-08-(?:1[7-9]|2[0-9]|3[01])T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z",
        observation["observed_date_utc"],
    )
    is None
):
    fail("post-builder observation UTC differs")
if observation["observation_scope"] != (
    "Read-only point-in-time filesystem observation on the authorized host; "
    "not a global or future-state proof."
):
    fail("post-builder observation scope differs")
expected_run001 = {
    "members": [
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
    ],
    "mode": "0500",
    "path": "/home/ubuntu/.waferqeq-m4-v2-run-001.claim",
    "present": True,
    "symlink": False,
}
if observation["run001_claim"] != expected_run001:
    fail("post-builder run-001 claim ledger differs")
if type(observation["run001_claim"]["present"]) is not bool:
    fail("post-builder run-001 presence type differs")
if type(observation["run001_claim"]["symlink"]) is not bool:
    fail("post-builder run-001 symlink type differs")
for member in observation["run001_claim"]["members"]:
    if type(member["bytes"]) is not int or type(member["symlink"]) is not bool:
        fail("post-builder run-001 member type differs")
expected_run002_claim = {
    "exists": False,
    "path": "/home/ubuntu/.waferqeq-m4-v2-run-002.claim",
    "symlink": False,
}
if observation["run002_claim"] != expected_run002_claim or any(
    type(observation["run002_claim"][key]) is not bool for key in ("exists", "symlink")
):
    fail("post-builder run-002 claim absence differs")
expected_run002_results = {
    "exists": False,
    "path": "results/m4-v2-run-002",
    "symlink": False,
}
if observation["run002_results_root"] != expected_run002_results or any(
    type(observation["run002_results_root"][key]) is not bool
    for key in ("exists", "symlink")
):
    fail("post-builder run-002 results absence differs")
expected_post_builder_record = {
    "observation": {
        "observed_date_utc": observation["observed_date_utc"],
        "observation_scope": (
            "Read-only point-in-time filesystem observation on the authorized host; "
            "not a global or future-state proof."
        ),
        "run001_claim": expected_run001,
        "run002_claim": expected_run002_claim,
        "run002_results_root": expected_run002_results,
    },
    "scope": "post-Q4-builder retained host closure; outside the Q4 record",
}
expected_post_builder_payload = (
    json.dumps(
        expected_post_builder_record,
        sort_keys=False,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    )
    + "\n"
).encode("ascii")
if post_builder_payload != expected_post_builder_payload:
    fail(
        "post-builder record is not exact historical producer-ordered compact "
        "ASCII JSON plus LF"
    )

if len(absence_arguments) % 2:
    fail("absence role/path arguments are not paired")
absences = []
for index in range(0, len(absence_arguments), 2):
    role, path = absence_arguments[index : index + 2]
    if os.path.lexists(path):
        fail(f"required-absent path exists: {role}: {path}")
    absences.append({"exists": False, "path": path, "role": role, "symlink": False})
if [item["role"] for item in absences] != sorted(item["role"] for item in absences):
    fail("absence roles are not in canonical C order")


def exact_absence_subset(prefix, expected_roles, digest_roles):
    selected = [item for item in absences if item["role"].startswith(prefix)]
    if [item["role"] for item in selected] != expected_roles:
        fail(f"{prefix} exact absence role map differs")
    if sorted(digest_roles) != expected_roles or len(set(digest_roles)) != 7:
        fail(f"{prefix} exact shell-order digest roles differ")
    selected_by_role = {item["role"]: item for item in selected}
    payload = "".join(
        "absent|true|{}\n".format(selected_by_role[role]["path"])
        for role in digest_roles
    ).encode("ascii")
    return selected, hashlib.sha256(payload).hexdigest()


unlaunched_attempt010_absences, calculated_attempt010_absence_digest = (
    exact_absence_subset(
        "attempt010_",
        [
            "attempt010_control",
            "attempt010_evidence",
            "attempt010_package",
            "attempt010_q7",
            "attempt010_root",
            "attempt010_run002_results",
            "attempt010_scratch",
        ],
        [
            "attempt010_package",
            "attempt010_root",
            "attempt010_evidence",
            "attempt010_scratch",
            "attempt010_control",
            "attempt010_q7",
            "attempt010_run002_results",
        ],
    )
)
if (
    unlaunched_attempt010_absence_digest
    != expected_unlaunched_attempt010_absence_digest
    or calculated_attempt010_absence_digest
    != expected_unlaunched_attempt010_absence_digest
):
    fail("unlaunched attempt-010 exact absence digest differs")
superseded_g13_attempt011_absences, calculated_g13_attempt011_absence_digest = (
    exact_absence_subset(
        "superseded_g13_attempt011_",
        [
            "superseded_g13_attempt011_control",
            "superseded_g13_attempt011_evidence",
            "superseded_g13_attempt011_package",
            "superseded_g13_attempt011_q7",
            "superseded_g13_attempt011_root",
            "superseded_g13_attempt011_run002_results",
            "superseded_g13_attempt011_scratch",
        ],
        [
            "superseded_g13_attempt011_package",
            "superseded_g13_attempt011_root",
            "superseded_g13_attempt011_evidence",
            "superseded_g13_attempt011_scratch",
            "superseded_g13_attempt011_control",
            "superseded_g13_attempt011_q7",
            "superseded_g13_attempt011_run002_results",
        ],
    )
)
if (
    superseded_g13_attempt011_absence_digest
    != expected_superseded_g13_attempt011_absence_digest
    or calculated_g13_attempt011_absence_digest
    != expected_superseded_g13_attempt011_absence_digest
):
    fail("superseded G13 attempt-011 exact absence digest differs")
if relevant_process_count_text != "0":
    fail("relevant process count is not exact typed zero")
if re.fullmatch(r"[0-9a-f]{64}", process_snapshot_sha256) is None:
    fail("process-census snapshot SHA-256 is malformed")

bundle_entry.update(
    {
        "complete_history_verified": True,
        "sole_ref_commit": prior_bundle_commit,
        "sole_ref_name": "refs/heads/agent/m4-sparse-multicast-v2",
    }
)
process_census = {
    "command": "ps -ww -eo pid=,ppid=,args=",
    "observation_scope": (
        "Strict point-in-time PID/PPID/argv census for frozen compiler, simulator, "
        "runtime, wrapper, qualifier, and builder process classes."
    ),
    "relevant_process_count": 0,
    "snapshot_sha256": process_snapshot_sha256,
}


def canonical(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("ascii")


scratch_manifest_sha256 = hashlib.sha256(canonical(scratch_manifest)).hexdigest()
package_manifest_sha256 = hashlib.sha256(canonical(package_manifest)).hexdigest()
state_basis = {
    "attempt008_broader_state_digest": attempt008_full_state_digest,
    "bounded_namespace_absences": absences,
    "failed_attempt009_absence_digest": failed_attempt009_absence_digest,
    "g12_bundle": bundle_entry,
    "package008_manifest": package_manifest,
    "prior007_broader_state_digest": prior007_full_state_digest,
    "prior007_post_builder_semantic_record": post_builder_record,
    "prior007_scratch_manifest": scratch_manifest,
    "process_census": process_census,
    "superseded_g13_attempt011_absence_digest": superseded_g13_attempt011_absence_digest,
    "superseded_g13_attempt011_absences": superseded_g13_attempt011_absences,
    "unlaunched_attempt010_absence_digest": unlaunched_attempt010_absence_digest,
    "unlaunched_attempt010_absences": unlaunched_attempt010_absences,
}
bounded_state_basis_sha256 = hashlib.sha256(canonical(state_basis)).hexdigest()
observed = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
if (
    re.fullmatch(
        r"2026-09-(?:0[2-4])T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z",
        observed,
    )
    is None
):
    fail(f"UTC is outside the frozen Q7 window: {observed}")
record = {
    "authority": {
        "compiler_authorized": False,
        "physical_wse3_execution_authorized": False,
        "retained_timing_authorized": False,
        "run002_claim_authorized": False,
        "simulator_or_runtime_authorized": False,
    },
    "diagnostic": {
        "attempt008_broader_state_digest": attempt008_full_state_digest,
        "attempt008_broader_state_digest_only": True,
        "attempt011_namespace_write_performed_before_observation": False,
        "bounded_state_basis_sha256": bounded_state_basis_sha256,
        "bounded_namespace_absences": absences,
        "failed_attempt009_absence_digest": failed_attempt009_absence_digest,
        "failed_attempt009_absences_only": True,
        "g12_bundle": bundle_entry,
        "historical_hash_baseline_matched": False,
        "package008_manifest": package_manifest,
        "package008_manifest_complete": True,
        "package008_manifest_sha256": package_manifest_sha256,
        "postqualification_bracket_pending": True,
        "prior007_broader_state_digest": prior007_full_state_digest,
        "prior007_broader_state_digest_only": True,
        "prior007_post_builder_semantic_record": post_builder_record,
        "prior007_scratch_manifest": scratch_manifest,
        "prior007_scratch_manifest_complete": True,
        "prior007_scratch_manifest_sha256": scratch_manifest_sha256,
        "process_census": process_census,
        "scoped_inventory_deltas_excluded_at_observation": True,
        "superseded_g13_attempt011_absence_digest": superseded_g13_attempt011_absence_digest,
        "superseded_g13_attempt011_absences": superseded_g13_attempt011_absences,
        "superseded_g13_attempt011_absences_only": True,
        "unlaunched_attempt010_absence_digest": unlaunched_attempt010_absence_digest,
        "unlaunched_attempt010_absences": unlaunched_attempt010_absences,
        "unlaunched_attempt010_absences_only": True,
        "unscoped_remote_inventory_deltas_excluded": False,
    },
    "governance": {"commit": governance_commit, "tree": governance_tree},
    "observation_scope": (
        "Point-in-time read-only authentication of the bounded preserved attempt-007 "
        "and attempt-008 state, failed attempt-009 namespace absences, unlaunched "
        "attempt-010 namespace absences, superseded G13 attempt-011 namespace absences, "
        "and fresh G14 attempt-011 namespace absences; not a qualification, scientific, execution, "
        "timing, or future-state proof."
    ),
    "observed_date_utc": observed,
    "schema": "waferqeq.m4-run002-q7-attempt011-integrated-readonly-prewrite.v1",
    "status": "prewrite-preserved-failure-state-authenticated",
    "version": 1,
}
payload = canonical(record) + b"\n"
payload_sha256 = hashlib.sha256(payload).hexdigest()
print("ATTEMPT011_DIAGNOSTIC_BEGIN")
print("DIAGNOSTIC_BYTES=" + str(len(payload)))
print("DIAGNOSTIC_SHA256=" + payload_sha256)
print("BOUNDED_STATE_BASIS_SHA256=" + bounded_state_basis_sha256)
print("DIAGNOSTIC_BASE64=" + base64.b64encode(payload).decode("ascii"))
print("ATTEMPT011_DIAGNOSTIC_END")
' \
    "${PRIOR007_SCRATCH}" "${PRIOR008_PACKAGE}" "${PRIOR_G12_BUNDLE}" \
    "${PRIOR007_STATE_BEFORE}" "${PRIOR008_STATE_BEFORE}" \
    "${FAILED_ATTEMPT009_ABSENCE_BEFORE}" \
    "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" "${EXPECTED_ATTEMPT010_ABSENCE_SHA256}" \
    "${SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE}" "${EXPECTED_SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256}" \
    "${G12}" "${G14}" "${G14_TREE}" \
    "${LAST_PROCESS_CENSUS_RELEVANT_COUNT}" "${LAST_PROCESS_CENSUS_SNAPSHOT_SHA256}" \
    attempt008_control "${PRIOR008_UNBOUND}" \
    attempt008_evidence "${PRIOR008_EVIDENCE}" \
    attempt008_q7 "${PRIOR008_Q7}" \
    attempt008_root "${PRIOR008_ROOT}" \
    attempt008_run002_results "${PRIOR008_RUN002_RESULTS}" \
    attempt008_scratch "${PRIOR008_SCRATCH}" \
    attempt009_control "${FAILED_ATTEMPT009_UNBOUND}" \
    attempt009_evidence "${FAILED_ATTEMPT009_EVIDENCE}" \
    attempt009_package "${FAILED_ATTEMPT009_PACKAGE}" \
    attempt009_q7 "${FAILED_ATTEMPT009_Q7}" \
    attempt009_root "${FAILED_ATTEMPT009_ROOT}" \
    attempt009_run002_results "${FAILED_ATTEMPT009_RUN002_RESULTS}" \
    attempt009_scratch "${FAILED_ATTEMPT009_SCRATCH}" \
    attempt010_control "${UNLAUNCHED_ATTEMPT010_UNBOUND}" \
    attempt010_evidence "${UNLAUNCHED_ATTEMPT010_EVIDENCE}" \
    attempt010_package "${UNLAUNCHED_ATTEMPT010_PACKAGE}" \
    attempt010_q7 "${UNLAUNCHED_ATTEMPT010_Q7}" \
    attempt010_root "${UNLAUNCHED_ATTEMPT010_ROOT}" \
    attempt010_run002_results "${UNLAUNCHED_ATTEMPT010_RUN002_RESULTS}" \
    attempt010_scratch "${UNLAUNCHED_ATTEMPT010_SCRATCH}" \
    attempt011_control "${UNBOUND}" \
    attempt011_evidence "${EVIDENCE}" \
    attempt011_package "${PACKAGE}" \
    attempt011_q7 "${Q4}" \
    attempt011_root "${ROOT}" \
    attempt011_run002_results "${RUN002_RESULTS}" \
    attempt011_scratch "${SCRATCH}" \
    run002_claim "${RUN002_CLAIM}" \
    superseded_g13_attempt011_control "${SUPERSEDED_G13_ATTEMPT011_UNBOUND}" \
    superseded_g13_attempt011_evidence "${SUPERSEDED_G13_ATTEMPT011_EVIDENCE}" \
    superseded_g13_attempt011_package "${SUPERSEDED_G13_ATTEMPT011_PACKAGE}" \
    superseded_g13_attempt011_q7 "${SUPERSEDED_G13_ATTEMPT011_Q7}" \
    superseded_g13_attempt011_root "${SUPERSEDED_G13_ATTEMPT011_ROOT}" \
    superseded_g13_attempt011_run002_results "${SUPERSEDED_G13_ATTEMPT011_RUN002_RESULTS}" \
    superseded_g13_attempt011_scratch "${SUPERSEDED_G13_ATTEMPT011_SCRATCH}"
}

build_bracket_completion_frame() {
  local diagnostic_payload_sha256="$1"
  local bounded_state_basis_sha256="$2"
  verify_host_python
  /usr/bin/env -i \
    HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin \
    LC_ALL=C LANG=C PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 \
    "${HOST_PYTHON}" -I -B -c 'import base64
import hashlib
import json
import re
import sys
from datetime import datetime, timezone

diagnostic_payload_sha256, bounded_state_basis_sha256 = sys.argv[1:]
if re.fullmatch(r"[0-9a-f]{64}", diagnostic_payload_sha256) is None:
    raise SystemExit("attempt-011 completion diagnostic payload digest is malformed")
if re.fullmatch(r"[0-9a-f]{64}", bounded_state_basis_sha256) is None:
    raise SystemExit("attempt-011 completion bounded-state digest is malformed")
observed = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
if (
    re.fullmatch(
        r"2026-09-(?:0[2-4])T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z",
        observed,
    )
    is None
):
    raise SystemExit("attempt-011 completion UTC is outside the frozen Q7 window")
record = {
    "completed_date_utc": observed,
    "bounded_state_basis_sha256": bounded_state_basis_sha256,
    "diagnostic_payload_sha256": diagnostic_payload_sha256,
    "postqualification_bracket_pending": False,
    "schema": "waferqeq.m4-run002-q7-attempt011-integrated-readonly-bracket-completion.v1",
    "status": "preserved-failure-state-bracket-complete",
    "version": 1,
}
payload = (
    json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n"
).encode("ascii")
print("ATTEMPT011_DIAGNOSTIC_BRACKET_COMPLETE_BEGIN")
print("COMPLETION_BYTES=" + str(len(payload)))
print("COMPLETION_SHA256=" + hashlib.sha256(payload).hexdigest())
print("DIAGNOSTIC_SHA256=" + diagnostic_payload_sha256)
print("BOUNDED_STATE_BASIS_SHA256=" + bounded_state_basis_sha256)
print("COMPLETION_BASE64=" + base64.b64encode(payload).decode("ascii"))
print("ATTEMPT011_DIAGNOSTIC_BRACKET_COMPLETE_END")
' "${diagnostic_payload_sha256}" "${bounded_state_basis_sha256}"
}

emit_stable_q7_record() {
  verify_host_python
  /usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu \
    PATH=/usr/bin:/bin LC_ALL=C LANG=C PYTHONDONTWRITEBYTECODE=1 \
    "${HOST_PYTHON}" -I -B -c 'import base64
import hashlib
import json
import os
import stat
import sys


def fail(message):
    raise SystemExit("ATTEMPT011_Q7_FRAME_ERROR: " + message)


def ordered_object(pairs):
    keys = [key for key, _value in pairs]
    if len(keys) != len(set(keys)):
        fail("Q7 JSON contains a duplicate object key")
    if keys != sorted(keys):
        fail("Q7 JSON object keys are not in canonical byte order")
    return dict(pairs)


def reject_constant(value):
    fail("Q7 JSON contains a non-finite numeric constant: " + value)


def identity(metadata):
    return (
        metadata.st_dev,
        metadata.st_ino,
        metadata.st_mode,
        metadata.st_uid,
        metadata.st_gid,
        metadata.st_nlink,
        metadata.st_size,
        metadata.st_mtime_ns,
        metadata.st_ctime_ns,
    )


path, governance, evidence, control = sys.argv[1:]
if os.path.realpath(path) != path:
    fail("Q7 path is noncanonical")
before = os.lstat(path)
if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
    fail("Q7 path is not a regular non-symlink file")
if stat.S_IMODE(before.st_mode) != 0o600:
    fail("Q7 file mode differs from 0600")
if before.st_uid != os.getuid() or before.st_gid != os.getgid():
    fail("Q7 file owner differs from the authenticated remote user")
if before.st_nlink != 1:
    fail("Q7 file link count differs from one")
if before.st_size < 1 or before.st_size > 1_000_000:
    fail("Q7 file byte length is outside the frozen safe retrieval bound")
required_flags = ("O_CLOEXEC", "O_NOATIME", "O_NOFOLLOW")
if any(not hasattr(os, name) for name in required_flags):
    fail("required read-only open flags are unavailable")
flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOATIME | os.O_NOFOLLOW
descriptor = os.open(path, flags)
try:
    opened = os.fstat(descriptor)
    if identity(opened) != identity(before):
        fail("Q7 path changed before stable read")
    chunks = []
    total = 0
    while True:
        chunk = os.read(descriptor, min(65536, before.st_size + 1 - total))
        if not chunk:
            break
        chunks.append(chunk)
        total += len(chunk)
        if total > before.st_size:
            fail("Q7 file grew beyond its opened byte length")
    payload = b"".join(chunks)
    after_fd = os.fstat(descriptor)
    if identity(after_fd) != identity(opened):
        fail("Q7 file changed during stable read")
finally:
    os.close(descriptor)
after_path = os.lstat(path)
if identity(after_path) != identity(before):
    fail("Q7 path changed after stable read")
if len(payload) != before.st_size:
    fail("Q7 stable-read byte count differs from metadata")
if b"\x00" in payload or b"\r" in payload or any(byte > 0x7F for byte in payload):
    fail("Q7 payload is not NUL-free, CR-free canonical ASCII")
if not payload.endswith(b"\n") or payload.count(b"\n") != 1:
    fail("Q7 payload is not compact JSON plus exactly one final LF")
try:
    text = payload.decode("utf-8", errors="strict")
    record = json.loads(
        text,
        object_pairs_hook=ordered_object,
        parse_constant=reject_constant,
    )
except (UnicodeDecodeError, json.JSONDecodeError) as exc:
    fail("Q7 payload is not strict UTF-8 JSON: " + str(exc))
if not isinstance(record, dict):
    fail("Q7 top level is not an object")
canonical = (
    json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )
    + "\n"
).encode("utf-8")
if canonical != payload:
    fail("Q7 payload is not exact canonical sorted ASCII JSON plus LF")
expected_top = {
    "authority",
    "claim_boundary",
    "execution_environment",
    "inputs",
    "pre_activation_observations",
    "qualification",
    "recorded_date_utc",
    "schema",
    "source",
    "status",
    "version",
}
if set(record) != expected_top:
    fail("Q7 top-level key set differs")
if record.get("schema") != (
    "waferqeq.m4-sparse-multicast-run002-preactivation-qualification"
):
    fail("Q7 schema differs")
if type(record.get("version")) is not int or record["version"] != 7:
    fail("Q7 version differs")
if record.get("status") != "compiler-free-run002-preactivation-passed":
    fail("Q7 status differs")
source = record.get("source")
if not isinstance(source, dict) or source.get("governance_commit") != governance:
    fail("Q7 source governance commit differs")
authority = record.get("authority")
expected_authority = {
    "compile_authorized": False,
    "fabric_simulator_execution_authorized": False,
    "materialization_authorized": False,
    "outcome_access_authorized": False,
    "physical_wse3_execution_authorized": False,
    "retained_timing_authorized": False,
}
if (
    not isinstance(authority, dict)
    or set(authority) != set(expected_authority)
    or any(authority[key] is not False for key in expected_authority)
):
    fail("Q7 authority boundary differs")
qualification = record.get("qualification")
if not isinstance(qualification, dict):
    fail("Q7 qualification ledger is not an object")
namespace = qualification.get("qualification_namespace")
if (
    not isinstance(namespace, dict)
    or set(namespace) != {"attempt", "series"}
    or namespace.get("series") != "q7"
    or type(namespace.get("attempt")) is not int
    or namespace.get("attempt") != 11
):
    fail("Q7 qualification namespace differs")
tests = qualification.get("tests")
expected_tests = {"count": 583, "errors": 0, "failures": 0, "skipped": 0}
if not isinstance(tests, dict) or set(tests) != set(expected_tests):
    fail("Q7 test ledger key set differs")
if any(type(tests[key]) is not int for key in expected_tests):
    fail("Q7 test ledger contains a non-integer or boolean value")
if tests != expected_tests:
    fail("Q7 test ledger differs from exact 583-pass qualification")
host_evidence = qualification.get("host_machine_identity_evidence")
expected_host_path = (
    "results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011/"
    "records/host-machine-identity.json"
)
if (
    not isinstance(host_evidence, dict)
    or host_evidence.get("path") != expected_host_path
):
    fail("Q7 host-machine evidence path differs")
try:
    host_control = qualification["container_bind_contract"]["contained_home_mount"][
        "host_home_control"
    ]
except (KeyError, TypeError):
    fail("Q7 contained-home host control is absent")
if not isinstance(host_control, dict) or host_control.get("path") != control:
    fail("Q7 contained-home control path differs")
expected_evidence = (
    "/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011/"
    "results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011"
)
if evidence != expected_evidence:
    fail("driver evidence argument differs from the frozen Q7 namespace")
digest = hashlib.sha256(payload).hexdigest()
encoded = base64.b64encode(payload).decode("ascii")
print("ATTEMPT011_Q7_PAYLOAD_BEGIN")
print("Q7_BYTES=" + str(len(payload)))
print("Q7_SHA256=" + digest)
print("Q7_BASE64=" + encoded)
print("ATTEMPT011_Q7_PAYLOAD_END")
' "${Q4}" "${G14}" "${EVIDENCE}" "${UNBOUND}"
}

# All checks through ATTEMPT011_PREFLIGHT_OK are read-only and occur before the
# first attempt-011 namespace-creating command.
[[ "$(/usr/bin/id -un)" == 'ubuntu' ]] || die 'wrong remote user'
verify_remote_host_identity
HOST_PYTHON="$(/usr/bin/readlink -f -- "${HOST_PYTHON_LINK}")" \
  || die 'could not resolve canonical host Python'
readonly HOST_PYTHON
[[ "${HOST_PYTHON}" == /usr/bin/python3.* ]] \
  || die 'canonical host Python is outside the expected /usr/bin/python3.* family'
HOST_PYTHON_IDENTITY="$(/usr/bin/stat -Lc '%d:%i:%s:%a:%U:%G' -- "${HOST_PYTHON}")" \
  || die 'could not capture canonical host Python metadata identity'
HOST_PYTHON_SHA256="$(/usr/bin/sha256sum -- "${HOST_PYTHON}" | /usr/bin/awk '{print $1}')" \
  || die 'could not capture canonical host Python SHA-256'
readonly HOST_PYTHON_IDENTITY HOST_PYTHON_SHA256
[[ "${HOST_PYTHON_IDENTITY}" =~ ^[0-9]+:[0-9]+:[0-9]+:[0-7]+:[^:]+:[^:]+$ \
    && "${HOST_PYTHON_SHA256}" =~ ^[0-9a-f]{64}$ ]] \
  || die 'canonical host Python identity is malformed'
verify_host_python
verify_utc_window
verify_unlaunched_attempt010_absences
UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE="$(unlaunched_attempt010_absence_digest)" \
  || die 'could not hash unlaunched attempt-010 namespace absences before attempt-011'
readonly UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE
[[ "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" == "${EXPECTED_ATTEMPT010_ABSENCE_SHA256}" ]] \
  || die 'unlaunched attempt-010 exact absence digest differs before first write'
verify_superseded_g13_attempt011_absences
SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE="$(superseded_g13_attempt011_absence_digest)" \
  || die 'could not hash superseded G13 attempt-011 namespace absences before fresh attempt-011'
readonly SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE
[[ "${SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE}" == "${EXPECTED_SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256}" ]] \
  || die 'superseded G13 attempt-011 exact absence digest differs before first write'
assert_absent "${PACKAGE}"
verify_prior_g12_bundle
verify_qualification_absences
verify_preserved_state
verify_preserved_attempt007
verify_preserved_attempt008
PRIOR007_STATE_BEFORE="$(prior007_state_digest)" \
  || die 'could not hash preserved successful attempt-007 state before attempt-011'
readonly PRIOR007_STATE_BEFORE
[[ "${PRIOR007_STATE_BEFORE}" =~ ^[0-9a-f]{64}$ ]] \
  || die 'preserved successful attempt-007 preflight digest is malformed'
PRIOR008_STATE_BEFORE="$(attempt008_state_digest)" \
  || die 'could not hash preserved attempt-008 state before attempt-011'
readonly PRIOR008_STATE_BEFORE
[[ "${PRIOR008_STATE_BEFORE}" =~ ^[0-9a-f]{64}$ ]] \
  || die 'preserved attempt-008 preflight digest is malformed'
FAILED_ATTEMPT009_ABSENCE_BEFORE="$(failed_attempt009_absence_digest)" \
  || die 'could not hash failed attempt-009 namespace absences before attempt-011'
readonly FAILED_ATTEMPT009_ABSENCE_BEFORE
[[ "${FAILED_ATTEMPT009_ABSENCE_BEFORE}" =~ ^[0-9a-f]{64}$ ]] \
  || die 'failed attempt-009 absence digest is malformed'
verify_no_prohibited_processes
PREWRITE_DIAGNOSTIC_FRAME="$(build_prewrite_diagnostic_frame)" \
  || die 'could not construct the attempt-011 prewrite diagnostic frame'
readonly PREWRITE_DIAGNOSTIC_FRAME
mapfile -t PREWRITE_DIAGNOSTIC_LINES <<<"${PREWRITE_DIAGNOSTIC_FRAME}"
[[ "${#PREWRITE_DIAGNOSTIC_LINES[@]}" -eq 6 \
    && "${PREWRITE_DIAGNOSTIC_LINES[0]}" == 'ATTEMPT011_DIAGNOSTIC_BEGIN' \
    && "${PREWRITE_DIAGNOSTIC_LINES[1]}" =~ ^DIAGNOSTIC_BYTES=[1-9][0-9]*$ \
    && "${PREWRITE_DIAGNOSTIC_LINES[2]}" =~ ^DIAGNOSTIC_SHA256=[0-9a-f]{64}$ \
    && "${PREWRITE_DIAGNOSTIC_LINES[3]}" =~ ^BOUNDED_STATE_BASIS_SHA256=[0-9a-f]{64}$ \
    && "${PREWRITE_DIAGNOSTIC_LINES[4]}" =~ ^DIAGNOSTIC_BASE64=[A-Za-z0-9+/]+={0,2}$ \
    && "${PREWRITE_DIAGNOSTIC_LINES[5]}" == 'ATTEMPT011_DIAGNOSTIC_END' ]] \
  || die 'attempt-011 prewrite diagnostic frame grammar differs'
DIAGNOSTIC_PAYLOAD_SHA256="${PREWRITE_DIAGNOSTIC_LINES[2]#DIAGNOSTIC_SHA256=}"
BOUNDED_STATE_BASIS_SHA256="${PREWRITE_DIAGNOSTIC_LINES[3]#BOUNDED_STATE_BASIS_SHA256=}"
readonly DIAGNOSTIC_PAYLOAD_SHA256 BOUNDED_STATE_BASIS_SHA256
/usr/bin/printf '%s\n' "${PREWRITE_DIAGNOSTIC_FRAME}"

# Close the potentially long diagnostic-construction interval before the
# atomic attempt-011 package reservation. These checks are silent on success.
verify_prior_g12_bundle
verify_qualification_absences
verify_preserved_state
verify_preserved_attempt007
verify_preserved_attempt008
[[ "$(prior007_state_digest)" == "${PRIOR007_STATE_BEFORE}" ]] \
  || die 'preserved successful attempt-007 state changed during prewrite diagnostic construction'
[[ "$(attempt008_state_digest)" == "${PRIOR008_STATE_BEFORE}" ]] \
  || die 'preserved attempt-008 state changed during prewrite diagnostic construction'
[[ "$(failed_attempt009_absence_digest)" == "${FAILED_ATTEMPT009_ABSENCE_BEFORE}" ]] \
  || die 'failed attempt-009 namespace absences changed during prewrite diagnostic construction'
verify_remote_host_identity
verify_host_python
verify_unlaunched_attempt010_absences
[[ "$(unlaunched_attempt010_absence_digest)" == "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" \
    && "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" == "${EXPECTED_ATTEMPT010_ABSENCE_SHA256}" ]] \
  || die 'unlaunched attempt-010 absences changed during prewrite diagnostic construction'
verify_superseded_g13_attempt011_absences
[[ "$(superseded_g13_attempt011_absence_digest)" == "${SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE}" \
    && "${SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE}" == "${EXPECTED_SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256}" ]] \
  || die 'superseded G13 attempt-011 absences changed during prewrite diagnostic construction'
assert_absent "${PACKAGE}"
verify_no_prohibited_processes

# No-clobber package transport. A failed extraction remains in place.
builtin printf 'ATTEMPT011_PREFLIGHT_OK package_tar_name=%s package_tar_bytes=%s package_tar_sha256=%s\n' \
  "${PACKAGE_TAR_NAME}" "${PACKAGE_TAR_BYTES}" "${PACKAGE_TAR_SHA256}"
/usr/bin/mkdir -m 700 -- "${PACKAGE}"
assert_real_dir "${PACKAGE}" 700
/usr/bin/base64 --decode <<'__Q7_G14_ATTEMPT011_PACKAGE_TAR_BASE64__' | \
  /usr/bin/tar --extract --directory="${PACKAGE}" --keep-old-files --no-same-owner
__Q7_G14_ATTEMPT011_PACKAGE_TAR_PAYLOAD__
__Q7_G14_ATTEMPT011_PACKAGE_TAR_BASE64__
verify_package
verify_g14_bundle

# Reuse the already-authenticated shared G12 bundle. It is never uploaded,
# created, replaced, copied, truncated, or modified by attempt-011.
verify_prior_g12_bundle

# Reauthenticate all inputs and boundaries before the sole qualifier call.
verify_package
verify_g14_bundle
verify_prior_g12_bundle
verify_qualification_absences
verify_preserved_state
verify_preserved_attempt007
verify_preserved_attempt008
[[ "$(prior007_state_digest)" == "${PRIOR007_STATE_BEFORE}" ]] \
  || die 'preserved successful attempt-007 state changed during transport prelaunch'
[[ "$(attempt008_state_digest)" == "${PRIOR008_STATE_BEFORE}" ]] \
  || die 'preserved attempt-008 state changed during transport prelaunch'
[[ "$(failed_attempt009_absence_digest)" == "${FAILED_ATTEMPT009_ABSENCE_BEFORE}" ]] \
  || die 'failed attempt-009 namespace absences changed during transport prelaunch'
QUALIFIER_INVOCATIONS='0'
[[ "${QUALIFIER_INVOCATIONS}" == '0' ]] || die 'qualifier invocation counter is not fresh'
QUALIFIER_INVOCATIONS='1'
readonly QUALIFIER_INVOCATIONS
verify_remote_host_identity
verify_host_python
verify_unlaunched_attempt010_absences
[[ "$(unlaunched_attempt010_absence_digest)" == "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" \
    && "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" == "${EXPECTED_ATTEMPT010_ABSENCE_SHA256}" ]] \
  || die 'unlaunched attempt-010 absences changed before the sole qualifier call'
verify_superseded_g13_attempt011_absences
[[ "$(superseded_g13_attempt011_absence_digest)" == "${SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE}" \
    && "${SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE}" == "${EXPECTED_SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256}" ]] \
  || die 'superseded G13 attempt-011 absences changed before the sole qualifier call'
verify_no_prohibited_processes
verify_utc_window
/usr/bin/printf 'ATTEMPT011_PRELAUNCH_OK\n'
/usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin \
  /usr/bin/bash --noprofile --norc "${QUALIFIER}" "${BUILDER}" \
  82519565f0c11557bd22d6e6782fc1a1e869bca163d0a04087307068780b5480 117525

[[ "${QUALIFIER_INVOCATIONS}" == '1' ]] || die 'qualifier invocation count differs'
verify_post_success
verify_retained_inventories
verify_post_builder_state
verify_package
verify_g14_bundle
verify_prior_g12_bundle
verify_preserved_state
verify_preserved_attempt007
verify_preserved_attempt008
PRIOR007_STATE_AFTER="$(prior007_state_digest)" \
  || die 'could not hash preserved successful attempt-007 state after attempt-011'
readonly PRIOR007_STATE_AFTER
[[ "${PRIOR007_STATE_AFTER}" == "${PRIOR007_STATE_BEFORE}" ]] \
  || die 'preserved successful attempt-007 state changed during attempt-011'
PRIOR008_STATE_AFTER="$(attempt008_state_digest)" \
  || die 'could not hash preserved attempt-008 state after attempt-011'
readonly PRIOR008_STATE_AFTER
[[ "${PRIOR008_STATE_AFTER}" == "${PRIOR008_STATE_BEFORE}" ]] \
  || die 'preserved attempt-008 package, shared G12 bundle, or downstream-absence state changed during attempt-011'
verify_failed_attempt009_absences
FAILED_ATTEMPT009_ABSENCE_AFTER="$(failed_attempt009_absence_digest)" \
  || die 'could not hash failed attempt-009 namespace absences after attempt-011'
readonly FAILED_ATTEMPT009_ABSENCE_AFTER
[[ "${FAILED_ATTEMPT009_ABSENCE_AFTER}" == "${FAILED_ATTEMPT009_ABSENCE_BEFORE}" ]] \
  || die 'failed attempt-009 namespace absences changed during attempt-011'
verify_unlaunched_attempt010_absences
UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER="$(unlaunched_attempt010_absence_digest)" \
  || die 'could not hash unlaunched attempt-010 namespace absences after attempt-011'
readonly UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER
[[ "${UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER}" == "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" \
    && "${UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER}" == "${EXPECTED_ATTEMPT010_ABSENCE_SHA256}" ]] \
  || die 'unlaunched attempt-010 namespace absences changed during attempt-011'
verify_superseded_g13_attempt011_absences
SUPERSEDED_G13_ATTEMPT011_ABSENCE_AFTER="$(superseded_g13_attempt011_absence_digest)" \
  || die 'could not hash superseded G13 attempt-011 namespace absences after fresh attempt-011'
readonly SUPERSEDED_G13_ATTEMPT011_ABSENCE_AFTER
[[ "${SUPERSEDED_G13_ATTEMPT011_ABSENCE_AFTER}" == "${SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE}" \
    && "${SUPERSEDED_G13_ATTEMPT011_ABSENCE_AFTER}" == "${EXPECTED_SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256}" ]] \
  || die 'superseded G13 attempt-011 namespace absences changed during fresh attempt-011'
verify_superseded_absences
verify_remote_host_identity
verify_host_python
verify_no_prohibited_processes
print_retained_evidence_manifest
BRACKET_COMPLETION_FRAME="$(build_bracket_completion_frame \
  "${DIAGNOSTIC_PAYLOAD_SHA256}" "${BOUNDED_STATE_BASIS_SHA256}")" \
  || die 'could not construct the attempt-011 diagnostic bracket-completion frame'
readonly BRACKET_COMPLETION_FRAME
mapfile -t BRACKET_COMPLETION_LINES <<<"${BRACKET_COMPLETION_FRAME}"
[[ "${#BRACKET_COMPLETION_LINES[@]}" -eq 7 \
    && "${BRACKET_COMPLETION_LINES[0]}" == 'ATTEMPT011_DIAGNOSTIC_BRACKET_COMPLETE_BEGIN' \
    && "${BRACKET_COMPLETION_LINES[1]}" =~ ^COMPLETION_BYTES=[1-9][0-9]*$ \
    && "${BRACKET_COMPLETION_LINES[2]}" =~ ^COMPLETION_SHA256=[0-9a-f]{64}$ \
    && "${BRACKET_COMPLETION_LINES[3]}" == "DIAGNOSTIC_SHA256=${DIAGNOSTIC_PAYLOAD_SHA256}" \
    && "${BRACKET_COMPLETION_LINES[4]}" == "BOUNDED_STATE_BASIS_SHA256=${BOUNDED_STATE_BASIS_SHA256}" \
    && "${BRACKET_COMPLETION_LINES[5]}" =~ ^COMPLETION_BASE64=[A-Za-z0-9+/]+={0,2}$ \
    && "${BRACKET_COMPLETION_LINES[6]}" == 'ATTEMPT011_DIAGNOSTIC_BRACKET_COMPLETE_END' ]] \
  || die 'attempt-011 diagnostic bracket-completion frame grammar differs'
/usr/bin/printf '%s\n' "${BRACKET_COMPLETION_FRAME}"
emit_stable_q7_record
/usr/bin/printf 'ATTEMPT011_QUALIFICATION_COMPLETE\n'
