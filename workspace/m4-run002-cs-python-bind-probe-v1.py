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
