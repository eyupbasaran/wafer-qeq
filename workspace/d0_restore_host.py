#!/usr/bin/python3
"""Restore the pre-D0 repository without deleting or overwriting either tree."""

import ctypes
import json
import os
import stat
import subprocess


BASE = "/home/ubuntu"
LIVE = "wafer-qeq"
BACKUP = "wafer-qeq-pre-d0-20260729T222002Z"
DONE = "wafer-qeq-d0-v3-completed-1e5e9ef"
SERVICE = "actions.runner.eyupbasaran-cerebras-lab.cerebras-ec2.service"
D0_INODE = 849129
OLD_INODE = 1573083
RENAME_NOREPLACE = 1
RENAME_EXCHANGE = 2


def abort(message: str) -> None:
    raise RuntimeError(message)


def signature(value: os.stat_result) -> tuple[int, int, int, int, int, int]:
    return (
        value.st_dev,
        value.st_ino,
        stat.S_IFMT(value.st_mode),
        value.st_mode & 0o7777,
        value.st_uid,
        value.st_gid,
    )


if os.path.realpath(BASE) != BASE:
    abort(f"base realpath mismatch: {os.path.realpath(BASE)!r}")

parent_fd = os.open(
    BASE,
    os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
)


def lstat_at(name: str) -> os.stat_result | None:
    try:
        return os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
    except FileNotFoundError:
        return None


def require_directory(name: str, inode: int) -> os.stat_result:
    value = lstat_at(name)
    if value is None or not stat.S_ISDIR(value.st_mode) or value.st_ino != inode:
        observed = None if value is None else signature(value)
        abort(f"{name}: expected ordinary directory inode {inode}, got {observed}")
    return value


service_check = subprocess.run(
    [
        "/usr/bin/systemctl",
        "show",
        SERVICE,
        "--property=ActiveState",
        "--property=SubState",
        "--property=MainPID",
        "--no-pager",
    ],
    check=False,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True,
    env={"LANG": "C", "LC_ALL": "C", "PATH": "/usr/bin:/bin"},
)
service_properties = dict(
    line.split("=", 1)
    for line in service_check.stdout.splitlines()
    if "=" in line
)
if (
    service_check.returncode != 0
    or service_properties.get("ActiveState") != "inactive"
    or service_properties.get("SubState") != "dead"
    or service_properties.get("MainPID") != "0"
):
    abort(
        "runner is not inactive/dead with MainPID 0: "
        f"rc={service_check.returncode}, properties={service_properties}, "
        f"stderr={service_check.stderr!r}"
    )

base_stat = os.fstat(parent_fd)
d0_stat = require_directory(LIVE, D0_INODE)
old_stat = require_directory(BACKUP, OLD_INODE)
d0_signature = signature(d0_stat)
old_signature = signature(old_stat)
if (
    d0_stat.st_dev != old_stat.st_dev
    or d0_stat.st_dev != base_stat.st_dev
):
    abort(
        "restore roots are not on one filesystem: "
        f"base={base_stat.st_dev}, live={d0_stat.st_dev}, "
        f"backup={old_stat.st_dev}"
    )
if lstat_at(DONE) is not None:
    abort(f"completed target already exists: {signature(lstat_at(DONE))}")


def parent_pid(pid: int) -> int:
    try:
        with open(f"/proc/{pid}/status", encoding="ascii") as handle:
            for line in handle:
                if line.startswith("PPid:"):
                    return int(line.split()[1])
    except (FileNotFoundError, PermissionError, ProcessLookupError, OSError):
        pass
    return 0


ancestors: set[int] = set()
candidate = os.getpid()
while candidate > 1 and candidate not in ancestors:
    ancestors.add(candidate)
    candidate = parent_pid(candidate)

source_roots = (f"{BASE}/{LIVE}", f"{BASE}/{BACKUP}")


def underneath_source(value: str) -> bool:
    if value.endswith(" (deleted)"):
        value = value[: -len(" (deleted)")]
    return any(value == root or value.startswith(root + "/") for root in source_roots)


