from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT_DIR = ROOT / "experiments" / "017_a2_critical_pair_development"
PRODUCER_PATH = (
    EXPERIMENT_DIR / "rectilinear_strict_pair_family_contract_v1.py"
)
SQUARE_PRODUCER_PATH = EXPERIMENT_DIR / "strict_pair_family_contract_v1.py"
VERIFIER_PATH = (
    ROOT / "tools" / "verify_experiment017_rectilinear_strict_pair_family.py"
)

EXPECTED_REGISTRY_SHA256 = (
    "5744c35ffc0f34bae6a342ab94aa388cdd64f8b4405950f8db8e46acf282ec79"
)
EXPECTED_CANONICAL_BYTES = 628_797
EXPECTED_MEMBER_COUNT = 112
EXPECTED_CORE_COUNT = 36
EXPECTED_CELL_COUNT = 1_792


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


producer = _load(
    "experiment017_rectilinear_strict_pair_family_producer_v1",
    PRODUCER_PATH,
)
square_producer = _load(
    "experiment017_square_strict_pair_family_producer_for_rectilinear_test",
    SQUARE_PRODUCER_PATH,
)
verifier = _load(
    "experiment017_rectilinear_strict_pair_family_independent_verifier_v1",
    VERIFIER_PATH,
)


def _canonical_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _sha256_json(value: object) -> str:
    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def _eligible_triples() -> list[tuple[int, int, int]]:
    triples = [
        (a, b, c)
        for a in range(1, 17)
        for b in range(1, 17)
        for c in range(1, 17)
        if 2 * a + b + 2 * c <= 16
    ]
    return sorted(
        triples,
        key=lambda triple: (
            triple[0] + triple[2],
            triple[0],
            triple[2],
            triple[1],
        ),
    )


def _is_core(a: int, b: int, c: int) -> bool:
    scale_sum = a + c
    if scale_sum not in {2, 4, 6}:
        return False
    maximum_b = 16 - 2 * scale_sum
    return b in {
        1,
        (maximum_b + 2) // 3,
        (2 * maximum_b + 2) // 3,
        maximum_b,
    }


def _yx_vertices(x: int, y: int) -> list[list[int]]:
    return (
        [[x, current_y] for current_y in range(y, -1, -1)]
        + [[current_x, 0] for current_x in range(x - 1, -1, -1)]
    )


def _xy_vertices(x: int, y: int) -> list[list[int]]:
    return (
        [[current_x, y] for current_x in range(x, -1, -1)]
        + [[0, current_y] for current_y in range(y - 1, -1, -1)]
    )


def _directed_edges(vertices: list[list[int]]) -> list[list[list[int]]]:
    return [
        [first, second]
        for first, second in zip(vertices, vertices[1:])
    ]


def _expected_objective(
    *,
    a: int,
    b: int,
    c: int,
    payload_words: int,
    capacity_id: str,
    state: str,
) -> list[int]:
    total_edges = 2 * a + b + 2 * c
    epochs = a + b + c
    if capacity_id == "2p":
        launched_batches = {
            "II": a + b + 2 * c,
            "AI": total_edges,
            "IA": total_edges,
            "AA": epochs,
        }[state]
        maximum_link_batches = 1
    else:
        assert capacity_id == "p"
        launched_batches = total_edges
        maximum_link_batches = 2 if state in {"II", "AA"} else 1
    return [
        epochs,
        launched_batches,
        maximum_link_batches,
        payload_words * total_edges,
        payload_words * (total_edges - 2),
    ]


@pytest.fixture(scope="module")
def registry_bytes() -> bytes:
    return producer.canonical_json_bytes(producer.REGISTRY)


@pytest.fixture(scope="module")
def independent_receipt(registry_bytes: bytes) -> dict[str, object]:
    return verifier.verify_registry_bytes(registry_bytes)


