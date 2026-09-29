#!/bin/bash

# Compiler-free capability probe for the frozen Cerebras cs_python launcher.
# Required launch prefix:
# /usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin /usr/bin/bash --noprofile --norc

set -Eeuo pipefail
set -o noclobber
umask 077

die() {
  printf 'PROBE_ERROR: %s\n' "$*" >&2
  exit 1
}

[[ "$#" -eq 0 ]] || die 'This probe accepts no arguments.'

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
export APPTAINERENV_PYTHONDONTWRITEBYTECODE=1
export APPTAINERENV_PYTHONNOUSERSITE=1
export APPTAINERENV_PYTEST_DISABLE_PLUGIN_AUTOLOAD=1

readonly HOSTNAME_EXPECTED='ip-172-31-47-234'
readonly MACHINE_ID_SHA256='b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968'
readonly SDK_DIR='/home/ubuntu/software/cerebras/sdk/cs_sdk'
readonly SIF='${SDK_DIR}/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
readonly CS_PYTHON='${SDK_DIR}/cs_python'
readonly SIF_SHA256='4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
readonly CS_PYTHON_SHA256='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
readonly LAUNCHER_STDERR_BYTES=175
readonly LAUNCHER_STDERR_SHA256='e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e'
readonly PROBE_ROOT='/home/ubuntu/wafer-qeq-m4-cs-python-bind-probe-v1'
readonly LAUNCH_DIR='${PROBE_ROOT}/launch'
readonly RO_DIR='${PROBE_ROOT}/readonly-input'
readonly RW_DIR='${PROBE_ROOT}/readwrite-output'
readonly UNBOUND_DIR='${PROBE_ROOT}/unbound-control'
readonly EVIDENCE_DIR='${PROBE_ROOT}/evidence'
readonly TMP_ROOT='${PROBE_ROOT}/tmp'
readonly RUN002_CLAIM='/home/ubuntu/.waferqeq-m4-v2-run-002.claim'
readonly RUN002_RESULTS='/home/ubuntu/wafer-qeq-m4-active-run002/results/m4-v2-run-002'
readonly LOCK='/tmp/waferqeq-wse3-fabric-simulator.lock'
readonly RO_TOKEN='waferqeq-bind-probe-readonly-v1'
readonly RW_MARKER='waferqeq-bind-probe-readwrite-v1'

sha256_file() {
  /usr/bin/sha256sum -- "$1" | /usr/bin/awk '{print $1}'
}

assert_absent() {
  [[ ! -e "$1" && ! -L "$1" ]] || die "Path must be absent: $1"
}

assert_regular_nonsymlink() {
  [[ -f "$1" && ! -L "$1" ]] || die "Expected regular non-symlink file: $1"
}

verify_identity() {
  local path="$1"
  local expected="$2"
  assert_regular_nonsymlink "${path}"
  [[ "$(sha256_file "${path}")" == "${expected}" ]] \
    || die "SHA-256 mismatch: ${path}"
}

[[ "$(/usr/bin/id -un)" == 'ubuntu' ]] || die 'Probe must run as ubuntu.'
[[ "${HOME-}" == '/home/ubuntu' && "${USER-}" == 'ubuntu' \
    && "${LOGNAME-}" == 'ubuntu' ]] \
  || die 'Probe requires the disclosed minimal HOME/USER/LOGNAME environment.'
[[ "$(/usr/bin/hostname)" == "${HOSTNAME_EXPECTED}" ]] \
  || die 'Host identity differs.'
[[ "$(sha256_file /etc/machine-id)" == "${MACHINE_ID_SHA256}" ]] \
  || die 'Machine identity differs.'
verify_identity "${SIF}" "${SIF_SHA256}"
verify_identity "${CS_PYTHON}" "${CS_PYTHON_SHA256}"
[[ -x "${CS_PYTHON}" ]] || die 'Frozen cs_python is not executable.'
[[ "$(/usr/bin/singularity --version)" == 'apptainer version 1.5.1' ]] \
  || die 'Container runtime identity differs.'

