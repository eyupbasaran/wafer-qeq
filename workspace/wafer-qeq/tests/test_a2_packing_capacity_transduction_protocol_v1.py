from __future__ import annotations

from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

from jsonschema import Draft202012Validator, FormatChecker
import pytest

from waferqeq_compiler.a2_packing_transduction import (
    A2PackingTransductionError,
    capacity_interaction,
    capacity_interaction_is_favorable,
    classify_epoch_cycle,
    validate_capacity_p_control,
    validate_mechanism_endpoint_selection,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = (
    ROOT
    / "docs"
    / "paper"
    / "a2-packing-capacity-transduction-protocol-v1-prefreeze.json"
)
SCHEMA_PATH = (
    ROOT
    / "docs"
    / "paper"
    / "schemas"
    / "a2-packing-capacity-transduction-protocol-v1.schema.json"
)
DOC_PATH = (
    ROOT
    / "docs"
    / "paper"
    / "A2_PACKING_CAPACITY_TRANSDUCTION_PROTOCOL_V1_2026-07-27.md"
)


def _strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _load(path: Path):
    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=_strict_object,
    )


def _load_module(name: str, relative_path: str):
    path = ROOT / relative_path
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_protocol_and_schema_are_strict_and_inactive() -> None:
    protocol = _load(PROTOCOL_PATH)
    schema = _load(SCHEMA_PATH)
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(
        schema,
        format_checker=FormatChecker(),
    ).validate(protocol)

    assert set(schema["required"]) == set(protocol)
    assert schema["additionalProperties"] is False
    assert protocol["document_status"] == "prefreeze-not-activated"
    assert protocol["simulator_mechanism_contract"]["selected_endpoint_id"] is None
    assert protocol["activation_blockers"]


def test_narrative_preserves_preoutcome_and_claim_boundaries() -> None:
    text = DOC_PATH.read_text(encoding="utf-8")
    assert "no Fabric Simulator outcome is authorized" in text
    assert "An epoch tie is `non-informative`" in text
    assert "Cycles cannot substitute for that endpoint" in text
    assert "The current 4-by-5 artifact is structural-only" in text
    assert "No level implies the next" in text


def test_all_source_bindings_reconstruct_from_current_bytes() -> None:
    protocol = _load(PROTOCOL_PATH)
    bindings = protocol["source_bindings"]
    applicability = protocol["applicability"]

    for path_field, digest_field in (
        ("motif_contract_path", "motif_contract_source_sha256"),
        ("taxonomy_contract_path", "taxonomy_contract_source_sha256"),
        ("optimizer_regression_path", "optimizer_regression_source_sha256"),
        (
            "structural_control_contract_path",
            "structural_control_contract_source_sha256",
        ),
    ):
        assert _sha256(ROOT / bindings[path_field]) == bindings[digest_field]
    assert (
        _sha256(ROOT / applicability["generic_epoch_protocol_path"])
        == applicability["generic_epoch_protocol_sha256"]
    )

    motif = _load_module(
        "experiment017_transduction_motif_contract_v1",
        bindings["motif_contract_path"],
    )
    taxonomy = _load_module(
        "experiment017_transduction_taxonomy_contract_v1",
        bindings["taxonomy_contract_path"],
    )
    control = _load_module(
        "experiment017_transduction_control_contract_v1",
        bindings["structural_control_contract_path"],
    )
    source_records = [motif.motif_template_record_v1(name) for name in motif.MOTIFS]
    assert (
        motif.motif_template_sha256_v1("packing-shared-detour")
        == bindings["primary_template_sha256"]
    )
    assert (
        taxonomy.motif_taxonomy_sha256_v1(source_records)
        == bindings["canonical_taxonomy_sha256"]
    )
    assert (
        control.packing_matched_control_sha256_v1()
        == bindings["structural_control_record_sha256"]
    )


def test_primary_construction_and_symbolic_predictions_are_exact() -> None:
    protocol = _load(PROTOCOL_PATH)
    construction = protocol["primary_construction"]
    prediction = protocol["abstract_prediction_contract"]

    assert construction == {
        "mesh_width": 3,
        "mesh_height": 3,
        "pe_serialization": "row-major rank=3*y+x",
        "consumer_rank": 0,
        "source_ranks": [4, 5],
        "incumbent_family_id": "pruned-yx",
        "alternative_family_id": "pruned-xy",
        "incumbent_paths": [[4, 1, 0], [5, 2, 1, 0]],
        "alternative_paths": [[4, 3, 0], [5, 4, 3, 0]],
        "state_order": ["II", "AI", "IA", "AA"],
        "shared_directed_edge_counts": [1, 0, 0, 2],
    }
    assert prediction["capacity_2p_expected_tuples"] == {
        "II": ["3", "4", "1", "5*p", "3*p"],
        "AI": ["3", "5", "1", "5*p", "3*p"],
        "IA": ["3", "5", "1", "5*p", "3*p"],
        "AA": ["3", "3", "1", "5*p", "3*p"],
    }
    assert prediction["capacity_p_expected_tuples"] == {
        "II": ["3", "5", "2", "5*p", "3*p"],
        "AI": ["3", "5", "1", "5*p", "3*p"],
        "IA": ["3", "5", "1", "5*p", "3*p"],
        "AA": ["3", "5", "2", "5*p", "3*p"],
    }


