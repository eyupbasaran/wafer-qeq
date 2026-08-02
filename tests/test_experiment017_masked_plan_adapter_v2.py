"""Protocol-v2 contract tests for the outcome-blind masked-plan adapter."""

from __future__ import annotations

import ast
from collections.abc import Iterator
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
from typing import Any, NamedTuple

import pytest

from tools import (
    build_experiment017_primary_sham_causal_followup_protocol_v2 as protocol_builder,
)
from tools import experiment017_masked_plan_adapter_v1 as adapter
from tools import (
    verify_experiment017_primary_sham_causal_followup_protocol_v2 as protocol_verifier,
)
from tools.experiment017_masked_contract_v1 import (
    Experiment017MaskedContractError,
    candidate_order,
    masked_spec_record,
    masked_spec_sha256,
    sha256_record,
)


ROOT = Path(__file__).resolve().parents[1]
TEST_PATH = Path(__file__).resolve()
ADAPTER_PATH = ROOT / "tools/experiment017_masked_plan_adapter_v1.py"
DESIGN_ID = "masked_main_vs_sham_optimizer_intervention"
EXPECTED_PROTOCOL_FILE_SHA256 = (
    "93b3ee8bed195de057fdcca825bc57d409cf0e687c26630c7ee120d11a9b91a7"
)
EXPECTED_PROTOCOL_SHA256 = (
    "3360c294fed20912be6588bcc1e8793a2aeefbe6c7a61f8de8a708a7385fe47f"
)
EXPECTED_MASKED_PLAN_SHA256 = (
    "fa5f65e4025f6f628b69c4aead0e170b44dd0dc19ecc9c9f8b6d51cac862a251"
)
RUNTIME_CLOSURE_PLACEHOLDER_SHA256 = hashlib.sha256(
    b"outcome-blind-v2-adapter-runtime-closure-placeholder"
).hexdigest()
FAKE_GATE_IDENTITY_SHA256 = hashlib.sha256(
    b"outcome-blind-v2-adapter-test-gate-identity"
).hexdigest()


class ProtocolInputs(NamedTuple):
    wrapper: dict[str, Any]
    plan: dict[str, Any]
    file_sha256: str
    protocol_sha256: str
    plan_sha256: str


def _disclosure_bytes() -> bytes:
    record = protocol_verifier._expected_disclosure_record()
    envelope = {
        "record": record,
        "record_sha256": protocol_verifier.sha256_record(record),
        "record_sha256_scope": protocol_verifier.ENVELOPE_SCOPE,
    }
    raw = protocol_verifier.canonical_json_bytes(envelope) + b"\n"
    assert hashlib.sha256(raw).hexdigest() == protocol_builder.DISCLOSURE_FILE_SHA256
    assert envelope["record_sha256"] == protocol_builder.DISCLOSURE_RECORD_SHA256
    return raw


