#!/bin/bash

# Materialized locally by replacing the single bundle payload marker below.
# The complete script is submitted once, over one pinned non-interactive SSH
# connection.  It never retries, cleans, or reuses a prior namespace.

set -Eeuo pipefail
set -o noclobber
umask 077

die() {
  /usr/bin/printf 'RUN002_SCIENCE_DRIVER_ERROR: %s\n' "$*" >&2
  exit 1
}

[[ "$#" -eq 0 ]] || die 'remote driver accepts no arguments'
[[ "${IFS}" == $' \t\n' ]] || die 'initial IFS differs'
[[ "${HOME-}" == '/home/ubuntu' ]] || die 'initial HOME differs'
[[ "${USER-}" == 'ubuntu' ]] || die 'initial USER differs'
[[ "${LOGNAME-}" == 'ubuntu' ]] || die 'initial LOGNAME differs'
[[ "${PATH-}" == '/usr/bin:/bin' ]] || die 'initial PATH differs'
[[ -z "$(declare -F | /usr/bin/awk '$3 != "die" {print}')" ]] \
  || die 'imported shell functions are forbidden'

readonly PATH='/usr/bin:/bin'
readonly LC_ALL='C'
readonly LANG='C'
readonly GIT_OPTIONAL_LOCKS='0'
export PATH LC_ALL LANG GIT_OPTIONAL_LOCKS

readonly EXPECTED_PRIVATE_IPV4='172.31.47.234'
readonly EXPECTED_HOSTNAME='ip-172-31-47-234'
readonly EXPECTED_MACHINE_ID_BYTES='33'
readonly EXPECTED_MACHINE_ID_SHA256='b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968'
readonly BRANCH='agent/m4-sparse-multicast-v2'
readonly ACTIVATION_COMMIT='0cd4f62da6f207b18277af65913c65fb2d396487'
readonly ACTIVATION_TREE='ecd2e9deba04e11ef018538f6400523c2d374c5a'
readonly QUALIFICATION_COMMIT='a18a3485c14223382222d5ec99113ce6c3ba4ae4'
readonly QUALIFICATION_TREE='8fb1da40cc98b77750ab1b65984d75d4f14fa330'
readonly GOVERNANCE_COMMIT='dcddfd803a2a4a79b2e5f34eba4057dc243fb36f'
readonly GOVERNANCE_TREE='3880bea4697b3eee88aec33a632a01f5bc4544aa'
readonly RECEIPT_REL='provenance/protocol_freezes/m4_sparse_multicast_run002_activation_repair_v1.json'
readonly RECEIPT_BYTES='10035'
readonly RECEIPT_SHA256='1b8add0aa570e02aa39a919b60687acc0d8eac86da700e83cc760ed3ffda3106'
readonly Q7_REL='provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json'
readonly Q7_BYTES='31640'
readonly Q7_SHA256='ded182fff426f03cbd32cb2a0dffcb0b4c75c452f8955450be062e3834dd124c'
readonly WRAPPER_REL='experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh'
readonly WRAPPER_BYTES='121648'
readonly WRAPPER_SHA256='768f7e2656fca80abcbe29c60c6f921b0a51f9ee598466ce07691b7566673283'
readonly GATE_REL='experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py'
readonly GATE_BYTES='128557'
readonly GATE_SHA256='553d4df909422c6b9099f0ab3121e8e39a09ee3095a2171ac69966a900dcc3e8'

readonly TAG='run002-a2-0cd4f62da6f2-science-v4'
readonly PACKAGE="/home/ubuntu/wafer-qeq-m4-${TAG}-package"
readonly BUNDLE="${PACKAGE}/wafer-qeq-m4-a2-0cd4f62da6f2.bundle"
readonly BUNDLE_BYTES='3715914'
readonly BUNDLE_SHA256='4732de605fbab2833b1f503f05803117d472f627b481900d4853106f93ad9c57'
readonly ROOT="/home/ubuntu/wafer-qeq-m4-${TAG}"
readonly SCRATCH="/home/ubuntu/wafer-qeq-m4-${TAG}-scratch"
readonly TERMINAL_ARCHIVE="/home/ubuntu/wafer-qeq-m4-${TAG}-terminal-evidence.tar.gz"
readonly TERMINAL_ARCHIVE_FALLBACK="/home/ubuntu/wafer-qeq-m4-${TAG}-terminal-evidence-fallback.tar.gz"
readonly CAMPAIGN="${ROOT}/results/m4-v2-run-002"
readonly CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-002.claim'
readonly SIMULATOR_LOCK='/tmp/waferqeq-wse3-fabric-simulator.lock'
readonly RUN001_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-001.claim'
readonly RUN001_ARCHIVE='/home/ubuntu/wafer-qeq-m4-run-001-compile-failure-478a8079.tar'
readonly RUN001_ARCHIVE_BYTES='133120'
readonly RUN001_ARCHIVE_SHA256='e2ca2fe06d25cd78f8f3a507749c82eed14a72b4bdb7b6c34ba478dcbcc813c3'
readonly SDK_SIF='/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
readonly SDK_SIF_SHA256='4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'

readonly ATTEMPT011_PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-011'
readonly ATTEMPT011_ROOT='/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011'
readonly ATTEMPT011_EVIDENCE="${ATTEMPT011_ROOT}/results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011"
readonly ATTEMPT011_SCRATCH='/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011-scratch'
readonly ATTEMPT011_CONTROL='/home/ubuntu/waferqeq-q7-unbound-control-dcddfd803a2a-attempt-011.txt'
readonly ATTEMPT012_PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-012'
readonly ATTEMPT012_ROOT='/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-012'
readonly ATTEMPT012_SCRATCH='/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-012-scratch'
readonly ATTEMPT012_CONTROL='/home/ubuntu/waferqeq-q7-unbound-control-dcddfd803a2a-attempt-012.txt'
readonly ATTEMPT012_Q7="${ATTEMPT012_ROOT}/${Q7_REL}"
readonly ATTEMPT012_RESULTS="${ATTEMPT012_ROOT}/results/m4-v2-run-002"
readonly CANONICAL_OLD_RESULTS='/home/ubuntu/wafer-qeq-m4/results/m4-v2-run-002'
readonly FAILED_TAG='run002-a2-0cd4f62da6f2-science-v1'
readonly FAILED_PACKAGE="/home/ubuntu/wafer-qeq-m4-${FAILED_TAG}-package"
readonly FAILED_BUNDLE="${FAILED_PACKAGE}/wafer-qeq-m4-a2-0cd4f62da6f2.bundle"
readonly FAILED_ROOT="/home/ubuntu/wafer-qeq-m4-${FAILED_TAG}"
readonly FAILED_SCRATCH="/home/ubuntu/wafer-qeq-m4-${FAILED_TAG}-scratch"
readonly FAILED_ARCHIVE="/home/ubuntu/wafer-qeq-m4-${FAILED_TAG}-terminal-evidence.tar.gz"
readonly FAILED_FALLBACK_ARCHIVE="/home/ubuntu/wafer-qeq-m4-${FAILED_TAG}-terminal-evidence-fallback.tar.gz"
readonly FAILED_CAMPAIGN="${FAILED_ROOT}/results/m4-v2-run-002"
readonly FAILED_DATASET="${FAILED_ROOT}/data/generated/lammps-reaxff-cho105-exact-v1"
readonly FAILED_ARCHIVE_BYTES='4383'
readonly FAILED_ARCHIVE_SHA256='dd06bdf9061b3dd5c6dd543e7f8bca64cc315290e2c22ac80fed547b30b21005'
readonly DATASET_REL='data/generated/lammps-reaxff-cho105-exact-v1'
readonly FAILURE_CLOSURE_BYTES='4128'
readonly FAILURE_CLOSURE_SHA256='ccd2c9219af35916908d5fdc2020709cc4b2910b73bc565017accdf0b08bc284'
readonly MANUAL_AUTHORIZATION_BYTES='1418'
readonly MANUAL_AUTHORIZATION_SHA256='c702f7e94180fc6cb2d1338a47873cf6a3b71c6a77ef03cf2268c513668b3c41'
readonly ATTEMPT002_TAG='run002-a2-0cd4f62da6f2-science-v2'
readonly ATTEMPT002_PACKAGE="/home/ubuntu/wafer-qeq-m4-${ATTEMPT002_TAG}-package"
readonly ATTEMPT002_BUNDLE="${ATTEMPT002_PACKAGE}/wafer-qeq-m4-a2-0cd4f62da6f2.bundle"
readonly ATTEMPT002_ROOT="/home/ubuntu/wafer-qeq-m4-${ATTEMPT002_TAG}"
readonly ATTEMPT002_SCRATCH="/home/ubuntu/wafer-qeq-m4-${ATTEMPT002_TAG}-scratch"
readonly ATTEMPT002_ARCHIVE="/home/ubuntu/wafer-qeq-m4-${ATTEMPT002_TAG}-terminal-evidence.tar.gz"
readonly ATTEMPT002_FALLBACK_ARCHIVE="/home/ubuntu/wafer-qeq-m4-${ATTEMPT002_TAG}-terminal-evidence-fallback.tar.gz"
readonly ATTEMPT002_CAMPAIGN="${ATTEMPT002_ROOT}/results/m4-v2-run-002"
readonly ATTEMPT002_DATASET="${ATTEMPT002_ROOT}/data/generated/lammps-reaxff-cho105-exact-v1"
readonly ATTEMPT002_GATE_E="${ATTEMPT002_ROOT}/evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
readonly ATTEMPT002_ARCHIVE_BYTES='7089'
readonly ATTEMPT002_ARCHIVE_SHA256='9f7f862270ca71759faba7b4ce9084d9929cc2c31ea0e91700cd59324d1e0a16'
readonly ATTEMPT002_CLOSURE_BYTES='5287'
readonly ATTEMPT002_CLOSURE_SHA256='eeab9c2a773b02e76815b6487a88ba0a4113a66a0aaf140dab667f95abf9ca32'
readonly ATTEMPT004_AUTHORIZATION_BYTES='10554'
readonly ATTEMPT004_AUTHORIZATION_SHA256='cc9f5b0c178097f4f62d84ee169b2f7d80c5dd966bd9f9e9ddedc6a708c105db'
readonly GATE_E_REL='evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz'
readonly GATE_E_BYTES='30082067'
readonly GATE_E_SHA256='d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f'
readonly ATTEMPT003_TAG='run002-a2-0cd4f62da6f2-science-v3'
readonly ATTEMPT003_PACKAGE="/home/ubuntu/wafer-qeq-m4-${ATTEMPT003_TAG}-package"
readonly ATTEMPT003_BUNDLE="${ATTEMPT003_PACKAGE}/wafer-qeq-m4-a2-0cd4f62da6f2.bundle"
readonly ATTEMPT003_ROOT="/home/ubuntu/wafer-qeq-m4-${ATTEMPT003_TAG}"
readonly ATTEMPT003_SCRATCH="/home/ubuntu/wafer-qeq-m4-${ATTEMPT003_TAG}-scratch"
readonly ATTEMPT003_ARCHIVE="/home/ubuntu/wafer-qeq-m4-${ATTEMPT003_TAG}-terminal-evidence.tar.gz"
readonly ATTEMPT003_FALLBACK_ARCHIVE="/home/ubuntu/wafer-qeq-m4-${ATTEMPT003_TAG}-terminal-evidence-fallback.tar.gz"
readonly ATTEMPT003_CAMPAIGN="${ATTEMPT003_ROOT}/results/m4-v2-run-002"
readonly ATTEMPT003_DATASET="${ATTEMPT003_ROOT}/data/generated/lammps-reaxff-cho105-exact-v1"
readonly ATTEMPT003_GATE_E="${ATTEMPT003_ROOT}/${GATE_E_REL}"
readonly ATTEMPT003_AUTHORIZATION_BYTES='4965'
readonly ATTEMPT003_AUTHORIZATION_SHA256='b45fed031c1d52f328ca03314fc4e83ce9dbc9a7bcbfaecf90638acf71605804'
readonly ATTEMPT003_CLOSURE_BYTES='10929'
readonly ATTEMPT003_CLOSURE_SHA256='d16bc008f20e198c7d1f8e6d5bbe8e1764e95c1eb6044da6fd2e9a3d359a6e54'
readonly LEGACY_STATE_EXPECTED='e0d9842bda860292d5e023cfbafa0f74e4a435bd9ddf03a2e6b4e7d8f3764867'

