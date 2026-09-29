from __future__ import annotations

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

from waferqeq_compiler.ir import MeshSpec, MulticastTree, ValueDemand, WorkloadIR
from waferqeq_compiler.verify import verify_multicast_trees


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "motif_contract_v1.py"
)
SPEC = importlib.util.spec_from_file_location(
    "experiment017_motif_contract_v1",
    MODULE_PATH,
)
assert SPEC is not None and SPEC.loader is not None
contract = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = contract
SPEC.loader.exec_module(contract)


EXPECTED_TEMPLATE_FACTS = {
    "packing-shared-detour": (
        (3, 3),
        1,
        "9fe10baa9773e30abfb9a2e64fcc642e8c271dc7bff9f5ede05f98e9d4287443",
    ),
    "cut-exchange": (
        (2, 3),
        1,
        "eebc10d134310f38e3c835f678a48bfa3c9072a9af16357a183c9657430b89b2",
    ),
    "causal-path-release": (
        (3, 3),
        1,
        "d80e4fd209f1ba18765e60fb4ff2010a0e58ce0355aa4c5c2bbb5b4efda4fe11",
    ),
    "hotspot-transfer": (
        (3, 3),
        1,
        "006992331c3c3272404fc88ce883e83e6944e881becf549b21146cdef42eb288",
    ),
    "multicast-trunk-attachment": (
        (4, 3),
        2,
        "09d76225e6ff59de06483704286d978311a9cbfb02be09ba3fc3518b72bb7529",
    ),
    "crossing-swap": (
        (3, 3),
        1,
        "4c5fb12cb643f137a88a2c999a607a8b5973689bd0b7668983781aa8cad34d99",
    ),
    "disjoint-additive": (
        (4, 2),
        1,
        "ace0ccb80f9afec772f654aa66b9df02fdec4212dd51c75a12b1548f38575e86",
    ),
    "symmetric-decoy": (
        (3, 3),
        1,
        "50857dc71d43309c3fd1ffb29a1a6887a7c73ee98336123d1a6daf4db6381df6",
    ),
}

def _coordinate_to_pe(width: int, coordinate: list[int]) -> int:
    return coordinate[1] * width + coordinate[0]


def _edge_to_pe(width: int, edge: list[list[int]]) -> tuple[int, int]:
    return (
        _coordinate_to_pe(width, edge[0]),
        _coordinate_to_pe(width, edge[1]),
    )


def _compiler_ir_trees(
    record: dict[str, object],
    *,
    key: str,
) -> tuple[WorkloadIR, tuple[MulticastTree, ...]]:
    dimensions = record["template_dimensions"]
    assert isinstance(dimensions, dict)
    width = dimensions["width"]
    height = dimensions["height"]
    assert isinstance(width, int) and isinstance(height, int)
    focal_trees = record["focal_trees"]
    assert isinstance(focal_trees, list)
    demands = []
    trees = []
    for role, focal in enumerate(focal_trees):
        assert isinstance(focal, dict)
        source = _coordinate_to_pe(width, focal["source"])
        remotes = tuple(
            sorted(
                _coordinate_to_pe(width, coordinate)
                for coordinate in focal["remote_terminals"]
            )
        )
        terminals = tuple(sorted((source, *remotes)))
        demands.append(ValueDemand(role, source, terminals, 1))
        trees.append(
            MulticastTree(
                value_id=role,
                root_pe=source,
                terminal_pes=terminals,
                edges=tuple(
                    sorted(_edge_to_pe(width, edge) for edge in focal[key])
                ),
            )
        )
    workload = WorkloadIR(
        mesh=MeshSpec(width, height),
        demands=tuple(demands),
        label=f"experiment017-{record['motif']}-{key}",
    )
    return workload, tuple(trees)


