from __future__ import annotations

import ast
import copy
import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
READINESS_PATH = ROOT / "tools/exp016_d0r2_sdk_readiness.py"
SPEC = importlib.util.spec_from_file_location(
    "exp016_d0r2_sdk_readiness",
    READINESS_PATH,
)
assert SPEC is not None and SPEC.loader is not None
READINESS = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = READINESS
SPEC.loader.exec_module(READINESS)

POSIX_HOST = os.name == "posix" and hasattr(os, "getuid")


def _row(
    path: str,
    *,
    entry_type: str,
    mode_octal: str,
    inode: int,
    size_bytes: int = 0,
) -> dict[str, object]:
    return {
        "ctime_ns": 1,
        "device": 7,
        "gid": 1000,
        "inode": inode,
        "mode_octal": mode_octal,
        "mtime_ns": 1,
        "nlink": 1,
        "path": path,
        "size_bytes": size_bytes,
        "type": entry_type,
        "uid": 1000,
    }


def _root_row() -> dict[str, object]:
    return {
        **_row(
            READINESS.SDK_ROOT_TEXT,
            entry_type="directory",
            mode_octal="0755",
            inode=1,
        ),
        "resolved_path": READINESS.SDK_ROOT_TEXT,
    }


def _ready_snapshot(
    *,
    entries: list[dict[str, object]] | None = None,
    violations: list[dict[str, object]] | None = None,
    scan_complete: bool = True,
) -> dict[str, object]:
    rows = (
        [
            _row(
                "cslc",
                entry_type="file",
                mode_octal="0755",
                inode=2,
                size_bytes=413,
            )
        ]
        if entries is None
        else entries
    )
    return READINESS._snapshot(
        aggregate_size_bytes=sum(
            int(row["size_bytes"]) for row in rows if row["type"] == "file"
        ),
        entries=rows,
        root=_root_row(),
        scan_complete=scan_complete,
        violations=[] if violations is None else violations,
    )


def _synthetic_lock(
    tmp_path: Path,
) -> tuple[object, list[int]]:
    path = tmp_path / "compiler-simulator.lock"
    path.write_bytes(b"")
    path.chmod(0o600)
    descriptor = os.open(path, os.O_RDWR)
    info = os.fstat(descriptor)
    record = READINESS._lock_identity_record(
        info,
        descriptor=descriptor,
        path=path,
    )
    unlock_calls: list[int] = []
    token = object()
    state = READINESS._LockState(
        descriptor=descriptor,
        identity=READINESS._fingerprint(info),
        owner_token=token,
        path=path,
        record=record,
        unlock=unlock_calls.append,
    )
    return READINESS.ReadinessLock(state, token), unlock_calls


def _real_scan(root: Path, **kwargs: object) -> dict[str, object]:
    return READINESS._scan_sdk_tree_once(
        root,
        expected_uid=int(os.getuid()),
        _allow_root_sticky_ancestors=True,
        **kwargs,
    )


def _lock_observation(lock: object) -> dict[str, object]:
    identity = {
        "device": 9,
        "inode": 10,
        "mode_octal": "0600",
        "nlink": 1,
        "path": READINESS.SHARED_LOCK_PATH_TEXT,
        "resolved_path": READINESS.SHARED_LOCK_PATH_TEXT,
        "uid": 1000,
    }
    return {
        "acquired": True,
        "descriptor": lock.descriptor,
        **identity,
        "identity_sha256": READINESS._sha256(identity),
    }


def _install_synthetic_observers(
    monkeypatch: pytest.MonkeyPatch,
    snapshots: list[dict[str, object]],
) -> tuple[list[int], list[int]]:
    scan_calls: list[int] = []
    lock_checks: list[int] = []
    remaining = iter(copy.deepcopy(snapshots))

    def scan() -> dict[str, object]:
        scan_calls.append(len(scan_calls) + 1)
        return next(remaining)

    def check(lock: object) -> dict[str, object]:
        assert lock.active is True
        lock_checks.append(lock.descriptor)
        return _lock_observation(lock)

    monkeypatch.setattr(READINESS, "_scan_sdk_tree_once", scan)
    monkeypatch.setattr(READINESS, "_assert_lock_active", check)
    return scan_calls, lock_checks


