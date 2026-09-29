from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "docs/paper/schemas/qeq-operator-frame-v2.schema.json"
DOC_PATH = ROOT / "docs/paper/C0_QEQ_OPERATOR_INTERCHANGE_V2_2026-07-26.md"
SHA256 = "0" * 64
SOURCE_SHA256 = "1" * 64
SHA1 = "0" * 40


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_json_float(value: str) -> None:
    raise ValueError(f"JSON floating-point token is forbidden: {value}")


def _strict_loads(text: str) -> Any:
    return json.loads(
        text,
        object_pairs_hook=_strict_object,
        parse_float=_reject_json_float,
    )


def _load_schema() -> dict[str, Any]:
    return _strict_loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def _descriptor(
    name: str,
    dtype: str,
    shape: list[str | int],
    offset: int,
    nbytes: int,
) -> dict[str, Any]:
    return {
        "name": name,
        "dtype": dtype,
        "shape": shape,
        "offset": offset,
        "nbytes": nbytes,
        "sha256": SHA256,
    }


def _descriptors(n_atoms: int, n_edges: int) -> list[dict[str, Any]]:
    specifications = [
        ("cell_origin", "f64be", [3], 24),
        ("cell_matrix", "f64be", [3, 3], 72),
        ("periodic", "u8", [3], 3),
        ("atom_id", "u64be", ["N"], 8 * n_atoms),
        ("atom_type", "u32be", ["N"], 4 * n_atoms),
        ("atomic_number", "u16be", ["N"], 2 * n_atoms),
        ("position_wrapped", "f64be", ["N", 3], 24 * n_atoms),
        ("chi", "f64be", ["N"], 8 * n_atoms),
        ("eta", "f64be", ["N"], 8 * n_atoms),
        ("gamma", "f64be", ["N"], 8 * n_atoms),
        ("source_b_s", "f64be", ["N"], 8 * n_atoms),
        ("source_b_t_raw", "f64be", ["N"], 8 * n_atoms),
        ("source_s_start", "f64be", ["N"], 8 * n_atoms),
        ("source_t_start_raw", "f64be", ["N"], 8 * n_atoms),
        ("source_s_final", "f64be", ["N"], 8 * n_atoms),
        ("source_t_final_raw", "f64be", ["N"], 8 * n_atoms),
        ("source_charge", "f64be", ["N"], 8 * n_atoms),
        ("edge_lo_id", "u64be", ["M"], 8 * n_edges),
        ("edge_hi_id", "u64be", ["M"], 8 * n_edges),
        ("edge_image", "i32be", ["M", 3], 12 * n_edges),
        (
            "edge_displacement_source",
            "f64be",
            ["M", 3],
            24 * n_edges,
        ),
        ("edge_weight", "f64be", ["M"], 8 * n_edges),
    ]
    offset = 32
    descriptors = []
    for name, dtype, shape, nbytes in specifications:
        descriptors.append(_descriptor(name, dtype, shape, offset, nbytes))
        offset += nbytes
    assert offset == 131 + 118 * n_atoms + 60 * n_edges
    return descriptors