def test_registry_hash_byte_count_and_cardinalities_are_frozen(
    registry_bytes: bytes,
) -> None:
    assert producer.REGISTRY_SHA256 == EXPECTED_REGISTRY_SHA256
    assert hashlib.sha256(registry_bytes).hexdigest() == EXPECTED_REGISTRY_SHA256
    assert len(registry_bytes) == EXPECTED_CANONICAL_BYTES
    assert producer.EXPECTED_MEMBER_COUNT == EXPECTED_MEMBER_COUNT
    assert producer.EXPECTED_CONFIRMATORY_CORE_COUNT == EXPECTED_CORE_COUNT
    assert producer.EXPECTED_INDEPENDENT_CELL_COUNT == EXPECTED_CELL_COUNT
    assert len(producer.MEMBERS) == EXPECTED_MEMBER_COUNT
    assert len(producer.MEMBER_HASHES) == EXPECTED_MEMBER_COUNT
    assert len(producer.CONFIRMATORY_CORE_IDS) == EXPECTED_CORE_COUNT
    assert len(producer.CONFIRMATORY_CORE_HASHES) == EXPECTED_CORE_COUNT
    assert producer.REGISTRY["member_count"] == EXPECTED_MEMBER_COUNT
    assert producer.REGISTRY["confirmatory_core"]["member_count"] == (
        EXPECTED_CORE_COUNT
    )
    assert producer.REGISTRY["expected_abstract_cells"][
        "independent_cell_count"
    ] == EXPECTED_CELL_COUNT
    assert producer.REGISTRY["expected_abstract_cells"][
        "statistical_independence_claimed"
    ] is False


def test_independent_verifier_reconstructs_all_members_and_cells(
    independent_receipt: dict[str, object],
) -> None:
    assert independent_receipt["input_registry_sha256"] == (
        EXPECTED_REGISTRY_SHA256
    )
    assert independent_receipt["input_canonical_byte_count"] == (
        EXPECTED_CANONICAL_BYTES
    )
    assert independent_receipt["verified_member_count"] == EXPECTED_MEMBER_COUNT
    assert independent_receipt["verified_confirmatory_core_count"] == (
        EXPECTED_CORE_COUNT
    )
    assert independent_receipt["verified_independent_cell_count"] == (
        EXPECTED_CELL_COUNT
    )

    member_receipts = independent_receipt["member_receipts"]
    assert isinstance(member_receipts, list)
    assert len(member_receipts) == EXPECTED_MEMBER_COUNT
    assert all(
        receipt["verified_cell_count"] == 16 for receipt in member_receipts
    )
    assert [receipt["member_id"] for receipt in member_receipts] == [
        member["member_id"] for member in producer.REGISTRY["members"]
    ]
    assert [receipt["member_sha256"] for receipt in member_receipts] == [
        record["sha256"] for record in producer.REGISTRY["member_hashes"]
    ]
    assert independent_receipt["member_receipts_sha256"] == _sha256_json(
        member_receipts
    )

    receipt_body = dict(independent_receipt)
    receipt_sha256 = receipt_body.pop("receipt_sha256")
    assert receipt_sha256 == _sha256_json(receipt_body)
    assert all(
        type(value) is bool and value is False
        for value in independent_receipt["claim_boundary"].values()
    )


