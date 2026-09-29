from __future__ import annotations

import ast
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
MOTIF_PATH = (
    ROOT / "experiments" / "017_a2_critical_pair_development" / "motif_contract_v1.py"
)
TAXONOMY_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "motif_taxonomy_contract_v1.py"
)


def _load(name: str, path: Path) -> object:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


motifs = _load("experiment017_motif_for_taxonomy_tests", MOTIF_PATH)
taxonomy = _load("experiment017_motif_taxonomy_v1", TAXONOMY_PATH)


EXPECTED_FINGERPRINTS = {
    "packing-shared-detour": (
        "9fe10baa9773e30abfb9a2e64fcc642e8c271dc7bff9f5ede05f98e9d4287443",
        "0ecc94f2115a5f711cf3af6aaec148dcf19b8caa6aab7d5ec2bfb4195268eebb",
        "8d9e726f36c6a3085b1f271beb3ac75709112dd77eaac418fb958a8b63638c2c",
    ),
    "cut-exchange": (
        "eebc10d134310f38e3c835f678a48bfa3c9072a9af16357a183c9657430b89b2",
        "1b9ed44e1dc48156a7c3fa52fca1a5edf5fafb748799625c2dd3a6b869a2bbfb",
        "4b2875b6cce6b491854975dcc7b0a5254735433912a099323cc618aded62835b",
    ),
    "causal-path-release": (
        "d80e4fd209f1ba18765e60fb4ff2010a0e58ce0355aa4c5c2bbb5b4efda4fe11",
        "a698a312bdc90a1b933250932533cd832083f0c6a52427722000792ea47b60cb",
        "c8917ab705dff663f02e16bd60ee389032eaf7034cec29876ea2cfe644f63c63",
    ),
    "hotspot-transfer": (
        "006992331c3c3272404fc88ce883e83e6944e881becf549b21146cdef42eb288",
        "e6314c0cebf259a632b32bf390c6c31f102a902fff066a82ca0628a4f1c223bd",
        "6c91e8cbbaebc8e45006a20a2b15cbb07b7000db8952c8cd1ea003fd3015285f",
    ),
    "multicast-trunk-attachment": (
        "09d76225e6ff59de06483704286d978311a9cbfb02be09ba3fc3518b72bb7529",
        "f8309378c77cdf163a5f55290ae122c1e7ae62c05a61f405d9f957c7b0f7d032",
        "2479d426d9b5486fceebec4b2ba2af9dffaefbb4f0ae0a65d8b7340fd90a5248",
    ),
    "crossing-swap": (
        "4c5fb12cb643f137a88a2c999a607a8b5973689bd0b7668983781aa8cad34d99",
        "99ca89d6d8107d254b08f995f38efdc42d56a4f0333195db2d63cd0e94872134",
        "c24144b14e9184cfda6648f35638c5fa4208680f6893bf77c3f42aaa5443a6c8",
    ),
    "disjoint-additive": (
        "ace0ccb80f9afec772f654aa66b9df02fdec4212dd51c75a12b1548f38575e86",
        "354ef3da1b8dd0c10d1d1426d9ae225acce3d064dc8cb355f4bad48117390174",
        "fa7ab5e8a53868ce5032377c7246a171952adae9c9cf55c2f0af7e4c956d4c22",
    ),
    "symmetric-decoy": (
        "50857dc71d43309c3fd1ffb29a1a6887a7c73ee98336123d1a6daf4db6381df6",
        "99316d890e9bd8516739c134683cf05ce1372574a794e0bedd64c81d2eeef3af",
        "b3cf11ff6ac1a72e799d0218a4ea9778b9ac0dd9f0824b681b7ce209aeedb700",
    ),
}

