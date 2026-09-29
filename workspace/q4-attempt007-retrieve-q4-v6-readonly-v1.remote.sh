#!/bin/bash

set -Eeuo pipefail
umask 077
export LC_ALL=C

# Python is isolated and bytecode-disabled. It performs one O_NOFOLLOW,
# O_NOATIME open, authenticates a stable single-fd snapshot, and emits only
# the already-authenticated Q4 bytes on stdout. No filesystem write is made.
exec /usr/bin/python3 -I -B -c '
import grp
import hashlib
import json
import os
import pwd
import socket
import stat

EXPECTED_USER = "ubuntu"
EXPECTED_GROUP = "ubuntu"
EXPECTED_HOST = "ip-172-31-47-234"
TARGET = "/home/ubuntu/wafer-qeq-m4-g10-9c920868-q4-attempt-007/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v6.json"
EXPECTED_BYTES = 29374
EXPECTED_SHA256 = "9816e7c4901a176e05d6ea680e4728f02c31f0136a7fedd58135c7f734b51212"


def fail(message):
    os.write(2, ("Q4_RETRIEVAL_ERROR: " + message + "\n").encode("ascii", "strict"))
    raise SystemExit(97)


def identity(observed):
    return (
        observed.st_dev,
        observed.st_ino,
        observed.st_mode,
        observed.st_nlink,
        observed.st_uid,
        observed.st_gid,
        observed.st_size,
        observed.st_mtime_ns,
        observed.st_ctime_ns,
    )


def reject_json_constant(value):
    raise ValueError("non-standard JSON constant: " + value)


def main():
    if pwd.getpwuid(os.geteuid()).pw_name != EXPECTED_USER:
        fail("wrong remote user")
    if grp.getgrgid(os.getegid()).gr_name != EXPECTED_GROUP:
        fail("wrong remote group")
    if socket.gethostname() != EXPECTED_HOST:
        fail("wrong remote host")
    if os.path.realpath(TARGET) != TARGET:
        fail("target path is noncanonical")
    before = os.lstat(TARGET)
    if not stat.S_ISREG(before.st_mode):
        fail("target is not a regular non-symlink file")
    if stat.S_IMODE(before.st_mode) != 0o600:
        fail("target mode differs from 0600")
    if pwd.getpwuid(before.st_uid).pw_name != EXPECTED_USER:
        fail("target owner differs")
    if grp.getgrgid(before.st_gid).gr_name != EXPECTED_GROUP:
        fail("target group differs")
    if before.st_nlink != 1:
        fail("target link count differs from one")
    if before.st_size != EXPECTED_BYTES:
        fail("target byte length differs")

    required_flags = ("O_CLOEXEC", "O_NOATIME", "O_NOFOLLOW")
    if any(not hasattr(os, name) for name in required_flags):
        fail("required read-only open flags are unavailable")
    flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOATIME | os.O_NOFOLLOW
    fd = os.open(TARGET, flags)
    try:
        opened = os.fstat(fd)
        if identity(opened) != identity(before):
            fail("target identity changed across O_NOFOLLOW open")
        chunks = []
        total = 0
        while True:
            chunk = os.read(fd, min(65536, EXPECTED_BYTES + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
            if total > EXPECTED_BYTES:
                fail("target grew beyond the frozen byte length")
        if total != EXPECTED_BYTES:
            fail("target read length differs")
        after_fd = os.fstat(fd)
        if identity(after_fd) != identity(opened):
            fail("open target identity changed during read")
        after_path = os.lstat(TARGET)
        if identity(after_path) != identity(opened):
            fail("target path identity changed during read")
    finally:
        os.close(fd)

    payload = b"".join(chunks)
    if hashlib.sha256(payload).hexdigest() != EXPECTED_SHA256:
        fail("target SHA-256 differs")
    if not payload.endswith(b"\n") or payload.count(b"\n") != 1:
        fail("target is not canonical one-line final-LF JSON")
    if b"\r" in payload or b"\x00" in payload:
        fail("target is not LF-only and NUL-free")
    try:
        text = payload.decode("utf-8", "strict")
        record = json.loads(text, parse_constant=reject_json_constant)
        canonical = (
            json.dumps(
                record,
                ensure_ascii=False,
                allow_nan=False,
                separators=(",", ":"),
                sort_keys=True,
            ).encode("utf-8")
            + b"\n"
        )
    except (UnicodeError, ValueError, TypeError) as error:
        fail("target JSON validation failed: " + str(error))
    if canonical != payload:
        fail("target JSON is not canonical UTF-8 sort-keys form")

    view = memoryview(payload)
    emitted = 0
    while emitted < len(view):
        emitted += os.write(1, view[emitted:])


try:
    main()
except SystemExit:
    raise
except (KeyError, OSError) as error:
    fail(type(error).__name__ + ": " + str(error))
'