assert_absent() {
  local path="$1"
  [[ ! -e "${path}" && ! -L "${path}" ]] || die "expected absent path exists: ${path}"
}

assert_file_identity() {
  local path="$1" expected_bytes="$2" expected_sha="$3" observed
  [[ -f "${path}" && ! -L "${path}" ]] || die "not a regular non-symlink: ${path}"
  [[ "$(/usr/bin/readlink -f -- "${path}")" == "${path}" ]] \
    || die "file is not canonical: ${path}"
  observed="$(/usr/bin/stat -Lc '%h:%s' -- "${path}")" || die "could not stat: ${path}"
  [[ "${observed}" == "1:${expected_bytes}" ]] || die "file metadata differs: ${path}"
  [[ "$(/usr/bin/sha256sum -- "${path}" | /usr/bin/awk '{print $1}')" == "${expected_sha}" ]] \
    || die "file SHA-256 differs: ${path}"
}

assert_old_package_shape() {
  local package="$1" qualifier="$2" qualifier_sha="$3" builder="$4" builder_sha="$5"
  [[ -d "${package}" && ! -L "${package}" ]] || die "old package missing: ${package}"
  [[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${package}")" == '700:ubuntu:ubuntu' ]] \
    || die "old package metadata differs: ${package}"
  [[ "$(/usr/bin/find "${package}" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '17' ]] \
    || die "old package file count differs: ${package}"
  [[ "$(/usr/bin/find "${package}" -mindepth 1 -maxdepth 1 \( -type l -o -type f ! -links 1 \) -printf . | /usr/bin/wc -c)" == '0' ]] \
    || die "old package link contract differs: ${package}"
  assert_file_identity "${package}/${qualifier}" '205826' "${qualifier_sha}"
  assert_file_identity "${package}/${builder}" '117525' "${builder_sha}"
  assert_file_identity "${package}/wafer-qeq-m4-g14-dcddfd803a2a.bundle" \
    '3698059' '8fdda32a892dfd06c0f888cc1b852b6cd8506949d509f073d31c2623c21aabf3'
}

state_digest() {
  "${HOST_PYTHON}" -I -B - "$@" <<'__RUN002_STATE_DIGEST_PY__'
import hashlib, os, stat, sys
h = hashlib.sha256()
for root_arg in sys.argv[1:]:
    root = os.path.abspath(root_arg)
    if not os.path.lexists(root):
        raise SystemExit(f"state path absent: {root}")
    paths = [root]
    if os.path.isdir(root) and not os.path.islink(root):
        for current, dirs, files in os.walk(root, topdown=True, followlinks=False):
            dirs.sort(); files.sort()
            paths.extend(os.path.join(current, name) for name in dirs)
            paths.extend(os.path.join(current, name) for name in files)
    for path in sorted(set(paths)):
        before = os.lstat(path)
        rel = path.encode("utf-8", "surrogateescape")
        kind = b"L" if stat.S_ISLNK(before.st_mode) else b"F" if stat.S_ISREG(before.st_mode) else b"D" if stat.S_ISDIR(before.st_mode) else b"O"
        h.update(kind + b"\0" + rel + b"\0")
        h.update(f"{stat.S_IMODE(before.st_mode)}:{before.st_uid}:{before.st_gid}:{before.st_nlink}:{before.st_size}:{before.st_mtime_ns}:{before.st_ctime_ns}".encode() + b"\0")
        if kind == b"F":
            with open(path, "rb", buffering=0) as handle:
                while True:
                    block = handle.read(1024 * 1024)
                    if not block: break
                    h.update(block)
            after = os.lstat(path)
            if (before.st_dev, before.st_ino, before.st_mode, before.st_nlink, before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (after.st_dev, after.st_ino, after.st_mode, after.st_nlink, after.st_size, after.st_mtime_ns, after.st_ctime_ns):
                raise SystemExit(f"state file changed while read: {path}")
        elif kind == b"L":
            h.update(os.readlink(path).encode("utf-8", "surrogateescape"))
print(h.hexdigest())
__RUN002_STATE_DIGEST_PY__
}

process_census() {
  /usr/bin/ps -eo pid=,ppid=,args= --sort=pid
}

assert_census_clear() {
  local census="$1" line pid ppid args
  while IFS= read -r line; do
    [[ "${line}" =~ ^[[:space:]]*([0-9]+)[[:space:]]+([0-9]+)[[:space:]]+(.*)$ ]] || continue
    pid="${BASH_REMATCH[1]}"; ppid="${BASH_REMATCH[2]}"; args="${BASH_REMATCH[3]}"
    [[ "${pid}" == "${BASHPID}" || "${pid}" == "$$" || "${pid}" == "${PPID}" ]] && continue
    case "${args}" in
      *commands_m4_sparse_multicast_run002.sh*|*commands_m4_sparse_multicast.sh*|*m4_run002_activation_gate.py*|*m4_sparse_multicast_runner.py*|*m4-run002-q7-qualify*|*m4-run002-q7-build*|*/cslc*|*/cs_python*|*sdk_debug_shell*|*cerebras*sif*|*fabric*simulator*|*apptainer*)
        /usr/bin/printf 'RUN002_CENSUS_CONFLICT: pid=%s ppid=%s args=%s\n' \
          "${pid}" "${ppid}" "${args}" >&2
        return 1 ;;
    esac
  done <<<"${census}"
}

verify_host() {
  local addresses matches now
  [[ "$(/usr/bin/id -un)" == 'ubuntu' ]] || die 'remote user differs'
  [[ "$(/usr/bin/hostname)" == "${EXPECTED_HOSTNAME}" ]] || die 'remote hostname differs'
  addresses="$(/usr/bin/hostname -I)" || die 'could not inspect interface addresses'
  matches="$(/usr/bin/printf '%s\n' "${addresses}" | /usr/bin/awk -v x="${EXPECTED_PRIVATE_IPV4}" '{for(i=1;i<=NF;i++)if($i==x)n++}END{print n+0}')"
  [[ "${matches}" == '1' ]] || die 'private IPv4 is not present exactly once'
  [[ "$(/usr/bin/wc -c </etc/machine-id | /usr/bin/awk '{print $1}')" == "${EXPECTED_MACHINE_ID_BYTES}" ]] \
    || die 'machine-id byte length differs'
  [[ "$(/usr/bin/sha256sum /etc/machine-id | /usr/bin/awk '{print $1}')" == "${EXPECTED_MACHINE_ID_SHA256}" ]] \
    || die 'machine-id SHA-256 differs'
  now="$(/usr/bin/date -u '+%Y-%m-%dT%H:%M:%SZ')" || die 'could not read UTC'
  [[ "${now}" =~ ^2026-09-(0[2-4])T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$ ]] \
    || die "UTC outside authorized September 2-4 window: ${now}"
  /usr/bin/printf '%s\n' "${now}"
}

# All operations through the final census below are read-only on the VM.
PREFLIGHT_UTC="$(verify_host)" || die 'host verification failed'
readonly PREFLIGHT_UTC
HOST_PYTHON="$(/usr/bin/readlink -f -- /usr/bin/python3)" || die 'could not resolve host Python'
readonly HOST_PYTHON
[[ "${HOST_PYTHON}" == /usr/bin/python3.* && -f "${HOST_PYTHON}" && ! -L "${HOST_PYTHON}" && -x "${HOST_PYTHON}" ]] \
  || die 'host Python identity is unsafe'
HOST_PYTHON_IDENTITY="$(/usr/bin/stat -Lc '%d:%i:%s:%a:%U:%G' -- "${HOST_PYTHON}")" || die 'could not stat host Python'
HOST_PYTHON_SHA256="$(/usr/bin/sha256sum -- "${HOST_PYTHON}" | /usr/bin/awk '{print $1}')" || die 'could not hash host Python'
readonly HOST_PYTHON_IDENTITY HOST_PYTHON_SHA256

LEGACY_STATE_ENTRY="$(state_digest "${ATTEMPT011_PACKAGE}" "${ATTEMPT012_PACKAGE}" "${ATTEMPT012_ROOT}" "${ATTEMPT012_SCRATCH}" "${ATTEMPT012_CONTROL}" "${FAILED_PACKAGE}" "${FAILED_ROOT}" "${FAILED_SCRATCH}" "${FAILED_ARCHIVE}" "${ATTEMPT002_PACKAGE}" "${ATTEMPT002_ROOT}" "${ATTEMPT002_SCRATCH}" "${ATTEMPT002_ARCHIVE}")" || die 'could not fingerprint legacy state at entry'
readonly LEGACY_STATE_ENTRY
[[ "${LEGACY_STATE_ENTRY}" == "${LEGACY_STATE_EXPECTED}" ]] || die 'legacy state differs from attempt003 preflight observation'
PRIOR_STATE_ENTRY="$(state_digest "${ATTEMPT011_PACKAGE}" "${ATTEMPT012_PACKAGE}" "${ATTEMPT012_ROOT}" "${ATTEMPT012_SCRATCH}" "${ATTEMPT012_CONTROL}" "${FAILED_PACKAGE}" "${FAILED_ROOT}" "${FAILED_SCRATCH}" "${FAILED_ARCHIVE}" "${ATTEMPT002_PACKAGE}" "${ATTEMPT002_ROOT}" "${ATTEMPT002_SCRATCH}" "${ATTEMPT002_ARCHIVE}" "${ATTEMPT003_PACKAGE}" "${ATTEMPT003_ROOT}" "${ATTEMPT003_SCRATCH}")" || die 'could not fingerprint full prior state at entry'
readonly PRIOR_STATE_ENTRY
[[ "${PRIOR_STATE_ENTRY}" =~ ^[0-9a-f]{64}$ ]] || die 'full prior-state entry digest is malformed'

assert_old_package_shape "${ATTEMPT011_PACKAGE}" \
  'm4-run002-q7-qualify-dcddfd803a2a-attempt-011-v8.sh' \
  '6bec9833bc603c7f7d22a66bb73bd6e9a7ea7c62dadce176ca01edce761b186d' \
  'm4-run002-q7-build-dcddfd803a2a-v7.py' \
  '82519565f0c11557bd22d6e6782fc1a1e869bca163d0a04087307068780b5480'
for path in "${ATTEMPT011_ROOT}" "${ATTEMPT011_EVIDENCE}" "${ATTEMPT011_SCRATCH}" "${ATTEMPT011_CONTROL}"; do
  assert_absent "${path}"
done
assert_old_package_shape "${ATTEMPT012_PACKAGE}" \
  'm4-run002-q7-qualify-dcddfd803a2a-attempt-012-v2.sh' \
  '9754720086e8ddd0ee203b325d9c5073585a18c94e045ced5c3ff6cc0b980246' \
  'm4-run002-q7-build-dcddfd803a2a-v8.py' \
  '5868c21f3372512cd8704e1df3e6809dc24b18ae5e31ead120b83d7b5f1e6c3d'
[[ -d "${ATTEMPT012_ROOT}" && ! -L "${ATTEMPT012_ROOT}" ]] || die 'Attempt012 root is missing'
[[ "$(/usr/bin/git -C "${ATTEMPT012_ROOT}" rev-parse HEAD)" == "${GOVERNANCE_COMMIT}" ]] || die 'Attempt012 HEAD differs'
[[ "$(/usr/bin/git -C "${ATTEMPT012_ROOT}" show -s --format=%T HEAD)" == "${GOVERNANCE_TREE}" ]] || die 'Attempt012 tree differs'
[[ "$(/usr/bin/git -C "${ATTEMPT012_ROOT}" branch --show-current)" == "${BRANCH}" ]] || die 'Attempt012 branch differs'
/usr/bin/git -C "${ATTEMPT012_ROOT}" diff --quiet || die 'Attempt012 tracked worktree differs'
/usr/bin/git -C "${ATTEMPT012_ROOT}" diff --cached --quiet || die 'Attempt012 index differs'
[[ "$(/usr/bin/git -C "${ATTEMPT012_ROOT}" status --porcelain --untracked-files=all)" == "?? ${Q7_REL}" ]] \
  || die 'Attempt012 sole-untracked-Q7 contract differs'
assert_file_identity "${ATTEMPT012_Q7}" "${Q7_BYTES}" "${Q7_SHA256}"
[[ -d "${ATTEMPT012_SCRATCH}" && ! -L "${ATTEMPT012_SCRATCH}" ]] || die 'Attempt012 scratch is missing'
[[ -f "${ATTEMPT012_CONTROL}" && ! -L "${ATTEMPT012_CONTROL}" ]] || die 'Attempt012 control is missing'
assert_absent "${ATTEMPT012_RESULTS}"

[[ -d "${FAILED_PACKAGE}" && ! -L "${FAILED_PACKAGE}" ]] || die 'failed attempt-001 package is missing'
[[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${FAILED_PACKAGE}")" == '700:ubuntu:ubuntu' ]] || die 'failed attempt-001 package metadata differs'
assert_file_identity "${FAILED_BUNDLE}" "${BUNDLE_BYTES}" "${BUNDLE_SHA256}"
[[ -d "${FAILED_ROOT}" && ! -L "${FAILED_ROOT}" ]] || die 'failed attempt-001 root is missing'
[[ "$(/usr/bin/git -C "${FAILED_ROOT}" rev-parse HEAD)" == "${ACTIVATION_COMMIT}" ]] || die 'failed attempt-001 HEAD differs'
[[ "$(/usr/bin/git -C "${FAILED_ROOT}" show -s --format=%T HEAD)" == "${ACTIVATION_TREE}" ]] || die 'failed attempt-001 tree differs'
[[ "$(/usr/bin/git -C "${FAILED_ROOT}" branch --show-current)" == "${BRANCH}" ]] || die 'failed attempt-001 branch differs'
/usr/bin/git -C "${FAILED_ROOT}" diff --quiet || die 'failed attempt-001 tracked worktree differs'
/usr/bin/git -C "${FAILED_ROOT}" diff --cached --quiet || die 'failed attempt-001 index differs'
[[ -z "$(/usr/bin/git -C "${FAILED_ROOT}" status --porcelain --untracked-files=all)" ]] || die 'failed attempt-001 checkout is dirty'
[[ -d "${FAILED_SCRATCH}" && ! -L "${FAILED_SCRATCH}" ]] || die 'failed attempt-001 scratch is missing'
assert_file_identity "${FAILED_ARCHIVE}" "${FAILED_ARCHIVE_BYTES}" "${FAILED_ARCHIVE_SHA256}"
assert_absent "${FAILED_FALLBACK_ARCHIVE}"
assert_absent "${FAILED_CAMPAIGN}"
assert_absent "${FAILED_DATASET}"
[[ -d "${ATTEMPT002_PACKAGE}" && ! -L "${ATTEMPT002_PACKAGE}" ]] || die 'failed attempt-002 package is missing'
[[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${ATTEMPT002_PACKAGE}")" == '700:ubuntu:ubuntu' ]] || die 'failed attempt-002 package metadata differs'
assert_file_identity "${ATTEMPT002_BUNDLE}" "${BUNDLE_BYTES}" "${BUNDLE_SHA256}"
[[ -d "${ATTEMPT002_ROOT}" && ! -L "${ATTEMPT002_ROOT}" ]] || die 'failed attempt-002 root is missing'
[[ "$(/usr/bin/git -C "${ATTEMPT002_ROOT}" rev-parse HEAD)" == "${ACTIVATION_COMMIT}" ]] || die 'failed attempt-002 HEAD differs'
[[ "$(/usr/bin/git -C "${ATTEMPT002_ROOT}" show -s --format=%T HEAD)" == "${ACTIVATION_TREE}" ]] || die 'failed attempt-002 tree differs'
[[ "$(/usr/bin/git -C "${ATTEMPT002_ROOT}" branch --show-current)" == "${BRANCH}" ]] || die 'failed attempt-002 branch differs'
/usr/bin/git -C "${ATTEMPT002_ROOT}" diff --quiet || die 'failed attempt-002 tracked worktree differs'
/usr/bin/git -C "${ATTEMPT002_ROOT}" diff --cached --quiet || die 'failed attempt-002 index differs'
[[ -z "$(/usr/bin/git -C "${ATTEMPT002_ROOT}" status --porcelain --untracked-files=all)" ]] || die 'failed attempt-002 checkout is dirty'
[[ -d "${ATTEMPT002_SCRATCH}" && ! -L "${ATTEMPT002_SCRATCH}" ]] || die 'failed attempt-002 scratch is missing'
assert_file_identity "${ATTEMPT002_ARCHIVE}" "${ATTEMPT002_ARCHIVE_BYTES}" "${ATTEMPT002_ARCHIVE_SHA256}"
assert_absent "${ATTEMPT002_FALLBACK_ARCHIVE}"
assert_absent "${ATTEMPT002_CAMPAIGN}"
[[ -d "${ATTEMPT002_DATASET}" && ! -L "${ATTEMPT002_DATASET}" ]] || die 'failed attempt-002 dataset is missing'
assert_file_identity "${ATTEMPT002_DATASET}/arrays.npz" '1485578' '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83'
assert_file_identity "${ATTEMPT002_DATASET}/manifest.json" '7098' '2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b'
assert_file_identity "${ATTEMPT002_DATASET}/source-evidence.npz" '1746382' '9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74'
assert_absent "${ATTEMPT002_GATE_E}"
[[ -d "${ATTEMPT003_PACKAGE}" && ! -L "${ATTEMPT003_PACKAGE}" ]] || die 'attempt003 package is missing or unsafe'
[[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${ATTEMPT003_PACKAGE}")" == '700:ubuntu:ubuntu' ]] || die 'attempt003 package metadata differs'
[[ "$(/usr/bin/find "${ATTEMPT003_PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f:%y
' | /usr/bin/sort)" == 'wafer-qeq-m4-a2-0cd4f62da6f2.bundle:f' ]] || die 'attempt003 package inventory differs'
assert_file_identity "${ATTEMPT003_BUNDLE}" "${BUNDLE_BYTES}" "${BUNDLE_SHA256}"
[[ "$(/usr/bin/stat -Lc '%a:%U:%G:%h' -- "${ATTEMPT003_BUNDLE}")" == '400:ubuntu:ubuntu:1' ]] || die 'attempt003 bundle metadata differs'
[[ -d "${ATTEMPT003_ROOT}" && ! -L "${ATTEMPT003_ROOT}" ]] || die 'attempt003 root is missing or unsafe'
[[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${ATTEMPT003_ROOT}")" == '700:ubuntu:ubuntu' ]] || die 'attempt003 root metadata differs'
[[ "$(/usr/bin/git -C "${ATTEMPT003_ROOT}" rev-parse HEAD)" == "${ACTIVATION_COMMIT}" ]] || die 'attempt003 HEAD differs'
[[ "$(/usr/bin/git -C "${ATTEMPT003_ROOT}" show -s --format=%T HEAD)" == "${ACTIVATION_TREE}" ]] || die 'attempt003 tree differs'
[[ "$(/usr/bin/git -C "${ATTEMPT003_ROOT}" branch --show-current)" == "${BRANCH}" ]] || die 'attempt003 branch differs'
/usr/bin/git -C "${ATTEMPT003_ROOT}" diff --quiet || die 'attempt003 tracked worktree differs'
/usr/bin/git -C "${ATTEMPT003_ROOT}" diff --cached --quiet || die 'attempt003 index differs'
[[ -z "$(/usr/bin/git -C "${ATTEMPT003_ROOT}" status --porcelain --untracked-files=all)" ]] || die 'attempt003 checkout is dirty'
[[ "$(/usr/bin/git -C "${ATTEMPT003_ROOT}" ls-files --others --ignored --exclude-standard)" == $'data/generated/lammps-reaxff-cho105-exact-v1/arrays.npz
data/generated/lammps-reaxff-cho105-exact-v1/manifest.json
data/generated/lammps-reaxff-cho105-exact-v1/source-evidence.npz
evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz' ]] || die 'attempt003 ignored external-file inventory differs'
[[ -d "${ATTEMPT003_DATASET}" && ! -L "${ATTEMPT003_DATASET}" ]] || die 'attempt003 dataset is missing or unsafe'
for prior_dir in "${ATTEMPT003_ROOT}/data" "${ATTEMPT003_ROOT}/data/generated" "${ATTEMPT003_DATASET}" "${ATTEMPT003_ROOT}/evidence/gate-e" "${ATTEMPT003_ROOT}/evidence/gate-e/campaign-v4"; do
  [[ -d "${prior_dir}" && ! -L "${prior_dir}" ]] || die 'attempt003 installed-payload directory is missing or unsafe'
  [[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${prior_dir}")" == '700:ubuntu:ubuntu' ]] || die 'attempt003 installed-payload directory metadata differs'
done
[[ "$(/usr/bin/find "${ATTEMPT003_DATASET}" -mindepth 1 -maxdepth 1 -printf '%f:%y
' | /usr/bin/sort)" == $'arrays.npz:f
manifest.json:f
source-evidence.npz:f' ]] || die 'attempt003 dataset inventory differs'
assert_file_identity "${ATTEMPT003_DATASET}/arrays.npz" '1485578' '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83'
assert_file_identity "${ATTEMPT003_DATASET}/manifest.json" '7098' '2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b'
assert_file_identity "${ATTEMPT003_DATASET}/source-evidence.npz" '1746382' '9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74'
for dataset_name in arrays.npz manifest.json source-evidence.npz; do
  [[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${ATTEMPT003_DATASET}/${dataset_name}")" == '400:ubuntu:ubuntu' ]] || die 'attempt003 dataset metadata differs'
done
[[ "$(/usr/bin/find "${ATTEMPT003_ROOT}/evidence/gate-e" -mindepth 1 -printf '%P:%y
' | /usr/bin/sort)" == $'campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz:f
campaign-v4:d' ]] || die 'attempt003 Gate-E inventory differs'
assert_file_identity "${ATTEMPT003_GATE_E}" "${GATE_E_BYTES}" "${GATE_E_SHA256}"
[[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${ATTEMPT003_GATE_E}")" == '400:ubuntu:ubuntu' ]] || die 'attempt003 Gate-E metadata differs'
ATTEMPT003_GATE_E_AUDIT="$("${HOST_PYTHON}" -I -B - "${ATTEMPT003_GATE_E}" <<'__RUN002_ATTEMPT003_GATE_E_READONLY_AUDIT_PY__'
import hashlib,pathlib,re,stat,sys,tarfile
p=pathlib.Path(sys.argv[1]); before=p.lstat()
if not stat.S_ISREG(before.st_mode) or stat.S_ISLNK(before.st_mode) or before.st_nlink != 1: raise SystemExit('unsafe Gate-E archive')
names=set(); files={}; directories=0
with tarfile.open(p,'r:gz') as archive:
    for member in archive.getmembers():
        name=member.name; parts=pathlib.PurePosixPath(name).parts
        if name.startswith('/') or '..' in parts or name in names or not parts or parts[0]!='m3-geometry-batching-campaign-v4': raise SystemExit('unsafe Gate-E member')
        names.add(name)
        if member.isdir(): directories+=1
        elif member.isfile():
            stream=archive.extractfile(member)
            if stream is None: raise SystemExit('unreadable Gate-E member')
            data=stream.read()
            if len(data)!=member.size: raise SystemExit('short Gate-E member')
            files[name]=data
        else: raise SystemExit('Gate-E link or exotic member')
if (len(names),len(files),directories)!=(1676,1366,310): raise SystemExit('Gate-E member counts differ')
manifest_name='m3-geometry-batching-campaign-v4/ARTIFACTS.sha256'; manifest=files[manifest_name].decode('utf-8'); expected={}
for line in manifest.splitlines():
    match=re.fullmatch(r'([0-9a-f]{64})  \./(.+)',line)
    if match is None: raise SystemExit('Gate-E ARTIFACTS line differs')
    sha,rel=match.groups(); full='m3-geometry-batching-campaign-v4/'+rel
    if full in expected or full==manifest_name: raise SystemExit('Gate-E ARTIFACTS path differs')
    expected[full]=sha
if set(expected)!=set(files)-{manifest_name}: raise SystemExit('Gate-E ARTIFACTS/file set differs')
for name,sha in expected.items():
    if hashlib.sha256(files[name]).hexdigest()!=sha: raise SystemExit('Gate-E ARTIFACTS digest differs')
after=p.lstat()
if (before.st_dev,before.st_ino,before.st_mode,before.st_nlink,before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_dev,after.st_ino,after.st_mode,after.st_nlink,after.st_size,after.st_mtime_ns,after.st_ctime_ns): raise SystemExit('Gate-E archive changed while audited')
print('gate_e_tar_audit=pass members=1676 files=1366 directories=310 artifacts=1365')
__RUN002_ATTEMPT003_GATE_E_READONLY_AUDIT_PY__
)" || die 'attempt003 Gate-E read-only tar audit failed'
readonly ATTEMPT003_GATE_E_AUDIT
[[ "${ATTEMPT003_GATE_E_AUDIT}" == 'gate_e_tar_audit=pass members=1676 files=1366 directories=310 artifacts=1365' ]] || die 'attempt003 Gate-E audit output differs'
[[ -d "${ATTEMPT003_SCRATCH}" && ! -L "${ATTEMPT003_SCRATCH}" ]] || die 'attempt003 scratch is missing or unsafe'
[[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${ATTEMPT003_SCRATCH}")" == '700:ubuntu:ubuntu' ]] || die 'attempt003 scratch metadata differs'
[[ "$(/usr/bin/find "${ATTEMPT003_SCRATCH}" -mindepth 1 -maxdepth 1 -printf '%f:%y
' | /usr/bin/sort)" == $'attempt001-failure-closure.json:f
attempt002-failure-closure.json:f
attempt002-manual-retry-authorization.json:f
clone.log:f
manual-retry-authorization.json:f
preflight-process-census.txt:f
transport-preflight.txt:f' ]] || die 'attempt003 scratch inventory differs'
assert_file_identity "${ATTEMPT003_SCRATCH}/attempt001-failure-closure.json" "${FAILURE_CLOSURE_BYTES}" "${FAILURE_CLOSURE_SHA256}"
assert_file_identity "${ATTEMPT003_SCRATCH}/attempt002-manual-retry-authorization.json" "${MANUAL_AUTHORIZATION_BYTES}" "${MANUAL_AUTHORIZATION_SHA256}"
assert_file_identity "${ATTEMPT003_SCRATCH}/attempt002-failure-closure.json" "${ATTEMPT002_CLOSURE_BYTES}" "${ATTEMPT002_CLOSURE_SHA256}"
assert_file_identity "${ATTEMPT003_SCRATCH}/manual-retry-authorization.json" "${ATTEMPT003_AUTHORIZATION_BYTES}" "${ATTEMPT003_AUTHORIZATION_SHA256}"
for name in attempt001-failure-closure.json attempt002-manual-retry-authorization.json attempt002-failure-closure.json manual-retry-authorization.json; do
  [[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${ATTEMPT003_SCRATCH}/${name}")" == '400:ubuntu:ubuntu' ]] || die 'attempt003 authority-file metadata differs'
done
for name in clone.log preflight-process-census.txt transport-preflight.txt; do
  [[ -f "${ATTEMPT003_SCRATCH}/${name}" && ! -L "${ATTEMPT003_SCRATCH}/${name}" ]] || die 'attempt003 dynamic scratch file is unsafe'
  [[ "$(/usr/bin/stat -Lc '%a:%U:%G:%h' -- "${ATTEMPT003_SCRATCH}/${name}")" == '600:ubuntu:ubuntu:1' ]] || die 'attempt003 dynamic scratch metadata differs'
done
assert_absent "${ATTEMPT003_CAMPAIGN}"
assert_absent "${ATTEMPT003_ARCHIVE}"
assert_absent "${ATTEMPT003_FALLBACK_ARCHIVE}"
for path in "${PACKAGE}" "${BUNDLE}" "${ROOT}" "${SCRATCH}" "${TERMINAL_ARCHIVE}" "${TERMINAL_ARCHIVE_FALLBACK}" "${CAMPAIGN}" "${CLAIM}" "${CANONICAL_OLD_RESULTS}"; do
  assert_absent "${path}"
done
[[ ! -L "${SIMULATOR_LOCK}" ]] || die 'simulator lock is a symlink'
[[ ! -e "${SIMULATOR_LOCK}" || -f "${SIMULATOR_LOCK}" ]] || die 'simulator lock is not absent or regular'
[[ -d "${RUN001_CLAIM}" && ! -L "${RUN001_CLAIM}" ]] || die 'run001 claim is missing or unsafe'
assert_file_identity "${RUN001_ARCHIVE}" "${RUN001_ARCHIVE_BYTES}" "${RUN001_ARCHIVE_SHA256}"
assert_file_identity "${SDK_SIF}" "$(/usr/bin/stat -Lc '%s' -- "${SDK_SIF}")" "${SDK_SIF_SHA256}"
HOME_FREE_KIB="$(/usr/bin/df -Pk /home/ubuntu | /usr/bin/awk 'NR==2{print $4}')" || die 'could not inspect /home capacity'
TMP_FREE_KIB="$(/usr/bin/df -Pk /tmp | /usr/bin/awk 'NR==2{print $4}')" || die 'could not inspect /tmp capacity'
[[ "${HOME_FREE_KIB}" =~ ^[0-9]+$ && "${HOME_FREE_KIB}" -ge 5242880 ]] || die 'less than 5 GiB free under /home'
[[ "${TMP_FREE_KIB}" =~ ^[0-9]+$ && "${TMP_FREE_KIB}" -ge 1048576 ]] || die 'less than 1 GiB free under /tmp'
readonly HOME_FREE_KIB TMP_FREE_KIB
OLD_STATE_BEFORE="$(state_digest "${ATTEMPT011_PACKAGE}" "${ATTEMPT012_PACKAGE}" "${ATTEMPT012_ROOT}" "${ATTEMPT012_SCRATCH}" "${ATTEMPT012_CONTROL}" "${FAILED_PACKAGE}" "${FAILED_ROOT}" "${FAILED_SCRATCH}" "${FAILED_ARCHIVE}" "${ATTEMPT002_PACKAGE}" "${ATTEMPT002_ROOT}" "${ATTEMPT002_SCRATCH}" "${ATTEMPT002_ARCHIVE}" "${ATTEMPT003_PACKAGE}" "${ATTEMPT003_ROOT}" "${ATTEMPT003_SCRATCH}")" \
  || die 'could not fingerprint preserved qualification and attempt003 state'
readonly OLD_STATE_BEFORE
[[ "${OLD_STATE_BEFORE}" =~ ^[0-9a-f]{64}$ ]] || die 'preserved-state digest is malformed'
[[ "${OLD_STATE_BEFORE}" == "${PRIOR_STATE_ENTRY}" ]] || die 'read-only preflight checks changed preserved state'
PRE_CENSUS="$(process_census)" || die 'could not capture preflight process census'
readonly PRE_CENSUS
assert_census_clear "${PRE_CENSUS}" || die 'preflight process census is not clear'

/usr/bin/printf 'RUN002_SCIENCE_ATTEMPT004_PREFLIGHT_OK utc=%s old_state=%s home_free_kib=%s tmp_free_kib=%s\n' \
  "${PREFLIGHT_UTC}" "${OLD_STATE_BEFORE}" "${HOME_FREE_KIB}" "${TMP_FREE_KIB}"

# First write in the new science namespace.
/usr/bin/mkdir -m 700 -- "${PACKAGE}"
/usr/bin/base64 --decode <<'__RUN002_A2_BUNDLE_BASE64__' | \
  "${HOST_PYTHON}" -I -B -c 'import hashlib,os,sys
data=sys.stdin.buffer.read(); path=sys.argv[1]; expected_bytes=int(sys.argv[2]); expected_sha=sys.argv[3]
if len(data)!=expected_bytes or hashlib.sha256(data).hexdigest()!=expected_sha: raise SystemExit("bundle identity differs")
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o400)
try:
    view=memoryview(data)
    while view:
        written=os.write(fd,view)
        if written<=0: raise OSError("short bundle write")
        view=view[written:]
    os.fsync(fd)
finally: os.close(fd)' "${BUNDLE}" "${BUNDLE_BYTES}" "${BUNDLE_SHA256}"
__RUN002_A2_BUNDLE_PAYLOAD__
__RUN002_A2_BUNDLE_BASE64__

assert_file_identity "${BUNDLE}" "${BUNDLE_BYTES}" "${BUNDLE_SHA256}"
[[ "$(/usr/bin/git bundle list-heads "${BUNDLE}")" == "${ACTIVATION_COMMIT} refs/heads/${BRANCH}" ]] \
  || die 'bundle head differs'
/usr/bin/mkdir -m 700 -- "${SCRATCH}"
/usr/bin/base64 --decode <<'__RUN002_ATTEMPT001_FAILURE_CLOSURE_BASE64__' | \
  "${HOST_PYTHON}" -I -B -c 'import hashlib,os,sys
data=sys.stdin.buffer.read(); path=sys.argv[1]; expected_bytes=int(sys.argv[2]); expected_sha=sys.argv[3]
if len(data)!=expected_bytes or hashlib.sha256(data).hexdigest()!=expected_sha: raise SystemExit("embedded payload identity differs")
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o400)
try:
    view=memoryview(data)
    while view:
        written=os.write(fd,view)
        if written<=0: raise OSError("short embedded-payload write")
        view=view[written:]
    os.fsync(fd)
finally: os.close(fd)' "${SCRATCH}/attempt001-failure-closure.json" '4128' 'ccd2c9219af35916908d5fdc2020709cc4b2910b73bc565017accdf0b08bc284'
__RUN002_ATTEMPT001_FAILURE_CLOSURE_PAYLOAD__
__RUN002_ATTEMPT001_FAILURE_CLOSURE_BASE64__
/usr/bin/base64 --decode <<'__RUN002_ATTEMPT002_MANUAL_AUTHORIZATION_BASE64__' | \
  "${HOST_PYTHON}" -I -B -c 'import hashlib,os,sys
data=sys.stdin.buffer.read(); path=sys.argv[1]; expected_bytes=int(sys.argv[2]); expected_sha=sys.argv[3]
if len(data)!=expected_bytes or hashlib.sha256(data).hexdigest()!=expected_sha: raise SystemExit("embedded payload identity differs")
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o400)
try:
    view=memoryview(data)
    while view:
        written=os.write(fd,view)
        if written<=0: raise OSError("short embedded-payload write")
        view=view[written:]
    os.fsync(fd)
finally: os.close(fd)' "${SCRATCH}/attempt002-manual-retry-authorization.json" '1418' 'c702f7e94180fc6cb2d1338a47873cf6a3b71c6a77ef03cf2268c513668b3c41'
__RUN002_ATTEMPT002_MANUAL_AUTHORIZATION_PAYLOAD__
__RUN002_ATTEMPT002_MANUAL_AUTHORIZATION_BASE64__
assert_file_identity "${SCRATCH}/attempt001-failure-closure.json" "${FAILURE_CLOSURE_BYTES}" "${FAILURE_CLOSURE_SHA256}"
assert_file_identity "${SCRATCH}/attempt002-manual-retry-authorization.json" "${MANUAL_AUTHORIZATION_BYTES}" "${MANUAL_AUTHORIZATION_SHA256}"
/usr/bin/base64 --decode <<'__RUN002_ATTEMPT002_FAILURE_CLOSURE_BASE64__' | \
  "${HOST_PYTHON}" -I -B -c 'import hashlib,os,sys
data=sys.stdin.buffer.read(); path=sys.argv[1]; expected_bytes=int(sys.argv[2]); expected_sha=sys.argv[3]
if len(data)!=expected_bytes or hashlib.sha256(data).hexdigest()!=expected_sha: raise SystemExit("embedded payload identity differs")
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o400)
try:
    view=memoryview(data)
    while view:
        written=os.write(fd,view)
        if written<=0: raise OSError("short embedded-payload write")
        view=view[written:]
    os.fsync(fd)
finally: os.close(fd)' "${SCRATCH}/attempt002-failure-closure.json" '5287' 'eeab9c2a773b02e76815b6487a88ba0a4113a66a0aaf140dab667f95abf9ca32'
__RUN002_ATTEMPT002_FAILURE_CLOSURE_PAYLOAD__
__RUN002_ATTEMPT002_FAILURE_CLOSURE_BASE64__
/usr/bin/base64 --decode <<'__RUN002_ATTEMPT003_MANUAL_AUTHORIZATION_BASE64__' | \
  "${HOST_PYTHON}" -I -B -c 'import hashlib,os,sys
data=sys.stdin.buffer.read(); path=sys.argv[1]; expected_bytes=int(sys.argv[2]); expected_sha=sys.argv[3]
if len(data)!=expected_bytes or hashlib.sha256(data).hexdigest()!=expected_sha: raise SystemExit("embedded payload identity differs")
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o400)
try:
    view=memoryview(data)
    while view:
        written=os.write(fd,view)
        if written<=0: raise OSError("short embedded-payload write")
        view=view[written:]
    os.fsync(fd)
finally: os.close(fd)' "${SCRATCH}/attempt003-manual-retry-authorization.json" '4965' 'b45fed031c1d52f328ca03314fc4e83ce9dbc9a7bcbfaecf90638acf71605804'
__RUN002_ATTEMPT003_MANUAL_AUTHORIZATION_PAYLOAD__
__RUN002_ATTEMPT003_MANUAL_AUTHORIZATION_BASE64__
/usr/bin/base64 --decode <<'__RUN002_ATTEMPT003_FAILURE_CLOSURE_BASE64__' | \
  "${HOST_PYTHON}" -I -B -c 'import hashlib,os,sys
data=sys.stdin.buffer.read(); path=sys.argv[1]; expected_bytes=int(sys.argv[2]); expected_sha=sys.argv[3]
if len(data)!=expected_bytes or hashlib.sha256(data).hexdigest()!=expected_sha: raise SystemExit("embedded payload identity differs")
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o400)
try:
    view=memoryview(data)
    while view:
        written=os.write(fd,view)
        if written<=0: raise OSError("short embedded-payload write")
        view=view[written:]
    os.fsync(fd)
finally: os.close(fd)' "${SCRATCH}/attempt003-failure-closure.json" '10929' 'd16bc008f20e198c7d1f8e6d5bbe8e1764e95c1eb6044da6fd2e9a3d359a6e54'
__RUN002_ATTEMPT003_FAILURE_CLOSURE_PAYLOAD__
__RUN002_ATTEMPT003_FAILURE_CLOSURE_BASE64__
/usr/bin/base64 --decode <<'__RUN002_ATTEMPT004_MANUAL_AUTHORIZATION_BASE64__' | \
  "${HOST_PYTHON}" -I -B -c 'import hashlib,os,sys
data=sys.stdin.buffer.read(); path=sys.argv[1]; expected_bytes=int(sys.argv[2]); expected_sha=sys.argv[3]
if len(data)!=expected_bytes or hashlib.sha256(data).hexdigest()!=expected_sha: raise SystemExit("embedded payload identity differs")
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o400)
try:
    view=memoryview(data)
    while view:
        written=os.write(fd,view)
        if written<=0: raise OSError("short embedded-payload write")
        view=view[written:]
    os.fsync(fd)
finally: os.close(fd)' "${SCRATCH}/manual-retry-authorization.json" '10554' 'cc9f5b0c178097f4f62d84ee169b2f7d80c5dd966bd9f9e9ddedc6a708c105db'
__RUN002_ATTEMPT004_MANUAL_AUTHORIZATION_PAYLOAD__
__RUN002_ATTEMPT004_MANUAL_AUTHORIZATION_BASE64__
assert_file_identity "${SCRATCH}/attempt002-failure-closure.json" "${ATTEMPT002_CLOSURE_BYTES}" "${ATTEMPT002_CLOSURE_SHA256}"
assert_file_identity "${SCRATCH}/attempt003-manual-retry-authorization.json" "${ATTEMPT003_AUTHORIZATION_BYTES}" "${ATTEMPT003_AUTHORIZATION_SHA256}"
assert_file_identity "${SCRATCH}/attempt003-failure-closure.json" "${ATTEMPT003_CLOSURE_BYTES}" "${ATTEMPT003_CLOSURE_SHA256}"
assert_file_identity "${SCRATCH}/manual-retry-authorization.json" "${ATTEMPT004_AUTHORIZATION_BYTES}" "${ATTEMPT004_AUTHORIZATION_SHA256}"
/usr/bin/printf '%s\n' "${PRE_CENSUS}" > "${SCRATCH}/preflight-process-census.txt"
/usr/bin/printf '%s\n' \
  "preflight_utc=${PREFLIGHT_UTC}" \
  "host=$( /usr/bin/hostname )" \
  "private_ipv4=${EXPECTED_PRIVATE_IPV4}" \
  "machine_id_sha256=${EXPECTED_MACHINE_ID_SHA256}" \
  "host_python=${HOST_PYTHON}" \
  "host_python_identity=${HOST_PYTHON_IDENTITY}" \
  "host_python_sha256=${HOST_PYTHON_SHA256}" \
  "home_free_kib=${HOME_FREE_KIB}" \
  "tmp_free_kib=${TMP_FREE_KIB}" \
  "old_state_before=${OLD_STATE_BEFORE}" \
  "attempt002_failure_closure_sha256=${ATTEMPT002_CLOSURE_SHA256}" \
  "attempt003_authorization_sha256=${ATTEMPT003_AUTHORIZATION_SHA256}" \
  "attempt003_failure_closure_sha256=${ATTEMPT003_CLOSURE_SHA256}" \
  "attempt004_authorization_sha256=${ATTEMPT004_AUTHORIZATION_SHA256}" \
  "gate_e_bytes=${GATE_E_BYTES}" \
  "gate_e_sha256=${GATE_E_SHA256}" \
  "bundle_bytes=${BUNDLE_BYTES}" \
  "bundle_sha256=${BUNDLE_SHA256}" \
  > "${SCRATCH}/transport-preflight.txt"

/usr/bin/mkdir -m 700 -- "${ROOT}"
/usr/bin/git clone --no-checkout --no-local --branch "${BRANCH}" "${BUNDLE}" "${ROOT}" \
  > "${SCRATCH}/clone.log" 2>&1 || die 'bundle clone failed'
/usr/bin/git -C "${ROOT}" checkout --force "${BRANCH}" >> "${SCRATCH}/clone.log" 2>&1 \
  || die 'bundle checkout failed'
/usr/bin/git -C "${ROOT}" config --local core.hooksPath /dev/null
/usr/bin/git -C "${ROOT}" config --local core.fsmonitor false
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse --show-toplevel)" == "${ROOT}" ]] || die 'fresh root canonicalization differs'
[[ "$(/usr/bin/git -C "${ROOT}" branch --show-current)" == "${BRANCH}" ]] || die 'fresh branch differs'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD)" == "${ACTIVATION_COMMIT}" ]] || die 'fresh activation commit differs'
[[ "$(/usr/bin/git -C "${ROOT}" show -s --format=%T HEAD)" == "${ACTIVATION_TREE}" ]] || die 'fresh activation tree differs'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD^)" == "${QUALIFICATION_COMMIT}" ]] || die 'fresh qualification parent differs'
[[ "$(/usr/bin/git -C "${ROOT}" show -s --format=%T HEAD^)" == "${QUALIFICATION_TREE}" ]] || die 'fresh qualification tree differs'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD^^)" == "${GOVERNANCE_COMMIT}" ]] || die 'fresh governance ancestor differs'
[[ "$(/usr/bin/git -C "${ROOT}" show -s --format=%T HEAD^^)" == "${GOVERNANCE_TREE}" ]] || die 'fresh governance tree differs'
[[ "$(/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-only -r HEAD)" == "${RECEIPT_REL}" ]] || die 'activation change surface differs'
[[ "$(/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-only -r HEAD^)" == "${Q7_REL}" ]] || die 'qualification change surface differs'
/usr/bin/git -C "${ROOT}" diff --quiet || die 'fresh tracked worktree differs'
/usr/bin/git -C "${ROOT}" diff --cached --quiet || die 'fresh index differs'
[[ -z "$(/usr/bin/git -C "${ROOT}" status --porcelain --untracked-files=all)" ]] || die 'fresh checkout is dirty'
assert_absent "${ROOT}/data"
/usr/bin/mkdir -m 700 -- "${ROOT}/data"
/usr/bin/mkdir -m 700 -- "${ROOT}/data/generated"
/usr/bin/mkdir -m 700 -- "${ROOT}/${DATASET_REL}"
/usr/bin/base64 --decode <<'__RUN002_ATTEMPT004_ARRAYS_NPZ_BASE64__' | \
  "${HOST_PYTHON}" -I -B -c 'import hashlib,os,sys
data=sys.stdin.buffer.read(); path=sys.argv[1]; expected_bytes=int(sys.argv[2]); expected_sha=sys.argv[3]
if len(data)!=expected_bytes or hashlib.sha256(data).hexdigest()!=expected_sha: raise SystemExit("embedded payload identity differs")
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o400)
try:
    view=memoryview(data)
    while view:
        written=os.write(fd,view)
        if written<=0: raise OSError("short embedded-payload write")
        view=view[written:]
    os.fsync(fd)
