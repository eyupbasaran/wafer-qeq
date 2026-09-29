from __future__ import annotations

import ast
import copy
from pathlib import Path
from typing import Any

import pytest

from tools import certify_experiment017_restricted_fixed_state_optimality_v2 as cert
from tools import verify_experiment017_primary_sham_causal_shards_v2 as validator


def _profile(cell: dict[str, Any]) -> dict[str, Any]:
    return cert._profile_from_cell(cell)


def _objective(schedule: dict[str, Any]) -> dict[str, Any]:
    demands = schedule["workload"]["demands"]
    trees = schedule["trees"]
    batches = schedule["batches"]
    state = cert._canonical_json_bytes(
        {
            "batches": batches,
            "schema": "waferqeq.a2-semantic-schedule-state",
            "trees": trees,
            "version": 1,
        }
    )
    links: dict[tuple[int, int], int] = {}
    for batch in batches:
        key = (batch["sender_pe"], batch["receiver_pe"])
        links[key] = links.get(key, 0) + 1
    transit = 0
    for demand, tree in zip(demands, trees, strict=True):
        nodes = {tree["root_pe"]}
        for sender, receiver in tree["edges"]:
            nodes.update((sender, receiver))
        transit += demand["payload_words"] * len(nodes - set(demand["terminal_pes"]))
    return {
        "canonical_state_hex": state.hex(),
        "canonical_state_sha256": cert._sha256_bytes(state),
        "launched_batches": len(batches),
        "maximum_directed_link_batches": max(links.values(), default=0),
        "occupied_epochs": max((batch["epoch"] for batch in batches), default=-1) + 1,
        "payload_word_hops": sum(
            demand["payload_words"] * len(tree["edges"])
            for demand, tree in zip(demands, trees, strict=True)
        ),
        "schema": "waferqeq.a2-objective",
        "transit_resident_words": transit,
        "version": 1,
    }


def _catalog(cell: dict[str, Any]) -> validator.FrozenCellCatalog:
    cell_bytes = cert._canonical_json_bytes(cell)
    return validator.FrozenCellCatalog(
        _cell_bytes={validator.DESIGN_S: (cell_bytes,)},
        cell_sha256s={validator.DESIGN_S: (cell["cell_sha256"],)},
        plan_sha256s={validator.DESIGN_S: "1" * 64},
        masked_spec_template_sha256s=(),
        masked_gate_identity_sha256="2" * 64,
    )


def _rebind(
    fixture: dict[str, Any],
    *,
    refresh_objective: bool = True,
) -> None:
    envelope = fixture["envelope"]
    record = envelope["record"]
    outcome = record["outcome"]
    schedule = outcome["schedule"]
    cell = record["plan_cell"]
    schedule["workload_sha256"] = cert._sha256_record(schedule["workload"])
    schedule["abstract_profile_sha256"] = cert._sha256_record(_profile(cell))
    cell["workload_sha256"] = schedule["workload_sha256"]
    cell["sham_fixed_tree_sha256"] = cert._fixed_tree_sha256(
        schedule["workload"],
        schedule["trees"],
    )
    body = dict(cell)
    body.pop("cell_sha256", None)
    cell["cell_sha256"] = cert._sha256_record(body)
    record["plan_cell_sha256"] = cell["cell_sha256"]
    outcome["schedule_sha256"] = cert._sha256_record(schedule)
    if refresh_objective:
        outcome["objective"] = _objective(schedule)
    outcome["objective_sha256"] = cert._sha256_record(outcome["objective"])
    envelope["record_sha256"] = cert._sha256_record(record)
    fixture["catalog"] = _catalog(cell)