@pytest.mark.parametrize(
    ("delta_epochs", "delta_cycles", "expected"),
    (
        (0, -1, "non-informative"),
        (0, 0, "non-informative"),
        (0, 1, "non-informative"),
        (-1, -9, "concordant"),
        (1, 2, "concordant"),
        (-1, 0, "discordant"),
        (-1, 4, "discordant"),
        (1, -4, "discordant"),
    ),
)
def test_epoch_cycle_gate_never_labels_epoch_ties_as_evidence(
    delta_epochs: int,
    delta_cycles: int,
    expected: str,
) -> None:
    assert classify_epoch_cycle(delta_epochs, delta_cycles) == expected


@pytest.mark.parametrize("bad", (True, 1.0, "1", None))
def test_transduction_integer_inputs_fail_closed(bad: object) -> None:
    with pytest.raises(A2PackingTransductionError):
        classify_epoch_cycle(bad, 1)
    with pytest.raises(A2PackingTransductionError):
        capacity_interaction(1, bad)


def test_capacity_interaction_orientation_is_negative_when_favorable() -> None:
    assert capacity_interaction(-1, 0) == -1
    assert capacity_interaction_is_favorable(-1, 0)
    assert capacity_interaction(0, -1) == 1
    assert not capacity_interaction_is_favorable(0, -1)
    assert not capacity_interaction_is_favorable(0, 0)


def test_mechanism_endpoint_must_be_homologous_and_pre_outcome() -> None:
    assert (
        validate_mechanism_endpoint_selection(
            "routed-batch-events",
            outcomes_visible=False,
        )
        == "routed-batch-events"
    )
    for endpoint in (None, "cycles", "wall-time"):
        with pytest.raises(A2PackingTransductionError):
            validate_mechanism_endpoint_selection(
                endpoint,
                outcomes_visible=False,
            )
    with pytest.raises(A2PackingTransductionError):
        validate_mechanism_endpoint_selection(
            "packets",
            outcomes_visible=True,
        )


def test_capacity_p_control_rejects_ai_ia_tie_and_path_drift() -> None:
    validate_capacity_p_control(
        a1_state="IA",
        a2_state="IA",
        a1_path_bytes=b"canonical-ia",
        a2_path_bytes=b"canonical-ia",
    )
    with pytest.raises(A2PackingTransductionError):
        validate_capacity_p_control(
            a1_state="AI",
            a2_state="IA",
            a1_path_bytes=b"canonical-ai",
            a2_path_bytes=b"canonical-ia",
        )
    with pytest.raises(A2PackingTransductionError):
        validate_capacity_p_control(
            a1_state="IA",
            a2_state="IA",
            a1_path_bytes=b"ia-a1",
            a2_path_bytes=b"ia-a2",
        )


def test_structural_control_and_claim_ladder_do_not_overclaim() -> None:
    protocol = _load(PROTOCOL_PATH)
    control = protocol["structural_control_contract"]
    assert control["essential_pair_claimed"] is False
    assert control["a2_over_a1_advantage_claimed"] is False
    assert control["optimizer_critical_pair_status"] == "unresolved"
    assert control["production_generator_presence_proved"] is False
    assert control["simulator_eligible"] is False
    assert control["equivalence_margin"] is None

    ladder = protocol["claim_ladder"]
    assert [item["level"] for item in ladder] == list(range(1, 7))
    assert all(item["implies_next_level"] is False for item in ladder)
    assert ladder[4]["current_state"] == "not-established"
    assert ladder[5]["current_state"] == ("not-established-no-hardware-access")
    assert (
        protocol["simulator_performance_contract"][
            "abstract_or_mechanism_success_implies_performance"
        ]
        is False
    )


@pytest.mark.parametrize(
    "mutate",
    (
        lambda record: record["epoch_cycle_gate"].__setitem__(
            "zero_delta_policy",
            "concordant",
        ),
        lambda record: record["simulator_mechanism_contract"].__setitem__(
            "forbidden_endpoint_ids",
            [],
        ),
        lambda record: record["capacity_p_control_contract"].__setitem__(
            "expected_a1_state",
            "AI",
        ),
        lambda record: record["structural_control_contract"].__setitem__(
            "essential_pair_claimed",
            True,
        ),
        lambda record: record["simulator_performance_contract"].__setitem__(
            "abstract_or_mechanism_success_implies_performance",
            True,
        ),
        lambda record: record.__setitem__("extra", False),
    ),
)
def test_critical_protocol_mutations_fail_schema_validation(mutate) -> None:
    protocol = deepcopy(_load(PROTOCOL_PATH))
    schema = _load(SCHEMA_PATH)
    mutate(protocol)
    with pytest.raises(Exception):
        Draft202012Validator(schema).validate(protocol)
