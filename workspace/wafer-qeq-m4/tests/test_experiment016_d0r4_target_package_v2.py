from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT_ROOT = ROOT / "experiments/016_generic_csl_backend"
V1_ROOT = EXPERIMENT_ROOT / "d0r4_target_v1"
V2_ROOT = EXPERIMENT_ROOT / "d0r4_target_v2"
EXPECTED_TREE_SHA256 = (
    "f758f8d86a15773488773787b7a47c84b69940f80b77970559a1b5fd1dfe569d"
)


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _files(root: Path) -> dict[str, bytes]:
    result: dict[str, bytes] = {}
    for path in sorted(root.rglob("*")):
        assert not path.is_symlink()
        if path.is_file():
            result[path.relative_to(root).as_posix()] = path.read_bytes()
    return result


def test_v2_package_is_path_for_path_byte_identical_to_v1() -> None:
    v1 = _files(V1_ROOT / "package")
    v2 = _files(V2_ROOT / "package")
    assert v2 == v1
    assert len(v2) == 27
    assert sum(map(len, v2.values())) == 105_607
    rows = [
        {"path": path, "sha256": _sha256(payload), "size_bytes": len(payload)}
        for path, payload in sorted(v2.items())
    ]
    assert _sha256(
        json.dumps(
            rows,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    ) == EXPECTED_TREE_SHA256


def test_v2_freeze_is_canonical_non_authorizing_and_binds_v1() -> None:
    path = V2_ROOT / "freeze.json"
    payload = path.read_bytes()
    record = json.loads(payload)
    canonical = (
        json.dumps(
            record,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
        + b"\n"
    )
    assert payload == canonical
    assert len(payload) == 1_760
    assert _sha256(payload) == (
        "3cf940591b10c7825b6fc47e02a6554555eb4d5d2d2be23d3332ee43d4583103"
    )
    assert record["schema"].endswith("d0r4-target-package-freeze.v2")
    assert record["version"] == 2
    assert record["canonical_tree_sha256"] == EXPECTED_TREE_SHA256
    assert record["package_path"].endswith("d0r4_target_v2/package")
    assert not any(record["authority"].values())
    predecessor = record["byte_identity_predecessor"]
    assert predecessor == {
        "canonical_tree_sha256": EXPECTED_TREE_SHA256,
        "exact_path_payload_map_required": True,
        "freeze_sha256": (
            "c28f1b6b7643cc773c9c0ce1801a558339e7a91d4706d49dcdb8d8860adfde3d"
        ),
        "package_path": (
            "experiments/016_generic_csl_backend/d0r4_target_v1/package"
        ),
    }


def test_v2_package_retains_no_launch_or_execution_authority() -> None:
    files = _files(V2_ROOT / "package")
    manifest = json.loads(files["manifest.json"])
    request = json.loads(files["compile-request.json"])
    assert manifest["launch_enabled"] is False
    assert request["execution_authorized"] is False
    assert request["argv"] == [
        "cslc",
        "./layout.csl",
        "--arch=wse3",
        "--fabric-dims=10,3",
        "--fabric-offsets=4,1",
        "--params=width:3,height:1,REDUCE_COLOR_ID:8",
        "--memcpy",
        "--channels=1",
        "--width-west-buf=0",
        "--width-east-buf=0",
        "-o",
        "out",
        "--out-routes",
    ]


def test_v1_package_metadata_remains_immutable() -> None:
    assert _sha256((V1_ROOT / "README.md").read_bytes()) == (
        "c3f79309014e80b822918ab6cf2d06982a7e8acf26636edef3c2a717e9a8f74e"
    )
    assert _sha256((V1_ROOT / "freeze.json").read_bytes()) == (
        "c28f1b6b7643cc773c9c0ce1801a558339e7a91d4706d49dcdb8d8860adfde3d"
    )