EXPECTED_TENSORS = {
    "packing-shared-detour": [[0], [1], [1], [2]],
    "cut-exchange": [[1, 1], [0, 2], [2, 0], [1, 1]],
    "causal-path-release": [[2, 2], [1, 2], [2, 1], [1, 1]],
    "hotspot-transfer": [[1, 1], [0, 2], [2, 0], [1, 1]],
    "multicast-trunk-attachment": [[1, 1], [0, 2], [2, 0], [1, 1]],
    "crossing-swap": [[1, 1], [0, 2], [2, 0], [1, 1]],
    "disjoint-additive": [[1, 1], [0, 1], [1, 0], [0, 0]],
    "symmetric-decoy": [[2], [1], [1], [0]],
}

EXPECTED_TOPOLOGY_MEMBERS = {
    "rectilinear-focal-core": list(EXPECTED_FINGERPRINTS),
    "path-only": [
        motif
        for motif in EXPECTED_FINGERPRINTS
        if motif != "multicast-trunk-attachment"
    ],
    "branched-multicast": ["multicast-trunk-attachment"],
    "coincident-source": ["multicast-trunk-attachment"],
    "common-remote": [
        "packing-shared-detour",
        "multicast-trunk-attachment",
        "crossing-swap",
        "symmetric-decoy",
    ],
    "all-state-role-vertex-disjoint": ["disjoint-additive"],
    "some-state-directed-edge-sharing": [
        motif for motif in EXPECTED_FINGERPRINTS if motif != "disjoint-additive"
    ],
    "state-preserving-role-swap-grid-automorphism": [
        "cut-exchange",
        "crossing-swap",
        "symmetric-decoy",
    ],
}

STATE_CHOICES = ((0, 0), (1, 0), (0, 1), (1, 1))


def _source_records() -> list[dict[str, object]]:
    return [motifs.motif_template_record_v1(motif) for motif in motifs.MOTIFS]


def _canonical_sha256(value: object) -> str:
    payload = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")
    return hashlib.sha256(payload).hexdigest()


def _edge_tuple(value: list[list[int]]) -> tuple[tuple[int, int], tuple[int, int]]:
    return tuple(value[0]), tuple(value[1])


def _choice_edges(
    record: dict[str, object],
    role: int,
    choice: int,
) -> set[tuple[tuple[int, int], tuple[int, int]]]:
    field = "alternative_edges" if choice else "incumbent_edges"
    return {_edge_tuple(edge) for edge in record["focal_trees"][role][field]}


def _edge_tensor(
    record: dict[str, object],
    channels: list[list[list[int]]],
) -> list[list[int]]:
    channel_edges = [_edge_tuple(edge) for edge in channels]
    return [
        [
            sum(
                channel in _choice_edges(record, role, state[role]) for role in range(2)
            )
            for channel in channel_edges
        ]
        for state in STATE_CHOICES
    ]


def _path_edges(path: list[list[int]]) -> set[tuple[tuple[int, int], tuple[int, int]]]:
    coordinates = [tuple(coordinate) for coordinate in path]
    return set(zip(coordinates, coordinates[1:]))


def _path_tensor(
    record: dict[str, object],
    paths: list[list[list[int]]],
) -> list[list[int]]:
    channel_paths = [_path_edges(path) for path in paths]
    return [
        [
            sum(
                channel.issubset(_choice_edges(record, role, state[role]))
                for role in range(2)
            )
            for channel in channel_paths
        ]
        for state in STATE_CHOICES
    ]


def _tree_path(
    record: dict[str, object],
    role: int,
    choice: int,
    target: tuple[int, int],
) -> list[tuple[int, int]]:
    source = tuple(record["focal_trees"][role]["source"])
    children: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for sender, receiver in _choice_edges(record, role, choice):
        children.setdefault(sender, []).append(receiver)
    parent = {source: None}
    frontier = [source]
    while frontier:
        sender = frontier.pop(0)
        for receiver in sorted(children.get(sender, ())):
            parent[receiver] = sender
            frontier.append(receiver)
    reverse_path = []
    cursor = target
    while cursor is not None:
        reverse_path.append(cursor)
        cursor = parent[cursor]
    return list(reversed(reverse_path))