def test_all_eight_normative_templates_are_exact_and_canonical() -> None:
    assert tuple(EXPECTED_TEMPLATE_FACTS) == contract.MOTIFS
    for motif, (dimensions, remote_count, expected_sha256) in (
        EXPECTED_TEMPLATE_FACTS.items()
    ):
        record = contract.motif_template_record_v1(motif)
        contract.validate_motif_template_record_v1(record)
        decoded = json.loads(contract.motif_template_bytes_v1(motif))
        assert decoded == record
        contract.validate_motif_template_record_v1(decoded)
        assert (
            record["template_dimensions"]["width"],
            record["template_dimensions"]["height"],
        ) == dimensions
        assert record["minimum_remote_terminals_per_value"] == remote_count
        assert contract.motif_template_sha256_v1(motif) == expected_sha256
        assert record["pressure_edges"]
        assert record["embedding_scope"] == {
            "scope": "normative-focal-core-template-v1",
            "full_axis_embedding_constructed": False,
            "background_placement_constructed": False,
            "candidate_family_presence_proved": False,
            "finite_coordinate_domain_frozen": False,
        }
        assert all(
            record[field] is False
            for field in (
                "schedule_constructed",
                "optimizer_executed",
                "simulator_or_device_used",
                "evidence_eligible",
            )
        )


@pytest.mark.parametrize("key", ("incumbent_edges", "alternative_edges"))
def test_every_normative_focal_tree_passes_existing_ir_verification(key: str) -> None:
    for motif in contract.MOTIFS:
        workload, trees = _compiler_ir_trees(
            contract.motif_template_record_v1(motif),
            key=key,
        )
        report = verify_multicast_trees(workload, trees)
        assert report.value_count == 2


def test_equal_hop_packing_core_has_exact_strict_overlap_signature() -> None:
    packing = contract.motif_template_record_v1("packing-shared-detour")
    witness = packing["witness"]
    assert witness["signature_id"] == contract.PACKING_SIGNATURE_ID
    assert witness["expected_shared_path_role_loads"] == [0, 1, 1, 2]
    assert witness["expected_directed_shared_edge_counts"] == [1, 0, 0, 2]
    assert witness["expected_total_focal_edge_counts"] == [5, 5, 5, 5]
    assert witness["shared_incumbent_edge"] == [[1, 0], [0, 0]]
    assert witness["common_remote_terminal"] == [0, 0]
    sources = {tuple(focal["source"]) for focal in packing["focal_trees"]}
    assert sources == {(1, 1), (2, 1)}
    assert all(
        focal["remote_terminals"] == [[0, 0]]
        for focal in packing["focal_trees"]
    )
    assert [
        len(focal["incumbent_edges"])
        for focal in packing["focal_trees"]
    ] == [2, 3]
    assert [
        len(focal["alternative_edges"])
        for focal in packing["focal_trees"]
    ] == [2, 3]

def test_protocol_decisions_resolve_hotspot_and_trunk_ambiguities() -> None:
    hotspot = contract.motif_template_record_v1("hotspot-transfer")
    witness = hotspot["witness"]
    assert witness["signature_id"] == contract.HOTSPOT_SIGNATURE_ID
    assert witness["state_order"] == list(contract.HOTSPOT_STATE_ORDER)
    assert witness["expected_directed_edge_loads"] == [
        [1, 1],
        [0, 2],
        [2, 0],
        [1, 1],
    ]
    assert witness["expected_peak_focal_loads"] == [1, 2, 2, 1]
    assert witness["total_load_formula_id"] == (
        "fixed-background-plus-payload-times-focal-count-v1"
    )
    assert witness["fixed_background_vector_binding_required"] is True
    trunk = contract.motif_template_record_v1("multicast-trunk-attachment")
    assert (
        trunk["witness"]["trunk_sharing_scope"]
        == "cross-role-common-directed-trunk-with-attachment-exchange-v1"
    )
    assert trunk["witness"]["expected_attachment_loads"] == [
        [1, 1],
        [0, 2],
        [2, 0],
        [1, 1],
    ]
    crossing = contract.motif_template_record_v1("crossing-swap")
    assert (
        crossing["witness"]["suffix_exchange_scope"]
        == "complete-c-to-d-path-with-common-endpoints-v1"
    )
    assert crossing["witness"]["reconvergence_coordinate"] == [2, 2]
    assert all(
        focal["remote_terminals"] == [[2, 2]]
        for focal in crossing["focal_trees"]
    )