def _copy_safe_protocol_inputs(root: Path) -> None:
    for relative in (
        protocol_builder.MANIFEST_RELATIVE_PATH,
        protocol_builder.ANALYSIS_RELATIVE_PATH,
        protocol_builder.CUSTODY_RELATIVE_PATH,
        protocol_builder.EXECUTION_POLICY_RELATIVE_PATH,
    ):
        source = ROOT.joinpath(*relative.parts)
        target = root.joinpath(*relative.parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    disclosure = root.joinpath(*protocol_builder.DISCLOSURE_RELATIVE_PATH.parts)
    disclosure.parent.mkdir(parents=True, exist_ok=True)
    disclosure.write_bytes(_disclosure_bytes())


def _build_protocol_bytes(root: Path) -> bytes:
    return protocol_builder.build_protocol_candidate_bytes(
        protocol_builder.ProtocolBuildLayout(root=root.resolve())
    )


def _parse_protocol_inputs(payload: bytes) -> ProtocolInputs:
    wrapper = json.loads(payload)
    assert type(wrapper) is dict
    assert set(wrapper) == {
        "protocol",
        "protocol_sha256",
        "protocol_sha256_scope",
    }
    protocol = wrapper["protocol"]
    assert type(protocol) is dict
    assert wrapper["protocol_sha256"] == sha256_record(protocol)
    plan = protocol["designs"][DESIGN_ID]
    assert type(plan) is dict
    plan_body = {key: value for key, value in plan.items() if key != "plan_sha256"}
    assert plan["plan_sha256"] == sha256_record(plan_body)
    return ProtocolInputs(
        wrapper=wrapper,
        plan=plan,
        file_sha256=hashlib.sha256(payload).hexdigest(),
        protocol_sha256=wrapper["protocol_sha256"],
        plan_sha256=plan["plan_sha256"],
    )


@pytest.fixture(scope="module")
def protocol_inputs(tmp_path_factory: pytest.TempPathFactory) -> ProtocolInputs:
    root = tmp_path_factory.mktemp("experiment017-adapter-v2-safe-layout").resolve()
    _copy_safe_protocol_inputs(root)
    return _parse_protocol_inputs(_build_protocol_bytes(root))


def _adapt(
    cell: dict[str, Any],
    protocol_inputs: ProtocolInputs,
    *,
    protocol_file_sha256: str | None = None,
    protocol_sha256: str | None = None,
    masked_plan_sha256: str | None = None,
) -> Any:
    return adapter.adapt_frozen_masked_cell(
        cell=cell,
        protocol_file_sha256=(
            protocol_inputs.file_sha256
            if protocol_file_sha256 is None
            else protocol_file_sha256
        ),
        protocol_sha256=(
            protocol_inputs.protocol_sha256
            if protocol_sha256 is None
            else protocol_sha256
        ),
        masked_plan_sha256=(
            protocol_inputs.plan_sha256
            if masked_plan_sha256 is None
            else masked_plan_sha256
        ),
        execution_source_closure_sha256=RUNTIME_CLOSURE_PLACEHOLDER_SHA256,
        gate_identity_sha256=FAKE_GATE_IDENTITY_SHA256,
    )


def _rehash(cell: dict[str, Any]) -> None:
    context = cell["masked_context"]
    cell["masked_context_sha256"] = sha256_record(context)
    body = {key: value for key, value in cell.items() if key != "cell_sha256"}
    cell["cell_sha256"] = sha256_record(body)


def _json_leaves(value: Any) -> Iterator[object]:
    if isinstance(value, dict):
        for child in value.values():
            yield from _json_leaves(child)
    elif isinstance(value, list):
        for child in value:
            yield from _json_leaves(child)
    else:
        yield value


def _is_private_local_absolute_path(value: str) -> bool:
    normalized = value.replace("\\", "/")
    has_windows_drive = (
        len(normalized) >= 3
        and normalized[0].isalpha()
        and normalized[1] == ":"
        and normalized[2] == "/"
    )
    return (
        has_windows_drive
        or normalized.startswith("~/")
        or normalized.casefold().startswith("/home/")
        or normalized.casefold().startswith("/users/")
    )


def _private_artifact_fragments() -> tuple[str, str]:
    protocol_name = (
        "_".join(("primary", "sham", "causal", "followup", "protocol", "v1")) + ".json"
    )
    campaign_path = "/".join(
        ("diagnostics", "experiment017-primary-sham-local-windows-campaign-a-v1")
    )
    return protocol_name, campaign_path


def test_protocol_v2_envelope_preserves_the_exact_version_1_masked_plan(
    protocol_inputs: ProtocolInputs,
) -> None:
    protocol = protocol_inputs.wrapper["protocol"]
    assert protocol_inputs.file_sha256 == EXPECTED_PROTOCOL_FILE_SHA256
    assert protocol_inputs.protocol_sha256 == EXPECTED_PROTOCOL_SHA256
    assert protocol["version"] == 2
    assert protocol["amendment"]["scientific_commitments_changed"] is False

    designs = protocol["designs"]
    assert {name: design["version"] for name, design in designs.items()} == {
        "legacy_main_optimizer_comparator": 1,
        "masked_main_vs_sham_optimizer_intervention": 1,
        "restricted_four_state_sham": 1,
    }
    plan = protocol_inputs.plan
    assert plan["version"] == 1
    assert protocol_inputs.plan_sha256 == EXPECTED_MASKED_PLAN_SHA256
    assert plan["cell_count"] == adapter.FROZEN_MASKED_CELL_COUNT == 1_120
    assert [cell["ordinal"] for cell in plan["cells"]] == list(range(1_120))
    assert len({cell["cell_sha256"] for cell in plan["cells"]}) == 1_120


def test_all_1120_cells_adapt_deterministically_in_exact_frozen_order(
    protocol_inputs: ProtocolInputs,
) -> None:
    cells = protocol_inputs.plan["cells"]
    first = [_adapt(cell, protocol_inputs) for cell in cells]
    second_records = [
        masked_spec_record(_adapt(cell, protocol_inputs)) for cell in cells
    ]
    first_records = [masked_spec_record(spec) for spec in first]

    assert first_records == second_records
    assert len(first) == len(first_records) == 1_120
    assert len({masked_spec_sha256(spec) for spec in first}) == 1_120
    assert [spec.plan_cell_sha256 for spec in first] == [
        cell["cell_sha256"] for cell in cells
    ]
    assert all(
        spec.protocol_file_sha256 == EXPECTED_PROTOCOL_FILE_SHA256
        and spec.protocol_sha256 == EXPECTED_PROTOCOL_SHA256
        and spec.masked_plan_sha256 == EXPECTED_MASKED_PLAN_SHA256
        and spec.execution_source_closure_sha256 == RUNTIME_CLOSURE_PLACEHOLDER_SHA256
        and spec.gate_identity_sha256 == FAKE_GATE_IDENTITY_SHA256
        for spec in first
    )

    for offset in range(0, len(first), 4):
        a1_main, a1_sham, a2_main, a2_sham = first[offset : offset + 4]
        quartet = (a1_main, a1_sham, a2_main, a2_sham)
        assert [spec.move_arm for spec in quartet] == ["A1", "A1", "A2", "A2"]
        assert [spec.condition for spec in quartet] == [
            "main-A0",
            "sham-S0",
            "main-A0",
            "sham-S0",
        ]

        for main, sham in ((a1_main, a1_sham), (a2_main, a2_sham)):
            assert main.role1_target_tree == sham.role1_target_tree
            assert main.role1_target_tree_sha256 == sham.role1_target_tree_sha256
            assert main.role0_target_tree != sham.role0_target_tree
            assert main.role0_target_tree_sha256 != sham.role0_target_tree_sha256
            assert main.workload_sha256 == sham.workload_sha256
            assert main.initial_schedule_sha256 == sham.initial_schedule_sha256
            assert main.initial_fixed_tree_sha256 == sham.initial_fixed_tree_sha256
            assert (
                main.initial_abstract_profile_sha256
                == sham.initial_abstract_profile_sha256
            )
            assert (
                masked_spec_record(main)["candidate_neighborhood"]["candidate_order"]
                == masked_spec_record(sham)["candidate_neighborhood"]["candidate_order"]
                == list(candidate_order(main.move_arm))
            )

        for a1, a2 in ((a1_main, a2_main), (a1_sham, a2_sham)):
            assert a1.role0_target_tree == a2.role0_target_tree
            assert a1.role1_target_tree == a2.role1_target_tree
            assert a1.workload_sha256 == a2.workload_sha256
            assert a1.initial_schedule_sha256 == a2.initial_schedule_sha256


def test_v2_fixture_builder_reads_exactly_the_five_safe_inputs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = (tmp_path / "safe-v2-layout").resolve()
    _copy_safe_protocol_inputs(root)
    observed: list[Path] = []
    original = Path.read_bytes

    def traced(path: Path) -> bytes:
        observed.append(path.resolve(strict=False))
        return original(path)

    monkeypatch.setattr(Path, "read_bytes", traced)
    candidate = _build_protocol_bytes(root)
    expected = {
        root.joinpath(*relative.parts).resolve()
        for relative in (
            protocol_builder.MANIFEST_RELATIVE_PATH,
            protocol_builder.ANALYSIS_RELATIVE_PATH,
            protocol_builder.CUSTODY_RELATIVE_PATH,
            protocol_builder.EXECUTION_POLICY_RELATIVE_PATH,
            protocol_builder.DISCLOSURE_RELATIVE_PATH,
        )
    }
    assert len(observed) == len(expected) == 5
    assert set(observed) == expected
    assert hashlib.sha256(candidate).hexdigest() == EXPECTED_PROTOCOL_FILE_SHA256
    forbidden = _private_artifact_fragments()
    assert all(
        all(
            fragment.casefold() not in path.as_posix().casefold()
            for fragment in forbidden
        )
        for path in observed
    )


def test_protocol_and_test_source_have_no_private_local_paths_or_artifacts(
    protocol_inputs: ProtocolInputs,
) -> None:
    assert not any(
        _is_private_local_absolute_path(value)
        for value in _json_leaves(protocol_inputs.wrapper)
        if isinstance(value, str)
    )

    source = TEST_PATH.read_text(encoding="utf-8")
    normalized = source.replace("\\", "/").casefold()
    assert all(
        fragment.casefold() not in normalized
        for fragment in _private_artifact_fragments()
    )
    syntax = ast.parse(source)
    tools_aliases = {
        alias.name
        for node in ast.walk(syntax)
        if isinstance(node, ast.ImportFrom) and node.module == "tools"
        for alias in node.names
    }
    assert tools_aliases == {
        "build_experiment017_primary_sham_causal_followup_protocol_v2",
        "experiment017_masked_plan_adapter_v1",
        "verify_experiment017_primary_sham_causal_followup_protocol_v2",
    }
    configured_paths = (
        protocol_builder.MANIFEST_RELATIVE_PATH,
        protocol_builder.ANALYSIS_RELATIVE_PATH,
        protocol_builder.CUSTODY_RELATIVE_PATH,
        protocol_builder.EXECUTION_POLICY_RELATIVE_PATH,
        protocol_builder.DISCLOSURE_RELATIVE_PATH,
    )
    assert all(not path.is_absolute() for path in configured_paths)
    assert all(
        all(
            fragment.casefold() not in path.as_posix().casefold()
            for fragment in _private_artifact_fragments()
        )
        for path in configured_paths
    )


def test_adapter_static_import_and_call_surface_is_solver_free() -> None:
    syntax = ast.parse(ADAPTER_PATH.read_text(encoding="utf-8"))
    imported_modules: set[str] = set()
    for node in ast.walk(syntax):
        if isinstance(node, ast.Import):
            imported_modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imported_modules.add(node.module)

    project_imports = {
        module
        for module in imported_modules
        if module.startswith("tools.") or module.startswith("waferqeq_compiler.")
    }
    assert project_imports == {
        "tools.experiment017_masked_contract_v1",
        "waferqeq_compiler.ir",
    }
    forbidden_fragments = {
        "a2_joint_optimizer",
        "certif",
        "exact_fixed_tree",
        "masked_exact_gate",
        "masked_optimizer",
        "primary_sham_causal_followups",
        "protocol_builder",
        "run_experiment017",
    }
    assert not any(
        fragment in module
        for module in imported_modules
        for fragment in forbidden_fragments
    )

    called_names: list[str] = []
    for node in ast.walk(syntax):
        if not isinstance(node, ast.Call):
            continue
        function = node.func
        if isinstance(function, ast.Name):
            called_names.append(function.id)
        elif isinstance(function, ast.Attribute):
            called_names.append(function.attr)
    assert not any(
        fragment in name.casefold()
        for name in called_names
        for fragment in ("solve", "optimize", "certify", "execute", "run_cell")
    )


def test_rejects_stale_cell_and_context_self_hashes(
    protocol_inputs: ProtocolInputs,
) -> None:
    stale_cell = deepcopy(protocol_inputs.plan["cells"][0])
    stale_cell["ordinal"] = 1
    with pytest.raises(
        Experiment017MaskedContractError,
        match="cell_sha256",
    ):
        _adapt(stale_cell, protocol_inputs)

    stale_context = deepcopy(protocol_inputs.plan["cells"][0])
    stale_context["masked_context"]["max_descent_steps"] = 7
    body = {key: value for key, value in stale_context.items() if key != "cell_sha256"}
    stale_context["cell_sha256"] = sha256_record(body)
    with pytest.raises(
        Experiment017MaskedContractError,
        match="masked_context.*SHA-256",
    ):
        _adapt(stale_context, protocol_inputs)


@pytest.mark.parametrize(
    ("target", "key"),
    [
        ("cell", "unexpected_cell_field"),
        ("context", "unexpected_context_field"),
        ("tree", "unexpected_tree_field"),
        ("limits", "unexpected_limit_field"),
    ],
)
def test_rejects_rehashed_non_frozen_nested_key_sets(
    target: str,
    key: str,
    protocol_inputs: ProtocolInputs,
) -> None:
    cell = deepcopy(protocol_inputs.plan["cells"][0])
    if target == "cell":
        cell[key] = 1
    elif target == "context":
        cell["masked_context"][key] = 1
    elif target == "tree":
        cell["masked_context"]["role0_candidate_tree"][key] = 1
        cell["masked_context"]["role0_candidate_tree_sha256"] = sha256_record(
            cell["masked_context"]["role0_candidate_tree"]
        )
    else:
        cell["masked_context"]["fixed_tree_solver_options"][key] = 1
    _rehash(cell)
    with pytest.raises(
        Experiment017MaskedContractError,
        match="non-frozen key set",
    ):
        _adapt(cell, protocol_inputs)


def test_rejects_rehashed_index_arm_condition_cap_and_limit_drift(
    protocol_inputs: ProtocolInputs,
) -> None:
    mutations = [
        ("ordinal", lambda cell: cell.__setitem__("ordinal", 1)),
        (
            "max_values_per_move",
            lambda cell: cell["masked_context"].__setitem__(
                "max_values_per_move",
                2,
            ),
        ),
        (
            "candidate_order",
            lambda cell: cell["masked_context"]["candidate_order"].__setitem__(
                1,
                "role0-S0",
            ),
        ),
        (
            "max_candidate_solves",
            lambda cell: cell["masked_context"].__setitem__(
                "max_candidate_solves",
                319,
            ),
        ),
        (
            "max_events",
            lambda cell: cell["masked_context"][
                "fixed_tree_solver_options"
            ].__setitem__("max_events", 15),
        ),
    ]
    for expected_message, mutate in mutations:
        cell = deepcopy(protocol_inputs.plan["cells"][0])
        mutate(cell)
        _rehash(cell)
        with pytest.raises(
            Experiment017MaskedContractError,
            match=expected_message,
        ):
            _adapt(cell, protocol_inputs)


def test_rejects_rehashed_tree_digest_and_value_id_drift(
    protocol_inputs: ProtocolInputs,
) -> None:
    stale_tree_digest = deepcopy(protocol_inputs.plan["cells"][0])
    stale_tree_digest["masked_context"]["role0_candidate_tree"]["edges"].append([8, 7])
    _rehash(stale_tree_digest)
    with pytest.raises(
        Experiment017MaskedContractError,
        match="retained SHA-256",
    ):
        _adapt(stale_tree_digest, protocol_inputs)

    wrong_value = deepcopy(protocol_inputs.plan["cells"][0])
    wrong_value["masked_context"]["role0_candidate_tree"]["value_id"] = 1
    wrong_value["masked_context"]["role0_candidate_tree_sha256"] = sha256_record(
        wrong_value["masked_context"]["role0_candidate_tree"],
    )
    _rehash(wrong_value)
    with pytest.raises(
        Experiment017MaskedContractError,
        match="value_id must be exactly 0",
    ):
        _adapt(wrong_value, protocol_inputs)


@pytest.mark.parametrize(
    "field",
    [
        "protocol_file_sha256",
        "protocol_sha256",
        "masked_plan_sha256",
    ],
)
def test_rejects_non_digest_external_bindings(
    field: str,
    protocol_inputs: ProtocolInputs,
) -> None:
    kwargs = {field: "not-a-sha256"}
    with pytest.raises(
        Experiment017MaskedContractError,
        match=field,
    ):
        _adapt(protocol_inputs.plan["cells"][0], protocol_inputs, **kwargs)