finally: os.close(fd)' "${ROOT}/${DATASET_REL}/arrays.npz" '1485578' '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83'
__RUN002_ATTEMPT004_ARRAYS_NPZ_PAYLOAD__
__RUN002_ATTEMPT004_ARRAYS_NPZ_BASE64__
/usr/bin/base64 --decode <<'__RUN002_ATTEMPT004_MANIFEST_JSON_BASE64__' | \
  "${HOST_PYTHON}" -I -B -c 'import hashlib,os,sys
data=sys.stdin.buffer.read(); path=sys.argv[1]; expected_bytes=int(sys.argv[2]); expected_sha=sys.argv[3]
if len(data)!=expected_bytes or hashlib.sha256(data).hexdigest()!=expected_sha: raise SystemExit("embedded payload identity differs")
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o400)
try:
    view=memoryview(data)
    while view:
        written=os.write(fd,view)
        if written<=0: raise OSError("short embedded-payload write")
        view=view[written:]
    os.fsync(fd)
finally: os.close(fd)' "${ROOT}/${DATASET_REL}/manifest.json" '7098' '2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b'
__RUN002_ATTEMPT004_MANIFEST_JSON_PAYLOAD__
__RUN002_ATTEMPT004_MANIFEST_JSON_BASE64__
/usr/bin/base64 --decode <<'__RUN002_ATTEMPT004_SOURCE_EVIDENCE_NPZ_BASE64__' | \
  "${HOST_PYTHON}" -I -B -c 'import hashlib,os,sys
