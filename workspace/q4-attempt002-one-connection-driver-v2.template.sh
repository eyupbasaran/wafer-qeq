set -Eeuo pipefail
umask 077
export LC_ALL=C

readonly EXPECTED_HOST="ip-172-31-47-234"
readonly PACKAGE="/home/ubuntu/wafer-qeq-m4-q4-package-3d3a78f4-attempt-002"
readonly QUALIFIER="${PACKAGE}/m4-run002-q4-qualify-3d3a78f4-attempt-002-v2.sh"
readonly CLOSURE="${PACKAGE}/wafer-qeq-m4-q4-attempt001-failure-closure-v1.json"
readonly CLOSURE_VERIFIER="${PACKAGE}/verify-wafer-qeq-m4-q4-attempt001-failure-closure-v1.py"
readonly BUILDER="/home/ubuntu/wafer-qeq-m4-q4-package-3d3a78f4/m4-run002-q4-build-3d3a78f4-v3.py"
readonly BUNDLE="/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4c644.bundle"
readonly OLD_ROOT="/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4"
readonly OLD_SCRATCH="/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-scratch"
readonly ROOT="/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-attempt-002"
readonly SCRATCH="/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-attempt-002-scratch"
readonly EVIDENCE="${ROOT}/results/m4-run002-q4-preactivation-3d3a78f4"
readonly Q4="${ROOT}/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v2.json"
readonly UNBOUND="/home/ubuntu/waferqeq-q4-unbound-control-3d3a78f4.txt"
readonly RUN002_CLAIM="/home/ubuntu/.waferqeq-m4-v2-run-002.claim"
readonly RUN002_RESULTS="${ROOT}/results/m4-v2-run-002"
readonly G4R="3d3a78f4c6442e4e9c3479360d0d942b81941041"
readonly G4R_TREE="f8d8171bd20cd5cce02a3b2f0a5220d91a86a4bf"
readonly BRANCH_REF="refs/heads/agent/m4-sparse-multicast-v2"
readonly ORIGIN="https://github.com/eyupbasaran/wafer-qeq.git"
readonly EMPTY_SHA="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
readonly ZERO_STATUS_SHA="9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa"

die() {
  /usr/bin/printf 'ATTEMPT002_DRIVER_ERROR: %s\n' "$*" >&2
  exit 97
}

assert_absent() {
  local path="$1"
  if [[ -e "${path}" || -L "${path}" ]]; then
    die "required-absent path exists: ${path}"
  fi
}

assert_real_dir() {
  local path="$1"
  local mode="$2"
  [[ -d "${path}" && ! -L "${path}" ]] || die "not a real directory: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] || die "noncanonical directory: ${path}"
  [[ "$(/usr/bin/stat -c '%a' -- "${path}")" == "${mode}" ]] || die "wrong directory mode: ${path}"
  [[ "$(/usr/bin/stat -c '%U:%G' -- "${path}")" == "ubuntu:ubuntu" ]] || die "wrong directory owner: ${path}"
}

assert_file() {
  local path="$1"
  local mode="$2"
  local bytes="$3"
  local expected_sha="$4"
  local digest
  [[ -f "${path}" && ! -L "${path}" ]] || die "not a regular non-symlink file: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] || die "noncanonical file: ${path}"
  [[ "$(/usr/bin/stat -c '%a' -- "${path}")" == "${mode}" ]] || die "wrong file mode: ${path}"
  [[ "$(/usr/bin/stat -c '%U:%G' -- "${path}")" == "ubuntu:ubuntu" ]] || die "wrong file owner: ${path}"
  [[ "$(/usr/bin/stat -c '%s' -- "${path}")" == "${bytes}" ]] || die "wrong file size: ${path}"
  digest="$(/usr/bin/sha256sum -- "${path}")"
  digest="${digest%% *}"
  [[ "${digest}" == "${expected_sha}" ]] || die "wrong file SHA-256: ${path}"
}

git_ro() {
  /usr/bin/env -i HOME=/home/ubuntu PATH=/usr/bin:/bin LC_ALL=C GIT_OPTIONAL_LOCKS=0 GIT_CONFIG_NOSYSTEM=1 \
    /usr/bin/git -c core.fsmonitor=false -c core.hooksPath=/dev/null "$@"
}