def _fixture() -> dict[str, Any]:
    workload = {
        "demands": [
            {
                "payload_words": 1,
                "source_pe": 0,
                "terminal_pes": [0, 2],
                "value_id": value_id,
            }
            for value_id in range(2)
        ],
        "kind": "workload",
        "label": "synthetic-independent-proof-fixture",
        "mesh": {"height": 1, "width": 3},
        "provenance": {"fixture": True},
        "schema": "waferqeq.wse-multicast-workload",
        "version": 1,
    }
    trees = [
        {
            "edges": [[0, 1], [1, 2]],
            "root_pe": 0,
            "terminal_pes": [0, 2],
            "value_id": value_id,
        }
        for value_id in range(2)
    ]
    cell = {
        "capacity_factor": 2,
        "capacity_id": "2p",
        "cell_sha256": "",
        "ordinal": 0,
        "parameters": {"a": 1, "b": 1, "c": 2},
        "payload_words": 1,
        "sham_fixed_tree_sha256": "",
        "workload_sha256": "",
    }
    schedule = {
        "abstract_profile_sha256": "",
        "algorithm": "synthetic-analytical-proof-fixture",
        "batches": [
            {
                "epoch": 0,
                "receiver_pe": 1,
                "receive_resource": "recv0",
                "sender_pe": 0,
                "send_resource": "send0",
                "slot": 0,
                "value_ids": [0, 1],
            },
            {
                "epoch": 1,
                "receiver_pe": 2,
                "receive_resource": "recv0",
                "sender_pe": 1,
                "send_resource": "send0",
                "slot": 0,
                "value_ids": [0, 1],
            },
        ],
        "kind": "schedule",
        "provenance": {"fixture": True},
        "schema": "waferqeq.wse-multicast-schedule",
        "trees": trees,
        "version": 1,
        "workload": workload,
        "workload_sha256": "",
    }
    outcome = {
        "all_stages_passed": True,
        "cap_status": {
            "capped": False,
            "capped_reason": None,
            "solver_status": "optimal",
        },
        "failures": [],
        "objective": {},
        "objective_sha256": "",
        "schedule": schedule,
        "schedule_sha256": "",
        "status": "completed",
    }
    record = {
        "design_id": validator.DESIGN_S,
        "execution_plan_sha256": "1" * 64,
        "execution_source_closure": {"closure_sha256": "3" * 64},
        "outcome": outcome,
        "plan_cell": cell,
        "plan_cell_sha256": "",
        "protocol_file_sha256": "4" * 64,
        "protocol_sha256": "5" * 64,
    }
    envelope = {
        "record": record,
        "record_sha256": "",
        "record_sha256_scope": cert.PROOF_SCOPE,
    }
    fixture = {"catalog": None, "envelope": envelope}
    _rebind(fixture)
    return fixture


def _accept_as_validated(monkeypatch: pytest.MonkeyPatch) -> None:
    def accept(envelope: object, **kwargs: object) -> object:
        assert kwargs["design_id"] == validator.DESIGN_S
        assert kwargs["ordinal"] == 0
        return envelope

    monkeypatch.setattr(validator, "validate_shard_envelope", accept)


