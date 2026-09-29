from __future__ import annotations

import hashlib
import importlib
import json
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT_ROOT = REPOSITORY_ROOT / "experiments" / "016_generic_csl_backend"
PACKAGE_ROOT = EXPERIMENT_ROOT / "d0r4_target_v1" / "package"
FREEZE_PATH = EXPERIMENT_ROOT / "d0r4_target_v1" / "freeze.json"
EMITTER = importlib.import_module("experiments.016_generic_csl_backend.emit_line_image")

MANIFEST_SHA256 = "e7f9e9f6859d9fc6bb57793d70f8e825e7dff26b06bbddd8dd222746adea4050"
COMPILE_REQUEST_SHA256 = (
    "79d507027842d9da1b563fdff8a4e7538b10a4028fd15cdbb8754d6a0bfb937d"
)
IMAGE_SHA256 = "363652048897ee769d4e3e4b6872e4041db65a855f44d60c5430ab8a627bf41a"
DEVICE_PROGRAM_SHA256 = (
    "f1a6ad00add251bba20ec4cab7a9f14feaec12d7eda97e6682e88b9d8f05df7a"
)
LAYOUT_SHA256 = "09f64e3ea7b49199e23286f3c20d3fe59afdaa590430441850bf421108cebc32"
PE_SHA256 = "2459bbd673c39ba5baa71aa1a5ef33f643cc1935d1e3bd430a07423e45486662"
FREEZE_SHA256 = "c28f1b6b7643cc773c9c0ce1801a558339e7a91d4706d49dcdb8d8860adfde3d"
PACKAGE_TREE_SHA256 = "f758f8d86a15773488773787b7a47c84b69940f80b77970559a1b5fd1dfe569d"
SOURCE_CLOSURE_SHA256 = (
    "712d7599d9ef8ef75977399e816ce40026df2b4ff1cd2fee78c0cad11bee22c0"
)
COMPILE_ARGV = [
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


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _files(root: Path) -> dict[str, bytes]:
    result: dict[str, bytes] = {}
    for path in sorted(root.rglob("*")):
        assert not path.is_symlink()
        if path.is_file():
            result[path.relative_to(root).as_posix()] = path.read_bytes()
    return result


def test_frozen_package_has_exact_identity_and_no_launch_authority() -> None:
    files = _files(PACKAGE_ROOT)
    assert len(files) == 27
    assert sum(map(len, files.values())) == 105_607
    assert _sha256(files["manifest.json"]) == MANIFEST_SHA256
    assert _sha256(files["compile-request.json"]) == COMPILE_REQUEST_SHA256
    assert _sha256(files["layout.csl"]) == LAYOUT_SHA256
    assert _sha256(files["pe.csl"]) == PE_SHA256

    manifest = json.loads(files["manifest.json"])
    assert manifest == {
        "device_program_sha256": DEVICE_PROGRAM_SHA256,
        "files": [
            {"path": path, "sha256": _sha256(payload)}
            for path, payload in sorted(files.items())
            if path != "manifest.json"
        ],
        "image_sha256": IMAGE_SHA256,
        "launch_enabled": False,
        "schema": "waferqeq.experiment016.source-package.v2",
    }

    request = json.loads(files["compile-request.json"])
    assert request == {
        "argv": COMPILE_ARGV,
        "execution_authorized": False,
        "required_next_gate": "trusted SDK 2.10 compile audit",
        "schema": "waferqeq.experiment016.source-package.v2",
        "working_directory": ".",
    }


def test_frozen_package_rebuilds_byte_exactly(tmp_path: Path) -> None:
    rebuilt = EMITTER.emit_source_package(tmp_path / "rebuilt")
    assert rebuilt.manifest_sha256 == MANIFEST_SHA256
    assert rebuilt.image_sha256 == IMAGE_SHA256
    assert rebuilt.device_program_sha256 == DEVICE_PROGRAM_SHA256
    assert _files(rebuilt.root) == _files(PACKAGE_ROOT)


def test_freeze_record_is_canonical_and_non_authorizing() -> None:
    payload = FREEZE_PATH.read_bytes()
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
    assert len(payload) == 1_441
    assert _sha256(payload) == FREEZE_SHA256
    assert record["package_manifest_sha256"] == MANIFEST_SHA256
    assert record["compile_request_sha256"] == COMPILE_REQUEST_SHA256
    assert record["host_source_closure_sha256"] == SOURCE_CLOSURE_SHA256
    assert record["canonical_tree_sha256"] == PACKAGE_TREE_SHA256
    assert record["file_count"] == 27
    assert record["total_bytes"] == 105_607
    assert record["compile_argv"] == COMPILE_ARGV
    assert not any(record["authority"].values())

    files = _files(PACKAGE_ROOT)
    rows = [
        {"path": path, "sha256": _sha256(content), "size_bytes": len(content)}
        for path, content in sorted(files.items())
    ]
    assert (
        _sha256(
            json.dumps(
                rows,
                allow_nan=False,
                ensure_ascii=True,
                separators=(",", ":"),
                sort_keys=True,
            ).encode("ascii")
        )
        == record["canonical_tree_sha256"]
    )


def test_compile_inputs_are_custody_bound_to_repaired_sources() -> None:
    assert (PACKAGE_ROOT / "layout.csl").read_bytes() == (
        EXPERIMENT_ROOT / "layout.csl"
    ).read_bytes()
    assert (PACKAGE_ROOT / "pe.csl").read_bytes() == (
        EXPERIMENT_ROOT / "pe.csl"
    ).read_bytes()

    vendor_root = (
        EXPERIMENT_ROOT.parent
        / "006_cho105_sparse_wse"
        / "third_party"
        / "cerebras_allreduce"
    )
    for name in ("LICENSE", "NOTICE", "layout.csl", "pe.csl"):
        assert (
            PACKAGE_ROOT / "third_party" / "cerebras_allreduce" / name
        ).read_bytes() == (vendor_root / name).read_bytes()

    pe_source = (PACKAGE_ROOT / "pe.csl").read_text(encoding="ascii")
    assert pe_source.count("action_direction") == 7
    assert "const direction:" not in pe_source