references: list[tuple[int, str, str]] = []
for process_entry in os.scandir("/proc"):
    if not process_entry.name.isdigit():
        continue
    pid = int(process_entry.name)
    if pid == os.getpid():
        continue
    for leaf in ("cwd", "root", "exe"):
        try:
            target = os.readlink(f"/proc/{pid}/{leaf}")
            if underneath_source(target):
                references.append((pid, leaf, target))
        except (FileNotFoundError, PermissionError, ProcessLookupError, OSError):
            pass
    try:
        for descriptor in os.scandir(f"/proc/{pid}/fd"):
            try:
                target = os.readlink(descriptor.path)
                if underneath_source(target):
                    references.append((pid, f"fd:{descriptor.name}", target))
            except (FileNotFoundError, PermissionError, ProcessLookupError, OSError):
                pass
    except (FileNotFoundError, PermissionError, ProcessLookupError, OSError):
        pass
    try:
        with open(
            f"/proc/{pid}/maps",
            encoding="utf-8",
            errors="replace",
        ) as handle:
            for line in handle:
                fields = line.rstrip("\n").split(None, 5)
                if len(fields) == 6 and underneath_source(fields[5]):
                    references.append((pid, "map", fields[5]))
    except (FileNotFoundError, PermissionError, ProcessLookupError, OSError):
        pass
    if pid not in ancestors:
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as handle:
                command = (
                    handle.read()
                    .replace(b"\0", b" ")
                    .decode("utf-8", errors="replace")
                )
            if any(root in command for root in source_roots):
                references.append((pid, "cmdline", command[:500]))
        except (FileNotFoundError, PermissionError, ProcessLookupError, OSError):
            pass

if references:
    abort(
        "process references exist under restore roots: "
        + json.dumps(references[:50], ensure_ascii=True)
    )

libc = ctypes.CDLL(None, use_errno=True)
try:
    renameat2 = libc.renameat2
except AttributeError:
    abort("libc has no renameat2; nothing changed")
renameat2.argtypes = [
    ctypes.c_int,
    ctypes.c_char_p,
    ctypes.c_int,
    ctypes.c_char_p,
    ctypes.c_uint,
]
renameat2.restype = ctypes.c_int


def rename(source: str, destination: str, flags: int) -> None:
    ctypes.set_errno(0)
    if (
        renameat2(
            parent_fd,
            os.fsencode(source),
            parent_fd,
            os.fsencode(destination),
            flags,
        )
        != 0
    ):
        error_number = ctypes.get_errno()
        raise OSError(
            error_number,
            os.strerror(error_number),
            f"{source}->{destination}",
        )


def require_signature(
    name: str,
    expected: tuple[int, int, int, int, int, int],
) -> None:
    value = lstat_at(name)
    if value is None or signature(value) != expected:
        observed = None if value is None else signature(value)
        abort(f"{name}: signature mismatch; want={expected}, got={observed}")


rename(LIVE, BACKUP, RENAME_EXCHANGE)
final_move_completed = False
try:
    os.fsync(parent_fd)
    require_signature(LIVE, old_signature)
    require_signature(BACKUP, d0_signature)
    rename(BACKUP, DONE, RENAME_NOREPLACE)
    final_move_completed = True
except BaseException as cause:
    if final_move_completed:
        abort(
            "failure after final rename; no automatic rollback; "
            f"runner must stay stopped: {cause!r}"
        )
    try:
        require_signature(LIVE, old_signature)
        require_signature(BACKUP, d0_signature)
        rename(LIVE, BACKUP, RENAME_EXCHANGE)
        os.fsync(parent_fd)
        require_signature(LIVE, d0_signature)
        require_signature(BACKUP, old_signature)
        print("RESTORE_ROLLBACK_OK")
    except BaseException as rollback:
        states = {
            name: (
                None
                if lstat_at(name) is None
                else signature(lstat_at(name))
            )
            for name in (LIVE, BACKUP, DONE)
        }
        abort(
            "CRITICAL: restore and rollback failed; runner must stay stopped; "
            f"cause={cause!r}; rollback={rollback!r}; "
            f"states={json.dumps(states, ensure_ascii=True)}"
        )
    raise RuntimeError(
        f"final move failed; original naming restored: {cause!r}"
    )

os.fsync(parent_fd)
require_signature(LIVE, old_signature)
require_signature(DONE, d0_signature)
if lstat_at(BACKUP) is not None:
    abort(
        "postcondition failed: old backup name still exists: "
        f"{signature(lstat_at(BACKUP))}"
    )

print(
    json.dumps(
        {
            "backup_absent": True,
            "completed_inode": lstat_at(DONE).st_ino,
            "live_inode": lstat_at(LIVE).st_ino,
            "status": "RESTORE_OK",
        },
        sort_keys=True,
    )
)
os.close(parent_fd)
