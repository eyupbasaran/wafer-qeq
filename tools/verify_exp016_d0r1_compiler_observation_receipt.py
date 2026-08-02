"""Independently verify an Experiment016 D0R1 compiler-observation receipt.

Offline verification authenticates retained bytes but never advances F0.
Same-host verification rebinds the live source gates, controls, G1-L record,
launcher chain, external TCB, and retained importer observation.  It never
invokes the compiler, simulator, runtime, network, or WSE.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import importlib
import json
import os
import re
import stat
import sys
from pathlib import Path, PurePosixPath
from typing import Final

CONTRACT = importlib.import_module("experiments.016_generic_csl_backend.d0r1_contract")

RESULT_SCHEMA: Final = CONTRACT.VERIFICATION_SCHEMA
RESULT_VERSION: Final = 1
RECEIPT_BYTES_MODE: Final = "receipt-bytes"
OFFLINE_ARTIFACTS_MODE: Final = "offline-artifacts"
SAME_HOST_LIVE_MODE: Final = "same-host-live"
MAX_SOURCE_EVIDENCE_BYTES: Final = 64 * 1024 * 1024
MAX_CONTROL_BYTES: Final = 256 * 1024 * 1024
LOGICAL_EXTERNAL_ROLES: Final = frozenset({"in_sif_cslc_driver", "in_sif_python"})
SHADOW_NAMES: Final = ("bash", "dirname", "realpath", "singularity", "tr")
BOUNDED_FAILURE_ERROR_POLICIES: Final = {
    "post-import-tree-observation-failed": (
        "post-import-tree-observation-failed",
        "post-import worker inventory failed: ",
    ),
    "pre-census-failed": ("exclusivity", "preflight process census failed: "),
    "pre-import-tree-observation-failed": (
        "pre-import-tree-observation-failed",
        "one or more pre-import worker inventories failed: ",
    ),
}
TREE_FAILURE_STAGES: Final = frozenset(
    {
        "post-import-tree-observation-failed",
        "post-import-tree-race",
        "pre-import-tree-observation-failed",
        "pre-import-tree-race",
    }
)


class D0R1ReceiptVerificationError(ValueError):
    """A deterministic D0R1 verification rejection."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _reject(code: str, message: str) -> None:
    raise D0R1ReceiptVerificationError(code, message)


def canonical_json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=True,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("ascii")


def _pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            _reject("E101", "JSON contains a duplicate key")
        value[key] = item
    return value