def _trunk_tensor(record: dict[str, object]) -> list[list[int]]:
    witness = record["witness"]
    trunk = [tuple(coordinate) for coordinate in witness["common_directed_trunk"]]
    fixed = tuple(witness["fixed_remote_beyond_trunk"])
    attachment_points = [
        tuple(coordinate) for coordinate in witness["attachment_points"]
    ]
    assignment = []
    for role in range(2):
        remotes = [
            tuple(remote) for remote in record["focal_trees"][role]["remote_terminals"]
        ]
        movable = next(remote for remote in remotes if remote != fixed)
        role_assignment = []
        for choice in range(2):
            path = _tree_path(record, role, choice, movable)
            shared_prefix = 0
            while (
                shared_prefix < len(path)
                and shared_prefix < len(trunk)
                and path[shared_prefix] == trunk[shared_prefix]
            ):
                shared_prefix += 1
            role_assignment.append(attachment_points.index(path[shared_prefix - 1]))
        assignment.append(role_assignment)
    return [
        [
            sum(assignment[role][state[role]] == channel for role in range(2))
            for channel in range(2)
        ]
        for state in STATE_CHOICES
    ]


def _independent_tensor(record: dict[str, object]) -> list[list[int]]:
    motif = record["motif"]
    witness = record["witness"]
    if motif == "packing-shared-detour":
        return _path_tensor(record, [witness["shared_alternative_path"]])
    if motif == "cut-exchange":
        return _edge_tensor(record, witness["incumbent_crossing_edge_by_role"])
    if motif == "causal-path-release":
        path = witness["shared_incumbent_path"]
        return _edge_tensor(
            record,
            [[path[index], path[index + 1]] for index in range(len(path) - 1)],
        )
    if motif == "hotspot-transfer":
        return _edge_tensor(record, witness["hotspot_edges"])
    if motif == "multicast-trunk-attachment":
        return _trunk_tensor(record)
    if motif == "crossing-swap":
        return _path_tensor(record, witness["incumbent_suffix_path_by_role"])
    return _edge_tensor(record, record["pressure_edges"])


def _fingerprints_by_motif(
    record: dict[str, object],
) -> dict[str, dict[str, object]]:
    return {fingerprint["motif"]: fingerprint for fingerprint in record["fingerprints"]}


def _nodes_by_id(hierarchy: dict[str, object]) -> dict[str, dict[str, object]]:
    return {node["class_id"]: node for node in hierarchy["nodes"]}


def test_taxonomy_is_exact_source_bound_canonical_and_hash_pinned() -> None:
    sources = _source_records()
    record = taxonomy.motif_taxonomy_record_v1(sources)
    taxonomy.validate_motif_taxonomy_record_v1(record, sources)
    decoded = json.loads(taxonomy.motif_taxonomy_bytes_v1(sources))
    assert decoded == record
    taxonomy.validate_motif_taxonomy_record_v1(decoded, sources)

    assert record["motif_order"] == list(EXPECTED_FINGERPRINTS)
    assert record["source_template_set_sha256"] == (
        "3d01302803db22e05551324a68e8e7636c577399bfc198c08705076b52ac362f"
    )
    assert taxonomy.motif_taxonomy_sha256_v1(sources) == (
        "dec455e901a90f6492ac27f233f0f0e4248ba1e24d7d694085be395954507e6e"
    )
    fingerprints = _fingerprints_by_motif(record)
    for motif, (
        source_hash,
        shape_hash,
        fingerprint_hash,
    ) in EXPECTED_FINGERPRINTS.items():
        fingerprint = fingerprints[motif]
        assert fingerprint["source_template_sha256"] == source_hash
        assert fingerprint["canonical_shape_sha256"] == shape_hash
        assert fingerprint["fingerprint_sha256"] == fingerprint_hash
        body = {
            key: value
            for key, value in fingerprint.items()
            if key != "fingerprint_sha256"
        }
        assert _canonical_sha256(body) == fingerprint_hash