assert_absent "${PROBE_ROOT}"
assert_absent "${RUN002_CLAIM}"
assert_absent "${RUN002_RESULTS}"

[[ ! -L "${LOCK}" ]] || die 'Simulator lock path is a symlink.'
if [[ ! -e "${LOCK}" ]]; then
  : >"${LOCK}" || die 'Could not exclusively create simulator lock file.'
fi
[[ -f "${LOCK}" && ! -L "${LOCK}" ]] \
  || die 'Simulator lock is not a regular non-symlink file.'
exec 9>>"${LOCK}"
/usr/bin/flock -n 9 || die 'Simulator lock is already held.'

/usr/bin/mkdir -m 700 -- "${PROBE_ROOT}"
/usr/bin/mkdir -m 700 -- \
  "${LAUNCH_DIR}" "${RO_DIR}" "${RW_DIR}" "${UNBOUND_DIR}" \
  "${EVIDENCE_DIR}" "${TMP_ROOT}"

printf '%s\n' "${RO_TOKEN}" >"${RO_DIR}/token.txt"
printf '%s\n' 'waferqeq-bind-probe-unbound-v1' >"${UNBOUND_DIR}/token.txt"
/usr/bin/chmod 400 -- "${RO_DIR}/token.txt" "${UNBOUND_DIR}/token.txt"

cat >"${LAUNCH_DIR}/probe.py" <<'PY'
import errno
import json
import os
from pathlib import Path
import stat
import sys


def fail(message: str) -> None:
    raise RuntimeError(message)


if len(sys.argv) != 7:
    fail("unexpected argv count")

ro_dir = Path(sys.argv[1])
rw_dir = Path(sys.argv[2])
unbound_token = Path(sys.argv[3])
expected_ro = sys.argv[4]
expected_marker = sys.argv[5]
marker_path = Path(sys.argv[6])

ro_token = ro_dir / "token.txt"
if ro_token.read_text(encoding="utf-8") != expected_ro + "\n":
    fail("read-only token differs")
if unbound_token.exists() or unbound_token.is_symlink():
    fail("unbound control is unexpectedly visible")

forbidden = ro_dir / "must-not-create.txt"
try:
    descriptor = os.open(
        forbidden,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
        0o600,
    )
except OSError as exc:
    if exc.errno not in {errno.EROFS, errno.EACCES, errno.EPERM}:
        raise
else:
    os.close(descriptor)
    fail("read-only bind accepted a write")

descriptor = os.open(
    marker_path,
    os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
    0o600,
)
with os.fdopen(descriptor, "wb") as handle:
    handle.write((expected_marker + "\n").encode("ascii"))
    handle.flush()
    os.fsync(handle.fileno())

mode = stat.S_IMODE(marker_path.stat().st_mode)
if mode != 0o600:
    fail("read-write marker mode differs")

result = {
    "read_only_input_visible": True,
    "read_only_write_rejected": True,
    "read_write_marker_created": True,
    "status": "mount-contract-passed",
    "unbound_control_visible": False,
}
print("RESULT_JSON=" + json.dumps(result, sort_keys=True, separators=(",", ":")))
PY
/usr/bin/chmod 400 -- "${LAUNCH_DIR}/probe.py"

process_census() {
  local phase="$1"
  local output="${EVIDENCE_DIR}/process-census-${phase}.txt"
  assert_absent "${output}"
  /usr/bin/ps -ww -eo pid=,ppid=,args= >"${output}"
  if /usr/bin/grep -E \
    '(commands_m4_sparse_multicast|m4_run002_activation_gate|run_m4_sparse_multicast|(^|[ /])cslc([ ]|$)|cs_sim|simfab|fabric_simulator|sdk_debug_shell|sdk-cbcore-.*[.]sif|(^|[ /])apptainer([ ]|$))' \
    "${output}" | /usr/bin/grep -v -- "$$" >"${EVIDENCE_DIR}/process-census-${phase}.relevant"; then
    die "Relevant process exists at ${phase}."
  fi
  : >"${EVIDENCE_DIR}/process-census-${phase}.relevant"
}