def test_member_order_and_confirmatory_core_are_independently_constructed() -> None:
    expected_triples = _eligible_triples()
    assert len(expected_triples) == EXPECTED_MEMBER_COUNT
    observed_triples = [
        (
            member["parameters"]["a"],
            member["parameters"]["b"],
            member["parameters"]["c"],
        )
        for member in producer.REGISTRY["members"]
    ]
    assert observed_triples == expected_triples
    assert [
        member["order_key"] for member in producer.REGISTRY["members"]
    ] == [[a + c, a, c, b] for a, b, c in expected_triples]

    expected_core_triples = [
        triple for triple in expected_triples if _is_core(*triple)
    ]
    assert len(expected_core_triples) == EXPECTED_CORE_COUNT
    expected_core_ids = [
        f"rectilinear-sp-v1-a{a:02d}-b{b:02d}-c{c:02d}"
        for a, b, c in expected_core_triples
    ]
    assert list(producer.CONFIRMATORY_CORE_IDS) == expected_core_ids
    assert producer.REGISTRY["confirmatory_core"]["member_ids"] == (
        expected_core_ids
    )
    assert {
        scale: sum(a + c == scale for a, _b, c in expected_core_triples)
        for scale in (2, 4, 6)
    } == {2: 4, 4: 12, 6: 20}
    assert producer.REGISTRY["confirmatory_core"]["selection_uses_outcomes"] is (
        False
    )
    assert producer.REGISTRY["confirmatory_core"]["selection_uses_hashes"] is (
        False
    )
    assert all(
        value is False
        for key, value in producer.REGISTRY["hash_firewall"].items()
        if key != "hashes_bind_integrity_only"
    )


def test_all_member_geometry_overlap_and_formula_records_are_exact() -> None:
    observed_cell_count = 0
    for member in producer.REGISTRY["members"]:
        a = member["parameters"]["a"]
        b = member["parameters"]["b"]
        c = member["parameters"]["c"]
        total_edges = 2 * a + b + 2 * c
        epochs = a + b + c
        assert total_edges <= 16
        assert member["canonical_template_mesh"] == {
            "width": a + b + 1,
            "height": 2 * c + 1,
            "coordinate_lift": {
                "x_template_coordinates": [0, 1, 2],
                "x_lifted_coordinates": [0, a, a + b],
                "y_template_coordinates": [0, 1, 2],
                "y_lifted_coordinates": [0, c, 2 * c],
            },
            "upper_strip_policy": "frozen-template-padding",
        }
        assert member["path_active_bounding_box"] == {
            "origin": [0, 0],
            "width": a + b + 1,
            "height": c + 1,
            "maximum_active_coordinate": [a + b, c],
        }
        assert member["terminals"] == {
            "consumer": [0, 0],
            "role0_source": [a, c],
            "role1_source": [a + b, c],
            "sources_are_distinct": True,
            "consumer_is_common": True,
        }

        expected_paths = {
            ("role0", "I"): ("pruned-yx", _yx_vertices(a, c)),
            ("role0", "A"): ("pruned-xy", _xy_vertices(a, c)),
            ("role1", "I"): ("pruned-yx", _yx_vertices(a + b, c)),
            ("role1", "A"): ("pruned-xy", _xy_vertices(a + b, c)),
        }
        for (role, choice), (family, vertices) in expected_paths.items():
            path = member["paths"][role][choice]
            assert path == {
                "family_id": family,
                "hop_count": len(vertices) - 1,
                "vertices": vertices,
                "directed_edges": _directed_edges(vertices),
            }

        assert member["derived"] == {
            "D_total_role_edge_incidences": total_edges,
            "R_longest_route_epochs": epochs,
            "role0_hops": a + c,
            "role1_hops": a + b + c,
            "transit_vertex_occurrences_per_word": total_edges - 2,
            "unilateral_batch_penalty_at_2p": a,
            "coordinated_batch_gain_at_2p": c,
        }
        assert member["directed_cross_role_overlap"]["counts"] == [
            a,
            0,
            0,
            a + c,
        ]
        assert member["confirmatory_core_member"] is _is_core(a, b, c)
        assert all(
            type(value) is bool and value is False
            for value in member["strict_false_claims"].values()
        )

        cells = member["expected_abstract_cells"]
        assert member["expected_abstract_cell_count"] == 16
        assert len(cells) == 16
        assert len({cell["cell_id"] for cell in cells}) == 16
        observed_cell_count += len(cells)
        for cell in cells:
            assert cell["objective"] == _expected_objective(
                a=a,
                b=b,
                c=c,
                payload_words=cell["payload_words"],
                capacity_id=cell["capacity_id"],
                state=cell["state"],
            )

        two_p = {
            cell["state"]: cell["objective"]
            for cell in cells
            if cell["payload_words"] == 1 and cell["capacity_id"] == "2p"
        }
        assert two_p["AA"] < two_p["II"] < two_p["AI"]
        assert two_p["AI"] == two_p["IA"]
        capacity_p = {
            cell["state"]: cell["objective"]
            for cell in cells
            if cell["payload_words"] == 1 and cell["capacity_id"] == "p"
        }
        assert capacity_p["AI"] == capacity_p["IA"]
        assert capacity_p["AI"] < capacity_p["II"]
        assert capacity_p["II"] == capacity_p["AA"]

    assert observed_cell_count == EXPECTED_CELL_COUNT