def test_four_state_channel_tensors_are_independently_recomputed() -> None:
    sources = _source_records()
    fingerprints = _fingerprints_by_motif(taxonomy.motif_taxonomy_record_v1(sources))
    for source in sources:
        motif = source["motif"]
        independently_recomputed = _independent_tensor(source)
        assert independently_recomputed == EXPECTED_TENSORS[motif]
        assert (
            fingerprints[motif]["four_state_channel_tensor"] == independently_recomputed
        )

    packing = sources[0]
    common_remote = (0, 0)
    assert packing["template_dimensions"] == {"width": 3, "height": 3}
    assert [tree["source"] for tree in packing["focal_trees"]] == [
        [1, 1],
        [2, 1],
    ]
    assert [
        _tree_path(packing, role, choice, common_remote)
        for role in range(2)
        for choice in range(2)
    ] == [
        [(1, 1), (1, 0), (0, 0)],
        [(1, 1), (0, 1), (0, 0)],
        [(2, 1), (2, 0), (1, 0), (0, 0)],
        [(2, 1), (1, 1), (0, 1), (0, 0)],
    ]
    assert packing["witness"]["shared_incumbent_edge"] == [
        [1, 0],
        [0, 0],
    ]
    selected = [
        (
            _choice_edges(packing, 0, state[0]),
            _choice_edges(packing, 1, state[1]),
        )
        for state in STATE_CHOICES
    ]
    assert [len(left & right) for left, right in selected] == [1, 0, 0, 2]
    assert [len(left) + len(right) for left, right in selected] == [5, 5, 5, 5]
    assert packing["focal_trees"][0]["source"] != packing["focal_trees"][1]["source"]
    assert (
        packing["focal_trees"][0]["remote_terminals"]
        == packing["focal_trees"][1]["remote_terminals"]
    )


def test_mechanism_dag_has_exact_memberships_and_parent_closure() -> None:
    record = taxonomy.motif_taxonomy_record_v1(_source_records())
    hierarchy = record["hierarchies"]["mechanism"]
    nodes = _nodes_by_id(hierarchy)
    assert hierarchy["root_id"] == "two-role-i-a-core"
    assert nodes["two-role-i-a-core"]["member_motifs"] == list(EXPECTED_FINGERPRINTS)
    assert nodes["shared-capable-resource"]["member_motifs"] == [
        motif for motif in EXPECTED_FINGERPRINTS if motif != "disjoint-additive"
    ]
    assert nodes["joint-alternative-concentration"]["member_motifs"] == [
        "packing-shared-detour"
    ]
    assert nodes["incumbent-to-alternative-release"]["member_motifs"] == [
        "causal-path-release",
        "symmetric-decoy",
    ]
    assert nodes["joint-only-release"]["member_motifs"] == ["causal-path-release"]
    assert nodes["stepwise-release"]["member_motifs"] == ["symmetric-decoy"]
    assert nodes["unilateral-exchange-trap"]["member_motifs"] == [
        "cut-exchange",
        "hotspot-transfer",
        "multicast-trunk-attachment",
        "crossing-swap",
    ]
    assert nodes["exact-balanced-two-channel-exchange"]["member_motifs"] == [
        "cut-exchange",
        "hotspot-transfer",
        "multicast-trunk-attachment",
        "crossing-swap",
    ]
    assert nodes["routed-resource-exchange"]["member_motifs"] == [
        "cut-exchange",
        "hotspot-transfer",
        "crossing-swap",
    ]
    assert nodes["attachment-resource-exchange"]["member_motifs"] == [
        "multicast-trunk-attachment"
    ]
    assert nodes["role-local-additive-control"]["member_motifs"] == [
        "disjoint-additive"
    ]
    seen = set()
    for node in hierarchy["nodes"]:
        assert set(node["parent_ids"]).issubset(seen)
        for parent_id in node["parent_ids"]:
            assert set(node["member_motifs"]).issubset(
                nodes[parent_id]["member_motifs"]
            )
        seen.add(node["class_id"])