def test_fixed_host_constants_and_non_authority_are_closed() -> None:
    assert READINESS.SDK_ROOT_TEXT == "/home/ubuntu/software/cerebras/sdk/cs_sdk"
    assert (
        READINESS.SHARED_LOCK_PATH_TEXT
        == "/home/ubuntu/wafer-qeq-evidence/compiler-simulator.lock"
    )
    assert READINESS.EXPECTED_UID == 1000
    assert READINESS.EXPECTED_SDK_ROOT_MODE == 0o755
    assert READINESS.READINESS_SCHEMA == "waferqeq.exp016.d0r2-sdk-readiness.v1"
    assert READINESS.AUTHORITY
    assert set(READINESS.AUTHORITY.values()) == {False}
    assert set(READINESS.ZERO_LAUNCH_COUNTS.values()) == {0}


def test_under_lock_success_runs_exactly_two_scans_and_retains_lock(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snapshot = _ready_snapshot()
    lock, _unlock_calls = _synthetic_lock(tmp_path)
    scan_calls, lock_checks = _install_synthetic_observers(
        monkeypatch,
        [snapshot, snapshot],
    )
    try:
        record = READINESS.evaluate_sdk_readiness_under_lock(lock)
        assert record["qualified"] is True
        assert record["claim_consumed"] is False
        assert record["launch_counts"] == READINESS.ZERO_LAUNCH_COUNTS
        assert record["scans"]["count"] == 2
        assert record["scans"]["first"] == snapshot
        assert record["scans"]["second"] == snapshot
        assert record["scans"]["identical"] is True
        assert (
            record["scans"]["first_sha256"]
            == record["scans"]["second_sha256"]
            == READINESS._sha256(snapshot)
        )
        assert record["shared_lock"]["active_after_readiness"] is True
        assert record["shared_lock"]["continuously_held_during_scans"] is True
        assert lock.active is True
        assert scan_calls == [1, 2]
        assert lock_checks == [lock.descriptor] * 3
    finally:
        lock.release()


def test_all_mode_violations_are_collected_without_fail_fast(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    entries = [
        _row(
            "bad-dir",
            entry_type="directory",
            mode_octal="0775",
            inode=2,
        ),
        _row(
            "bad-dir/a.bin",
            entry_type="file",
            mode_octal="0664",
            inode=3,
            size_bytes=1,
        ),
        _row(
            "bad-dir/b.bin",
            entry_type="file",
            mode_octal="0666",
            inode=4,
            size_bytes=1,
        ),
    ]
    violations = [
        READINESS._violation(
            "sdk-entry-writable-by-others",
            str(row["path"]),
            entry_type=str(row["type"]),
            mode_octal=str(row["mode_octal"]),
        )
        for row in entries
    ]
    snapshot = _ready_snapshot(entries=entries, violations=violations)
    lock, _unlock_calls = _synthetic_lock(tmp_path)
    _install_synthetic_observers(monkeypatch, [snapshot, snapshot])
    try:
        record = READINESS.evaluate_sdk_readiness_under_lock(lock)
    finally:
        lock.release()
    assert record["qualified"] is False
    assert record["scans"]["identical"] is True
    assert len(record["violations"]) == 3
    assert {row["path"] for row in record["violations"]} == {
        "bad-dir",
        "bad-dir/a.bin",
        "bad-dir/b.bin",
    }
    assert {row["code"] for row in record["violations"]} == {
        "sdk-entry-writable-by-others"
    }


def test_scan_drift_is_nonqualifying_even_when_each_scan_is_individually_safe(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = _ready_snapshot()
    second_entry = copy.deepcopy(first["entries"][0])
    second_entry["mtime_ns"] = 2
    second = _ready_snapshot(entries=[second_entry])
    lock, _unlock_calls = _synthetic_lock(tmp_path)
    scan_calls, _lock_checks = _install_synthetic_observers(
        monkeypatch,
        [first, second],
    )
    try:
        record = READINESS.evaluate_sdk_readiness_under_lock(lock)
    finally:
        lock.release()
    assert scan_calls == [1, 2]
    assert record["qualified"] is False
    assert record["scans"]["identical"] is False
    assert record["scans"]["first_sha256"] != record["scans"]["second_sha256"]
    assert record["violations"] == [
        {
            "code": "sdk-snapshot-drift",
            "path": READINESS.SDK_ROOT_TEXT,
            "type": "directory",
        }
    ]


def test_incomplete_identical_scans_remain_nonqualifying(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    violation = READINESS._violation(
        "sdk-entry-symlink",
        "unsafe-link",
        entry_type="symlink",
        mode_octal="0777",
    )
    snapshot = _ready_snapshot(
        entries=[
            {
                **_row(
                    "unsafe-link",
                    entry_type="symlink",
                    mode_octal="0777",
                    inode=3,
                ),
                "link_text": "target",
            }
        ],
        violations=[violation],
        scan_complete=False,
    )
    lock, _unlock_calls = _synthetic_lock(tmp_path)
    _install_synthetic_observers(monkeypatch, [snapshot, snapshot])
    try:
        record = READINESS.evaluate_sdk_readiness_under_lock(lock)
    finally:
        lock.release()
    assert record["scans"]["identical"] is True
    assert record["qualified"] is False
    assert record["violations"] == [violation]


def test_lock_identity_is_checked_before_between_and_after_scans(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snapshot = _ready_snapshot()
    lock, _unlock_calls = _synthetic_lock(tmp_path)
    observations = [
        _lock_observation(lock),
        {**_lock_observation(lock), "inode": 999},
        _lock_observation(lock),
    ]
    remaining = iter(observations)
    scan_calls: list[int] = []
    monkeypatch.setattr(READINESS, "_assert_lock_active", lambda _lock: next(remaining))
    monkeypatch.setattr(
        READINESS,
        "_scan_sdk_tree_once",
        lambda: scan_calls.append(1) or copy.deepcopy(snapshot),
    )
    try:
        with pytest.raises(READINESS.ReadinessError) as captured:
            READINESS.evaluate_sdk_readiness_under_lock(lock)
        assert captured.value.code == "shared-lock-raced"
        assert scan_calls == [1, 1]
        assert lock.active is True
    finally:
        lock.release()


def test_lock_transfer_preserves_descriptor_and_has_one_release_owner(
    tmp_path: Path,
) -> None:
    original, unlock_calls = _synthetic_lock(tmp_path)
    descriptor = original.descriptor
    record = original.record
    transferred = original.transfer()
    assert original.active is False
    assert transferred.active is True
    assert transferred.descriptor == descriptor
    assert transferred.record is record
    original.release()
    assert unlock_calls == []
    transferred.release()
    transferred.release()
    assert unlock_calls == [descriptor]
    assert record["release_attempted"] is True
    assert record["release_completed"] is True
    assert record["release_result"] == "released"


def test_advisory_wrapper_releases_only_after_readiness_record_is_built(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snapshot = _ready_snapshot()
    lock, unlock_calls = _synthetic_lock(tmp_path)
    descriptor = lock.descriptor
    monkeypatch.setattr(READINESS, "acquire_shared_lock", lambda: lock)
    _install_synthetic_observers(monkeypatch, [snapshot, snapshot])
    record = READINESS.evaluate_sdk_readiness()
    assert record["qualified"] is True
    assert record["shared_lock"]["descriptor"] == descriptor
    assert record["shared_lock"]["active_after_readiness"] is False
    assert record["shared_lock"]["release_attempted"] is True
    assert record["shared_lock"]["release_completed"] is True
    assert record["shared_lock"]["release_error_code"] is None
    assert record["shared_lock"]["release_result"] == "released"
    assert record["shared_lock"]["released_before_output"] is True
    assert lock.active is False
    assert unlock_calls == [descriptor]


def test_evaluate_rejects_transferred_and_wrong_owner_without_scanning(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original, _unlock_calls = _synthetic_lock(tmp_path)
    owner = original.transfer()
    scan_calls: list[int] = []
    monkeypatch.setattr(
        READINESS,
        "_scan_sdk_tree_once",
        lambda: scan_calls.append(1) or _ready_snapshot(),
    )
    impostor = READINESS.ReadinessLock(owner._state, object())
    try:
        for inactive in (original, impostor):
            with pytest.raises(READINESS.ReadinessError) as captured:
                READINESS.evaluate_sdk_readiness_under_lock(inactive)
            assert captured.value.code == "shared-lock-owner-inactive"
        assert scan_calls == []
        assert owner.active is True
    finally:
        owner.release()


def test_snapshot_and_violation_order_is_canonical() -> None:
    first_entry = _row(
        "z-file",
        entry_type="file",
        mode_octal="0644",
        inode=2,
        size_bytes=1,
    )
    second_entry = _row(
        "a-file",
        entry_type="file",
        mode_octal="0644",
        inode=3,
        size_bytes=1,
    )
    first_violation = READINESS._violation(
        "z-code",
        "z-file",
        entry_type="file",
    )
    second_violation = READINESS._violation(
        "a-code",
        "a-file",
        entry_type="file",
    )
    forward = _ready_snapshot(
        entries=[first_entry, second_entry],
        violations=[first_violation, second_violation],
    )
    reverse = _ready_snapshot(
        entries=[second_entry, first_entry],
        violations=[second_violation, first_violation],
    )
    assert forward == reverse
    assert READINESS.canonical_record_bytes(
        forward
    ) == READINESS.canonical_record_bytes(reverse)
    assert [row["path"] for row in forward["entries"]] == ["a-file", "z-file"]


def test_advisory_failure_preserves_acquisition_partial_scan_and_release_truth(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snapshot = _ready_snapshot()
    lock, unlock_calls = _synthetic_lock(tmp_path)
    descriptor = lock.descriptor
    checks = 0

    def check(owner: object) -> dict[str, object]:
        nonlocal checks
        checks += 1
        if checks == 2:
            raise READINESS.ReadinessError(
                "shared-lock-raced",
                "synthetic between-scan identity failure",
            )
        return _lock_observation(owner)

    monkeypatch.setattr(READINESS, "acquire_shared_lock", lambda: lock)
    monkeypatch.setattr(READINESS, "_assert_lock_active", check)
    monkeypatch.setattr(
        READINESS,
        "_scan_sdk_tree_once",
        lambda: copy.deepcopy(snapshot),
    )
    record = READINESS.evaluate_sdk_readiness()
    assert record["qualified"] is False
    assert record["scans"]["count"] == 1
    assert record["scans"]["first"] == snapshot
    assert record["scans"]["first_sha256"] == READINESS._sha256(snapshot)
    assert record["scans"]["second"] is None
    assert record["shared_lock"]["acquired"] is True
    assert record["shared_lock"]["descriptor"] == descriptor
    assert record["shared_lock"]["release_completed"] is True
    assert record["shared_lock"]["released_before_output"] is True
    assert any(row["code"] == "shared-lock-raced" for row in record["violations"])
    assert unlock_calls == [descriptor]


def test_advisory_unexpected_scan_error_is_canonical_and_releases(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lock, unlock_calls = _synthetic_lock(tmp_path)
    descriptor = lock.descriptor

    def fail_scan() -> dict[str, object]:
        raise OSError("synthetic unexpected scan failure")

    monkeypatch.setattr(READINESS, "acquire_shared_lock", lambda: lock)
    monkeypatch.setattr(READINESS, "_assert_lock_active", _lock_observation)
    monkeypatch.setattr(READINESS, "_scan_sdk_tree_once", fail_scan)

    record = READINESS.evaluate_sdk_readiness()

    assert record["qualified"] is False
    assert record["scans"]["count"] == 0
    assert record["shared_lock"]["acquired"] is True
    assert record["shared_lock"]["active_after_readiness"] is False
    assert record["shared_lock"]["release_attempted"] is True
    assert record["shared_lock"]["release_completed"] is True
    assert record["shared_lock"]["release_result"] == "released"
    assert record["shared_lock"]["released_before_output"] is True
    assert any(
        row["code"] == "sdk-readiness-evaluation-error" for row in record["violations"]
    )
    assert unlock_calls == [descriptor]
    assert READINESS.canonical_record_bytes(record) == READINESS.canonical_record_bytes(
        copy.deepcopy(record)
    )


def test_canonical_record_is_ascii_sorted_compact_json_plus_lf(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snapshot = _ready_snapshot()
    lock, _unlock_calls = _synthetic_lock(tmp_path)
    _install_synthetic_observers(monkeypatch, [snapshot, snapshot])
    try:
        record = READINESS.evaluate_sdk_readiness_under_lock(lock)
    finally:
        lock.release()
    raw = READINESS.canonical_record_bytes(record)
    assert raw.endswith(b"\n")
    assert not raw.endswith(b"\n\n")
    assert b"\r" not in raw
    assert raw == (
        json.dumps(
            json.loads(raw),
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
        + b"\n"
    )


def test_module_has_no_claim_creation_or_child_process_launch_surface() -> None:
    source = READINESS_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported_roots: set[str] = set()
    defined_functions: set[str] = set()
    called_attributes: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_roots.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imported_roots.add(node.module.split(".", 1)[0])
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defined_functions.add(node.name)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            called_attributes.add(node.func.attr)
    assert imported_roots.isdisjoint({"asyncio", "multiprocessing", "subprocess"})
    assert called_attributes.isdisjoint(
        {
            "create_subprocess_exec",
            "create_subprocess_shell",
            "execv",
            "execve",
            "fork",
            "popen",
            "posix_spawn",
            "posix_spawnp",
            "run",
            "spawn",
            "system",
        }
    )
    assert all("claim" not in name for name in defined_functions)


def _bind_real_lock_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Path:
    path = tmp_path / "compiler-simulator.lock"
    monkeypatch.setattr(READINESS, "SHARED_LOCK_PATH", path)
    monkeypatch.setattr(READINESS, "SHARED_LOCK_PATH_TEXT", path.as_posix())
    monkeypatch.setattr(READINESS, "EXPECTED_UID", int(os.getuid()))
    return path


@pytest.mark.skipif(
    not POSIX_HOST,
    reason="real flock transfer requires POSIX descriptor APIs",
)
def test_real_flock_survives_transfer_and_releases_exactly_once(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import fcntl

    path = _bind_real_lock_path(tmp_path, monkeypatch)
    original = READINESS.acquire_shared_lock(_allow_root_sticky_ancestors=True)
    descriptor = original.descriptor
    transferred = original.transfer()
    competitor = os.open(path, os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        with pytest.raises(BlockingIOError):
            fcntl.flock(competitor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        original.release()
        with pytest.raises(BlockingIOError):
            fcntl.flock(competitor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert transferred.descriptor == descriptor
        transferred.release()
        transferred.release()
        fcntl.flock(competitor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(competitor, fcntl.LOCK_UN)
        assert transferred.record["release_completed"] is True
        identity_keys = (
            "ctime_ns",
            "device",
            "gid",
            "inode",
            "mode_octal",
            "mtime_ns",
            "nlink",
            "path",
            "resolved_path",
            "size_bytes",
            "uid",
        )
        identity = {key: transferred.record[key] for key in identity_keys}
        assert transferred.record["identity_sha256"] == READINESS._sha256(identity)
    finally:
        if transferred.active:
            transferred.release()
        os.close(competitor)


@pytest.mark.skipif(
    not POSIX_HOST,
    reason="unsafe lock-type prevalidation requires POSIX descriptor APIs",
)
@pytest.mark.parametrize("kind", ("directory", "fifo", "symlink"))
def test_real_lock_rejects_unsafe_existing_type_before_open(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    kind: str,
) -> None:
    path = _bind_real_lock_path(tmp_path, monkeypatch)
    if kind == "directory":
        path.mkdir(mode=0o700)
    elif kind == "fifo":
        os.mkfifo(path, 0o600)
    else:
        target = tmp_path / "target"
        target.write_bytes(b"")
        path.symlink_to(target.name)
    with pytest.raises(READINESS.ReadinessError) as captured:
        READINESS.acquire_shared_lock(_allow_root_sticky_ancestors=True)
    assert captured.value.code == "shared-lock-unsafe"


@pytest.mark.skipif(
    not POSIX_HOST,
    reason="strict ancestor-mode custody requires POSIX descriptor APIs",
)
def test_real_scan_rejects_group_writable_ancestor(
    tmp_path: Path,
) -> None:
    unsafe = tmp_path / "unsafe"
    unsafe.mkdir(mode=0o755)
    unsafe.chmod(0o775)
    sdk = unsafe / "sdk"
    sdk.mkdir(mode=0o755)
    sdk.chmod(0o755)
    snapshot = _real_scan(sdk)
    assert snapshot["scan_complete"] is False
    assert any(
        row["code"] == "directory-chain-unsafe" for row in snapshot["violations"]
    )


@pytest.mark.skipif(
    not POSIX_HOST,
    reason="exact mode/UID and descriptor-relative scan requires POSIX UID 1000",
)
def test_real_scan_accepts_safe_nested_tree(tmp_path: Path) -> None:
    sdk = tmp_path / "sdk"
    sdk.mkdir(mode=0o755)
    sdk.chmod(0o755)
    nested = sdk / "nested"
    nested.mkdir(mode=0o755)
    nested.chmod(0o755)
    payload = nested / "payload.bin"
    payload.write_bytes(b"abc")
    payload.chmod(0o644)
    snapshot = _real_scan(sdk)
    assert snapshot["scan_complete"] is True
    assert snapshot["violations"] == []
    assert snapshot["entry_count"] == 2
    assert snapshot["aggregate_size_bytes"] == 3
    assert [row["path"] for row in snapshot["entries"]] == [
        "nested",
        "nested/payload.bin",
    ]


@pytest.mark.skipif(
    not POSIX_HOST,
    reason="exact mode/UID and descriptor-relative scan requires POSIX UID 1000",
)
def test_real_scan_collects_every_writable_file_and_directory(
    tmp_path: Path,
) -> None:
    sdk = tmp_path / "sdk"
    sdk.mkdir(mode=0o755)
    sdk.chmod(0o755)
    bad_dir = sdk / "bad-dir"
    bad_dir.mkdir(mode=0o775)
    bad_dir.chmod(0o775)
    first = bad_dir / "first.bin"
    first.write_bytes(b"a")
    first.chmod(0o664)
    second = sdk / "second.bin"
    second.write_bytes(b"b")
    second.chmod(0o666)
    snapshot = _real_scan(sdk)
    mode_violations = [
        row
        for row in snapshot["violations"]
        if row["code"] == "sdk-entry-writable-by-others"
    ]
    assert snapshot["scan_complete"] is True
    assert {row["path"] for row in mode_violations} == {
        "bad-dir",
        "bad-dir/first.bin",
        "second.bin",
    }


@pytest.mark.skipif(
    not POSIX_HOST,
    reason="symlink custody requires POSIX UID 1000",
)
def test_real_scan_records_bounded_link_text_but_rejects_symlink(
    tmp_path: Path,
) -> None:
    sdk = tmp_path / "sdk"
    sdk.mkdir(mode=0o755)
    sdk.chmod(0o755)
    target = sdk / "target"
    target.write_bytes(b"x")
    target.chmod(0o644)
    (sdk / "link").symlink_to("target")
    snapshot = _real_scan(sdk)
    link = next(row for row in snapshot["entries"] if row["path"] == "link")
    assert link["type"] == "symlink"
    assert link["link_text"] == "target"
    assert any(
        row["code"] == "sdk-entry-symlink" and row["path"] == "link"
        for row in snapshot["violations"]
    )


@pytest.mark.skipif(
    not POSIX_HOST,
    reason="special-file custody requires POSIX UID 1000",
)
def test_real_scan_rejects_unsafe_entry_type(tmp_path: Path) -> None:
    sdk = tmp_path / "sdk"
    sdk.mkdir(mode=0o755)
    sdk.chmod(0o755)
    os.mkfifo(sdk / "pipe", 0o600)
    snapshot = _real_scan(sdk)
    assert snapshot["scan_complete"] is False
    assert any(
        row["code"] == "sdk-entry-unsafe-type" and row["path"] == "pipe"
        for row in snapshot["violations"]
    )


@pytest.mark.skipif(
    not POSIX_HOST,
    reason="bounded descriptor-relative scan requires POSIX UID 1000",
)
def test_real_scan_fails_closed_at_entry_and_aggregate_bounds(
    tmp_path: Path,
) -> None:
    sdk = tmp_path / "sdk"
    sdk.mkdir(mode=0o755)
    sdk.chmod(0o755)
    for name in ("a", "b"):
        path = sdk / name
        path.write_bytes(b"x")
        path.chmod(0o644)
    entry_bounded = _real_scan(sdk, maximum_entries=1)
    assert entry_bounded["scan_complete"] is False
    assert any(
        row["code"] == "sdk-tree-entry-bound-exceeded"
        for row in entry_bounded["violations"]
    )
    byte_bounded = _real_scan(
        sdk,
        maximum_aggregate_size=1,
    )
    assert any(
        row["code"] == "sdk-tree-aggregate-size-bound-exceeded"
        for row in byte_bounded["violations"]
    )


@pytest.mark.skipif(
    not POSIX_HOST,
    reason="race injection requires POSIX descriptor-relative stat",
)
def test_real_scan_detects_file_identity_race(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sdk = tmp_path / "sdk"
    sdk.mkdir(mode=0o755)
    sdk.chmod(0o755)
    payload = sdk / "payload.bin"
    payload.write_bytes(b"x")
    payload.chmod(0o644)
    payload_info = payload.stat()
    payload_identity = (int(payload_info.st_dev), int(payload_info.st_ino))
    real_fstat = os.fstat
    race_injected = False

    def raced_fstat(descriptor: int) -> os.stat_result:
        nonlocal race_injected
        info = real_fstat(descriptor)
        identity = (int(info.st_dev), int(info.st_ino))
        if not race_injected and identity == payload_identity:
            payload.chmod(0o600)
            race_injected = True
        return info

    monkeypatch.setattr(READINESS.os, "fstat", raced_fstat)
    snapshot = _real_scan(sdk)
    assert race_injected is True
    assert snapshot["scan_complete"] is False
    assert any(
        row["code"] == "sdk-entry-raced" and row["path"] == "payload.bin"
        for row in snapshot["violations"]
    )