@pytest.mark.parametrize("m", (1, 2, 3))
def test_square_subfamily_is_exactly_the_landed_square_family(m: int) -> None:
    rectilinear = producer.build_member(m, m, m)
    square = square_producer.strict_pair_family_member_record_v1(m)

    assert rectilinear["square_subfamily"] == {
        "is_member": True,
        "m": m,
        "relation": "a=b=c=m",
    }
    assert rectilinear["canonical_template_mesh"]["width"] == (
        square["dimensions"]["width"]
    )
    assert rectilinear["canonical_template_mesh"]["height"] == (
        square["dimensions"]["height"]
    )
    assert rectilinear["terminals"]["consumer"] == square["common_consumer"]
    assert rectilinear["terminals"]["role0_source"] == (
        square["roles"][0]["source"]
    )
    assert rectilinear["terminals"]["role1_source"] == (
        square["roles"][1]["source"]
    )
    for role_index, role_name in enumerate(("role0", "role1")):
        assert rectilinear["paths"][role_name]["I"]["vertices"] == (
            square["roles"][role_index]["incumbent_path"]
        )
        assert rectilinear["paths"][role_name]["A"]["vertices"] == (
            square["roles"][role_index]["alternative_path"]
        )

    invariants = square["structural_invariants"]
    assert rectilinear["directed_cross_role_overlap"]["counts"] == (
        invariants["directed_cross_role_overlap_counts"]
    )
    assert rectilinear["derived"]["D_total_role_edge_incidences"] == (
        invariants["payload_word_hop_coefficient"]
    )
    assert rectilinear["derived"]["R_longest_route_epochs"] == (
        invariants["occupied_epoch_prediction"]
    )
    assert rectilinear["derived"][
        "transit_vertex_occurrences_per_word"
    ] == invariants["transit_resident_word_coefficient"]

    cells = {
        (
            cell["payload_words"],
            cell["capacity_id"],
            cell["state"],
        ): cell["objective"]
        for cell in rectilinear["expected_abstract_cells"]
    }
    for capacity_id, square_key in (
        ("p", "capacity_p"),
        ("2p", "capacity_2p"),
    ):
        square_objectives = square["capacity_contract"][square_key][
            "unit_payload_objectives_by_state"
        ]
        assert [
            cells[(1, capacity_id, state)]
            for state in producer.STATE_ORDER
        ] == square_objectives
        assert [
            cells[(2, capacity_id, state)]
            for state in producer.STATE_ORDER
        ] == [
            [*objective[:3], 2 * objective[3], 2 * objective[4]]
            for objective in square_objectives
        ]


@pytest.mark.parametrize(
    ("field", "value"),
    (
        ("a", 0),
        ("a", True),
        ("a", 1.0),
        ("b", 0),
        ("b", True),
        ("b", "1"),
        ("c", -1),
        ("c", True),
        ("c", None),
    ),
)
def test_producer_rejects_nonpositive_and_non_exact_parameters(
    field: str,
    value: object,
) -> None:
    arguments = {"a": 1, "b": 1, "c": 1}
    arguments[field] = value
    with pytest.raises(ValueError, match="exact integer"):
        producer.build_member(**arguments)