def test_topology_and_control_hierarchies_are_graph_derived_and_exact() -> None:
    record = taxonomy.motif_taxonomy_record_v1(_source_records())
    topology_nodes = _nodes_by_id(record["hierarchies"]["topology"])
    assert {
        class_id: node["member_motifs"] for class_id, node in topology_nodes.items()
    } == EXPECTED_TOPOLOGY_MEMBERS

    control = record["hierarchies"]["control"]
    control_nodes = _nodes_by_id(control)
    assert control["root_id"] == "focal-core-control-audit"
    assert control_nodes["focal-core-control-audit"]["member_motifs"] == list(
        EXPECTED_FINGERPRINTS
    )
    assert control_nodes["automorphic-local-feature-tie-control"]["member_motifs"] == [
        "symmetric-decoy"
    ]

    fingerprints = _fingerprints_by_motif(record)
    packing_nuisance = {
        item["field_id"]: item["value"]
        for item in fingerprints["packing-shared-detour"]["nuisance_vector"]
    }
    assert packing_nuisance["mesh_dimensions"] == [3, 3]
    assert packing_nuisance["mesh_area"] == 9
    assert packing_nuisance["active_vertex_count"] == 6
    assert packing_nuisance["terminal_distance_multiset"] == [2, 3]
    assert packing_nuisance["source_coincidence"] is False
    assert packing_nuisance["common_terminal_coincidence"] is True
    assert packing_nuisance["i_a_edge_count_vector"] == [[2, 2], [3, 3]]
    assert packing_nuisance["symmetric_difference_edge_count"] == [4, 6]
    assert packing_nuisance["automorphism_count"] == 1


def test_nuisance_registry_has_exclusive_frozen_status_partition() -> None:
    record = taxonomy.motif_taxonomy_record_v1(_source_records())
    observed = {
        item["field_id"]: item["status"] for item in record["nuisance_registry"]
    }
    assert observed == {
        "mesh_dimensions": "balance-eligible",
        "mesh_area": "balance-eligible",
        "active_vertex_count": "balance-eligible",
        "terminal_distance_multiset": "balance-eligible",
        "remote_terminal_count": "balance-eligible",
        "source_coincidence": "balance-eligible",
        "common_terminal_coincidence": "balance-eligible",
        "i_a_edge_count_vector": "balance-eligible",
        "symmetric_difference_edge_count": "mechanism-entangled",
        "designated_h_unit_count": "balance-eligible",
        "branch_excess": "mechanism-entangled",
        "transition_tensor_equality": "mechanism-entangled",
        "automorphism_count": "report-only",
    }
    assert set(record["nuisance_status_semantics"]) == {
        "balance-eligible",
        "mechanism-entangled",
        "report-only",
    }
    for fingerprint in record["fingerprints"]:
        assert [item["field_id"] for item in fingerprint["nuisance_vector"]] == list(
            observed
        )


