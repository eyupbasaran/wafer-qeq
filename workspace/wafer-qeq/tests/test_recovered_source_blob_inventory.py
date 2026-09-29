from __future__ import annotations

import hashlib
import json
from pathlib import Path
import stat
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "provenance" / "source_blobs"
INVENTORY = STORE / "manifest.json"
RECEIPT = STORE / "a2_joint_optimizer_recovery_receipt_v1.json"
EXPECTED_BASE = "79f9d0edf00586e5cbb8818c34b8e7bed17885e005363da283477588d5af709d"
EXPECTED_OPTIMIZER = "ec01a2a4c7d6d1f8bca05fd39c5e2ec4c65712cea624c983baa71c206d8af8bc"
EXPECTED_RECEIPT = "b270c9b1651370116b21ff7ca577f4848c99572180f5800eb5be0369628cc072"


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate field {key!r}")
        value[key] = item
    return value


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite constant {value}")


def _canonical(value: object) -> bytes:
    return (
        json.dumps(
            value,
            sort_keys=True,
            indent=2,
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii")
        + b"\n"
    )


def _load_canonical(path: Path) -> tuple[dict[str, Any], bytes]:
    raw = path.read_bytes()
    value = json.loads(
        raw.decode("ascii"),
        object_pairs_hook=_strict_object,
        parse_constant=_reject_constant,
    )
    assert type(value) is dict
    assert raw == _canonical(value)
    return value, raw


def _load() -> tuple[dict[str, Any], bytes]:
    return _load_canonical(INVENTORY)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_source_blob_inventory_is_canonical_and_complete() -> None:
    inventory, _raw = _load()
    assert set(inventory) == {
        "authorities",
        "blobs",
        "claims",
        "discovered_utc_date",
        "missing_blobs",
        "recovery_receipts",
        "schema",
        "version",
    }
    assert inventory["schema"] == "waferqeq.recovered-source-blob-inventory"
    assert inventory["version"] == 2
    assert inventory["discovered_utc_date"] == "2026-07-28"
    assert inventory["claims"] == {
        "all_declared_recovered_blobs_present": True,
        "historical_timestamps_authenticated": False,
        "rectilinear_receipt_source_closure_complete": True,
    }
    assert inventory["missing_blobs"] == []
    assert inventory["recovery_receipts"] == [
        {
            "bytes": 3422,
            "path": (
                "provenance/source_blobs/a2_joint_optimizer_recovery_receipt_v1.json"
            ),
            "sha256": EXPECTED_RECEIPT,
        }
    ]
    optimizer = [
        item for item in inventory["blobs"] if item["sha256"] == EXPECTED_OPTIMIZER
    ]
    assert optimizer == [
        {
            "bytes": 75424,
            "original_path": "src/waferqeq_compiler/a2_joint_optimizer.py",
            "recovery_source": "verified-session-patch-replay-20260726",
            "sha256": EXPECTED_OPTIMIZER,
        }
    ]
    _assert_optimizer_recovery_receipt()


def test_every_recovered_blob_and_authority_is_regular_and_byte_exact() -> None:
    inventory, _raw = _load()
    authority_payloads: list[bytes] = []
    authority_paths = [item["path"] for item in inventory["authorities"]]
    assert authority_paths == sorted(set(authority_paths))
    for item in inventory["authorities"]:
        assert set(item) == {"bytes", "path", "sha256"}
        path = ROOT / item["path"]
        metadata = path.lstat()
        assert not path.is_symlink()
        assert stat.S_ISREG(metadata.st_mode)
        payload = path.read_bytes()
        assert len(payload) == item["bytes"]
        assert hashlib.sha256(payload).hexdigest() == item["sha256"]
        authority_payloads.append(payload)

    for item in inventory["recovery_receipts"]:
        assert set(item) == {"bytes", "path", "sha256"}
        path = ROOT / item["path"]
        metadata = path.lstat()
        assert not path.is_symlink()
        assert stat.S_ISREG(metadata.st_mode)
        assert metadata.st_size == item["bytes"]
        assert _sha256(path) == item["sha256"]

    digests = [item["sha256"] for item in inventory["blobs"]]
    assert digests == sorted(set(digests))
    assert EXPECTED_OPTIMIZER in digests
    for item in inventory["blobs"]:
        assert set(item) == {
            "bytes",
            "original_path",
            "recovery_source",
            "sha256",
        }
        digest = item["sha256"]
        path = STORE / "sha256" / digest
        metadata = path.lstat()
        assert not path.is_symlink()
        assert stat.S_ISREG(metadata.st_mode)
        assert path.suffix == ""
        assert metadata.st_size == item["bytes"]
        assert _sha256(path) == digest
        assert any(digest.encode("ascii") in payload for payload in authority_payloads)

    assert (STORE / "sha256" / EXPECTED_OPTIMIZER).exists()
    assert not tuple(STORE.rglob("*.py"))


def test_both_rectilinear_receipt_source_closures_are_fully_resolvable() -> None:
    inventory, _raw = _load()
    blob_by_identity = {
        (item["original_path"], item["bytes"], item["sha256"]): item
        for item in inventory["blobs"]
    }
    assert len(blob_by_identity) == len(inventory["blobs"])
    receipt_paths = [
        ROOT / item["path"]
        for item in inventory["authorities"]
        if item["path"].startswith(
            "evidence/experiment017-rectilinear-development-20260727/"
        )
    ]
    assert [path.name for path in receipt_paths] == [
        "rectilinear-production-core-receipt.json",
        "rectilinear-production-full-receipt.json",
    ]

    retained_source_hashes: list[list[dict[str, Any]]] = []
    for receipt_path in receipt_paths:
        envelope = json.loads(
            receipt_path.read_text(encoding="utf-8"),
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
        source_hashes = envelope["receipt"]["source_hashes"]
        assert type(source_hashes) is list
        assert len(source_hashes) == 10
        resolution_modes: list[str] = []
        for source in source_hashes:
            assert type(source) is dict
            assert set(source) == {"byte_count", "path", "sha256"}
            identity = (
                source["path"],
                source["byte_count"],
                source["sha256"],
            )
            live_path = ROOT / source["path"]
            live_payload = live_path.read_bytes()
            if (
                len(live_payload) == source["byte_count"]
                and hashlib.sha256(live_payload).hexdigest() == source["sha256"]
            ):
                resolution_modes.append("live")
                continue
            assert identity in blob_by_identity
            blob_path = STORE / "sha256" / source["sha256"]
            blob_payload = blob_path.read_bytes()
            assert len(blob_payload) == source["byte_count"]
            assert hashlib.sha256(blob_payload).hexdigest() == source["sha256"]
            resolution_modes.append("recovered")
        assert resolution_modes.count("live") == 4
        assert resolution_modes.count("recovered") == 6
        retained_source_hashes.append(source_hashes)

    assert retained_source_hashes[0] == retained_source_hashes[1]


def _assert_optimizer_recovery_receipt() -> None:
    receipt, raw = _load_canonical(RECEIPT)
    assert set(receipt) == {
        "base",
        "discovered_utc_date",
        "final",
        "nonclaims",
        "reconstruction",
        "schema",
        "sessions",
        "version",
    }
    assert receipt["schema"] == "waferqeq.source-blob-recovery-receipt"
    assert receipt["version"] == 1
    assert receipt["discovered_utc_date"] == "2026-07-28"
    assert receipt["base"] == {
        "bytes": 62819,
        "crlf_count": 0,
        "eof_newline": True,
        "lf_count": 1766,
        "original_path": "src/waferqeq_compiler/a2_joint_optimizer.py",
        "sha256": EXPECTED_BASE,
        "source_label": "wafer-qeq-source-only-20260726-5cc5b0bfa4cf",
    }
    assert receipt["final"] == {
        "bytes": 75424,
        "crlf_count": 0,
        "eof_newline": True,
        "lf_count": 2083,
        "original_path": "src/waferqeq_compiler/a2_joint_optimizer.py",
        "sha256": EXPECTED_OPTIMIZER,
    }
    assert receipt["nonclaims"] == {
        "contemporaneous_git_commit_recovered": False,
        "historical_timestamp_authenticated": False,
    }
    assert receipt["reconstruction"]["successful_call_count"] == 16
    assert receipt["reconstruction"]["failed_calls_used"] == 0
    assert (
        "paired function-call output to report process exit 0"
        in receipt["reconstruction"]["method"]
    )

    assert [
        (session["name"], session["bytes"], session["sha256"])
        for session in receipt["sessions"]
    ] == [
        (
            ("rollout-2026-07-26T10-57-41-019f9d6e-07a3-7042-8cac-3049678e6b94.jsonl"),
            48319115,
            "637103db803223810ab1626d9a9d073c2eb93ca4c5d5d243278a399fffd76a0b",
        ),
        (
            ("rollout-2026-07-26T12-26-30-019f9dbf-57a0-79f0-8d5c-f154b722b39d.jsonl"),
            44751581,
            "db699a696bc6ffa6b1b20e07f51243a0f197e01ef8201897e2bbef263ae4c808",
        ),
    ]
    calls = [
        (call["jsonl_line"], call["call_id"])
        for session in receipt["sessions"]
        for call in session["calls"]
    ]
    assert calls == [
        (16025, "call_zJ3Wnn1cAYnrwX0SGrddTcsN"),
        (16055, "call_rMSAua55UseAcy0kC3wonVnB"),
        (16059, "call_SkOAizEAJ2y9BVRFfmJyWzTZ"),
        (16063, "call_SgRPyPx8zbTQl8gSwxj5NzyP"),
        (16067, "call_WV8vxJ49DZkVOxctrVb0F0Pj"),
        (16230, "call_Ehdhf03AzJyujGp6485LmT1f"),
        (16240, "call_tVRFQvZ7LOCKYSWa60Sw7gWi"),
        (15454, "call_d5t2faV3iK4qprZ6Vyreenxd"),
        (15489, "call_PYkhnBHovbcbkRRLoydMjbov"),
        (15493, "call_lgTXbj6hOtzHF46Bas7iL4nM"),
        (15497, "call_vCQ0n67jy5kp1FRd1f2Izg9o"),
        (15501, "call_GYGBUv45vcg3szp3il4ON37t"),
        (15505, "call_BtQFcPYyb0iYUR6QioBcMUzr"),
        (15509, "call_zM47YcWTLXEPHSPyInaDQPSq"),
        (15513, "call_qZAyL0Cle4TLMSDgpZh8RvYf"),
        (15517, "call_87pFAA72quutT6A2zf7Qn2J0"),
    ]
    assert len({call_id for _line, call_id in calls}) == 16
    for session in receipt["sessions"]:
        assert Path(session["name"]).name == session["name"]
    assert bytes((67, 58, 92)) not in raw
    assert b"/home/" not in raw
