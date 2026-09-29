import errno
import json
import os
from pathlib import Path
import stat
import sys


def fail(message: str) -> None:
    raise RuntimeError(message)


def mount_options(path: Path) -> set[str]:
    target = str(path)
    matches: list[set[str]] = []
    for line in Path("/proc/self/mountinfo").read_text(encoding="utf-8").splitlines():
        left, separator, right = line.partition(" - ")
        if not separator:
            fail("malformed mountinfo row")
        left_fields = left.split()
        right_fields = right.split()
        if len(left_fields) < 6 or len(right_fields) < 3:
            fail("short mountinfo row")
        if left_fields[4] == target:
            matches.append(set(left_fields[5].split(",")) | set(right_fields[2].split(",")))
    if len(matches) != 1:
        fail(f"expected one mountinfo row for {target}, observed {len(matches)}")
    return matches[0]


def require_read_only(path: Path) -> None:
    options = mount_options(path)
    if "ro" not in options or "rw" in options:
        fail(f"read-only mount options differ: {path}")


if len(sys.argv) != 8:
    fail("unexpected argv count")

ro_file = Path(sys.argv[1])
ro_dir = Path(sys.argv[2])
rw_dir = Path(sys.argv[3])
unbound_token = Path(sys.argv[4])
expected_file = sys.argv[5]
expected_dir = sys.argv[6]
expected_marker = sys.argv[7]
marker_path = rw_dir / "marker.txt"

require_read_only(ro_file)
require_read_only(ro_dir)
rw_options = mount_options(rw_dir)
if "rw" not in rw_options or "ro" in rw_options:
    fail("read-write bind mount options differ")

if ro_file.read_text(encoding="utf-8") != expected_file + "\n":
    fail("read-only file token differs")
ro_dir_token = ro_dir / "token.txt"
if ro_dir_token.read_text(encoding="utf-8") != expected_dir + "\n":
    fail("read-only directory token differs")
if unbound_token.exists() or unbound_token.is_symlink():
    fail("unbound control is unexpectedly visible")

try:
    descriptor = os.open(
        ro_file,
        os.O_WRONLY | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0),
    )
except OSError as exc:
    if exc.errno != errno.EROFS:
        raise
else:
    os.close(descriptor)
    fail("read-only file bind accepted a write")

forbidden = ro_dir / "must-not-create.txt"
try:
    descriptor = os.open(
        forbidden,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
        0o600,
    )
except OSError as exc:
    if exc.errno != errno.EROFS:
        raise
else:
    os.close(descriptor)
    fail("read-only directory bind accepted a write")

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
    "mountinfo_read_only_directory": True,
    "mountinfo_read_only_file": True,
    "mountinfo_read_write_directory": True,
    "read_only_directory_write_rejected_with_erofs": True,
    "read_only_file_write_rejected_with_erofs": True,
    "read_only_inputs_visible": True,
    "read_write_marker_created": True,
    "status": "mount-contract-passed",
    "unbound_control_visible": False,
}
print("RESULT_JSON=" + json.dumps(result, sort_keys=True, separators=(",", ":")))