process_census pre

readonly APPTAINER_BINDPATH_VALUE="${RO_DIR}:${RO_DIR}:ro,${RW_DIR}:${RW_DIR}:rw"
export APPTAINER_BINDPATH="${APPTAINER_BINDPATH_VALUE}"
export TMPDIR="${TMP_ROOT}"

readonly STDOUT_PATH="${EVIDENCE_DIR}/probe.stdout"
readonly RAW_STDERR_PATH="${EVIDENCE_DIR}/probe.launcher-stderr"
readonly STATUS_PATH="${EVIDENCE_DIR}/probe.exit-status"
assert_absent "${STDOUT_PATH}"
assert_absent "${RAW_STDERR_PATH}"
assert_absent "${STATUS_PATH}"
assert_absent "${RW_DIR}/marker.txt"
assert_absent "${RO_DIR}/must-not-create.txt"

status=0
(
  cd -- "${LAUNCH_DIR}"
  [[ "${PWD}" == "${LAUNCH_DIR}" && "$(pwd -P)" == "${LAUNCH_DIR}" ]] \
    || exit 97
  exec "${CS_PYTHON}" -I -B "${LAUNCH_DIR}/probe.py" \
    "${RO_DIR}" "${RW_DIR}" "${UNBOUND_DIR}/token.txt" \
    "${RO_TOKEN}" "${RW_MARKER}" "${RW_DIR}/marker.txt"
) >"${STDOUT_PATH}" 2>"${RAW_STDERR_PATH}" || status=$?
printf '%s\n' "${status}" >"${STATUS_PATH}"
[[ "${status}" -eq 0 ]] || die "Frozen cs_python probe exited ${status}."

assert_regular_nonsymlink "${RAW_STDERR_PATH}"
[[ "$(/usr/bin/stat -c '%s' -- "${RAW_STDERR_PATH}")" -eq \
    "${LAUNCHER_STDERR_BYTES}" ]] \
  || die 'Launcher stderr byte count differs.'
[[ "$(sha256_file "${RAW_STDERR_PATH}")" == \
    "${LAUNCHER_STDERR_SHA256}" ]] \
  || die 'Launcher stderr digest differs.'

readonly EXPECTED_STDOUT='RESULT_JSON={"read_only_input_visible":true,"read_only_write_rejected":true,"read_write_marker_created":true,"status":"mount-contract-passed","unbound_control_visible":false}'
[[ "$(<"${STDOUT_PATH}")" == "${EXPECTED_STDOUT}" ]] \
  || die 'Probe RESULT_JSON differs.'
assert_regular_nonsymlink "${RW_DIR}/marker.txt"
[[ "$(/usr/bin/stat -c '%a' -- "${RW_DIR}/marker.txt")" == '600' ]] \
  || die 'Read-write marker host mode differs.'
[[ "$(<"${RW_DIR}/marker.txt")" == "${RW_MARKER}" ]] \
  || die 'Read-write marker host bytes differ.'
assert_absent "${RO_DIR}/must-not-create.txt"
[[ "$(<"${RO_DIR}/token.txt")" == "${RO_TOKEN}" ]] \
  || die 'Read-only host token changed.'
[[ "$(<"${UNBOUND_DIR}/token.txt")" == \
    'waferqeq-bind-probe-unbound-v1' ]] \
  || die 'Unbound host token changed.'
assert_absent "${RUN002_CLAIM}"
assert_absent "${RUN002_RESULTS}"

process_census post
printf '%s\n' "${APPTAINER_BINDPATH_VALUE}" \
  >"${EVIDENCE_DIR}/apptainer-bindpath.txt"
printf 'PROBE_COMPLETE root=%s evidence=%s stdout_sha256=%s marker_sha256=%s\n' \
  "${PROBE_ROOT}" "${EVIDENCE_DIR}" \
  "$(sha256_file "${STDOUT_PATH}")" \
  "$(sha256_file "${RW_DIR}/marker.txt")"