def _certify(
    fixture: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> dict[str, Any]:
    _accept_as_validated(monkeypatch)
    return cert.certify_validated_s_envelope(
        fixture["envelope"],
        ordinal=0,
        catalog=fixture["catalog"],
    )


def test_exact_analytical_bounds_mint_deterministic_proof(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _fixture()
    first = _certify(fixture, monkeypatch)
    second = _certify(fixture, monkeypatch)

    assert first == second
    assert first["record_sha256"] == cert.proof_record_sha256(first["record"])
    record = first["record"]
    assert first["record_sha256_scope"] == cert.PROOF_SCOPE
    assert record["schema"] == cert.PROOF_SCHEMA
    assert record["version"] == 2
    assert record["execution_plan_sha256"] == "1" * 64
    assert record["execution_source_closure_sha256"] == "3" * 64
    assert record["protocol_file_sha256"] == "4" * 64
    assert record["protocol_sha256"] == "5" * 64
    assert record["analytical_lower_bounds"] == {
        "launched_batches": 2,
        "maximum_directed_link_batches": 1,
        "occupied_epochs": 2,
    }
    assert record["fixed_objective_terms"] == {
        "payload_word_hops": 4,
        "transit_resident_words": 2,
    }
    assert record["observed_scientific_tuple"] == {
        "launched_batches": 2,
        "maximum_directed_link_batches": 1,
        "occupied_epochs": 2,
        "payload_word_hops": 4,
        "transit_resident_words": 2,
    }
    assert (
        record["claim_boundary"]["canonical_state_byte_minimality_certified"] is False
    )
    assert (
        record["claim_boundary"][
            "analytical_lower_bounds_independent_of_production_solver"
        ]
        is True
    )
    for nonclaim in (
        "canonical_state_byte_minimality_certified",
        "compiler_or_csl_execution_certified",
        "fabric_simulator_execution_certified",
        "global_variable_tree_optimality_certified",
        "physical_wse3_execution_certified",
        "production_solver_or_optimizer_invoked",
        "runtime_execution_certified",
        "scientific_wall_time_or_throughput_certified",
        "self_hash_establishes_authenticity",
    ):
        assert record["claim_boundary"][nonclaim] is False


@pytest.mark.parametrize(
    "field",
    [
        "occupied_epochs",
        "launched_batches",
        "maximum_directed_link_batches",
        "payload_word_hops",
        "transit_resident_words",
    ],
)
def test_each_retained_scientific_field_is_independently_recomputed(
    field: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _fixture()
    fixture["envelope"]["record"]["outcome"]["objective"][field] += 1
    _rebind(fixture, refresh_objective=False)

    with pytest.raises(
        cert.RestrictedFixedStateOptimalityError,
        match=f"retained objective {field}",
    ):
        _certify(fixture, monkeypatch)


def test_legal_but_unpackaged_schedule_cannot_claim_the_lower_bound(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _fixture()
    schedule = fixture["envelope"]["record"]["outcome"]["schedule"]
    schedule["batches"] = [
        {
            "epoch": 0,
            "receiver_pe": 1,
            "receive_resource": "recv0",
            "sender_pe": 0,
            "send_resource": "send0",
            "slot": 0,
            "value_ids": [0],
        },
        {
            "epoch": 1,
            "receiver_pe": 1,
            "receive_resource": "recv0",
            "sender_pe": 0,
            "send_resource": "send0",
            "slot": 0,
            "value_ids": [1],
        },
        {
            "epoch": 1,
            "receiver_pe": 2,
            "receive_resource": "recv0",
            "sender_pe": 1,
            "send_resource": "send0",
            "slot": 0,
            "value_ids": [0],
        },
        {
            "epoch": 2,
            "receiver_pe": 2,
            "receive_resource": "recv0",
            "sender_pe": 1,
            "send_resource": "send0",
            "slot": 0,
            "value_ids": [1],
        },
    ]
    _rebind(fixture)

    with pytest.raises(
        cert.RestrictedFixedStateOptimalityError,
        match="does not attain every analytical lower bound",
    ):
        _certify(fixture, monkeypatch)


def test_tree_depth_perturbation_cannot_bypass_store_forward_legality(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _fixture()
    record = fixture["envelope"]["record"]
    schedule = record["outcome"]["schedule"]
    schedule["workload"]["mesh"]["width"] = 4
    for demand in schedule["workload"]["demands"]:
        demand["terminal_pes"] = [0, 3]
    for tree in schedule["trees"]:
        tree["terminal_pes"] = [0, 3]
        tree["edges"].append([2, 3])
    schedule["batches"].append(
        {
            "epoch": 1,
            "receiver_pe": 3,
            "receive_resource": "recv0",
            "sender_pe": 2,
            "send_resource": "send0",
            "slot": 0,
            "value_ids": [0, 1],
        }
    )
    schedule["batches"].sort(
        key=lambda batch: (
            batch["epoch"],
            batch["slot"],
            batch["sender_pe"],
            batch["receiver_pe"],
            tuple(batch["value_ids"]),
            batch["send_resource"],
            batch["receive_resource"],
        )
    )
    _rebind(fixture)

    with pytest.raises(
        cert.RestrictedFixedStateOptimalityError,
        match="before value residency",
    ):
        _certify(fixture, monkeypatch)


def test_edge_payload_perturbation_is_not_hidden_by_rehashing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _fixture()
    fixture["envelope"]["record"]["outcome"]["schedule"]["workload"]["demands"][0][
        "payload_words"
    ] = 2
    _rebind(fixture)

    with pytest.raises(
        cert.RestrictedFixedStateOptimalityError,
        match="differs from frozen S workload",
    ):
        _certify(fixture, monkeypatch)


def test_schedule_resource_or_link_reuse_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _fixture()
    schedule = fixture["envelope"]["record"]["outcome"]["schedule"]
    schedule["batches"][0]["value_ids"] = [0]
    duplicate = copy.deepcopy(schedule["batches"][0])
    duplicate["value_ids"] = [1]
    schedule["batches"].insert(1, duplicate)
    _rebind(fixture)

    with pytest.raises(
        cert.RestrictedFixedStateOptimalityError,
        match="reuses a directed link",
    ):
        _certify(fixture, monkeypatch)


def test_incomplete_or_capped_S_outcome_cannot_receive_proof(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _fixture()
    outcome = fixture["envelope"]["record"]["outcome"]
    outcome["cap_status"] = {
        "capped": True,
        "capped_reason": "synthetic-cap",
        "solver_status": "capped",
    }
    outcome["status"] = "censored"
    outcome["all_stages_passed"] = False
    fixture["envelope"]["record_sha256"] = cert._sha256_record(
        fixture["envelope"]["record"]
    )

    with pytest.raises(
        cert.RestrictedFixedStateOptimalityError,
        match="completed, uncapped",
    ):
        _certify(fixture, monkeypatch)


def test_source_has_no_solver_optimizer_or_certifier_import() -> None:
    source_path = Path(cert.__file__)
    tree = ast.parse(source_path.read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
    forbidden = {
        name
        for name in imported
        if "solver" in name or "optimizer" in name or "certif" in name
    }
    assert forbidden == set()
    text = source_path.read_text(encoding="utf-8")
    assert "solve_fixed_tree" not in text
    assert "optimize_development" not in text


def test_proof_record_self_hash_detects_tampering(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    proof = _certify(_fixture(), monkeypatch)
    tampered = copy.deepcopy(proof)
    tampered["record"]["observed_scientific_tuple"]["occupied_epochs"] += 1

    assert cert.proof_record_sha256(tampered["record"]) != proof["record_sha256"]


def test_v2_certifier_source_has_no_private_campaign_inputs() -> None:
    text = Path(cert.__file__).read_text(encoding="utf-8")
    forbidden = (
        "primary_sham_causal_followup_protocol_" + "v1.json",
        "primary_sham_masked_execution_preflight_" + "v1.json",
        "experiment017-primary-sham-local-windows-campaign-a-" + "v1",
        "AppData" + "/Local/Temp",
    )
    assert all(item not in text for item in forbidden)