def _manifest() -> dict[str, Any]:
    n_atoms = 2
    n_edges = 2
    return {
        "schema": "waferqeq.qeq-operator-frame",
        "version": 2,
        "status": "development-candidate-unactivated",
        "evidence_eligible": False,
        "identity": {
            "group_id": "synthetic-group",
            "frame_id": "frame-000000",
            "frame_index": 0,
            "source_timestep": 0,
            "case_partition": "unassigned-development",
            "previous_frame_manifest_sha256": "",
        },
        "source": {
            "engine": "SYNTHETIC",
            "engine_commit_sha1": SHA1,
            "source_format": "WAFERQEQ_SYNTHETIC_QEQ_SYSTEM",
            "source_format_version": 2,
            "raw_frame_sha256": SOURCE_SHA256,
            "producer_source_closure_sha256": SOURCE_SHA256,
            "upstream_input_manifest_sha256": SOURCE_SHA256,
            "acquisition_protocol_sha256": SOURCE_SHA256,
            "qeq_style": "synthetic-qeq/reaxff-contract",
            "qeq_group": "all-atoms",
            "mpi_ranks": 1,
            "image_authority": "synthetic-explicit-integer-v2",
        },
        "units": {
            "length": "angstrom",
            "energy": "electron_volt",
            "charge": "elementary_charge",
        },
        "counts": {
            "atoms": n_atoms,
            "operator_entries": n_edges,
            "logical_pairs": 1,
        },
        "cell": {
            "representation": "lammps-restricted-triclinic-row-vectors",
            "origin_array": "cell_origin",
            "matrix_array": "cell_matrix",
            "periodic_array": "periodic",
            "cutoff_safety": ("exact-periodic-face-height-gt-cutoff-upper-v1"),
        },
        "operator": {
            "representation": "symmetric-half-edge-explicit-image-v2",
            "diagonal_array": "eta",
            "edge_weight_array": "edge_weight",
            "cutoff_lower_f64be": "0000000000000000",
            "cutoff_upper_f64be": "4024000000000000",
            "multiple_image_policy": "preserve-separate",
            "self_image_policy": "reject",
            "edge_order": "lo-id-hi-id-image-lexicographic",
            "edge_displacement_check": (
                "componentwise-exact-rational-32u-cell-relative-l1-capped-v3"
            ),
            "arithmetic_claim": (
                "real-linear-operator-values-bit-exact-evaluation-order-not-claimed"
            ),
        },
        "dual_rhs": {
            "source_s": "negative-chi",
            "source_t": "negative-one",
            "wafer_s": "negative-chi",
            "wafer_t": "positive-one",
            "wafer_t_transform": "binary64-sign-bit-xor",
            "total_charge_f64be": "0000000000000000",
            "source_u_f64be": "0000000000000000",
            "source_u_rule": "source-u=(sum(s)-Q)/sum(t-raw)",
            "charge_rule": ("q=s-source_u*t_raw=s-wafer_lambda*t_wafer"),
            "lambda_rule": "wafer_lambda=-source_u",
        },
        "source_solver": {
            "tolerance_f64be": "3d719799812dea11",
            "max_iterations": 200,
            "history_depth": 4,
            "matvecs_s": 3,
            "matvecs_t": 3,
            "exit_rule": "matvecs-strictly-less-than-max-iterations",
        },
        "payload": {
            "path": "payload.bin",
            "bytes": 131 + 118 * n_atoms + 60 * n_edges,
            "sha256": SHA256,
            "layout": "waferqeq.qeq-operator-frame-payload-v2",
            "arrays": _descriptors(n_atoms, n_edges),
        },
        "claim_boundary": {
            "source_exact_representation_candidate": True,
            "source_reconstruction_verified": False,
            "chemistry_accuracy_claimed": False,
            "workload_partitioned": False,
            "simulator_used": False,
            "device_used": False,
        },
    }


def _assert_invalid(validator: Draft202012Validator, manifest: dict[str, Any]) -> None:
    assert list(validator.iter_errors(manifest))


def test_schema_is_valid_closed_and_accepts_exact_reference_tree() -> None:
    schema = _load_schema()
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    manifest = _manifest()
    validator.validate(manifest)
    assert set(schema["required"]) == set(manifest)
    assert schema["additionalProperties"] is False
    arrays = schema["$defs"]["payload"]["properties"]["arrays"]
    assert arrays["minItems"] == arrays["maxItems"] == 22
    assert arrays["items"] is False
    assert manifest["payload"]["arrays"][5]["name"] == "atomic_number"
    assert manifest["payload"]["arrays"][5]["dtype"] == "u16be"
    assert manifest["payload"]["bytes"] == 131 + 118 * 2 + 60 * 2


