from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT_DIR = ROOT / "experiments" / "017_a2_critical_pair_development"
PRODUCER_PATH = EXPERIMENT_DIR / "transform_contract_v1.py"
VERIFIER_PATH = ROOT / "tools" / "verify_experiment017_v3_transform.py"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


producer = _load("experiment017_transform_producer_for_verifier", PRODUCER_PATH)
verifier = _load("experiment017_transform_independent_verifier", VERIFIER_PATH)


def _record(action):
    return producer.transform_record_v1(
        action,
        width=4,
        height=3,
        value_count=8,
    )


def _bytes(record: object) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def test_independent_verifier_accepts_all_actions() -> None:
    for action in producer.all_grid_actions_v1():
        receipt = verifier.parse_and_verify_transform_bytes(_bytes(_record(action)))
        assert receipt["verified"] is True
        assert receipt["producer_transform_helper_imported"] is False
        assert receipt["record_sha256"] == producer.transform_sha256_v1(
            action,
            width=4,
            height=3,
            value_count=8,
        )


@pytest.mark.parametrize(
    "mutation",
    (
        "unknown",
        "mapped-coordinate",
        "mapped-rank",
        "semantic-label",
        "value-map",
        "inverse",
        "realized-dimension",
        "source-semantic-frame",
        "source-semantic-role",
        "outcome-boundary",
    ),
)
def test_independent_verifier_rejects_registered_mutations(
    mutation: str,
) -> None:
    record = copy.deepcopy(
        _record(producer.GridActionV1(producer.TRANSPOSE_MAIN, True))
    )
    if mutation == "unknown":
        record["unexpected"] = True
    elif mutation == "mapped-coordinate":
        record["coordinate_transport"][0]["realized_coordinate"] = [1, 1]
    elif mutation == "mapped-rank":
        record["coordinate_transport"][0]["realized_pe"] += 1
    elif mutation == "semantic-label":
        record["coordinate_transport"][0]["transported_semantic_label"] = [1, 0]
    elif mutation == "value-map":
        record["value_transport"][0]["realized_value_id"] = 0
    elif mutation == "inverse":
        record["inverse"]["spatial_action"] = producer.IDENTITY
    elif mutation == "realized-dimension":
        record["realized_dimensions"]["width"] += 1
    elif mutation == "source-semantic-frame":
        record["source_semantic_frame"][0] = [99, 99]
    elif mutation == "source-semantic-role":
        record["source_semantic_role_ordinals"][0] = 1
    elif mutation == "outcome-boundary":
        record["schedule_constructed"] = True
    else:
        raise AssertionError("unknown mutation")
    with pytest.raises(verifier.TransformVerificationError):
        verifier.verify_transform_record(record)


def test_independent_verifier_accepts_composed_semantic_lineage() -> None:
    action = producer.GridActionV1(
        producer.TRANSPOSE_MAIN,
        reverse_values=True,
    )
    width, height, value_count = 4, 3, 8
    base_frame = tuple((10 + x, 20 + y) for y in range(height) for x in range(width))
    child_frame = producer.transported_semantic_frame_v1(
        action,
        width=width,
        height=height,
        semantic_frame=base_frame,
    )
    child_roles = producer.transported_semantic_roles_v1(
        action,
        value_count=value_count,
    )
    child_width, child_height = action.realized_dimensions(width, height)
    record = producer.transform_record_v1(
        action.inverse(),
        width=child_width,
        height=child_height,
        value_count=value_count,
        semantic_frame=child_frame,
        semantic_role_ordinals=child_roles,
    )
    receipt = verifier.verify_transform_record(record)
    assert receipt["verified"] is True
    assert receipt["record_sha256"] == producer.transform_sha256_v1(
        action.inverse(),
        width=child_width,
        height=child_height,
        value_count=value_count,
        semantic_frame=child_frame,
        semantic_role_ordinals=child_roles,
    )


def test_duplicate_json_keys_and_non_ascii_are_rejected() -> None:
    with pytest.raises(
        verifier.TransformVerificationError,
        match="duplicate JSON",
    ):
        verifier.parse_and_verify_transform_bytes(b'{"schema":1,"schema":2}')
    with pytest.raises(
        verifier.TransformVerificationError,
        match="ASCII",
    ):
        verifier.parse_and_verify_transform_bytes("é".encode())
    huge_integer = b'{"schema":' + b"9" * 5000 + b"}"
    with pytest.raises(
        verifier.TransformVerificationError,
        match="bounded valid JSON",
    ):
        verifier.parse_and_verify_transform_bytes(huge_integer)


def test_verifier_has_no_producer_import_or_schedule_dependency() -> None:
    source = VERIFIER_PATH.read_text(encoding="utf-8")
    assert "import transform_contract_v1" not in source
    assert "from transform_contract_v1" not in source
    assert "waferqeq_compiler" not in source
    assert ".batches" not in source
    assert "ScheduleIR" not in source


def test_standalone_cli_emits_canonical_verified_receipt(
    tmp_path: Path,
) -> None:
    record = _record(producer.GridActionV1(producer.TRANSPOSE_ANTI, True))
    input_path = tmp_path / "transform.json"
    input_path.write_bytes(_bytes(record))
    completed = subprocess.run(
        [
            sys.executable,
            str(VERIFIER_PATH),
            "--input",
            str(input_path),
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )
    receipt = json.loads(completed.stdout)
    assert receipt["verified"] is True
    assert completed.stdout == (
        json.dumps(
            receipt,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        )
        + "\n"
    )
