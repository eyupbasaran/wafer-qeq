from __future__ import annotations

import ast
import copy
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType
from typing import Any

from jsonschema import Draft202012Validator
import pytest


ROOT = Path(__file__).resolve().parents[1]
BUILDER_PATH = (
    ROOT / "tools" / "build_experiment017_chemistry_occurrence_synthetic_v1.py"
)
VERIFIER_PATH = (
    ROOT / "tools" / "verify_experiment017_chemistry_occurrence_synthetic_v1.py"
)
PLAN_SCHEMA_PATH = (
    ROOT
    / "docs"
    / "paper"
    / "schemas"
    / "qeq-packing-parent-lift-plan-v1.schema.json"
)
RECEIPT_SCHEMA_PATH = (
    ROOT
    / "docs"
    / "paper"
    / "schemas"
    / "qeq-packing-occurrence-receipt-v1.schema.json"
)
D4_CHILD_ORDER = (
    "mirror-x",
    "mirror-y",
    "rotate-180",
    "transpose-main",
    "rotate-90-clockwise",
    "rotate-90-counterclockwise",
    "transpose-anti",
)


def _load(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


builder = _load(
    "experiment017_occurrence_hardened_builder_test_v1",
    BUILDER_PATH,
)
verifier = _load(
    "experiment017_occurrence_hardened_verifier_test_v1",
    VERIFIER_PATH,
)


@pytest.fixture(scope="module")
def pipeline() -> tuple[dict[str, Any], dict[str, Any]]:
    return builder.build_synthetic_pipeline_v1()


@pytest.fixture(scope="module")
def schema_validators() -> tuple[
    Draft202012Validator,
    Draft202012Validator,
]:
    plan_schema = json.loads(PLAN_SCHEMA_PATH.read_text(encoding="utf-8"))
    receipt_schema = json.loads(
        RECEIPT_SCHEMA_PATH.read_text(encoding="utf-8")
    )
    Draft202012Validator.check_schema(plan_schema)
    Draft202012Validator.check_schema(receipt_schema)
    return (
        Draft202012Validator(plan_schema),
        Draft202012Validator(receipt_schema),
    )


def _assert_invalid(
    validator: Draft202012Validator,
    mutations: list[tuple[str, dict[str, Any]]],
) -> None:
    for label, record in mutations:
        assert list(validator.iter_errors(record)), label


def _assert_no_publication_residue(directory: Path) -> None:
    assert not [
        child
        for child in directory.iterdir()
        if child.name.endswith(".tmp")
    ]


def test_schema_scalar_definitions_reject_trailing_newlines() -> None:
    for schema_path in (PLAN_SCHEMA_PATH, RECEIPT_SCHEMA_PATH):
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        ascii_validator = Draft202012Validator(
            schema["$defs"]["nonemptyAscii"]
        )
        digest_validator = Draft202012Validator(schema["$defs"]["digest"])
        assert ascii_validator.is_valid("synthetic-id")
        assert digest_validator.is_valid("0" * 64)
        for invalid in ("synthetic-id\n", "synthetic-id\r\n"):
            assert not ascii_validator.is_valid(invalid)
        for invalid in ("0" * 64 + "\n", "0" * 63, "0" * 65):
            assert not digest_validator.is_valid(invalid)


def test_schemas_reject_fixture_semantic_mutations(
    pipeline: tuple[dict[str, Any], dict[str, Any]],
    schema_validators: tuple[
        Draft202012Validator,
        Draft202012Validator,
    ],
) -> None:
    plan, receipt = pipeline
    plan_validator, receipt_validator = schema_validators

    plan_mutations: list[tuple[str, dict[str, Any]]] = []

    def mutate_plan(label: str) -> dict[str, Any]:
        record = copy.deepcopy(plan)
        plan_mutations.append((label, record))
        return record

    mutate_plan("wrong plan id")["plan_id"] = "wrong-plan"
    record = mutate_plan("duplicate parent")
    record["ordered_parents"].append(
        copy.deepcopy(record["ordered_parents"][0])
    )
    record = mutate_plan("reordered extra parent")
    extra_parent = copy.deepcopy(record["ordered_parents"][0])
    extra_parent["parent_id"] = "wrong-parent"
    record["ordered_parents"].insert(0, extra_parent)
    mutate_plan("wrong parent id")["ordered_parents"][0][
        "parent_id"
    ] = "wrong-parent"
    record = mutate_plan("duplicate frame")
    parent = record["ordered_parents"][0]
    parent["ordered_frame_slots"].append(
        copy.deepcopy(parent["ordered_frame_slots"][0])
    )
    record = mutate_plan("reordered extra frame")
    parent = record["ordered_parents"][0]
    extra_frame = copy.deepcopy(parent["ordered_frame_slots"][0])
    extra_frame["frame_id"] = "wrong-frame"
    parent["ordered_frame_slots"].insert(0, extra_frame)
    mutate_plan("wrong frame id")["ordered_parents"][0][
        "ordered_frame_slots"
    ][0]["frame_id"] = "wrong-frame"
    record = mutate_plan("reversed D4 ids")
    record["ordered_parents"][0]["verification_child_ids"].reverse()
    record = mutate_plan("duplicated D4 id")
    record["ordered_parents"][0]["verification_child_ids"][1] = (
        D4_CHILD_ORDER[0]
    )
    mutate_plan("wrong atom count")["ordered_parents"][0][
        "atom_set_contract"
    ]["atom_count"] = 8
    _assert_invalid(plan_validator, plan_mutations)

    generic_plan = copy.deepcopy(plan)
    generic_plan["status"] = "identity-only-prefreeze-plan"
    generic_plan["plan_id"] = "generic-identity-plan"
    generic_plan["ordered_parents"][0]["parent_id"] = "generic-parent"
    plan_validator.validate(generic_plan)

    receipt_mutations: list[tuple[str, dict[str, Any]]] = []

    def mutate_receipt(label: str) -> dict[str, Any]:
        record = copy.deepcopy(receipt)
        receipt_mutations.append((label, record))
        return record

    mutate_receipt("wrong receipt id")["receipt_id"] = "wrong-receipt"
    record = mutate_receipt("duplicate parent receipt")
    record["ordered_parent_receipts"].append(
        copy.deepcopy(record["ordered_parent_receipts"][0])
    )
    mutate_receipt("wrong receipt parent id")["ordered_parent_receipts"][0][
        "parent_id"
    ] = "wrong-parent"
    record = mutate_receipt("duplicate frame receipt")
    parent_receipt = record["ordered_parent_receipts"][0]
    parent_receipt["ordered_frame_receipts"].append(
        copy.deepcopy(parent_receipt["ordered_frame_receipts"][0])
    )
    record = mutate_receipt("reordered extra frame receipt")
    parent_receipt = record["ordered_parent_receipts"][0]
    extra_frame_receipt = copy.deepcopy(
        parent_receipt["ordered_frame_receipts"][0]
    )
    extra_frame_receipt["frame_slot_id"] = "wrong-frame"
    parent_receipt["ordered_frame_receipts"].insert(0, extra_frame_receipt)
    mutate_receipt("wrong frame slot id")["ordered_parent_receipts"][0][
        "ordered_frame_receipts"
    ][0]["frame_slot_id"] = "wrong-frame"
    record = mutate_receipt("swapped D4 children")
    children = record["ordered_parent_receipts"][0][
        "ordered_frame_receipts"
    ][0]["d4_verification_children"]
    children[0], children[1] = children[1], children[0]
    record = mutate_receipt("duplicated D4 child")
    children = record["ordered_parent_receipts"][0][
        "ordered_frame_receipts"
    ][0]["d4_verification_children"]
    children[1] = copy.deepcopy(children[0])
    mutate_receipt("wrong frame metric")["ordered_parent_receipts"][0][
        "ordered_frame_receipts"
    ][0]["suffix_edge_sum"] = 5
    mutate_receipt("wrong child metric")["ordered_parent_receipts"][0][
        "ordered_frame_receipts"
    ][0]["d4_verification_children"][0]["metrics"]["suffix_edge_sum"] = 5
    mutate_receipt("wrong parent summary metric")["ordered_parent_receipts"][
        0
    ]["parent_summary"]["equal_frame_mean_metrics"]["suffix_edge_sum"] = 5
    mutate_receipt("wrong frame count")["ordered_parent_receipts"][0][
        "parent_summary"
    ]["frame_count"] = 2
    _assert_invalid(receipt_validator, receipt_mutations)


def test_publication_refuses_existing_receipt_without_partial_plan(
    tmp_path: Path,
) -> None:
    plan_path = tmp_path / "plan.json"
    receipt_path = tmp_path / "receipt.json"
    receipt_path.write_bytes(b"preserve-me")
    with pytest.raises(
        builder.SyntheticOccurrencePipelineV1Error,
        match="refusing to replace",
    ):
        builder._publish_output_pair(
            plan_path,
            b"plan",
            receipt_path,
            b"receipt",
        )
    assert not plan_path.exists()
    assert receipt_path.read_bytes() == b"preserve-me"
    _assert_no_publication_residue(tmp_path)


def test_publication_refuses_resolved_alias(tmp_path: Path) -> None:
    detour = tmp_path / "detour"
    detour.mkdir()
    final_path = tmp_path / "same.json"
    with pytest.raises(
        builder.SyntheticOccurrencePipelineV1Error,
        match="must be distinct",
    ):
        builder._publish_output_pair(
            detour / ".." / "same.json",
            b"plan",
            final_path,
            b"receipt",
        )
    assert not final_path.exists()
    _assert_no_publication_residue(tmp_path)


def test_publication_cleans_first_stage_when_second_stage_fails(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_stage = builder._stage_output
    call_count = 0

    def fail_second(final_path: Path, data: bytes) -> Path:
        nonlocal call_count
        call_count += 1
        if call_count == 2:
            raise OSError("injected second staging write failure")
        return real_stage(final_path, data)

    monkeypatch.setattr(builder, "_stage_output", fail_second)
    plan_path = tmp_path / "plan.json"
    receipt_path = tmp_path / "receipt.json"
    with pytest.raises(
        builder.SyntheticOccurrencePipelineV1Error,
        match="publication failed",
    ):
        builder._publish_output_pair(
            plan_path,
            b"plan",
            receipt_path,
            b"receipt",
        )
    assert call_count == 2
    assert not plan_path.exists()
    assert not receipt_path.exists()
    _assert_no_publication_residue(tmp_path)


def test_publication_rolls_back_when_second_link_fails(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_link = builder.os.link
    call_count = 0

    def fail_second(source: Path, destination: Path) -> None:
        nonlocal call_count
        call_count += 1
        if call_count == 2:
            raise OSError("injected second link failure")
        real_link(source, destination)

    monkeypatch.setattr(builder.os, "link", fail_second)
    plan_path = tmp_path / "plan.json"
    receipt_path = tmp_path / "receipt.json"
    with pytest.raises(
        builder.SyntheticOccurrencePipelineV1Error,
        match="publication failed",
    ):
        builder._publish_output_pair(
            plan_path,
            b"plan",
            receipt_path,
            b"receipt",
        )
    assert call_count == 2
    assert not plan_path.exists()
    assert not receipt_path.exists()
    _assert_no_publication_residue(tmp_path)


def test_publication_cleans_staging_on_fsync_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_fsync(_descriptor: int) -> None:
        raise OSError("injected fsync failure")

    monkeypatch.setattr(builder.os, "fsync", fail_fsync)
    plan_path = tmp_path / "plan.json"
    receipt_path = tmp_path / "receipt.json"
    with pytest.raises(
        builder.SyntheticOccurrencePipelineV1Error,
        match="publication failed",
    ):
        builder._publish_output_pair(
            plan_path,
            b"plan",
            receipt_path,
            b"receipt",
        )
    assert not plan_path.exists()
    assert not receipt_path.exists()
    _assert_no_publication_residue(tmp_path)


def test_publication_cleans_staging_on_write_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_fdopen = builder.os.fdopen

    class FailingWriter:
        def __init__(self, descriptor: int, mode: str, *, closefd: bool):
            self._context = real_fdopen(
                descriptor,
                mode,
                closefd=closefd,
            )
            self._stream = None

        def __enter__(self):
            self._stream = self._context.__enter__()
            return self

        def __exit__(self, *args):
            return self._context.__exit__(*args)

        def write(self, _data: bytes) -> int:
            raise OSError("injected write failure")

        def flush(self) -> None:
            assert self._stream is not None
            self._stream.flush()

        def fileno(self) -> int:
            assert self._stream is not None
            return self._stream.fileno()

    monkeypatch.setattr(builder.os, "fdopen", FailingWriter)
    plan_path = tmp_path / "plan.json"
    receipt_path = tmp_path / "receipt.json"
    with pytest.raises(
        builder.SyntheticOccurrencePipelineV1Error,
        match="publication failed",
    ):
        builder._publish_output_pair(
            plan_path,
            b"plan",
            receipt_path,
            b"receipt",
        )
    assert not plan_path.exists()
    assert not receipt_path.exists()
    _assert_no_publication_residue(tmp_path)


def test_publication_cleans_both_stages_when_second_fsync_fails(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_fsync = builder.os.fsync
    call_count = 0

    def fail_second_fsync(descriptor: int) -> None:
        nonlocal call_count
        call_count += 1
        if call_count == 2:
            raise OSError("injected second fsync failure")
        real_fsync(descriptor)

    monkeypatch.setattr(builder.os, "fsync", fail_second_fsync)
    plan_path = tmp_path / "plan.json"
    receipt_path = tmp_path / "receipt.json"
    with pytest.raises(
        builder.SyntheticOccurrencePipelineV1Error,
        match="publication failed",
    ):
        builder._publish_output_pair(
            plan_path,
            b"plan",
            receipt_path,
            b"receipt",
        )
    assert call_count == 2
    assert not plan_path.exists()
    assert not receipt_path.exists()
    _assert_no_publication_residue(tmp_path)

def test_output_path_requires_exact_path_type() -> None:
    with pytest.raises(
        builder.SyntheticOccurrencePipelineV1Error,
        match="pathlib.Path",
    ):
        builder._new_output_path("not-a-path")


def test_bounded_reader_rejects_oversize_nonregular_and_symlink(
    tmp_path: Path,
) -> None:
    exact = tmp_path / "exact.bin"
    exact.write_bytes(b"0123456789")
    assert verifier._read_bounded(exact, maximum_bytes=10) == b"0123456789"

    oversized = tmp_path / "oversized.bin"
    oversized.write_bytes(b"01234567890")
    with pytest.raises(
        verifier.SyntheticOccurrenceVerificationV1Error,
        match="exceeds 10 bytes",
    ):
        verifier._read_bounded(oversized, maximum_bytes=10)

    with pytest.raises(
        (OSError, verifier.SyntheticOccurrenceVerificationV1Error),
    ):
        verifier._read_bounded(tmp_path, maximum_bytes=10)

    symlink_path = tmp_path / "link.bin"
    try:
        symlink_path.symlink_to(exact)
    except (NotImplementedError, OSError) as error:
        pytest.skip(f"symlink creation unavailable: {error}")
    with pytest.raises(
        verifier.SyntheticOccurrenceVerificationV1Error,
        match="symlink",
    ):
        verifier._read_bounded(symlink_path, maximum_bytes=10)


def test_bounded_reader_uses_no_unbounded_path_read() -> None:
    source = VERIFIER_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source)
    function = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "_read_bounded"
    )
    function_source = ast.get_source_segment(source, function)
    assert function_source is not None
    assert "read_bytes" not in function_source
    reads = [
        node
        for node in ast.walk(function)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "read"
    ]
    assert len(reads) == 1