@pytest.mark.parametrize(
    ("source_format_version", "image_authority"),
    [
        (2, "exporter-explicit-integer-v2"),
        (1, "displacement-derived-v1-diagnostic"),
    ],
)
def test_schema_accepts_each_lammps_provenance_branch(
    source_format_version: int,
    image_authority: str,
) -> None:
    manifest = _manifest()
    manifest["source"].update(
        {
            "engine": "LAMMPS",
            "engine_commit_sha1": "2" * 40,
            "source_format": "WAFERQEQ_QEQ_SYSTEM",
            "source_format_version": source_format_version,
            "qeq_style": "qeq/reaxff",
            "image_authority": image_authority,
        }
    )
    candidate = source_format_version == 2
    manifest["claim_boundary"]["source_exact_representation_candidate"] = candidate
    validator = Draft202012Validator(_load_schema())
    validator.validate(manifest)

    wrong_claim = copy.deepcopy(manifest)
    wrong_claim["claim_boundary"][
        "source_exact_representation_candidate"
    ] = not candidate
    _assert_invalid(validator, wrong_claim)


def test_schema_rejects_recursive_unknowns_layout_drift_and_claim_drift() -> None:
    validator = Draft202012Validator(_load_schema())
    mutations = []

    unknown_top = copy.deepcopy(_manifest())
    unknown_top["unexpected"] = True
    mutations.append(unknown_top)

    unknown_nested = copy.deepcopy(_manifest())
    unknown_nested["operator"]["unexpected"] = True
    mutations.append(unknown_nested)

    swapped_blocks = copy.deepcopy(_manifest())
    arrays = swapped_blocks["payload"]["arrays"]
    arrays[4], arrays[5] = arrays[5], arrays[4]
    mutations.append(swapped_blocks)

    missing_atomic_number = copy.deepcopy(_manifest())
    del missing_atomic_number["payload"]["arrays"][5]
    mutations.append(missing_atomic_number)

    false_source_attestation = copy.deepcopy(_manifest())
    false_source_attestation["claim_boundary"]["source_reconstruction_verified"] = True
    mutations.append(false_source_attestation)

    wrong_image_policy = copy.deepcopy(_manifest())
    wrong_image_policy["operator"]["multiple_image_policy"] = "deduplicate"
    mutations.append(wrong_image_policy)

    unknown_future_source = copy.deepcopy(_manifest())
    unknown_future_source["source"]["source_format_version"] = 3
    mutations.append(unknown_future_source)

    false_synthetic_engine = copy.deepcopy(_manifest())
    false_synthetic_engine["source"]["engine"] = "LAMMPS"
    mutations.append(false_synthetic_engine)

    zero_source_binding = copy.deepcopy(_manifest())
    zero_source_binding["source"]["raw_frame_sha256"] = SHA256
    mutations.append(zero_source_binding)

    wrong_sign_rule = copy.deepcopy(_manifest())
    wrong_sign_rule["dual_rhs"]["source_u_rule"] = "sum(s)/sum(t)"
    mutations.append(wrong_sign_rule)

    json_number_cutoff = copy.deepcopy(_manifest())
    json_number_cutoff["operator"]["cutoff_upper_f64be"] = 10.0
    mutations.append(json_number_cutoff)

    for mutation in mutations:
        _assert_invalid(validator, mutation)


def test_strict_manifest_parser_rejects_duplicates_and_json_float_tokens() -> None:
    with pytest.raises(ValueError, match="duplicate JSON key"):
        _strict_loads('{"version":2,"version":2}')
    with pytest.raises(ValueError, match="floating-point token"):
        _strict_loads('{"version":2.0}')
    with pytest.raises(ValueError, match="floating-point token"):
        _strict_loads('{"count":2e0}')