def test_producer_accepts_boundary_and_rejects_over_cap() -> None:
    boundary = producer.build_member(1, 12, 1)
    assert boundary["derived"]["D_total_role_edge_incidences"] == 16
    with pytest.raises(ValueError, match="exceeds"):
        producer.build_member(1, 13, 1)


def test_parser_rejects_duplicate_keys_and_noncanonical_bytes(
    registry_bytes: bytes,
) -> None:
    with pytest.raises(verifier.VerificationError, match="duplicate JSON"):
        verifier.verify_registry_bytes(b'{"schema":1,"schema":2}')

    noncanonical_inputs = (
        registry_bytes + b"\n",
        b" " + registry_bytes,
        json.dumps(
            producer.REGISTRY,
            sort_keys=False,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii"),
    )
    for raw in noncanonical_inputs:
        assert raw != registry_bytes
        with pytest.raises(
            verifier.VerificationError,
            match="not exact canonical ASCII JSON",
        ):
            verifier.verify_registry_bytes(raw)


def test_parser_rejects_empty_non_ascii_nonfinite_and_nonobject_inputs() -> None:
    cases = (
        (b"", "empty"),
        (b"\xff", "not ASCII"),
        (b"NaN", "non-finite"),
        (b"[]", "top-level JSON value must be an object"),
    )
    for raw, message in cases:
        with pytest.raises(verifier.VerificationError, match=message):
            verifier.verify_registry_bytes(raw)


def test_boolean_and_unknown_key_records_fail_closed() -> None:
    boolean_member = copy.deepcopy(producer.REGISTRY["members"][0])
    boolean_member["parameters"]["a"] = True
    with pytest.raises(ValueError, match="exact integer"):
        producer.verify_member(boolean_member)

    boolean_registry = copy.deepcopy(producer.REGISTRY)
    boolean_registry["schema_version"] = True
    with pytest.raises(verifier.VerificationError):
        verifier.verify_registry_bytes(_canonical_bytes(boolean_registry))

    for location in ("registry", "member", "cell"):
        mutated = copy.deepcopy(producer.REGISTRY)
        if location == "registry":
            mutated["unknown"] = False
        elif location == "member":
            mutated["members"][0]["unknown"] = False
        else:
            mutated["members"][0]["expected_abstract_cells"][0]["unknown"] = (
                False
            )
        with pytest.raises(verifier.VerificationError):
            verifier.verify_registry_bytes(_canonical_bytes(mutated))


@pytest.mark.parametrize(
    "location",
    ("registry", "member", "parameters", "paths", "role", "path-record"),
)
def test_direct_producer_verifiers_reject_unknown_keys(location: str) -> None:
    if location == "registry":
        registry = copy.deepcopy(producer.REGISTRY)
        registry["unknown"] = False
        with pytest.raises(ValueError, match="registry keys mismatch"):
            producer.verify_registry(registry)
        return

    member = copy.deepcopy(producer.REGISTRY["members"][0])
    if location == "member":
        target = member
    elif location == "parameters":
        target = member["parameters"]
    elif location == "paths":
        target = member["paths"]
    elif location == "role":
        target = member["paths"]["role0"]
    elif location == "path-record":
        target = member["paths"]["role0"]["I"]
    else:
        raise AssertionError(location)
    target["unknown"] = False
    with pytest.raises(ValueError, match="keys mismatch"):
        producer.verify_member(member)


@pytest.mark.parametrize(
    "mutation",
    (
        "schema",
        "member-order",
        "member-id",
        "parameter",
        "path",
        "overlap",
        "objective",
        "member-hash",
        "core-id",
        "cell-count",
        "square-domain",
        "claim",
        "hash-firewall",
    ),
)
def test_independent_verifier_rejects_canonical_mutations(
    mutation: str,
) -> None:
    record = copy.deepcopy(producer.REGISTRY)
    if mutation == "schema":
        record["schema"] += "-mutated"
    elif mutation == "member-order":
        record["members"][0], record["members"][1] = (
            record["members"][1],
            record["members"][0],
        )
    elif mutation == "member-id":
        record["members"][0]["member_id"] += "-mutated"
    elif mutation == "parameter":
        record["members"][0]["parameters"]["b"] += 1
    elif mutation == "path":
        record["members"][0]["paths"]["role1"]["A"]["vertices"][1][0] += 1
    elif mutation == "overlap":
        record["members"][0]["directed_cross_role_overlap"]["counts"][0] += 1
    elif mutation == "objective":
        record["members"][0]["expected_abstract_cells"][0]["objective"][1] += 1
    elif mutation == "member-hash":
        record["member_hashes"][0]["sha256"] = "0" * 64
    elif mutation == "core-id":
        record["confirmatory_core"]["member_ids"][0] += "-mutated"
    elif mutation == "cell-count":
        record["expected_abstract_cells"]["independent_cell_count"] -= 1
    elif mutation == "square-domain":
        record["square_subfamily"]["m_domain_under_edge_bound"].append(4)
    elif mutation == "claim":
        record["strict_false_claims"][
            "chemistry_relevance_verified"
        ] = True
    elif mutation == "hash-firewall":
        record["hash_firewall"]["hashes_used_for_selection"] = True
    else:
        raise AssertionError("unknown mutation")
    with pytest.raises(verifier.VerificationError):
        verifier.verify_registry_bytes(_canonical_bytes(record))


def test_cli_rejects_oversized_file_before_read(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    input_path = tmp_path / "oversized-registry.json"
    with input_path.open("wb") as stream:
        stream.truncate(verifier.MAX_INPUT_BYTES + 1)

    read_count = 0

    def fail_if_read(_path: Path) -> bytes:
        nonlocal read_count
        read_count += 1
        raise AssertionError("oversized file was read")

    monkeypatch.setattr(Path, "read_bytes", fail_if_read)
    assert verifier.main(["--input", str(input_path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert (
        f"exceeds {verifier.MAX_INPUT_BYTES} bytes before read"
        in captured.err
    )
    assert read_count == 0


def test_standalone_cli_under_isolated_python_emits_canonical_receipt(
    tmp_path: Path,
    registry_bytes: bytes,
) -> None:
    input_path = tmp_path / "rectilinear-family-v1.json"
    input_path.write_bytes(registry_bytes)
    completed = subprocess.run(
        [
            sys.executable,
            "-I",
            str(VERIFIER_PATH),
            "--input",
            str(input_path),
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.stderr == ""
    receipt = json.loads(completed.stdout)
    assert receipt["input_registry_sha256"] == EXPECTED_REGISTRY_SHA256
    assert receipt["verified_member_count"] == EXPECTED_MEMBER_COUNT
    assert receipt["verified_confirmatory_core_count"] == EXPECTED_CORE_COUNT
    assert receipt["verified_independent_cell_count"] == EXPECTED_CELL_COUNT
    assert completed.stdout == _canonical_bytes(receipt).decode("ascii")


def test_independent_verifier_has_only_stdlib_static_imports() -> None:
    source = VERIFIER_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported_modules: set[str] = set()
    forbidden_dynamic_calls: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported_modules.add(node.module or "")
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in {"__import__", "eval", "exec"}
        ):
            forbidden_dynamic_calls.append(node.func.id)

    assert imported_modules <= {
        "__future__",
        "argparse",
        "collections.abc",
        "hashlib",
        "json",
        "pathlib",
        "sys",
        "typing",
    }
    assert not forbidden_dynamic_calls
    assert "rectilinear_strict_pair_family_contract_v1" not in source
    assert all(not module.startswith("waferqeq") for module in imported_modules)
    assert all("compiler" not in module for module in imported_modules)
    assert all("scheduler" not in module for module in imported_modules)