data=sys.stdin.buffer.read(); path=sys.argv[1]; expected_bytes=int(sys.argv[2]); expected_sha=sys.argv[3]
if len(data)!=expected_bytes or hashlib.sha256(data).hexdigest()!=expected_sha: raise SystemExit("embedded payload identity differs")
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o400)
try:
    view=memoryview(data)
    while view:
        written=os.write(fd,view)
        if written<=0: raise OSError("short embedded-payload write")
        view=view[written:]
    os.fsync(fd)
finally: os.close(fd)' "${ROOT}/${DATASET_REL}/source-evidence.npz" '1746382' '9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74'
__RUN002_ATTEMPT004_SOURCE_EVIDENCE_NPZ_PAYLOAD__
__RUN002_ATTEMPT004_SOURCE_EVIDENCE_NPZ_BASE64__
[[ "$(/usr/bin/find "${ROOT}/${DATASET_REL}" -mindepth 1 -maxdepth 1 -type f -printf '%f
' | /usr/bin/sort)" == $'arrays.npz
manifest.json
source-evidence.npz' ]] || die 'installed dataset inventory differs'
assert_file_identity "${ROOT}/${DATASET_REL}/arrays.npz" '1485578' '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83'
assert_file_identity "${ROOT}/${DATASET_REL}/manifest.json" '7098' '2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b'
assert_file_identity "${ROOT}/${DATASET_REL}/source-evidence.npz" '1746382' '9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74'
for dataset_name in arrays.npz manifest.json source-evidence.npz; do
  /usr/bin/git -C "${ROOT}" check-ignore -q -- "${DATASET_REL}/${dataset_name}" || die 'dataset ignore custody differs'
done
[[ -z "$(/usr/bin/git -C "${ROOT}" status --porcelain --untracked-files=all)" ]] || die 'ignored dataset changed Git custody'
assert_absent "${ROOT}/evidence/gate-e"
/usr/bin/mkdir -m 700 -- "${ROOT}/evidence/gate-e"
/usr/bin/mkdir -m 700 -- "${ROOT}/evidence/gate-e/campaign-v4"
[[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${ROOT}/evidence/gate-e")" == '700:ubuntu:ubuntu' ]] || die 'Gate-E parent metadata differs'
[[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${ROOT}/evidence/gate-e/campaign-v4")" == '700:ubuntu:ubuntu' ]] || die 'Gate-E campaign parent metadata differs'
/usr/bin/base64 --decode <<'__RUN002_ATTEMPT004_GATE_E_ARCHIVE_BASE64__' | \
  "${HOST_PYTHON}" -I -B -c 'import hashlib,os,sys
data=sys.stdin.buffer.read(); path=sys.argv[1]; expected_bytes=int(sys.argv[2]); expected_sha=sys.argv[3]
if len(data)!=expected_bytes or hashlib.sha256(data).hexdigest()!=expected_sha: raise SystemExit("embedded payload identity differs")
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o400)
try:
    view=memoryview(data)
    while view:
        written=os.write(fd,view)
        if written<=0: raise OSError("short embedded-payload write")
        view=view[written:]
    os.fsync(fd)
finally: os.close(fd)' "${ROOT}/${GATE_E_REL}" '30082067' 'd0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f'
__RUN002_ATTEMPT004_GATE_E_ARCHIVE_PAYLOAD__
__RUN002_ATTEMPT004_GATE_E_ARCHIVE_BASE64__
[[ "$(/usr/bin/find "${ROOT}/evidence/gate-e" -mindepth 1 -printf '%P:%y
' | /usr/bin/sort)" == $'campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz:f
campaign-v4:d' ]] || die 'installed Gate-E inventory differs'
assert_file_identity "${ROOT}/${GATE_E_REL}" "${GATE_E_BYTES}" "${GATE_E_SHA256}"
/usr/bin/git -C "${ROOT}" check-ignore -q -- "${GATE_E_REL}" || die 'Gate-E ignore custody differs'
[[ "$(/usr/bin/git -C "${ROOT}" ls-files --others --ignored --exclude-standard)" == $'data/generated/lammps-reaxff-cho105-exact-v1/arrays.npz
data/generated/lammps-reaxff-cho105-exact-v1/manifest.json
data/generated/lammps-reaxff-cho105-exact-v1/source-evidence.npz
evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz' ]] || die 'fresh ignored external-file inventory differs'
"${HOST_PYTHON}" -I -B - "${ROOT}/${GATE_E_REL}" > "${SCRATCH}/gate-e-tar-audit.txt" <<'__RUN002_GATE_E_TAR_AUDIT_PY__'
import hashlib, pathlib, re, stat, sys, tarfile
p=pathlib.Path(sys.argv[1]); before=p.lstat()
if not stat.S_ISREG(before.st_mode) or stat.S_ISLNK(before.st_mode) or before.st_nlink != 1: raise SystemExit("unsafe Gate-E archive")
names=set(); files={}; directories=0
with tarfile.open(p,"r:gz") as archive:
    members=archive.getmembers()
    for member in members:
        name=member.name; parts=pathlib.PurePosixPath(name).parts
        if name.startswith("/") or ".." in parts or name in names or not parts or parts[0] != "m3-geometry-batching-campaign-v4": raise SystemExit("unsafe Gate-E member")
        names.add(name)
        if member.isdir(): directories += 1
        elif member.isfile():
            stream=archive.extractfile(member)
            if stream is None: raise SystemExit("unreadable Gate-E member")
            data=stream.read()
            if len(data) != member.size: raise SystemExit("short Gate-E member")
            files[name]=data
        else: raise SystemExit("Gate-E link or exotic member")
if (len(names),len(files),directories)!=(1676,1366,310): raise SystemExit("Gate-E member counts differ")
manifest_name="m3-geometry-batching-campaign-v4/ARTIFACTS.sha256"
manifest=files[manifest_name].decode("utf-8"); expected={}
for line in manifest.splitlines():
    match=re.fullmatch(r"([0-9a-f]{64})  \./(.+)",line)
    if match is None: raise SystemExit("Gate-E ARTIFACTS line differs")
    sha,rel=match.groups(); full="m3-geometry-batching-campaign-v4/"+rel
    if full in expected or full==manifest_name: raise SystemExit("Gate-E ARTIFACTS path differs")
    expected[full]=sha
if set(expected)!=set(files)-{manifest_name}: raise SystemExit("Gate-E ARTIFACTS/file set differs")
for name,sha in expected.items():
    if hashlib.sha256(files[name]).hexdigest()!=sha: raise SystemExit("Gate-E ARTIFACTS digest differs")
after=p.lstat()
if (before.st_dev,before.st_ino,before.st_mode,before.st_nlink,before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_dev,after.st_ino,after.st_mode,after.st_nlink,after.st_size,after.st_mtime_ns,after.st_ctime_ns): raise SystemExit("Gate-E archive changed while audited")
print("gate_e_tar_audit=pass members=1676 files=1366 directories=310 artifacts=1365")
__RUN002_GATE_E_TAR_AUDIT_PY__
[[ -z "$(/usr/bin/git -C "${ROOT}" status --porcelain --untracked-files=all)" ]] || die 'ignored external payloads changed Git custody'
assert_file_identity "${ROOT}/${RECEIPT_REL}" "${RECEIPT_BYTES}" "${RECEIPT_SHA256}"
assert_file_identity "${ROOT}/${Q7_REL}" "${Q7_BYTES}" "${Q7_SHA256}"
assert_file_identity "${ROOT}/${WRAPPER_REL}" "${WRAPPER_BYTES}" "${WRAPPER_SHA256}"
assert_file_identity "${ROOT}/${GATE_REL}" "${GATE_BYTES}" "${GATE_SHA256}"
/usr/bin/git -C "${ROOT}" bundle verify "${BUNDLE}" > "${SCRATCH}/bundle-verify.log" 2>&1 \
  || die 'bundle verification failed'

assert_absent "${CLAIM}"
assert_absent "${CAMPAIGN}"
assert_absent "${ATTEMPT003_CAMPAIGN}"
assert_absent "${ATTEMPT003_ARCHIVE}"
assert_absent "${ATTEMPT003_FALLBACK_ARCHIVE}"
assert_absent "${ATTEMPT012_RESULTS}"
assert_absent "${CANONICAL_OLD_RESULTS}"
[[ "$(state_digest "${ATTEMPT011_PACKAGE}" "${ATTEMPT012_PACKAGE}" "${ATTEMPT012_ROOT}" "${ATTEMPT012_SCRATCH}" "${ATTEMPT012_CONTROL}" "${FAILED_PACKAGE}" "${FAILED_ROOT}" "${FAILED_SCRATCH}" "${FAILED_ARCHIVE}" "${ATTEMPT002_PACKAGE}" "${ATTEMPT002_ROOT}" "${ATTEMPT002_SCRATCH}" "${ATTEMPT002_ARCHIVE}" "${ATTEMPT003_PACKAGE}" "${ATTEMPT003_ROOT}" "${ATTEMPT003_SCRATCH}")" == "${OLD_STATE_BEFORE}" ]] \
  || die 'preserved qualification state changed before wrapper'
PRELAUNCH_CENSUS="$(process_census)" || die 'could not capture prelaunch process census'
readonly PRELAUNCH_CENSUS
assert_census_clear "${PRELAUNCH_CENSUS}" || die 'prelaunch process census is not clear'
/usr/bin/printf '%s\n' "${PRELAUNCH_CENSUS}" > "${SCRATCH}/prelaunch-process-census.txt"
/usr/bin/printf 'RUN002_SCIENCE_ATTEMPT004_PRELAUNCH_OK root=%s head=%s\n' "${ROOT}" "${ACTIVATION_COMMIT}"

WRAPPER_STARTED_UTC="$(/usr/bin/date -u '+%Y-%m-%dT%H:%M:%SZ')"
readonly WRAPPER_STARTED_UTC
WRAPPER_INVOCATIONS='0'
WRAPPER_INVOCATIONS='1'
readonly WRAPPER_INVOCATIONS
set +e
(
  cd -- "${ROOT}" &&
  /usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin \
    /usr/bin/bash --noprofile --norc "${ROOT}/${WRAPPER_REL}" </dev/null
) 2>&1 | /usr/bin/tee "${SCRATCH}/wrapper-combined.log"
PIPE_STATUSES=("${PIPESTATUS[@]}")
set -e
if [[ "${#PIPE_STATUSES[@]}" == '2' ]]; then
  WRAPPER_STATUS="${PIPE_STATUSES[0]}"
  TEE_STATUS="${PIPE_STATUSES[1]}"
else
  WRAPPER_STATUS='125'
  TEE_STATUS='125'
fi
readonly WRAPPER_STATUS TEE_STATUS
[[ "${WRAPPER_INVOCATIONS}" == '1' ]] || die 'wrapper invocation count differs'
WRAPPER_ENDED_UTC="$(/usr/bin/date -u '+%Y-%m-%dT%H:%M:%SZ')"
readonly WRAPPER_ENDED_UTC
/usr/bin/printf '%s\n' \
  "wrapper_started_utc=${WRAPPER_STARTED_UTC}" \
  "wrapper_ended_utc=${WRAPPER_ENDED_UTC}" \
  "wrapper_exit_status=${WRAPPER_STATUS}" \
  "tee_exit_status=${TEE_STATUS}" \
  "wrapper_invocations=${WRAPPER_INVOCATIONS}" \
  > "${SCRATCH}/wrapper-status.txt"

TRANSPORT_STATUS='0'
[[ "${TEE_STATUS}" == '0' ]] || TRANSPORT_STATUS='89'
if [[ "${WRAPPER_STATUS}" == '0' ]]; then
  if [[ ! -d "${CAMPAIGN}" || -L "${CAMPAIGN}" ]]; then
    TRANSPORT_STATUS='90'
  elif [[ -n "$(/usr/bin/find "${CAMPAIGN}" -type l -print -quit)" ]]; then
    TRANSPORT_STATUS='91'
  elif [[ ! -f "${CAMPAIGN}/ARTIFACTS.sha256" || -L "${CAMPAIGN}/ARTIFACTS.sha256" ]]; then
    TRANSPORT_STATUS='92'
  else
    EXPECTED_TERMINAL_LINE="$(/usr/bin/sha256sum -- "${CAMPAIGN}/ARTIFACTS.sha256")"
    OBSERVED_TERMINAL_LINE="$(/usr/bin/tail -n 1 -- "${SCRATCH}/wrapper-combined.log")"
    if [[ "${OBSERVED_TERMINAL_LINE}" != "${EXPECTED_TERMINAL_LINE}" ]]; then
      TRANSPORT_STATUS='93'
    elif ! (cd -- "${CAMPAIGN}" && /usr/bin/sha256sum --check --strict ARTIFACTS.sha256) \
      > "${SCRATCH}/post-transport-artifacts-check.log" 2>&1; then
      TRANSPORT_STATUS='94'
    fi
  fi
  for required in \
    result.json verification.json ARTIFACTS.sha256 \
    qualification/result.json qualification/verification.json \
    qualification/packed-exact/capture.npz qualification/packed-sparse/capture.npz \
    retained/pair-a-packed-exact/capture.npz retained/pair-a-packed-sparse/capture.npz \
    retained/pair-b-packed-sparse/capture.npz retained/pair-b-packed-exact/capture.npz \
    records/m4-compiled-v2-audit.json records/host-record.json; do
    [[ -f "${CAMPAIGN}/${required}" && ! -L "${CAMPAIGN}/${required}" ]] \
      || TRANSPORT_STATUS='95'
  done
  /usr/bin/git -C "${ROOT}" diff --quiet || TRANSPORT_STATUS='96'
  /usr/bin/git -C "${ROOT}" diff --cached --quiet || TRANSPORT_STATUS='96'
fi

set +e
OLD_STATE_AFTER="$(state_digest "${ATTEMPT011_PACKAGE}" "${ATTEMPT012_PACKAGE}" "${ATTEMPT012_ROOT}" "${ATTEMPT012_SCRATCH}" "${ATTEMPT012_CONTROL}" "${FAILED_PACKAGE}" "${FAILED_ROOT}" "${FAILED_SCRATCH}" "${FAILED_ARCHIVE}" "${ATTEMPT002_PACKAGE}" "${ATTEMPT002_ROOT}" "${ATTEMPT002_SCRATCH}" "${ATTEMPT002_ARCHIVE}" "${ATTEMPT003_PACKAGE}" "${ATTEMPT003_ROOT}" "${ATTEMPT003_SCRATCH}")"
OLD_STATE_CAPTURE_STATUS=$?
set -e
if [[ "${OLD_STATE_CAPTURE_STATUS}" != '0' ]]; then
  OLD_STATE_AFTER='unavailable'
  TRANSPORT_STATUS='97'
elif [[ "${OLD_STATE_AFTER}" != "${OLD_STATE_BEFORE}" ]]; then
  TRANSPORT_STATUS='97'
fi
if [[ -e "${ATTEMPT003_ARCHIVE}" || -L "${ATTEMPT003_ARCHIVE}" || -e "${ATTEMPT003_FALLBACK_ARCHIVE}" || -L "${ATTEMPT003_FALLBACK_ARCHIVE}" ]]; then
  TRANSPORT_STATUS='97'
fi
set +e
POST_CENSUS="$(process_census)"
POST_CENSUS_CAPTURE_STATUS=$?
set -e
if [[ "${POST_CENSUS_CAPTURE_STATUS}" == '0' ]]; then
  /usr/bin/printf '%s\n' "${POST_CENSUS}" > "${SCRATCH}/post-wrapper-process-census.txt" \
    || TRANSPORT_STATUS='98'
  set +e
  assert_census_clear "${POST_CENSUS}"
  POST_CENSUS_STATUS=$?
  set -e
  [[ "${POST_CENSUS_STATUS}" == '0' ]] || TRANSPORT_STATUS='98'
else
  POST_CENSUS='unavailable'
  POST_CENSUS_STATUS="${POST_CENSUS_CAPTURE_STATUS}"
  TRANSPORT_STATUS='98'
fi
readonly OLD_STATE_AFTER OLD_STATE_CAPTURE_STATUS POST_CENSUS POST_CENSUS_CAPTURE_STATUS POST_CENSUS_STATUS TRANSPORT_STATUS

# Build a curated, failure-safe terminal evidence archive outside the campaign.
# The complete campaign stays untouched on the VM for later full retrieval.
set +e
"${HOST_PYTHON}" -I -B - "${ROOT}" "${SCRATCH}" "${CLAIM}" "${TERMINAL_ARCHIVE}" \
  "${WRAPPER_STATUS}" "${TRANSPORT_STATUS}" "${PREFLIGHT_UTC}" \
  "${WRAPPER_STARTED_UTC}" "${WRAPPER_ENDED_UTC}" "${OLD_STATE_BEFORE}" "${OLD_STATE_AFTER}" \
  "${ACTIVATION_COMMIT}" "${ACTIVATION_TREE}" "${QUALIFICATION_COMMIT}" "${GOVERNANCE_COMMIT}" \
  "${BUNDLE_BYTES}" "${BUNDLE_SHA256}" <<'__RUN002_EVIDENCE_PY__'
import gzip, hashlib, io, json, os, pathlib, stat, sys, tarfile

(root_s, scratch_s, claim_s, archive_s, wrapper_status_s, transport_status_s,
 preflight_utc, wrapper_started, wrapper_ended, activation_commit, activation_tree,
 qualification_commit, governance_commit, bundle_bytes_s, bundle_sha) = (
    sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6],
    sys.argv[7], sys.argv[8], sys.argv[9], sys.argv[12], sys.argv[13], sys.argv[14],
    sys.argv[15], sys.argv[16], sys.argv[17])
old_before, old_after = sys.argv[10], sys.argv[11]
root = pathlib.Path(root_s); scratch = pathlib.Path(scratch_s); claim = pathlib.Path(claim_s)
campaign = root / "results" / "m4-v2-run-002"; archive = pathlib.Path(archive_s)

def digest(data): return hashlib.sha256(data).hexdigest()
def stable_read(path):
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or stat.S_ISLNK(before.st_mode):
        raise RuntimeError(f"unsafe evidence file: {path}")
    if before.st_nlink != 1:
        raise RuntimeError(f"multiply-linked evidence file: {path}")
    data = path.read_bytes(); after = path.lstat()
    a = (before.st_dev,before.st_ino,before.st_mode,before.st_nlink,before.st_size,before.st_mtime_ns,before.st_ctime_ns)
    b = (after.st_dev,after.st_ino,after.st_mode,after.st_nlink,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
    if a != b: raise RuntimeError(f"evidence changed while read: {path}")
    return data, stat.S_IMODE(after.st_mode)

inventory = []
selected = {}
if campaign.exists():
    if campaign.is_symlink() or not campaign.is_dir(): raise RuntimeError("campaign root unsafe")
    for path in sorted(campaign.rglob("*"), key=lambda p: p.as_posix()):
        rel = path.relative_to(campaign).as_posix(); meta = path.lstat()
        if stat.S_ISLNK(meta.st_mode): raise RuntimeError(f"campaign symlink: {rel}")
        item = {"path": rel, "mode": oct(stat.S_IMODE(meta.st_mode)), "nlink": meta.st_nlink, "size_bytes": meta.st_size}
        if stat.S_ISDIR(meta.st_mode): item["type"] = "directory"
        elif stat.S_ISREG(meta.st_mode):
            item["type"] = "file"
            data, mode = stable_read(path); item["sha256"] = digest(data)
            parts = pathlib.PurePosixPath(rel).parts
            name = path.name
            keep = (
                rel in {"ARTIFACTS.sha256", "result.json", "verification.json", "compiled-v2/compile-command.argv0"}
                or (parts and parts[0] in {"records", "logs"})
                or (parts and parts[0] in {"qualification", "retained"} and (
                    name in {"capture.npz", "child.json", "child.log", "result.json", "verification.json", "aggregate.log", "verify.log", "M4_RUN002_PREACTIVATION_QUALIFICATION.json", "simconfig.json", "sim_stats.json", "sim.log"}
                    or name.endswith(".log")
                ))
                or (name.lower().endswith((".log", ".json", ".txt", ".out", ".err")) and any(part in {"compiled-v2", "materialization-initial", "materialization-verify", "runtime"} for part in parts))
            )
            if keep: selected[f"campaign/{rel}"] = (data, mode)
        else: item["type"] = "other"
        inventory.append(item)

for path in sorted(scratch.rglob("*"), key=lambda p: p.as_posix()):
    if path.is_file() and not path.is_symlink():
        data, mode = stable_read(path)
        selected[f"transport/{path.relative_to(scratch).as_posix()}"] = (data, mode)
if claim.exists():
    if claim.is_symlink() or not claim.is_dir(): raise RuntimeError("run002 claim unsafe")
    for path in sorted(claim.rglob("*"), key=lambda p: p.as_posix()):
        if path.is_file() and not path.is_symlink():
            data, mode = stable_read(path)
            selected[f"claim/{path.relative_to(claim).as_posix()}"] = (data, mode)

status = {
    "schema": "waferqeq.m4-run002-g16-terminal-evidence.v1", "version": 1,
    "wrapper_exit_status": int(wrapper_status_s), "transport_postvalidation_status": int(transport_status_s),
    "preflight_utc": preflight_utc, "wrapper_started_utc": wrapper_started, "wrapper_ended_utc": wrapper_ended,
    "endpoint": {"user": "ubuntu", "public_ipv4": "13.60.31.131", "private_ipv4": "172.31.47.234", "hostname": "ip-172-31-47-234"},
    "repository": {"activation_commit": activation_commit, "tree": activation_tree, "qualification_commit": qualification_commit, "governance_commit": governance_commit},
    "bundle": {"bytes": int(bundle_bytes_s), "sha256": bundle_sha},
    "preserved_qualification_state": {"before_sha256": old_before, "after_sha256": old_after, "unchanged": old_before == old_after},
    "one_connection": True, "connections_this_attempt": 1, "transport_attempt": 4, "manual_retry_performed": True, "attempt004_transport_authority_consumed": True, "prior_attempt_number": 3, "prior_attempt_driver_exit_status": 1, "prior_attempt_wrapper_invocations": 0, "prior_attempt_wrapper_exit_status": None, "prior_attempt_preclaim": True, "attempt001_preclaim": True, "attempt002_preclaim": True, "attempt003_preclaim_preparation_failure": True, "attempt003_transport_authority_consumed": True, "unused_attempt003_wrapper_allowance_reusable": False, "automatic_retry_performed": False, "retry_performed_within_attempt": False, "retry_performed": False,
    "campaign_namespace_preserved_remote": campaign.exists(),
    "full_campaign_preserved_remote": int(wrapper_status_s) == 0 and int(transport_status_s) == 0 and campaign.exists(),
    "campaign_path": str(campaign), "selection_policy": "curated observations and ledgers; full tree represented by inventory and preserved remotely",
}
status_data = (json.dumps(status, sort_keys=True, separators=(",", ":")) + "\n").encode()
inventory_data = b"".join((json.dumps(item, sort_keys=True, separators=(",", ":")) + "\n").encode() for item in inventory)
selected["transport/status.json"] = (status_data, 0o400)
selected["transport/campaign-inventory.jsonl"] = (inventory_data, 0o400)
member_manifest = [{"path": name, "bytes": len(data), "sha256": digest(data), "mode": oct(mode)} for name,(data,mode) in sorted(selected.items())]
manifest_data = (json.dumps({"schema":"waferqeq.m4-run002-curated-evidence-members.v1","members":member_manifest}, sort_keys=True, separators=(",", ":")) + "\n").encode()
selected["transport/evidence-members.json"] = (manifest_data, 0o400)

fd = os.open(archive, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o400)
try:
    with os.fdopen(fd, "wb", closefd=True) as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
            with tarfile.open(fileobj=gz, mode="w", format=tarfile.PAX_FORMAT) as tar:
                for name, (data, mode) in sorted(selected.items()):
                    if name.startswith("/") or ".." in pathlib.PurePosixPath(name).parts: raise RuntimeError("unsafe archive name")
                    info = tarfile.TarInfo(name); info.size=len(data); info.mode=mode; info.mtime=0; info.uid=0; info.gid=0; info.uname="root"; info.gname="root"
                    tar.addfile(info, io.BytesIO(data))
        raw.flush(); os.fsync(raw.fileno())
except BaseException:
    raise
__RUN002_EVIDENCE_PY__

PRIMARY_ARCHIVE_STATUS=$?
set -e
EVIDENCE_ARCHIVE="${TERMINAL_ARCHIVE}"
FRAME_TRANSPORT_STATUS="${TRANSPORT_STATUS}"
if [[ "${PRIMARY_ARCHIVE_STATUS}" != '0' ]]; then
  FRAME_TRANSPORT_STATUS='99'
  EVIDENCE_ARCHIVE="${TERMINAL_ARCHIVE_FALLBACK}"
  "${HOST_PYTHON}" -I -B - "${ROOT}" "${SCRATCH}" "${CLAIM}" "${TERMINAL_ARCHIVE_FALLBACK}" \
    "${WRAPPER_STATUS}" "${FRAME_TRANSPORT_STATUS}" "${PREFLIGHT_UTC}" \
    "${WRAPPER_STARTED_UTC}" "${WRAPPER_ENDED_UTC}" "${OLD_STATE_BEFORE}" "${OLD_STATE_AFTER}" \
    "${PRIMARY_ARCHIVE_STATUS}" <<'__RUN002_FALLBACK_EVIDENCE_PY__'
import gzip, hashlib, io, json, os, pathlib, stat, sys, tarfile
root, scratch, claim, archive = map(pathlib.Path, sys.argv[1:5])
wrapper_status, transport_status = map(int, sys.argv[5:7])
preflight, started, ended, old_before, old_after = sys.argv[7:12]
primary_archive_status = int(sys.argv[12])
campaign = root / "results" / "m4-v2-run-002"
def digest(data): return hashlib.sha256(data).hexdigest()
def safe_read(path):
    try:
        before=path.lstat()
        if not stat.S_ISREG(before.st_mode) or stat.S_ISLNK(before.st_mode) or before.st_nlink != 1: return None
        data=path.read_bytes(); after=path.lstat()
        if (before.st_dev,before.st_ino,before.st_mode,before.st_nlink,before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_dev,after.st_ino,after.st_mode,after.st_nlink,after.st_size,after.st_mtime_ns,after.st_ctime_ns): return None
        return data
    except OSError: return None
selected={}
for path in sorted(scratch.glob("*"), key=lambda p:p.name):
    data=safe_read(path)
    if data is not None: selected[f"transport/{path.name}"]=(data,stat.S_IMODE(path.stat().st_mode))
selected.setdefault("transport/wrapper-combined.log",(b"fallback: wrapper log unavailable\n",0o400))
selected.setdefault("transport/wrapper-status.txt",(f"wrapper_exit_status={wrapper_status}\n".encode(),0o400))
if claim.exists() and claim.is_dir() and not claim.is_symlink():
    for path in sorted(claim.glob("*"), key=lambda p:p.name):
        data=safe_read(path)
        if data is not None: selected[f"claim/{path.name}"]=(data,stat.S_IMODE(path.stat().st_mode))
for rel in ("result.json","verification.json","qualification/result.json","qualification/verification.json"):
    path=campaign / rel; data=safe_read(path)
    if data is not None: selected[f"campaign/{rel}"]=(data,stat.S_IMODE(path.stat().st_mode))
status={"schema":"waferqeq.m4-run002-g16-terminal-evidence.v1","version":1,"wrapper_exit_status":wrapper_status,"transport_postvalidation_status":transport_status,"preflight_utc":preflight,"wrapper_started_utc":started,"wrapper_ended_utc":ended,"endpoint":{"user":"ubuntu","public_ipv4":"13.60.31.131","private_ipv4":"172.31.47.234","hostname":"ip-172-31-47-234"},"repository":{"activation_commit":"0cd4f62da6f207b18277af65913c65fb2d396487","tree":"ecd2e9deba04e11ef018538f6400523c2d374c5a","qualification_commit":"a18a3485c14223382222d5ec99113ce6c3ba4ae4","governance_commit":"dcddfd803a2a4a79b2e5f34eba4057dc243fb36f"},"bundle":{"bytes":3715914,"sha256":"4732de605fbab2833b1f503f05803117d472f627b481900d4853106f93ad9c57"},"preserved_qualification_state":{"before_sha256":old_before,"after_sha256":old_after,"unchanged":old_before==old_after},"one_connection":True,"connections_this_attempt":1,"transport_attempt":4,"manual_retry_performed":True,"attempt004_transport_authority_consumed":True,"prior_attempt_number":3,"prior_attempt_driver_exit_status":1,"prior_attempt_wrapper_invocations":0,"prior_attempt_wrapper_exit_status":None,"prior_attempt_preclaim":True,"attempt001_preclaim":True,"attempt002_preclaim":True,"attempt003_preclaim_preparation_failure":True,"attempt003_transport_authority_consumed":True,"unused_attempt003_wrapper_allowance_reusable":False,"automatic_retry_performed":False,"retry_performed_within_attempt":False,"retry_performed":False,"campaign_namespace_preserved_remote":campaign.exists(),"full_campaign_preserved_remote":False,"campaign_path":str(campaign),"selection_policy":"minimal fallback after primary archive builder failure","primary_archive_builder_exit_status":primary_archive_status}
status_data=(json.dumps(status,sort_keys=True,separators=(",",":"))+"\n").encode()
selected["transport/status.json"]=(status_data,0o400)
selected["transport/campaign-inventory.jsonl"]=(b"",0o400)
members=[{"path":name,"bytes":len(data),"sha256":digest(data),"mode":oct(mode)} for name,(data,mode) in sorted(selected.items())]
selected["transport/evidence-members.json"]=((json.dumps({"schema":"waferqeq.m4-run002-curated-evidence-members.v1","members":members},sort_keys=True,separators=(",",":"))+"\n").encode(),0o400)
fd=os.open(archive,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o400)
with os.fdopen(fd,"wb",closefd=True) as raw:
    with gzip.GzipFile(filename="",mode="wb",fileobj=raw,mtime=0) as gz:
        with tarfile.open(fileobj=gz,mode="w",format=tarfile.PAX_FORMAT) as tar:
            for name,(data,mode) in sorted(selected.items()):
                info=tarfile.TarInfo(name); info.size=len(data); info.mode=mode; info.mtime=0; info.uid=0; info.gid=0; info.uname="root"; info.gname="root"; tar.addfile(info,io.BytesIO(data))
    raw.flush(); os.fsync(raw.fileno())
__RUN002_FALLBACK_EVIDENCE_PY__
fi
readonly PRIMARY_ARCHIVE_STATUS EVIDENCE_ARCHIVE FRAME_TRANSPORT_STATUS

[[ -f "${EVIDENCE_ARCHIVE}" && ! -L "${EVIDENCE_ARCHIVE}" ]] || die 'terminal archive is missing or unsafe'
[[ "$(/usr/bin/stat -Lc '%a:%U:%G:%h' -- "${EVIDENCE_ARCHIVE}")" == '400:ubuntu:ubuntu:1' ]] \
  || die 'terminal archive metadata differs'
EVIDENCE_BYTES="$(/usr/bin/stat -Lc '%s' -- "${EVIDENCE_ARCHIVE}")"
EVIDENCE_SHA256="$(/usr/bin/sha256sum -- "${EVIDENCE_ARCHIVE}" | /usr/bin/awk '{print $1}')"
readonly EVIDENCE_BYTES EVIDENCE_SHA256
[[ "${EVIDENCE_BYTES}" =~ ^[1-9][0-9]*$ && "${EVIDENCE_SHA256}" =~ ^[0-9a-f]{64}$ ]] \
  || die 'terminal archive identity is malformed'

/usr/bin/printf 'RUN002_WRAPPER_EXIT_STATUS=%s\n' "${WRAPPER_STATUS}"
/usr/bin/printf 'RUN002_TRANSPORT_POSTVALIDATION_STATUS=%s\n' "${FRAME_TRANSPORT_STATUS}"
/usr/bin/printf 'RUN002_EVIDENCE_BEGIN\n'
/usr/bin/printf 'EVIDENCE_BYTES=%s\n' "${EVIDENCE_BYTES}"
/usr/bin/printf 'EVIDENCE_SHA256=%s\n' "${EVIDENCE_SHA256}"
/usr/bin/printf 'EVIDENCE_BASE64='
/usr/bin/base64 --wrap=0 -- "${EVIDENCE_ARCHIVE}"
/usr/bin/printf '\nRUN002_EVIDENCE_END\n'
/usr/bin/printf 'RUN002_TRANSPORT_COMPLETE\n'

if [[ "${WRAPPER_STATUS}" != '0' ]]; then
  exit "${WRAPPER_STATUS}"
fi
if [[ "${FRAME_TRANSPORT_STATUS}" != '0' ]]; then
  exit "${FRAME_TRANSPORT_STATUS}"
fi
exit 0