def test_canonical_manifest_bytes_are_ascii_compact_and_newline_free() -> None:
    canonical = json.dumps(
        _manifest(),
        ensure_ascii=True,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("ascii")
    assert not canonical.endswith(b"\n")
    assert b" " not in canonical
    assert _strict_loads(canonical.decode("ascii")) == _manifest()


def test_normative_doc_freezes_geometry_sign_demand_and_trust_boundaries() -> None:
    text = DOC_PATH.read_text(encoding="utf-8")
    required_fragments = (
        "payload.bytes = 131 + 118*N + 60*M",
        "V^2 > c_hi^2 * (g_k dot g_k)",
        "allowed_c = 32 * 2^-53 * L_c",
        "|d_source[c] - d_exact[c]| <= allowed_c",
        "Two records with the same endpoints and different image",
        "source_u        = (sum(s) - Q) / sum(t_raw)",
        "source_reconstruction_verified = false",
        "current-frame-distinct-nonself-endpoint-pairs",
        "displacement-derived-v1-diagnostic",
        "Passing the first check does not prove the source was represented exactly",
        "descriptor shape dimensions, offsets, and byte sizes",
        "previous_frame_manifest_sha256` is empty if and only if",
        "source.source_format_version == 1",
        "source.source_format_version == 2",
        "0 < tolerance <= binary64(1e-8)",
        "source matvec-count and history",
        "full source bit record",
        "producer_source_closure_sha256",
        "WAFERQEQ_SYNTHETIC_QEQ_SYSTEM",
        "synthetic-qeq/reaxff-contract",
        "source_solver.tolerance_f64be` decodes to a finite value",
        "source matvec counts are positive and strictly less than",
        "All atoms sharing one `atom_type` MUST have identical",
        "`edge_weight` is strictly positive",
        "0 <= p dot g_k < V",
        "negative zero is an alternate encoding",
        "size cap is exactly 256 atoms",
        "|p_j[c]| + |p_i[c]| + sum_k |n[k] * A[k,c]|",
        "large absolute origin",
        "cell-relative-l1-capped-v3",
        "periodic or nonperiodic",
        "3ddb7cdfd9d7bdbb",
        "stored coordinates are too poorly resolved",
        "IEEE-754 binary64, round-to-nearest",
        "Fused multiply-add, extended-precision accumulation",
        "nonfinite reference-arithmetic intermediate",
        "y[i] = RN(eta[i] * x[i])",
        "T >= -2^-52 * max(1, A)",
        "electronegativity vector fails v2",
        "rho <= residual_limit",
        "q_error <= RN(binary64(5e-12) * q_scale)",
        "beta     = RN(||r_K||_inf / beta_den)",
        "beta <= kkt_limit",
        "condition_term_upper < binary64(0.25)",
        "binary64-nextafter-outward-scalar-interval-v1",
        "binary64-outward-interval-ldlt-positive-pivot-v1",
        "binary64-outward-neumann-right-inverse-inf-v1",
        "r_upper < 1",
        "source_charge_forward_error_upper",
        "A replay result is not a numerical certificate",
        "NumPy array storage and explicit scalar",
        "false/null until a separate scalable",
        "qualification receipt or independently activated",
        "scalar-rne-cholesky-unpivoted-canonical-v1",
        "scalar-rne-gaussian-partial-pivot-low-row-tie-augmented-v1",
        "bounded_direct_dense_qualified = false",
        "scalable_numerical_qualified = false",
        "spd_certified = false",
        "kkt_inverse_certified = false",
        "caller-supplied expected canonical frame-manifest SHA-256",
        "source_exact_representation_candidate = false",
        "expected_digest_provenance_verified = false",
        "caller-digest-bound-envelope-self-consistency-only",
        "`verifier_source_sha256`, `normative_spec_sha256`, and",
        "`normative_schema_sha256`",
        "does **not** bind",
        "accumulation order of a WSE SpMV kernel",
    )
    for fragment in required_fragments:
        assert fragment in text
