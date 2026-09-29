from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
import sys

from jsonschema import Draft202012Validator
import pytest


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT_DIR = ROOT / "experiments" / "017_a2_critical_pair_development"
MODULE_PATH = EXPERIMENT_DIR / "transform_contract_v1.py"
SCHEMA_PATH = EXPERIMENT_DIR / "schemas" / "transform-record-v1.schema.json"
SPEC = importlib.util.spec_from_file_location(
    "experiment017_transform_schema_contract",
    MODULE_PATH,
)
assert SPEC is not None and SPEC.loader is not None
contract = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = contract
SPEC.loader.exec_module(contract)


def _schema() -> dict[str, object]:
    record = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    assert isinstance(record, dict)
    return record


def _reference() -> dict[str, object]:
    return contract.transform_record_v1(
        contract.GridActionV1(
            contract.TRANSPOSE_MAIN,
            reverse_values=True,
        ),
        width=4,
        height=3,
        value_count=8,
    )


def _assert_invalid(record: dict[str, object]) -> None:
    assert list(Draft202012Validator(_schema()).iter_errors(record))


def test_transform_schema_is_valid_closed_and_accepts_reference() -> None:
    schema = _schema()
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    reference = _reference()
    validator.validate(reference)
    assert set(schema["required"]) == set(reference)
    assert schema["additionalProperties"] is False
    assert len(reference["coordinate_transport"]) == 12
    assert len(reference["value_transport"]) == 8


def test_all_sixteen_actions_validate() -> None:
    validator = Draft202012Validator(_schema())
    for action in contract.all_grid_actions_v1():
        validator.validate(
            contract.transform_record_v1(
                action,
                width=2,
                height=3,
                value_count=4,
            )
        )


@pytest.mark.parametrize(
    "mutation",
    (
        "unknown-top",
        "unknown-coordinate",
        "missing-field",
        "wrong-schema",
        "negative-rank",
        "outcome-boundary",
        "bad-coordinate-length",
    ),
)
def test_schema_rejects_registered_mutations(mutation: str) -> None:
    record = copy.deepcopy(_reference())
    if mutation == "unknown-top":
        record["unexpected"] = True
    elif mutation == "unknown-coordinate":
        record["coordinate_transport"][0]["unexpected"] = True
    elif mutation == "missing-field":
        del record["inverse"]
    elif mutation == "wrong-schema":
        record["schema"] = "waferqeq.a2-critical-pair-grid-action-v2"
    elif mutation == "negative-rank":
        record["coordinate_transport"][0]["realized_pe"] = -1
    elif mutation == "outcome-boundary":
        record["optimizer_executed"] = True
    elif mutation == "bad-coordinate-length":
        record["coordinate_transport"][0]["source_coordinate"].append(2)
    else:
        raise AssertionError("unregistered mutation")
    _assert_invalid(record)