verify_old_attempt() {
  local total dirs regs links
  assert_real_dir "${OLD_ROOT}" 700
  assert_real_dir "${OLD_SCRATCH}" 700
  assert_real_dir "${OLD_SCRATCH}/logs" 700
  [[ "$(git_ro -C "${OLD_ROOT}" rev-parse HEAD)" == "${G4R}" ]] || die "attempt-001 HEAD drift"
  [[ "$(git_ro -C "${OLD_ROOT}" rev-parse 'HEAD^{tree}')" == "${G4R_TREE}" ]] || die "attempt-001 tree drift"
  [[ "$(git_ro -C "${OLD_ROOT}" symbolic-ref --quiet HEAD)" == "${BRANCH_REF}" ]] || die "attempt-001 branch drift"
  [[ "$(git_ro -C "${OLD_ROOT}" config --get remote.origin.url)" == "${ORIGIN}" ]] || die "attempt-001 origin drift"
  [[ -z "$(git_ro -C "${OLD_ROOT}" status --porcelain=v1 --untracked-files=all)" ]] || die "attempt-001 worktree drift"
  total="$(/usr/bin/find "${OLD_SCRATCH}" -mindepth 1 -printf . | /usr/bin/wc -c)"
  dirs="$(/usr/bin/find "${OLD_SCRATCH}" -mindepth 1 -type d -printf . | /usr/bin/wc -c)"
  regs="$(/usr/bin/find "${OLD_SCRATCH}" -mindepth 1 -type f -printf . | /usr/bin/wc -c)"
  links="$(/usr/bin/find "${OLD_SCRATCH}" -mindepth 1 -type l -printf . | /usr/bin/wc -c)"
  [[ "${total}" == 7 && "${dirs}" == 1 && "${regs}" == 6 && "${links}" == 0 ]] || die "attempt-001 scratch inventory drift"
  assert_file "${OLD_SCRATCH}/logs/clone.stdout" 600 0 "${EMPTY_SHA}"
  assert_file "${OLD_SCRATCH}/logs/clone.stderr" 600 60 989aca58c5c5b0f4cdbb0ea1a48b34922a4ecadb8393191c5cc83dfaeff0259d
  assert_file "${OLD_SCRATCH}/logs/clone.exit-status" 600 2 "${ZERO_STATUS_SHA}"
  assert_file "${OLD_SCRATCH}/logs/bundle-verify.stdout" 600 192 16342c34eeae799b786232e2c8ae221db0ce3c6a342fa37a374d84b4c0e8c4d8
  assert_file "${OLD_SCRATCH}/logs/bundle-verify.stderr" 600 58 31d2c4d22cee8fd8f42363b3a10d7128779ac846bd7cd9bf6c17af7f316a5de6
  assert_file "${OLD_SCRATCH}/logs/bundle-verify.exit-status" 600 2 "${ZERO_STATUS_SHA}"
  assert_absent "${OLD_ROOT}/results"
  assert_absent "${OLD_ROOT}/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v2.json"
}

verify_fresh_absences() {
  assert_absent "${ROOT}"
  assert_absent "${SCRATCH}"
  assert_absent "${UNBOUND}"
  assert_absent "${RUN002_CLAIM}"
}

verify_existing_inputs() {
  assert_file "${BUILDER}" 400 61877 c03096e53b5d5ba47fdde74793b6c98b413dff6829b3508e74c4b982f0b57665
  assert_file "${BUNDLE}" 400 3495520 98ae3d3831445264eae038c09e6d8ff5546bdaa0ff1ef6a130f89fe5be85ae19
}

[[ "$(/usr/bin/hostname)" == "${EXPECTED_HOST}" ]] || die "wrong host"
[[ "$(/usr/bin/id -un)" == "ubuntu" ]] || die "wrong user"
assert_absent "${PACKAGE}"
verify_fresh_absences
verify_old_attempt
verify_existing_inputs
/usr/bin/printf 'ATTEMPT002_PREFLIGHT_OK\n'

/usr/bin/mkdir -m 700 -- "${PACKAGE}"
assert_real_dir "${PACKAGE}" 700

/usr/bin/base64 --decode <<'__Q4_ATTEMPT002_TAR_BASE64__' | \
  /usr/bin/tar --extract --directory="${PACKAGE}" --keep-old-files --no-overwrite-dir --no-same-owner --no-same-permissions
__Q4_ATTEMPT002_TAR_PAYLOAD__
__Q4_ATTEMPT002_TAR_BASE64__

/usr/bin/chmod 0400 -- "${QUALIFIER}" "${CLOSURE}" "${CLOSURE_VERIFIER}"
[[ "$(/usr/bin/find "${PACKAGE}" -mindepth 1 -maxdepth 1 -printf . | /usr/bin/wc -c)" == 3 ]] || die "package member count differs"
[[ "$(/usr/bin/find "${PACKAGE}" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == 3 ]] || die "package regular-file count differs"
[[ "$(/usr/bin/find "${PACKAGE}" -mindepth 1 -maxdepth 1 -type l -printf . | /usr/bin/wc -c)" == 0 ]] || die "package contains symlink"
assert_file "${QUALIFIER}" 400 48012 1eb3666d8d0468901abea9aa0595e3bc7a832665847256b4df92cf08c4c19756
assert_file "${CLOSURE}" 400 10395 25c2a08daad3052a1874b8e96ff3b73ff38c825b040c97154894b1a36780671a
assert_file "${CLOSURE_VERIFIER}" 400 4208 6baedbaa351a583a2e93b6e4c779a58d262720b0ed0af3a252b1e3a10754bb5e

verify_fresh_absences
verify_old_attempt
verify_existing_inputs
/usr/bin/printf 'ATTEMPT002_PRELAUNCH_OK\n'

/usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin \
  /usr/bin/bash --noprofile --norc "${QUALIFIER}" "${BUILDER}" \
  c03096e53b5d5ba47fdde74793b6c98b413dff6829b3508e74c4b982f0b57665 61877

[[ -f "${Q4}" && ! -L "${Q4}" ]] || die "Q4 record missing after successful qualifier"
[[ "$(/usr/bin/readlink -f -- "${Q4}")" == "${Q4}" ]] || die "Q4 record is noncanonical"
[[ "$(/usr/bin/stat -c '%a' -- "${Q4}")" == 600 ]] || die "Q4 record mode differs"
assert_absent "${RUN002_CLAIM}"
assert_absent "${RUN002_RESULTS}"
assert_file "${UNBOUND}" 600 37 fc5caf87f2672458ec28f452cee8247ab52abd1235dc365ad22267836ddf646f
verify_old_attempt
/usr/bin/printf 'Q4_RECORD_BYTES=%s\n' "$(/usr/bin/stat -c '%s' -- "${Q4}")"
/usr/bin/sha256sum -- "${Q4}"
/usr/bin/printf 'ATTEMPT002_QUALIFICATION_COMPLETE\n'