def _parse_canonical(payload: bytes, context: str) -> dict[str, object]:
    if not payload.endswith(b"\n") or payload.startswith(b"\xef\xbb\xbf"):
        _reject("E101", f"{context} is not canonical JSON plus LF")
    try:
        text = payload[:-1].decode("ascii")
        value = json.loads(
            text,
            object_pairs_hook=_pairs,
            parse_constant=lambda _value: _reject(
                "E101", f"{context} contains a non-finite number"
            ),
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise D0R1ReceiptVerificationError(
            "E101", f"{context} is not strict ASCII JSON"
        ) from error
    if type(value) is not dict or canonical_json_bytes(value) + b"\n" != payload:
        _reject("E101", f"{context} canonical bytes differ")
    return value


def _fingerprint(info: os.stat_result) -> tuple[int, ...]:
    return (
        int(info.st_dev),
        int(info.st_ino),
        int(info.st_mode),
        int(info.st_nlink),
        int(getattr(info, "st_uid", 0)),
        int(getattr(info, "st_gid", 0)),
        int(info.st_size),
        int(getattr(info, "st_mtime_ns", 0)),
        int(getattr(info, "st_ctime_ns", 0)),
    )


def _regular_stat(
    path: Path,
    *,
    maximum: int,
    modes: frozenset[str],
) -> tuple[Path, os.stat_result]:
    try:
        named = path.lstat()
        resolved = path.resolve(strict=True)
    except OSError as error:
        raise D0R1ReceiptVerificationError(
            "E110", "evidence path cannot resolve"
        ) from error
    reparse = int(getattr(named, "st_file_attributes", 0)) & 0x400
    mode = f"{stat.S_IMODE(named.st_mode):04o}"
    if (
        not stat.S_ISREG(named.st_mode)
        or stat.S_ISLNK(named.st_mode)
        or reparse
        or named.st_nlink != 1
        or named.st_size > maximum
        or mode not in modes
        or resolved != path.resolve(strict=False)
    ):
        _reject("E110", "evidence file identity is unsafe")
    return resolved, named


def _read_regular(
    path: Path,
    *,
    maximum: int,
    modes: frozenset[str] = frozenset({"0600", "0644"}),
) -> tuple[bytes, dict[str, object]]:
    resolved, named = _regular_stat(path, maximum=maximum, modes=modes)
    flags = os.O_RDONLY | int(getattr(os, "O_CLOEXEC", 0))
    flags |= int(getattr(os, "O_NOFOLLOW", 0))
    try:
        descriptor = os.open(path, flags)
        try:
            opened = os.fstat(descriptor)
            if _fingerprint(opened) != _fingerprint(named):
                _reject("E110", "evidence file changed before read")
            chunks: list[bytes] = []
            total = 0
            while True:
                chunk = os.read(descriptor, min(1 << 20, maximum + 1 - total))
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
                if total > maximum:
                    _reject("E110", "evidence file exceeds its bound")
            after = os.fstat(descriptor)
        finally:
            os.close(descriptor)
    except OSError as error:
        raise D0R1ReceiptVerificationError(
            "E110", "evidence file cannot be read safely"
        ) from error
    if _fingerprint(after) != _fingerprint(opened):
        _reject("E110", "evidence file changed during read")
    payload = b"".join(chunks)
    return payload, {
        "mode_octal": f"{stat.S_IMODE(opened.st_mode):04o}",
        "path": str(resolved),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }


def _hash_regular(
    path: Path,
    expected: dict[str, object],
    *,
    maximum: int,
) -> None:
    size = int(expected["size_bytes"])
    resolved, named = _regular_stat(
        path,
        maximum=maximum,
        modes=frozenset({str(expected["mode_octal"])}),
    )
    if size != named.st_size or str(resolved) != str(expected["resolved_path"]):
        _reject("E510", "live external-TCB identity differs")
    digest = hashlib.sha256()
    flags = os.O_RDONLY | int(getattr(os, "O_CLOEXEC", 0))
    flags |= int(getattr(os, "O_NOFOLLOW", 0))
    try:
        descriptor = os.open(path, flags)
        try:
            opened = os.fstat(descriptor)
            if _fingerprint(opened) != _fingerprint(named):
                _reject("E510", "external-TCB file raced before hashing")
            while True:
                chunk = os.read(descriptor, 1 << 20)
                if not chunk:
                    break
                digest.update(chunk)
            after = os.fstat(descriptor)
        finally:
            os.close(descriptor)
    except OSError as error:
        raise D0R1ReceiptVerificationError(
            "E510", "external-TCB file cannot be hashed"
        ) from error
    if (
        _fingerprint(after) != _fingerprint(opened)
        or digest.hexdigest() != expected["sha256"]
    ):
        _reject("E510", "live external-TCB hash differs")


def _embedded_payload(evidence: object, context: str) -> bytes:
    if type(evidence) is not dict or type(evidence.get("payload_b64")) is not str:
        _reject("E120", f"{context} embedded payload is absent")
    try:
        payload = base64.b64decode(evidence["payload_b64"], validate=True)
    except (ValueError, TypeError) as error:
        raise D0R1ReceiptVerificationError(
            "E120", f"{context} embedded payload is malformed"
        ) from error
    if len(payload) != evidence.get("size_bytes") or hashlib.sha256(
        payload
    ).hexdigest() != evidence.get("sha256"):
        _reject("E120", f"{context} embedded identity differs")
    return payload


def _verify_bounded_failure_error(receipt: dict[str, object]) -> None:
    errors = receipt.get("errors")
    if type(errors) is not list:
        _reject("E210", "terminal error collection is malformed")
    for error in errors:
        if type(error) is not dict:
            _reject("E210", "terminal error row is malformed")
        code = error.get("code")
        if code not in BOUNDED_FAILURE_ERROR_POLICIES:
            continue
        expected_stage, prefix = BOUNDED_FAILURE_ERROR_POLICIES[code]
        if (
            error.get("stage") != expected_stage
            or type(error.get("message")) is not str
            or re.fullmatch(
                re.escape(prefix) + r"[A-Za-z_][A-Za-z0-9_]{0,127}",
                error["message"],
            )
            is None
        ):
            _reject("E210", "bounded terminal error binding differs")


def _verify_tree_failure_binding(receipt: dict[str, object]) -> None:
    worker = receipt.get("worker_evidence")
    if type(worker) is not dict:
        _reject("E210", "worker evidence is malformed")
    stage = worker.get("stage")
    if stage not in TREE_FAILURE_STAGES:
        return
    errors = receipt.get("errors")
    outcome = receipt.get("outcome")
    observations = worker.get("tree_observations")
    if (
        type(errors) is not list
        or len(errors) != 1
        or type(errors[0]) is not dict
        or errors[0].get("code") != stage
        or errors[0].get("stage") != stage
        or type(outcome) is not dict
        or outcome.get("status") != CONTRACT.COLLECTION_FAILURE_STATUS
        or outcome.get("reason_codes") != [stage]
        or type(observations) is not list
    ):
        _reject("E210", "worker tree failure root binding differs")
    phases = [row.get("phase") if type(row) is dict else None for row in observations]
    trees = [row.get("tree") if type(row) is dict else None for row in observations]
    if stage.startswith("pre-import-"):
        if (
            phases != ["pre-import-1", "pre-import-2"]
            or worker.get("tree") is not None
            or worker.get("importer") is not None
        ):
            _reject("E210", "pre-import failure evidence differs")
        if stage == "pre-import-tree-observation-failed":
            if trees[0] is not None and trees[1] is not None:
                _reject("E210", "pre-import observation failure has two trees")
        elif trees[0] is None or trees[1] is None or trees[0] == trees[1]:
            _reject("E210", "pre-import race lacks two differing trees")
        return
    if (
        phases != ["pre-import-1", "pre-import-2", "post-import"]
        or trees[0] is None
        or trees[0] != trees[1]
        or worker.get("tree") != trees[0]
        or worker.get("importer") is None
    ):
        _reject("E210", "post-import failure prerequisites differ")
    if stage == "post-import-tree-observation-failed":
        if trees[2] is not None:
            _reject("E210", "post-import observation failure retained a tree")
    elif trees[2] is None or trees[2] == trees[0]:
        _reject("E210", "post-import race lacks a differing tree")


def load_receipt_bytes(payload: bytes) -> tuple[dict[str, object], bool]:
    if len(payload) > CONTRACT.MAX_RECEIPT_BYTES:
        _reject("E100", "D0R1 receipt exceeds its bound")
    receipt = _parse_canonical(payload, "D0R1 receipt")
    try:
        CONTRACT.validate_receipt(receipt)
    except CONTRACT.D0R1ContractError as error:
        raise D0R1ReceiptVerificationError(
            "E200", "D0R1 receipt violates the frozen contract"
        ) from error
    _verify_bounded_failure_error(receipt)
    _verify_tree_failure_binding(receipt)
    outcome = receipt["outcome"]
    assert isinstance(outcome, dict)
    return receipt, outcome["status"] == CONTRACT.PASS_STATUS


def receipt_sha256(payload: bytes) -> str:
    load_receipt_bytes(payload)
    return hashlib.sha256(payload).hexdigest()


def _result(
    receipt: dict[str, object],
    passing: bool,
    payload: bytes,
    *,
    mode: str,
    live: bool,
) -> dict[str, object]:
    advancing = passing and live
    if advancing:
        status = "verified-compiler-observation-recorded"
    elif passing:
        status = "verified-structural-compiler-observation"
    else:
        status = "verified-terminal-nonadvancing"
    outcome = receipt["outcome"]
    assert isinstance(outcome, dict)
    return {
        "advances_to_f0": advancing,
        "authority": dict(CONTRACT.AUTHORITY),
        "compiler_observation_recorded": advancing,
        "receipt_sha256": hashlib.sha256(payload).hexdigest(),
        "receipt_status": outcome["status"],
        "same_host_live_checks_performed": live,
        "schema": RESULT_SCHEMA,
        "status": status,
        "verification_mode": mode,
        "version": RESULT_VERSION,
    }


def verify_receipt_bytes(payload: bytes) -> dict[str, object]:
    receipt, passing = load_receipt_bytes(payload)
    return _result(
        receipt,
        passing,
        payload,
        mode=RECEIPT_BYTES_MODE,
        live=False,
    )


def verify_receipt_path(path: str | Path) -> dict[str, object]:
    payload, _identity = _read_regular(
        Path(path),
        maximum=CONTRACT.MAX_RECEIPT_BYTES,
        modes=frozenset({"0600"}),
    )
    return verify_receipt_bytes(payload)


def _compare_explicit_file(
    evidence: dict[str, object],
    path: Path,
    *,
    basename: str,
    same_host: bool,
) -> dict[str, object]:
    if path.name != basename:
        _reject("E300", "explicit source evidence basename differs")
    payload, identity = _read_regular(
        path,
        maximum=MAX_SOURCE_EVIDENCE_BYTES,
    )
    if payload != _embedded_payload(evidence, basename):
        _reject("E300", "explicit source evidence bytes differ")
    if (
        identity["mode_octal"] != evidence["mode_octal"]
        or identity["sha256"] != evidence["sha256"]
        or identity["size_bytes"] != evidence["size_bytes"]
    ):
        _reject("E300", "explicit source evidence identity differs")
    if same_host and identity["path"] != evidence["path"]:
        _reject("E300", "explicit source evidence residency differs")
    return _parse_canonical(payload, basename)


def _verify_explicit_source(
    receipt: dict[str, object],
    source_receipt_path: Path,
    source_outer_result_path: Path,
    *,
    same_host: bool,
) -> tuple[dict[str, object], dict[str, object]]:
    try:
        if source_receipt_path.resolve(strict=True) == source_outer_result_path.resolve(
            strict=True
        ):
            _reject("E300", "explicit source evidence aliases")
    except OSError as error:
        raise D0R1ReceiptVerificationError(
            "E300", "explicit source evidence cannot resolve"
        ) from error
    gates = receipt["gates"]
    assert isinstance(gates, dict)
    source_gate = gates["source"]
    assert isinstance(source_gate, dict)
    source_record = _compare_explicit_file(
        source_gate["receipt"],
        source_receipt_path,
        basename=CONTRACT.SOURCE_GATE_RECEIPT_BASENAME,
        same_host=same_host,
    )
    outer_record = _compare_explicit_file(
        source_gate["outer_result"],
        source_outer_result_path,
        basename=CONTRACT.SOURCE_GATE_OUTER_BASENAME,
        same_host=same_host,
    )
    return source_record, outer_record


def _verify_live_controls(receipt: dict[str, object]) -> None:
    wrapper = receipt["controls"]
    assert isinstance(wrapper, dict)
    controls = wrapper["pre"]
    assert isinstance(controls, dict)
    root = Path(str(CONTRACT.REPOSITORY_ROOT))
    for role, expected in controls.items():
        assert isinstance(expected, dict)
        modes = frozenset({str(expected["mode_octal"])})
        payload, identity = _read_regular(
            root / PurePosixPath(str(expected["path"])),
            maximum=MAX_CONTROL_BYTES,
            modes=modes,
        )
        if (
            identity["mode_octal"] != expected["mode_octal"]
            or identity["sha256"] != expected["sha256"]
            or identity["size_bytes"] != expected["size_bytes"]
            or hashlib.sha256(payload).hexdigest() != expected["sha256"]
        ):
            _reject("E400", f"live control differs: {role}")


def _verify_source_live(
    source_receipt_path: Path,
    expected_outer: dict[str, object],
) -> None:
    verifier = importlib.import_module("tools.verify_exp016_d0r1_source_receipt")
    try:
        result = verifier.verify_source_receipt(
            receipt=source_receipt_path,
            workspace=Path(str(CONTRACT.REPOSITORY_ROOT)),
        )
    except Exception as error:
        raise D0R1ReceiptVerificationError(
            "E410", "live source-gate verification failed"
        ) from error
    if result != expected_outer:
        _reject("E410", "live source-gate reconstruction differs")


def _verify_generic_live(receipt: dict[str, object]) -> None:
    gates = receipt["gates"]
    assert isinstance(gates, dict)
    generic = gates["generic_compatibility"]
    assert isinstance(generic, dict)
    root = Path(str(CONTRACT.REPOSITORY_ROOT))
    for role, relative in CONTRACT.GENERIC_EVIDENCE_PATHS.items():
        expected = generic[role]
        assert isinstance(expected, dict)
        payload, identity = _read_regular(
            root / PurePosixPath(relative),
            maximum=MAX_SOURCE_EVIDENCE_BYTES,
            modes=frozenset({str(expected["mode_octal"])}),
        )
        if (
            payload != _embedded_payload(expected, f"generic {role}")
            or identity["sha256"] != expected["sha256"]
            or identity["size_bytes"] != expected["size_bytes"]
        ):
            _reject("E420", f"live generic evidence differs: {role}")
    verifier = importlib.import_module(
        "tools.verify_exp016_d0r1_generic_compat_receipt"
    )
    try:
        result = verifier.verify_receipt_artifacts(
            root / PurePosixPath(CONTRACT.GENERIC_EVIDENCE_PATHS["receipt"]),
            root / PurePosixPath(CONTRACT.GENERIC_EVIDENCE_PATHS["receipt_sidecar"]),
            same_host=True,
        )
    except Exception as error:
        raise D0R1ReceiptVerificationError(
            "E420", "live generic-gate verification failed"
        ) from error
    expected = generic["same_host_verification"]
    assert isinstance(expected, dict)
    if result != expected["record"]:
        _reject("E420", "live generic-gate reconstruction differs")


def _verify_g1l_live(receipt: dict[str, object]) -> None:
    g1l_payload, identity = _read_regular(
        Path(str(CONTRACT.G1L_RECEIPT_PATH)),
        maximum=MAX_SOURCE_EVIDENCE_BYTES,
        modes=frozenset({"0600"}),
    )
    if identity["sha256"] != CONTRACT.G1L_RECEIPT_SHA256:
        _reject("E430", "fixed G1-L receipt hash differs")
    g1l = _parse_canonical(g1l_payload, "fixed G1-L receipt")
    external_digest = hashlib.sha256(
        canonical_json_bytes(g1l["external_tcb"])
    ).hexdigest()
    if external_digest != CONTRACT.G1L_EXTERNAL_TCB_SHA256:
        _reject("E430", "fixed G1-L whole external-TCB digest differs")
    outer_external = receipt["external_tcb"]
    assert isinstance(outer_external, dict)
    if outer_external["g1l_external_tcb_sha256"] != external_digest:
        _reject("E430", "D0R1/G1-L external-TCB binding differs")
    verifier = importlib.import_module(
        "tools.verify_exp016_g1l_host_qualification_receipt"
    )
    try:
        result = verifier.verify_receipt_artifacts(
            Path(str(CONTRACT.G1L_RECEIPT_PATH)),
            Path(str(CONTRACT.G1L_SIDECAR_PATH)),
            same_host=True,
        )
    except Exception as error:
        raise D0R1ReceiptVerificationError(
            "E430", "live G1-L verification failed"
        ) from error
    evidence = receipt["g1l_evidence"]
    assert isinstance(evidence, dict)
    if result != evidence["live_verification_result"]:
        _reject("E430", "live G1-L verification result differs")


def _verify_external_live(receipt: dict[str, object]) -> None:
    wrapper = receipt["external_tcb"]
    assert isinstance(wrapper, dict)
    rows = wrapper["pre"]
    assert isinstance(rows, list)
    if rows != CONTRACT.expected_external_tcb():
        _reject("E510", "receipt external-TCB rows differ")
    sdk = Path(str(CONTRACT.SDK_DIRECTORY))
    _sdk_directory, names = _safe_sdk_directory_state(sdk)
    for name in SHADOW_NAMES:
        if name in names:
            _reject("E510", "SDK PATH shadow appeared")
    candidates = [
        str(sdk / name)
        for name in sorted(names)
        if not name.startswith(".") and name.endswith(".sif")
    ]
    if candidates != [str(CONTRACT.SDK_SIF_PATH)]:
        _reject("E510", "SDK SIF candidate closure differs")
    for row in rows:
        assert isinstance(row, dict)
        role = str(row["role"])
        if role in LOGICAL_EXTERNAL_ROLES:
            continue
        if role == "singularity_alias":
            alias = Path(str(row["path"]))
            try:
                named = alias.lstat()
                link_text = os.readlink(alias)
                resolved = alias.resolve(strict=True)
            except OSError as error:
                raise D0R1ReceiptVerificationError(
                    "E510", "singularity alias cannot resolve"
                ) from error
            if (
                not stat.S_ISLNK(named.st_mode)
                or link_text != row["link_text"]
                or str(resolved) != row["resolved_path"]
            ):
                _reject("E510", "singularity alias differs")
            target = dict(row)
            target.pop("link_text")
            target["path"] = row["resolved_path"]
            _hash_regular(
                resolved,
                target,
                maximum=int(row["size_bytes"]),
            )
            continue
        _hash_regular(
            Path(str(row["path"])),
            row,
            maximum=max(int(row["size_bytes"]), 1),
        )


def _directory_chain(path: Path) -> list[Path]:
    if not path.is_absolute():
        _reject("E520", "launcher directory is not absolute")
    chain: list[Path] = []
    current = path
    while True:
        chain.append(current)
        if current.parent == current:
            break
        current = current.parent
    chain.reverse()
    return chain


def _safe_sdk_directory_state(
    path: Path,
) -> tuple[dict[str, object], list[str]]:
    observed: list[tuple[Path, tuple[int, ...]]] = []
    try:
        for current in _directory_chain(path):
            info = current.lstat()
            if (
                stat.S_ISLNK(info.st_mode)
                or int(getattr(info, "st_file_attributes", 0)) & 0x400
                or not stat.S_ISDIR(info.st_mode)
            ):
                _reject("E520", "SDK directory chain is unsafe")
            observed.append((current, _fingerprint(info)))
        before = path.lstat()
        if stat.S_IMODE(before.st_mode) & 0o022:
            _reject("E520", "SDK directory is group/other writable")
        flags = (
            os.O_RDONLY
            | int(getattr(os, "O_DIRECTORY", 0))
            | int(getattr(os, "O_CLOEXEC", 0))
            | int(getattr(os, "O_NOFOLLOW", 0))
        )
        descriptor = os.open(path, flags)
        try:
            opened = os.fstat(descriptor)
            if _fingerprint(opened) != _fingerprint(before):
                _reject("E520", "SDK directory raced before enumeration")
            names = os.listdir(descriptor)
            after_open = os.fstat(descriptor)
        finally:
            os.close(descriptor)
        after = path.lstat()
        if _fingerprint(after_open) != _fingerprint(before) or _fingerprint(
            after
        ) != _fingerprint(before):
            _reject("E520", "SDK directory raced during enumeration")
        for current, identity in observed:
            current_info = current.lstat()
            if (
                stat.S_ISLNK(current_info.st_mode)
                or int(getattr(current_info, "st_file_attributes", 0)) & 0x400
                or not stat.S_ISDIR(current_info.st_mode)
                or _fingerprint(current_info) != identity
            ):
                _reject("E520", "SDK directory chain raced")
        resolved = path.resolve(strict=True)
    except D0R1ReceiptVerificationError:
        raise
    except OSError as error:
        raise D0R1ReceiptVerificationError(
            "E520", "SDK directory cannot be inspected safely"
        ) from error
    if resolved != path:
        _reject("E520", "SDK directory path is noncanonical")
    return {
        "ctime_ns": int(before.st_ctime_ns),
        "device": int(before.st_dev),
        "gid": int(getattr(before, "st_gid", 0)),
        "inode": int(before.st_ino),
        "mode_octal": f"{stat.S_IMODE(before.st_mode):04o}",
        "mtime_ns": int(before.st_mtime_ns),
        "nlink": int(before.st_nlink),
        "path": str(path),
        "resolved_path": str(resolved),
        "size_bytes": int(before.st_size),
        "uid": int(getattr(before, "st_uid", 0)),
    }, names


def _directory_projection(path: Path) -> dict[str, object]:
    try:
        named = path.lstat()
        resolved = path.resolve(strict=True)
    except OSError as error:
        raise D0R1ReceiptVerificationError(
            "E520", "launcher directory cannot resolve"
        ) from error
    if (
        not stat.S_ISDIR(named.st_mode)
        or stat.S_ISLNK(named.st_mode)
        or int(getattr(named, "st_file_attributes", 0)) & 0x400
        or resolved != path
    ):
        _reject("E520", "launcher directory identity is unsafe")
    return {
        "device": int(named.st_dev),
        "inode": int(named.st_ino),
        "mode_octal": f"{stat.S_IMODE(named.st_mode):04o}",
        "path": str(path),
        "resolved_path": str(resolved),
        "uid": int(getattr(named, "st_uid", 0)),
    }


def _verify_launcher_live(receipt: dict[str, object]) -> None:
    custody = receipt["launcher_custody"]
    assert isinstance(custody, dict)
    post = custody["post"]
    assert isinstance(post, dict)
    tmpdir = post["tmpdir"]
    assert isinstance(tmpdir, dict)
    expected_projection = {
        name: tmpdir[name]
        for name in (
            "device",
            "inode",
            "mode_octal",
            "path",
            "resolved_path",
            "uid",
        )
    }
    if _directory_projection(Path(str(CONTRACT.CAMPAIGN_ROOT / "tmp"))) != (
        expected_projection
    ):
        _reject("E520", "live TMPDIR structural custody differs")
    observer = importlib.import_module(
        "experiments.016_generic_csl_backend.observe_compile_v3"
    )
    try:
        observer.snapshot_tree(
            Path(str(CONTRACT.CAMPAIGN_ROOT / "tmp")),
            max_tree_entries=CONTRACT.MAX_TREE_ENTRIES,
            max_tree_bytes=CONTRACT.MAX_TREE_BYTES,
        )
    except Exception as error:
        raise D0R1ReceiptVerificationError(
            "E520", "live TMPDIR inventory is unsafe"
        ) from error
    sdk = post["sdk_sif_selection"]
    assert isinstance(sdk, dict)
    if sdk != custody["pre"]["sdk_sif_selection"]:
        _reject("E520", "receipt SIF selection changed")
    directory = sdk["directory"]
    assert isinstance(directory, dict)
    live_directory, _names = _safe_sdk_directory_state(
        Path(str(CONTRACT.SDK_DIRECTORY))
    )
    if live_directory != directory:
        _reject("E520", "live SDK-directory fingerprint differs")


def _verify_importer_replay(receipt: dict[str, object]) -> None:
    worker = receipt["worker_evidence"]
    assert isinstance(worker, dict)
    if worker["stage"] not in {
        "complete-success",
        "complete-compiler-failure",
    }:
        return
    evidence = worker["importer"]
    assert isinstance(evidence, dict)
    observer = importlib.import_module(
        "experiments.016_generic_csl_backend.observe_compile_v3"
    )
    run_root = CONTRACT.CAMPAIGN_ROOT / "worker" / "compile"
    try:
        replay = observer.build_observation(
            Path(str(run_root)),
            max_stream_bytes=4 * 1024 * 1024,
            max_fact_file_bytes=128 * 1024 * 1024,
            max_tree_entries=CONTRACT.MAX_TREE_ENTRIES,
            max_tree_bytes=CONTRACT.MAX_TREE_BYTES,
        )
    except Exception as error:
        raise D0R1ReceiptVerificationError(
            "E530", "retained importer replay failed"
        ) from error
    if replay != evidence["record"]:
        _reject("E530", "retained importer replay differs")


def _verify_same_host(
    receipt: dict[str, object],
    source_receipt_path: Path,
    expected_source_outer: dict[str, object],
) -> None:
    _verify_live_controls(receipt)
    _verify_source_live(source_receipt_path, expected_source_outer)
    _verify_generic_live(receipt)
    _verify_g1l_live(receipt)
    _verify_external_live(receipt)
    _verify_launcher_live(receipt)
    _verify_importer_replay(receipt)


def verify_receipt_artifacts(
    receipt_path: str | Path,
    digest_path: str | Path,
    source_receipt_path: str | Path,
    source_outer_result_path: str | Path,
    *,
    same_host: bool = True,
) -> dict[str, object]:
    if type(same_host) is not bool:
        raise TypeError("same_host must be bool")
    receipt_file = Path(receipt_path)
    sidecar_file = Path(digest_path)
    if (
        receipt_file.name != CONTRACT.RECEIPT_NAME
        or sidecar_file.name != CONTRACT.RECEIPT_SIDECAR_NAME
    ):
        _reject("E600", "D0R1 receipt/sidecar basename differs")
    try:
        if receipt_file.parent.resolve(strict=True) != sidecar_file.parent.resolve(
            strict=True
        ):
            _reject("E600", "D0R1 sidecar is not an exact sibling")
    except OSError as error:
        raise D0R1ReceiptVerificationError(
            "E600", "D0R1 artifact directory cannot resolve"
        ) from error
    payload, _identity = _read_regular(
        receipt_file,
        maximum=CONTRACT.MAX_RECEIPT_BYTES,
        modes=frozenset({"0600"}),
    )
    sidecar, _sidecar_identity = _read_regular(
        sidecar_file,
        maximum=4096,
        modes=frozenset({"0600"}),
    )
    expected_sidecar = (
        f"{hashlib.sha256(payload).hexdigest()}  {CONTRACT.RECEIPT_NAME}\n"
    ).encode("ascii")
    if sidecar != expected_sidecar:
        _reject("E600", "D0R1 sidecar bytes differ")
    receipt, passing = load_receipt_bytes(payload)
    source_outer: dict[str, object] | None = None
    if receipt["gates"] is not None:
        _source_record, source_outer = _verify_explicit_source(
            receipt,
            Path(source_receipt_path),
            Path(source_outer_result_path),
            same_host=same_host,
        )
    live = False
    outcome = receipt["outcome"]
    assert isinstance(outcome, dict)
    if same_host and outcome["status"] in {
        CONTRACT.PASS_STATUS,
        CONTRACT.RETAINED_FAILURE_STATUS,
    }:
        if source_outer is None:
            _reject("E600", "normal terminal receipt lacks source gates")
        _verify_same_host(
            receipt,
            Path(source_receipt_path),
            source_outer,
        )
        live = True
    mode = SAME_HOST_LIVE_MODE if same_host else OFFLINE_ARTIFACTS_MODE
    return _result(receipt, passing, payload, mode=mode, live=live)


verify_receipt_file = verify_receipt_path


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, _message: str) -> None:
        raise D0R1ReceiptVerificationError("E001", "invalid command-line arguments")


def main(argv: list[str] | None = None) -> int:
    parser = _ArgumentParser()
    parser.add_argument("--receipt", required=True, type=Path)
    parser.add_argument("--receipt-sha256", required=True, type=Path)
    parser.add_argument("--source-receipt", required=True, type=Path)
    parser.add_argument("--source-outer-result", required=True, type=Path)
    parser.add_argument("--offline", action="store_true")
    try:
        arguments = parser.parse_args(argv)
        result = verify_receipt_artifacts(
            arguments.receipt,
            arguments.receipt_sha256,
            arguments.source_receipt,
            arguments.source_outer_result,
            same_host=not arguments.offline,
        )
    except D0R1ReceiptVerificationError as error:
        message = " ".join(str(error).split())[:192]
        print(
            f"D0R1 receipt rejected [{error.code}]: {message}",
            file=sys.stderr,
        )
        return 2
    except (OSError, TypeError, ValueError):
        print(
            "D0R1 receipt rejected [E999]: internal verification failure",
            file=sys.stderr,
        )
        return 2
    print(canonical_json_bytes(result).decode("ascii"))
    return 0 if result["advances_to_f0"] is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