def test_symmetric_decoy_has_exact_automorphism_and_equal_features() -> None:
    record = contract.motif_template_record_v1("symmetric-decoy")
    witness = record["witness"]
    features = witness["local_selector_features_by_role"]
    assert features[0] == features[1]
    assert tuple(features[0]) == contract.LOCAL_SELECTOR_FEATURE_FIELDS
    coordinate_map = witness["automorphism_coordinate_map"]
    assert len(coordinate_map) == 9
    assert coordinate_map[0] == {"source": [0, 0], "target": [2, 0]}
    assert coordinate_map[-1] == {"source": [2, 2], "target": [0, 2]}


def test_contract_registry_binds_every_template_without_activation() -> None:
    record = contract.motif_contract_record_v1()
    assert record["motif_order"] == list(contract.MOTIFS)
    assert [
        item["template_sha256"] for item in record["templates"]
    ] == [
        EXPECTED_TEMPLATE_FACTS[motif][2] for motif in contract.MOTIFS
    ]
    assert record["scope"] == "normative-focal-core-only-v1"
    assert record["full_axis_embedding_constructed"] is False
    assert record["stage_f_catalog_constructed"] is False
    assert record["evidence_eligible"] is False


def test_contract_is_pythonhashseed_independent() -> None:
    script = (
        "import importlib.util,json,pathlib,sys;"
        f"p=pathlib.Path({str(MODULE_PATH)!r});"
        "s=importlib.util.spec_from_file_location('m',p);"
        "m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;"
        "s.loader.exec_module(m);"
        "print(json.dumps(m.motif_contract_record_v1(),"
        "sort_keys=True,separators=(',',':')))"
    )
    outputs = []
    for seed in ("0", "1", "987654"):
        completed = subprocess.run(
            [sys.executable, "-c", script],
            cwd=ROOT,
            env={
                "PYTHONHASHSEED": seed,
                "PYTHONDONTWRITEBYTECODE": "1",
            },
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        outputs.append(completed.stdout)
    assert len(set(outputs)) == 1


@pytest.mark.parametrize(
    ("motif", "mutate"),
    (
        (
            "packing-shared-detour",
            lambda record: record["witness"].__setitem__(
                "shared_alternative_path",
                [[0, 0], [1, 0], [2, 0]],
            ),
        ),
        (
            "cut-exchange",
            lambda record: record["witness"].__setitem__(
                "alternative_crossing_edge_by_role",
                deepcopy(
                    record["witness"]["incumbent_crossing_edge_by_role"]
                ),
            ),
        ),
        (
            "causal-path-release",
            lambda record: record["witness"].__setitem__(
                "removed_edge_by_alternative_role",
                list(
                    reversed(
                        record["witness"][
                            "removed_edge_by_alternative_role"
                        ]
                    )
                ),
            ),
        ),
        (
            "hotspot-transfer",
            lambda record: record["witness"][
                "expected_directed_edge_loads"
            ][0].__setitem__(0, 0),
        ),
        (
            "multicast-trunk-attachment",
            lambda record: record["witness"].__setitem__(
                "alternative_branch_point_by_role",
                deepcopy(
                    record["witness"][
                        "incumbent_branch_point_by_role"
                    ]
                ),
            ),
        ),
        (
            "crossing-swap",
            lambda record: record["witness"].__setitem__(
                "alternative_suffix_path_by_role",
                deepcopy(
                    record["witness"]["incumbent_suffix_path_by_role"]
                ),
            ),
        ),
        (
            "disjoint-additive",
            lambda record: record["witness"][
                "region_vertices_by_role"
            ][1].__setitem__(0, [0, 0]),
        ),
        (
            "symmetric-decoy",
            lambda record: record["witness"][
                "local_selector_features_by_role"
            ][1].__setitem__("incumbent_edge_count", 999),
        ),
    ),
)
def test_each_motif_predicate_rejects_a_targeted_witness_mutation(
    motif: str,
    mutate: object,
) -> None:
    record = deepcopy(contract.motif_template_record_v1(motif))
    mutate(record)
    with pytest.raises(contract.MotifContractV1Error):
        contract.validate_motif_template_record_v1(record)


@pytest.mark.parametrize(
    "mutate",
    (
        lambda record: record.__setitem__("schema", "wrong"),
        lambda record: record.__setitem__("template_id", "wrong"),
        lambda record: record["protocol_decisions"].__setitem__(
            "motif_promises_objective_improvement",
            True,
        ),
        lambda record: record["embedding_scope"].__setitem__(
            "full_axis_embedding_constructed",
            True,
        ),
        lambda record: record.__setitem__("pressure_edges", []),
        lambda record: record.__setitem__("schedule_constructed", True),
        lambda record: record["focal_trees"][0]["source"].__setitem__(0, 99),
        lambda record: record["focal_trees"][0][
            "incumbent_edges"
        ][0].__setitem__(1, [2, 2]),
    ),
)
def test_common_contract_mutations_fail_closed(mutate: object) -> None:
    record = deepcopy(
        contract.motif_template_record_v1("packing-shared-detour")
    )
    mutate(record)
    with pytest.raises(contract.MotifContractV1Error):
        contract.validate_motif_template_record_v1(record)



def test_exact_integer_and_boolean_types_fail_closed() -> None:
    mutations = (
        lambda record: record.__setitem__("version", True),
        lambda record: record.__setitem__("version", 1.0),
        lambda record: record["focal_trees"][0].__setitem__(
            "semantic_role_ordinal", False
        ),
        lambda record: record["focal_trees"][1].__setitem__(
            "semantic_role_ordinal", 1.0
        ),
        lambda record: record["protocol_decisions"].__setitem__(
            "motif_promises_objective_improvement", 0
        ),
        lambda record: record["protocol_decisions"].__setitem__(
            "hotspot_fixed_background_vector_binding_required", 1
        ),
        lambda record: record["embedding_scope"].__setitem__(
            "full_axis_embedding_constructed", 0
        ),
    )
    for mutate in mutations:
        record = deepcopy(
            contract.motif_template_record_v1("packing-shared-detour")
        )
        mutate(record)
        with pytest.raises(contract.MotifContractV1Error):
            contract.validate_motif_template_record_v1(record)


def test_cut_and_cycle_witnesses_have_one_canonical_orientation() -> None:
    cut = deepcopy(contract.motif_template_record_v1("cut-exchange"))
    cut["witness"]["cut_sides"].reverse()
    with pytest.raises(contract.MotifContractV1Error):
        contract.validate_motif_template_record_v1(cut)

    disjoint = deepcopy(contract.motif_template_record_v1("disjoint-additive"))
    cycle = disjoint["witness"]["cycle_vertices_by_role"][0]
    disjoint["witness"]["cycle_vertices_by_role"][0] = cycle[1:] + cycle[:1]
    with pytest.raises(contract.MotifContractV1Error):
        contract.validate_motif_template_record_v1(disjoint)


def test_trunk_and_crossing_predicates_reject_nonterminal_dummy_leaves() -> None:
    trunk = deepcopy(
        contract.motif_template_record_v1("multicast-trunk-attachment")
    )
    trunk_edges = trunk["focal_trees"][0]["incumbent_edges"]
    trunk_edges.append([[0, 1], [0, 0]])
    trunk_edges.sort()
    with pytest.raises(contract.MotifContractV1Error):
        contract.validate_motif_template_record_v1(trunk)

    crossing = deepcopy(contract.motif_template_record_v1("crossing-swap"))
    crossing_edges = crossing["focal_trees"][0]["alternative_edges"]
    crossing_edges.append([[1, 1], [1, 0]])
    crossing_edges.sort()
    with pytest.raises(contract.MotifContractV1Error):
        contract.validate_motif_template_record_v1(crossing)
def test_unknown_motif_and_noncanonical_edge_order_fail_closed() -> None:
    with pytest.raises(contract.MotifContractV1Error):
        contract.motif_template_record_v1("unknown")
    record = deepcopy(
        contract.motif_template_record_v1("packing-shared-detour")
    )
    record["focal_trees"][0]["alternative_edges"].reverse()
    with pytest.raises(contract.MotifContractV1Error):
        contract.validate_motif_template_record_v1(record)