def test_overlap_matrix_is_symmetric_closed_and_diagonal_reconstructs() -> None:
    record = taxonomy.motif_taxonomy_record_v1(_source_records())
    matrix = record["overlap_matrix"]
    fingerprints = record["fingerprints"]
    field_ids = [item["field_id"] for item in record["nuisance_registry"]]
    expected_cell_keys = {
        "left_motif",
        "right_motif",
        "same_primitive",
        "canonical_shape_equal",
        "channel_kind_equal",
        "channel_tensor_equal",
        "shared_mechanism_superclass_ids",
        "shared_topology_superclass_ids",
        "shared_control_superclass_ids",
        "equal_nuisance_field_ids",
        "different_nuisance_field_ids",
    }
    assert len(matrix) == len(EXPECTED_FINGERPRINTS)
    assert all(len(row) == len(EXPECTED_FINGERPRINTS) for row in matrix)
    for left_index, left in enumerate(fingerprints):
        for right_index, right in enumerate(fingerprints):
            cell = matrix[left_index][right_index]
            reverse = matrix[right_index][left_index]
            assert set(cell) == expected_cell_keys
            assert cell["left_motif"] == left["motif"]
            assert cell["right_motif"] == right["motif"]
            assert {
                key: value
                for key, value in cell.items()
                if key not in ("left_motif", "right_motif")
            } == {
                key: value
                for key, value in reverse.items()
                if key not in ("left_motif", "right_motif")
            }
            assert set(cell["equal_nuisance_field_ids"]).isdisjoint(
                cell["different_nuisance_field_ids"]
            )
            assert set(cell["equal_nuisance_field_ids"]) | set(
                cell["different_nuisance_field_ids"]
            ) == set(field_ids)
            assert cell["equal_nuisance_field_ids"] == [
                field_id
                for field_id in field_ids
                if field_id in cell["equal_nuisance_field_ids"]
            ]
            assert cell["different_nuisance_field_ids"] == [
                field_id
                for field_id in field_ids
                if field_id in cell["different_nuisance_field_ids"]
            ]
            if left_index == right_index:
                assert (
                    cell["shared_mechanism_superclass_ids"]
                    == left["mechanism_class_ids"]
                )
                assert (
                    cell["shared_topology_superclass_ids"] == left["topology_class_ids"]
                )
                assert (
                    cell["shared_control_superclass_ids"] == left["control_class_ids"]
                )
                assert cell["equal_nuisance_field_ids"] == field_ids
                assert cell["different_nuisance_field_ids"] == []
            else:
                assert (
                    "two-role-i-a-core" not in cell["shared_mechanism_superclass_ids"]
                )
                assert (
                    "rectilinear-focal-core"
                    not in cell["shared_topology_superclass_ids"]
                )
                assert (
                    "focal-core-control-audit"
                    not in cell["shared_control_superclass_ids"]
                )


def test_overlap_matrix_distinguishes_tensor_resource_and_primitive_overlap() -> None:
    record = taxonomy.motif_taxonomy_record_v1(_source_records())
    ordinal = {motif: index for index, motif in enumerate(record["motif_order"])}

    def cell(left: str, right: str) -> dict[str, object]:
        return record["overlap_matrix"][ordinal[left]][ordinal[right]]

    cut_hotspot = cell("cut-exchange", "hotspot-transfer")
    assert cut_hotspot["same_primitive"] is True
    assert cut_hotspot["channel_kind_equal"] is True
    assert cut_hotspot["channel_tensor_equal"] is True
    assert "routed-resource-exchange" in cut_hotspot["shared_mechanism_superclass_ids"]

    cut_trunk = cell("cut-exchange", "multicast-trunk-attachment")
    assert cut_trunk["same_primitive"] is False
    assert cut_trunk["channel_kind_equal"] is False
    assert cut_trunk["channel_tensor_equal"] is True
    assert cut_trunk["shared_mechanism_superclass_ids"] == [
        "shared-capable-resource",
        "unilateral-exchange-trap",
        "exact-balanced-two-channel-exchange",
    ]


def test_all_activation_outcome_and_evidence_flags_remain_false() -> None:
    record = taxonomy.motif_taxonomy_record_v1(_source_records())
    assert record["source_scope"] == (
        "passed-json-native-normative-focal-core-records-only-v1"
    )
    assert set(record["claim_boundary"]) == {
        "full_axis_embedding_constructed",
        "background_placement_constructed",
        "candidate_family_presence_proved",
        "schedule_constructed",
        "optimizer_executed",
        "simulator_used",
        "device_used",
        "outcome_observed",
        "evidence_eligible",
    }
    assert all(value is False for value in record["claim_boundary"].values())


def test_input_order_and_repeated_calls_do_not_change_canonical_bytes() -> None:
    sources = _source_records()
    first = taxonomy.motif_taxonomy_bytes_v1(sources)
    assert taxonomy.motif_taxonomy_bytes_v1(list(reversed(sources))) == first
    assert taxonomy.motif_taxonomy_bytes_v1(deepcopy(sources)) == first
    assert taxonomy.motif_taxonomy_record_v1(sources) == (
        taxonomy.motif_taxonomy_record_v1(sources)
    )


def test_taxonomy_is_pythonhashseed_independent() -> None:
    script = (
        "import importlib.util,pathlib,sys;"
        f"mp=pathlib.Path({str(MOTIF_PATH)!r});"
        f"tp=pathlib.Path({str(TAXONOMY_PATH)!r});"
        "s=importlib.util.spec_from_file_location('m',mp);"
        "m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;"
        "s.loader.exec_module(m);"
        "s=importlib.util.spec_from_file_location('t',tp);"
        "t=importlib.util.module_from_spec(s);sys.modules[s.name]=t;"
        "s.loader.exec_module(t);"
        "r=[m.motif_template_record_v1(x) for x in reversed(m.MOTIFS)];"
        "print(t.motif_taxonomy_sha256_v1(r))"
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
    assert outputs == [outputs[0]] * 3
    assert outputs[0].strip() == (
        "dec455e901a90f6492ac27f233f0f0e4248ba1e24d7d694085be395954507e6e"
    )


@pytest.mark.parametrize(
    "mutate",
    (
        lambda record: record.__setitem__("version", True),
        lambda record: record.__setitem__("extra", False),
        lambda record: record["fingerprints"][0]["four_state_channel_tensor"][
            0
        ].__setitem__(0, 1),
        lambda record: record["fingerprints"][0].__setitem__(
            "fingerprint_sha256",
            "0" * 64,
        ),
        lambda record: record["hierarchies"]["mechanism"]["nodes"][1][
            "member_motifs"
        ].pop(),
        lambda record: record["overlap_matrix"][0][1][
            "shared_mechanism_superclass_ids"
        ].append("two-role-i-a-core"),
        lambda record: record["claim_boundary"].__setitem__(
            "outcome_observed",
            True,
        ),
    ),
)
def test_taxonomy_record_mutations_fail_closed(mutate: object) -> None:
    sources = _source_records()
    record = taxonomy.motif_taxonomy_record_v1(sources)
    mutate(record)
    with pytest.raises(taxonomy.MotifTaxonomyContractV1Error):
        taxonomy.validate_motif_taxonomy_record_v1(record, sources)


@pytest.mark.parametrize(
    "mutate",
    (
        lambda records: records[0].__setitem__("extra", False),
        lambda records: records[0].__setitem__("version", True),
        lambda records: records[0].__setitem__("schedule_constructed", True),
        lambda records: records[0]["witness"].__setitem__("extra", 0),
        lambda records: records[0]["witness"].__setitem__(
            "shared_incumbent_edge",
            [[1, 1], [0, 1]],
        ),
        lambda records: records[0]["focal_trees"][0].__setitem__(
            "semantic_role_ordinal",
            False,
        ),
        lambda records: records[0]["focal_trees"][0]["incumbent_edges"].reverse(),
    ),
)
def test_source_record_mutations_fail_closed(mutate: object) -> None:
    records = _source_records()
    mutate(records)
    with pytest.raises(taxonomy.MotifTaxonomyContractV1Error):
        taxonomy.motif_taxonomy_record_v1(records)


def test_source_set_requires_exact_json_list_and_unique_registry() -> None:
    sources = _source_records()
    with pytest.raises(taxonomy.MotifTaxonomyContractV1Error):
        taxonomy.motif_taxonomy_record_v1(tuple(sources))
    duplicate = deepcopy(sources)
    duplicate[-1] = deepcopy(duplicate[0])
    with pytest.raises(taxonomy.MotifTaxonomyContractV1Error):
        taxonomy.motif_taxonomy_record_v1(duplicate)


def test_taxonomy_module_has_a_hermetic_stdlib_only_import_boundary() -> None:
    tree = ast.parse(TAXONOMY_PATH.read_text(encoding="utf-8"))
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.module is not None
            imports.add(node.module.split(".")[0])
    assert imports == {"__future__", "collections", "hashlib", "json"}
    assert not any(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in {"open", "exec", "eval", "__import__"}
        for node in ast.walk(tree)
    )
