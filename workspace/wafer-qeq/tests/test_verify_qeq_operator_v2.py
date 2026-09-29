from __future__ import annotations

import hashlib
import json
import struct
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any

import numpy as np
import pytest

import tools.verify_qeq_operator_v2 as verifier_module
from tools.verify_qeq_operator_v2 import (
    VerificationError,
    _assemble_exact_operator_interval,
    _cholesky_rne,
    _gaussian_elimination_rne,
    _interval_add,
    _interval_divide,
    _interval_multiply,
    _interval_subtract,
    _matrix_inf_norm_rne,
    _outward_interval_ldlt_spd_certificate,
    _outward_linear_residual_inf_upper,
    _outward_matrix_inf_norm_bounds,
    _outward_neumann_inverse_certificate,
    _select_partial_pivot_lowest_row,
    main,
    verify_envelope,
)
from waferqeq_interchange.qeq_operator_v2 import (
    derive_logical_demand_graph_v2,
    encode_qeq_operator_frame_v2,
    parse_qeq_operator_frame_v2,
)


ARRAY_LAYOUT = (
    ("cell_origin", "f64be", (3,)),
    ("cell_matrix", "f64be", (3, 3)),
    ("periodic", "u8", (3,)),
    ("atom_id", "u64be", ("N",)),
    ("atom_type", "u32be", ("N",)),
    ("atomic_number", "u16be", ("N",)),
    ("position_wrapped", "f64be", ("N", 3)),
    ("chi", "f64be", ("N",)),
    ("eta", "f64be", ("N",)),
    ("gamma", "f64be", ("N",)),
    ("source_b_s", "f64be", ("N",)),
    ("source_b_t_raw", "f64be", ("N",)),
    ("source_s_start", "f64be", ("N",)),
    ("source_t_start_raw", "f64be", ("N",)),
    ("source_s_final", "f64be", ("N",)),
    ("source_t_final_raw", "f64be", ("N",)),
    ("source_charge", "f64be", ("N",)),
    ("edge_lo_id", "u64be", ("M",)),
    ("edge_hi_id", "u64be", ("M",)),
    ("edge_image", "i32be", ("M", 3)),
    ("edge_displacement_source", "f64be", ("M", 3)),
    ("edge_weight", "f64be", ("M",)),
)


@dataclass
class Fixture:
    root: Path
    manifest: dict[str, Any]
    payload: bytearray
    manifest_sha256: str


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _sha256(value: bytes | bytearray) -> str:
    return hashlib.sha256(value).hexdigest()


def _f64_hex(value: float) -> str:
    return struct.pack(">d", value).hex()


def _pack(dtype: str, values: list[int | float]) -> bytes:
    format_by_dtype = {
        "f64be": ">d",
        "u8": ">B",
        "u64be": ">Q",
        "u32be": ">I",
        "u16be": ">H",
        "i32be": ">i",
    }
    return b"".join(struct.pack(format_by_dtype[dtype], value) for value in values)


def _left_fold(values: np.ndarray) -> float:
    total = 0.0
    for value in values:
        total = total + float(value)
    return total


def _make_fixture(
    root: Path,
    *,
    images: list[tuple[int, int, int]] | None = None,
    cell_width: float = 10.0,
    positions_x: tuple[float, float] = (1.0, 2.0),
    cutoff: float = 5.0,
) -> Fixture:
    if images is None:
        images = [(0, 0, 0)]
    n = 2
    m = len(images)
    atom_ids = [10, 20]
    weights = [0.5 / m] * m if m else []
    displacements = [
        (
            positions_x[1] - positions_x[0] + image[0] * cell_width,
            float(image[1]) * cell_width,
            float(image[2]) * cell_width,
        )
        for image in images
    ]
    eta = np.array([2.0, 3.0], dtype=np.float64)
    chi = np.array([1.0, -1.0], dtype=np.float64)
    dense = np.diag(eta)
    for weight in weights:
        dense[0, 1] += weight
        dense[1, 0] += weight
    b_s = -chi
    b_t = -np.ones(n, dtype=np.float64)
    s = np.linalg.solve(dense, b_s)
    t_raw = np.linalg.solve(dense, b_t)
    source_u = _left_fold(s) / _left_fold(t_raw)
    charge = s - source_u * t_raw

    values: dict[str, list[int | float]] = {
        "cell_origin": [0.0, 0.0, 0.0],
        "cell_matrix": [
            cell_width,
            0.0,
            0.0,
            0.0,
            cell_width,
            0.0,
            0.0,
            0.0,
            cell_width,
        ],
        "periodic": [1, 1, 1],
        "atom_id": atom_ids,
        "atom_type": [1, 2],
        "atomic_number": [6, 8],
        "position_wrapped": [
            positions_x[0],
            1.0,
            1.0,
            positions_x[1],
            1.0,
            1.0,
        ],
        "chi": chi.tolist(),
        "eta": eta.tolist(),
        "gamma": [1.0, 1.0],
        "source_b_s": b_s.tolist(),
        "source_b_t_raw": b_t.tolist(),
        "source_s_start": [0.0, 0.0],
        "source_t_start_raw": [0.0, 0.0],
        "source_s_final": s.tolist(),
        "source_t_final_raw": t_raw.tolist(),
        "source_charge": charge.tolist(),
        "edge_lo_id": [10] * m,
        "edge_hi_id": [20] * m,
        "edge_image": [component for image in images for component in image],
        "edge_displacement_source": [
            component for displacement in displacements for component in displacement
        ],
        "edge_weight": weights,
    }
    payload = bytearray(struct.pack(">8sIIQQ", b"WQEQOP2\x00", 2, 0, n, m))
    descriptors: list[dict[str, Any]] = []
    for name, dtype, shape in ARRAY_LAYOUT:
        block = _pack(dtype, values[name])
        descriptors.append(
            {
                "name": name,
                "dtype": dtype,
                "shape": list(shape),
                "offset": len(payload),
                "nbytes": len(block),
                "sha256": _sha256(block),
            }
        )
        payload.extend(block)

    binding64 = "1" * 64
    manifest: dict[str, Any] = {
        "schema": "waferqeq.qeq-operator-frame",
        "version": 2,
        "status": "development-candidate-unactivated",
        "evidence_eligible": False,
        "identity": {
            "group_id": "synthetic",
            "frame_id": "frame-000",
            "frame_index": 0,
            "source_timestep": 0,
            "case_partition": "unassigned-development",
            "previous_frame_manifest_sha256": "",
        },
        "source": {
            "engine": "SYNTHETIC",
            "engine_commit_sha1": "0" * 40,
            "source_format": "WAFERQEQ_SYNTHETIC_QEQ_SYSTEM",
            "source_format_version": 2,
            "raw_frame_sha256": binding64,
            "producer_source_closure_sha256": binding64,
            "upstream_input_manifest_sha256": binding64,
            "acquisition_protocol_sha256": binding64,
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
            "atoms": n,
            "operator_entries": m,
            "logical_pairs": 1 if m else 0,
        },
        "cell": {
            "representation": "lammps-restricted-triclinic-row-vectors",
            "origin_array": "cell_origin",
            "matrix_array": "cell_matrix",
            "periodic_array": "periodic",
            "cutoff_safety": "exact-periodic-face-height-gt-cutoff-upper-v1",
        },
        "operator": {
            "representation": "symmetric-half-edge-explicit-image-v2",
            "diagonal_array": "eta",
            "edge_weight_array": "edge_weight",
            "cutoff_lower_f64be": _f64_hex(0.0),
            "cutoff_upper_f64be": _f64_hex(cutoff),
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
            "source_u_f64be": _f64_hex(source_u),
            "source_u_rule": "source-u=(sum(s)-Q)/sum(t-raw)",
            "charge_rule": "q=s-source_u*t_raw=s-wafer_lambda*t_wafer",
            "lambda_rule": "wafer_lambda=-source_u",
        },
        "source_solver": {
            "tolerance_f64be": _f64_hex(1.0e-12),
            "max_iterations": 10,
            "history_depth": 5,
            "matvecs_s": 3,
            "matvecs_t": 3,
            "exit_rule": "matvecs-strictly-less-than-max-iterations",
        },
        "payload": {
            "path": "payload.bin",
            "bytes": len(payload),
            "sha256": _sha256(payload),
            "layout": "waferqeq.qeq-operator-frame-payload-v2",
            "arrays": descriptors,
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
    root.mkdir()
    fixture = Fixture(root, manifest, payload, "")
    _rewrite(fixture)
    return fixture


def _rewrite(fixture: Fixture) -> None:
    fixture.manifest["payload"]["bytes"] = len(fixture.payload)
    fixture.manifest["payload"]["sha256"] = _sha256(fixture.payload)
    manifest_bytes = _canonical(fixture.manifest)
    fixture.manifest_sha256 = _sha256(manifest_bytes)
    (fixture.root / "manifest.json").write_bytes(manifest_bytes)
    (fixture.root / "payload.bin").write_bytes(fixture.payload)


def _rewrite_manifest_bytes(fixture: Fixture, value: bytes) -> str:
    (fixture.root / "manifest.json").write_bytes(value)
    return _sha256(value)


def _mutate_block(fixture: Fixture, name: str, replacement: bytes) -> None:
    descriptor = next(
        item for item in fixture.manifest["payload"]["arrays"] if item["name"] == name
    )
    assert len(replacement) == descriptor["nbytes"]
    start = descriptor["offset"]
    fixture.payload[start : start + len(replacement)] = replacement
    descriptor["sha256"] = _sha256(replacement)
    _rewrite(fixture)


def _set_lammps_source(
    fixture: Fixture,
    *,
    authority: str,
    version: int,
) -> None:
    source = fixture.manifest["source"]
    source.update(
        {
            "engine": "LAMMPS",
            "engine_commit_sha1": "2" * 40,
            "source_format": "WAFERQEQ_QEQ_SYSTEM",
            "source_format_version": version,
            "qeq_style": "qeq/reaxff",
            "image_authority": authority,
        }
    )
    fixture.manifest["claim_boundary"]["source_exact_representation_candidate"] = (
        authority != "displacement-derived-v1-diagnostic"
    )
    _rewrite(fixture)


def _make_large_diagonal_fixture(root: Path, n: int) -> Fixture:
    fixture = _make_fixture(root, images=[])
    atom_ids = list(range(1, n + 1))
    chi = [1.0] + [0.0] * (n - 1)
    eta = [2.0] * n
    b_s = [-1.0] + [-0.0] * (n - 1)
    b_t = [-1.0] * n
    s = [-0.5] + [-0.0] * (n - 1)
    t_raw = [-0.5] * n
    source_u = _left_fold(np.asarray(s)) / _left_fold(np.asarray(t_raw))
    charge = [float(s_i - float(source_u * t_i)) for s_i, t_i in zip(s, t_raw)]
    values: dict[str, list[int | float]] = {
        "cell_origin": [0.0, 0.0, 0.0],
        "cell_matrix": [10.0, 0.0, 0.0, 0.0, 10.0, 0.0, 0.0, 0.0, 10.0],
        "periodic": [1, 1, 1],
        "atom_id": atom_ids,
        "atom_type": atom_ids,
        "atomic_number": [6] * n,
        "position_wrapped": [
            coordinate for _ in range(n) for coordinate in (1.0, 1.0, 1.0)
        ],
        "chi": chi,
        "eta": eta,
        "gamma": [1.0] * n,
        "source_b_s": b_s,
        "source_b_t_raw": b_t,
        "source_s_start": [0.0] * n,
        "source_t_start_raw": [0.0] * n,
        "source_s_final": s,
        "source_t_final_raw": t_raw,
        "source_charge": charge,
        "edge_lo_id": [],
        "edge_hi_id": [],
        "edge_image": [],
        "edge_displacement_source": [],
        "edge_weight": [],
    }
    payload = bytearray(struct.pack(">8sIIQQ", b"WQEQOP2\x00", 2, 0, n, 0))
    descriptors: list[dict[str, Any]] = []
    for name, dtype, shape in ARRAY_LAYOUT:
        block = _pack(dtype, values[name])
        descriptors.append(
            {
                "name": name,
                "dtype": dtype,
                "shape": list(shape),
                "offset": len(payload),
                "nbytes": len(block),
                "sha256": _sha256(block),
            }
        )
        payload.extend(block)
    fixture.payload = payload
    fixture.manifest["counts"] = {
        "atoms": n,
        "operator_entries": 0,
        "logical_pairs": 0,
    }
    fixture.manifest["dual_rhs"]["source_u_f64be"] = _f64_hex(source_u)
    fixture.manifest["payload"]["arrays"] = descriptors
    _rewrite(fixture)
    return fixture


def test_accepts_independently_built_bound_envelope(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    receipt = verify_envelope(
        fixture.root,
        expected_manifest_sha256=fixture.manifest_sha256,
    )
    assert receipt["status"] == "pass"
    assert receipt["authoritative"] is False
    assert receipt["verification_scope"] == (
        "caller-digest-bound-envelope-self-consistency-only"
    )
    assert receipt["expected_manifest_sha256_supplied"] is True
    assert receipt["expected_manifest_sha256_match"] is True
    assert receipt["expected_digest_provenance_verified"] is False
    assert receipt["source_reconstruction_verified"] is False
    assert receipt["source_matvec_count_reconstruction_verified"] is False
    assert receipt["source_history_reconstruction_verified"] is False
    assert receipt["evidence_eligible"] is False
    assert receipt["checks"]["sparse_dense_checked"] is True
    assert receipt["checks"]["direct_dense_checked"] is True
    assert receipt["checks"]["bounded_direct_dense_qualified"] is True
    assert receipt["checks"]["scalable_numerical_qualified"] is False
    assert receipt["checks"]["spd_certified"] is True
    assert receipt["checks"]["kkt_inverse_certified"] is True
    assert receipt["checks"]["operator_interval_assembly_algorithm"] == (
        "binary64-outward-interval-qeq-assembly-distinct-image-v1"
    )
    assert receipt["checks"]["interval_arithmetic_algorithm"] == (
        "binary64-nextafter-outward-scalar-interval-v1"
    )
    assert receipt["checks"]["spd_certificate_algorithm"] == (
        "binary64-outward-interval-ldlt-positive-pivot-v1"
    )
    assert receipt["checks"]["kkt_inverse_certificate_algorithm"] == (
        "binary64-outward-neumann-right-inverse-inf-v1"
    )
    certificate_metrics = (
        "kkt_right_inverse_residual_inf_upper",
        "kkt_inverse_norm_inf_upper",
        "kkt_condition_inf_upper",
        "source_kkt_residual_inf_upper",
        "source_kkt_beta_upper",
        "direct_kkt_residual_inf_upper",
        "source_state_forward_error_inf_upper",
        "direct_state_forward_error_inf_upper",
        "source_direct_charge_difference_inf_upper",
        "source_charge_forward_error_inf_upper",
        "direct_agreement_allowance_inf_upper",
    )
    for field in certificate_metrics:
        value = receipt["checks"][field]
        assert isinstance(value, float)
        assert np.isfinite(value)
        assert value >= 0.0
    assert receipt["checks"]["kkt_right_inverse_residual_inf_upper"] < 1.0
    assert (
        receipt["checks"]["direct_state_forward_error_inf_upper"]
        <= receipt["checks"]["direct_agreement_allowance_inf_upper"]
    )
    assert (
        receipt["checks"]["source_charge_forward_error_inf_upper"]
        <= receipt["checks"]["direct_agreement_allowance_inf_upper"]
    )
    assert receipt["checks"]["cholesky_algorithm"] == (
        "scalar-rne-cholesky-unpivoted-canonical-v1"
    )
    assert receipt["checks"]["kkt_direct_algorithm"] == (
        "scalar-rne-gaussian-partial-pivot-low-row-tie-augmented-v1"
    )


def test_cli_refuses_unbound_verification(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    with pytest.raises(SystemExit) as exc_info:
        main([str(fixture.root)])
    assert exc_info.value.code == 2
    assert "--expected-manifest-sha256" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("mutation", "error"),
    [
        ("unknown", "unknown keys"),
        ("newline", "not canonical"),
        ("float_token", "floating-point token"),
        ("false_evidence", "evidence_eligible"),
        ("false_reconstruction", "source_reconstruction_verified"),
        ("descriptor_offset", "noncanonical offset"),
    ],
)
def test_rejects_manifest_mutations(
    tmp_path: Path,
    mutation: str,
    error: str,
) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    if mutation == "unknown":
        fixture.manifest["unexpected"] = 1
        expected = _rewrite_manifest_bytes(fixture, _canonical(fixture.manifest))
    elif mutation == "newline":
        bytes_value = _canonical(fixture.manifest) + b"\n"
        expected = _rewrite_manifest_bytes(fixture, bytes_value)
    elif mutation == "float_token":
        bytes_value = _canonical(fixture.manifest).replace(
            b'"version":2', b'"version":2.0'
        )
        expected = _rewrite_manifest_bytes(fixture, bytes_value)
    elif mutation == "false_evidence":
        fixture.manifest["evidence_eligible"] = True
        expected = _rewrite_manifest_bytes(fixture, _canonical(fixture.manifest))
    elif mutation == "false_reconstruction":
        fixture.manifest["claim_boundary"]["source_reconstruction_verified"] = True
        expected = _rewrite_manifest_bytes(fixture, _canonical(fixture.manifest))
    else:
        fixture.manifest["payload"]["arrays"][3]["offset"] += 1
        expected = _rewrite_manifest_bytes(fixture, _canonical(fixture.manifest))
    with pytest.raises(VerificationError, match=error):
        verify_envelope(fixture.root, expected_manifest_sha256=expected)


def test_rejects_duplicate_json_key_before_object_construction(
    tmp_path: Path,
) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    duplicate = (
        b'{"schema":"waferqeq.qeq-operator-frame",' + _canonical(fixture.manifest)[1:]
    )
    expected = _rewrite_manifest_bytes(fixture, duplicate)
    with pytest.raises(VerificationError, match="duplicate JSON key"):
        verify_envelope(fixture.root, expected_manifest_sha256=expected)


def test_deeply_nested_manifest_fails_with_controlled_verification_error() -> None:
    nested = b"[" * 2_000 + b"0" + b"]" * 2_000
    with pytest.raises(VerificationError, match="invalid manifest JSON"):
        verifier_module._parse_canonical_manifest(nested)


def test_rejects_external_digest_mismatch(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    with pytest.raises(VerificationError, match="caller-supplied expected"):
        verify_envelope(fixture.root, expected_manifest_sha256="f" * 64)


def test_rejects_payload_and_per_array_hash_mutations(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    fixture.payload[-1] ^= 1
    (fixture.root / "payload.bin").write_bytes(fixture.payload)
    with pytest.raises(VerificationError, match="complete payload SHA-256"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )

    fixture = _make_fixture(tmp_path / "frame-2")
    fixture.payload[-1] ^= 1
    fixture.manifest["payload"]["sha256"] = _sha256(fixture.payload)
    expected = _rewrite_manifest_bytes(fixture, _canonical(fixture.manifest))
    (fixture.root / "payload.bin").write_bytes(fixture.payload)
    with pytest.raises(VerificationError, match="edge_weight SHA-256"):
        verify_envelope(fixture.root, expected_manifest_sha256=expected)


def test_rejects_nonfinite_payload_scalar(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    chi = bytearray(_pack("f64be", [float("inf"), -1.0]))
    _mutate_block(fixture, "chi", chi)
    with pytest.raises(VerificationError, match="NaN or infinity"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def test_rejects_rhs_sign_and_source_u_mutations(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path / "rhs")
    _mutate_block(fixture, "source_b_s", _pack("f64be", [1.0, 1.0]))
    with pytest.raises(VerificationError, match="sign-bit XOR"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )

    fixture = _make_fixture(tmp_path / "u")
    fixture.manifest["dual_rhs"]["source_u_f64be"] = _f64_hex(0.5)
    _rewrite(fixture)
    with pytest.raises(VerificationError, match="exact frozen source-u"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def test_rejects_nonperiodic_image_and_displacement_mutations(
    tmp_path: Path,
) -> None:
    fixture = _make_fixture(tmp_path / "image")
    _mutate_block(fixture, "periodic", bytes([0, 1, 1]))
    _mutate_block(fixture, "edge_image", _pack("i32be", [1, 0, 0]))
    with pytest.raises(VerificationError, match="nonzero image on nonperiodic"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )

    fixture = _make_fixture(tmp_path / "displacement")
    _mutate_block(
        fixture,
        "edge_displacement_source",
        _pack("f64be", [2.0, 0.0, 0.0]),
    )
    with pytest.raises(VerificationError, match="32u L1 bound"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def test_preserves_distinct_images_then_rejects_duplicate_or_order_drift(
    tmp_path: Path,
) -> None:
    distinct = _make_fixture(
        tmp_path / "distinct",
        images=[(-1, 0, 0), (0, 0, 0)],
        cell_width=100.0,
        positions_x=(25.0, 75.0),
        cutoff=60.0,
    )
    receipt = verify_envelope(
        distinct.root,
        expected_manifest_sha256=distinct.manifest_sha256,
    )
    assert receipt["checks"]["operator_entries"] == 2
    assert receipt["checks"]["logical_pairs"] == 1

    duplicate = _make_fixture(
        tmp_path / "duplicate",
        images=[(-1, 0, 0), (-1, 0, 0)],
        cell_width=100.0,
        positions_x=(25.0, 75.0),
        cutoff=60.0,
    )
    with pytest.raises(VerificationError, match="duplicates a complete edge key"):
        verify_envelope(
            duplicate.root,
            expected_manifest_sha256=duplicate.manifest_sha256,
        )

    unsorted = _make_fixture(
        tmp_path / "unsorted",
        images=[(0, 0, 0), (-1, 0, 0)],
        cell_width=100.0,
        positions_x=(25.0, 75.0),
        cutoff=60.0,
    )
    with pytest.raises(VerificationError, match="not in strict canonical"):
        verify_envelope(
            unsorted.root,
            expected_manifest_sha256=unsorted.manifest_sha256,
        )


def test_rejects_extra_envelope_entry(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    (fixture.root / "extra.txt").write_text("not part of envelope", encoding="ascii")
    with pytest.raises(VerificationError, match="exactly"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def test_rejects_oversized_json_integer_token(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    oversized = _canonical(fixture.manifest).replace(
        b'"frame_index":0',
        b'"frame_index":1234567890123456789012345678901234567890',
    )
    expected = _rewrite_manifest_bytes(fixture, oversized)
    with pytest.raises(VerificationError, match="exceeds 20 decimal digits"):
        verify_envelope(fixture.root, expected_manifest_sha256=expected)


def test_rejects_previous_digest_and_image_authority_cross_field_mismatches(
    tmp_path: Path,
) -> None:
    cases: list[tuple[str, str]] = []

    first_has_previous = _make_fixture(tmp_path / "first-has-previous")
    first_has_previous.manifest["identity"]["previous_frame_manifest_sha256"] = "a" * 64
    _rewrite(first_has_previous)
    cases.append((str(first_has_previous.root), first_has_previous.manifest_sha256))

    later_missing_previous = _make_fixture(tmp_path / "later-missing-previous")
    later_missing_previous.manifest["identity"]["frame_index"] = 1
    _rewrite(later_missing_previous)
    cases.append(
        (str(later_missing_previous.root), later_missing_previous.manifest_sha256)
    )

    explicit_v1 = _make_fixture(tmp_path / "explicit-v1")
    _set_lammps_source(
        explicit_v1,
        authority="exporter-explicit-integer-v2",
        version=1,
    )
    cases.append((str(explicit_v1.root), explicit_v1.manifest_sha256))

    explicit_v3 = _make_fixture(tmp_path / "explicit-v3")
    _set_lammps_source(
        explicit_v3,
        authority="exporter-explicit-integer-v2",
        version=3,
    )
    cases.append((str(explicit_v3.root), explicit_v3.manifest_sha256))

    diagnostic_v2 = _make_fixture(tmp_path / "diagnostic-v2")
    _set_lammps_source(
        diagnostic_v2,
        authority="displacement-derived-v1-diagnostic",
        version=2,
    )
    cases.append((str(diagnostic_v2.root), diagnostic_v2.manifest_sha256))

    for root, digest in cases:
        with pytest.raises(
            VerificationError, match="empty exactly|requires source format"
        ):
            verify_envelope(root, expected_manifest_sha256=digest)


def test_rejects_same_type_chemistry_mismatch(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    _mutate_block(fixture, "atom_type", _pack("u32be", [1, 1]))
    with pytest.raises(VerificationError, match="inconsistent atomic_number"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


@pytest.mark.parametrize("weight", [0.0, -0.0, -0.25])
def test_rejects_nonpositive_edge_weights(tmp_path: Path, weight: float) -> None:
    fixture = _make_fixture(tmp_path / f"weight-{struct.pack('>d', weight).hex()}")
    _mutate_block(fixture, "edge_weight", _pack("f64be", [weight]))
    with pytest.raises(VerificationError, match="strictly positive"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def test_rejects_negative_zero_lower_cutoff(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    fixture.manifest["operator"]["cutoff_lower_f64be"] = "8000000000000000"
    _rewrite(fixture)
    with pytest.raises(VerificationError, match="positive-zero encoding"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


@pytest.mark.parametrize(
    "positions",
    [
        [-1.0, 1.0, 1.0, 2.0, 1.0, 1.0],
        [1.0, 1.0, 1.0, 10.0, 1.0, 1.0],
    ],
)
def test_rejects_periodic_wrap_lower_and_upper_faces(
    tmp_path: Path,
    positions: list[float],
) -> None:
    fixture = _make_fixture(tmp_path / f"frame-{positions[0]}-{positions[3]}")
    _mutate_block(fixture, "position_wrapped", _pack("f64be", positions))
    with pytest.raises(VerificationError, match="not canonically"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def test_rejects_periodic_face_height_equality_and_outside_cutoff(
    tmp_path: Path,
) -> None:
    equality = _make_fixture(tmp_path / "equality")
    equality.manifest["operator"]["cutoff_upper_f64be"] = _f64_hex(10.0)
    _rewrite(equality)
    with pytest.raises(VerificationError, match="face-height gate fails"):
        verify_envelope(
            equality.root,
            expected_manifest_sha256=equality.manifest_sha256,
        )

    outside = _make_fixture(
        tmp_path / "outside",
        positions_x=(1.0, 7.0),
        cutoff=5.0,
    )
    with pytest.raises(VerificationError, match="outside the inclusive upper cutoff"):
        verify_envelope(
            outside.root,
            expected_manifest_sha256=outside.manifest_sha256,
        )


def test_rejects_self_absent_and_unsorted_atom_edge_identities(
    tmp_path: Path,
) -> None:
    self_edge = _make_fixture(tmp_path / "self")
    _mutate_block(self_edge, "edge_hi_id", _pack("u64be", [10]))
    with pytest.raises(VerificationError, match="edge_lo_id < edge_hi_id"):
        verify_envelope(
            self_edge.root,
            expected_manifest_sha256=self_edge.manifest_sha256,
        )

    absent = _make_fixture(tmp_path / "absent")
    _mutate_block(absent, "edge_hi_id", _pack("u64be", [30]))
    with pytest.raises(VerificationError, match="absent from atom_id"):
        verify_envelope(
            absent.root,
            expected_manifest_sha256=absent.manifest_sha256,
        )

    unsorted_atoms = _make_fixture(tmp_path / "unsorted-atoms")
    _mutate_block(unsorted_atoms, "atom_id", _pack("u64be", [20, 10]))
    with pytest.raises(VerificationError, match="strictly increasing"):
        verify_envelope(
            unsorted_atoms.root,
            expected_manifest_sha256=unsorted_atoms.manifest_sha256,
        )


def test_rejects_all_zero_chi_and_matvec_nonconvergence(tmp_path: Path) -> None:
    all_zero = _make_fixture(tmp_path / "all-zero")
    _mutate_block(all_zero, "chi", _pack("f64be", [0.0, -0.0]))
    _mutate_block(all_zero, "source_b_s", _pack("f64be", [-0.0, 0.0]))
    with pytest.raises(VerificationError, match="all numerical zero"):
        verify_envelope(
            all_zero.root,
            expected_manifest_sha256=all_zero.manifest_sha256,
        )

    nonconverged = _make_fixture(tmp_path / "nonconverged")
    nonconverged.manifest["source_solver"]["matvecs_s"] = 10
    _rewrite(nonconverged)
    with pytest.raises(VerificationError, match="source convergence is false"):
        verify_envelope(
            nonconverged.root,
            expected_manifest_sha256=nonconverged.manifest_sha256,
        )


def test_rejects_residual_charge_and_neutrality_mutations(tmp_path: Path) -> None:
    residual = _make_fixture(tmp_path / "residual")
    descriptor = next(
        item
        for item in residual.manifest["payload"]["arrays"]
        if item["name"] == "source_s_final"
    )
    start = descriptor["offset"]
    original_s = struct.unpack(">2d", residual.payload[start : start + 16])
    _mutate_block(
        residual,
        "source_s_final",
        _pack("f64be", [original_s[1], original_s[0]]),
    )
    with pytest.raises(VerificationError, match="residual ratio exceeds"):
        verify_envelope(
            residual.root,
            expected_manifest_sha256=residual.manifest_sha256,
        )

    charge = _make_fixture(tmp_path / "charge")
    _mutate_block(charge, "source_charge", _pack("f64be", [0.0, 0.0]))
    with pytest.raises(VerificationError, match="charge reconstruction"):
        verify_envelope(
            charge.root,
            expected_manifest_sha256=charge.manifest_sha256,
        )

    neutrality = _make_fixture(tmp_path / "neutrality")
    delta = 4.0e-12
    _mutate_block(
        neutrality,
        "source_charge",
        _pack("f64be", [-0.5 + delta, 0.5 + delta]),
    )
    with pytest.raises(VerificationError, match="neutral total-charge"):
        verify_envelope(
            neutrality.root,
            expected_manifest_sha256=neutrality.manifest_sha256,
        )


def test_rejects_indefinite_h_even_when_dense_kkt_is_solvable(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    _mutate_block(fixture, "eta", _pack("f64be", [0.1, 0.1]))
    with pytest.raises(VerificationError, match="Cholesky qualification failed"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def test_rejects_header_magic_reserved_count_truncation_and_trailing_bytes(
    tmp_path: Path,
) -> None:
    cases: list[Fixture] = []

    magic = _make_fixture(tmp_path / "magic")
    magic.payload[0:8] = b"BADMAGC\x00"
    _rewrite(magic)
    cases.append(magic)

    reserved = _make_fixture(tmp_path / "reserved")
    reserved.payload[12:16] = struct.pack(">I", 1)
    _rewrite(reserved)
    cases.append(reserved)

    version = _make_fixture(tmp_path / "version")
    version.payload[8:12] = struct.pack(">I", 3)
    _rewrite(version)
    cases.append(version)

    count = _make_fixture(tmp_path / "count")
    count.payload[16:24] = struct.pack(">Q", 3)
    _rewrite(count)
    cases.append(count)

    truncated = _make_fixture(tmp_path / "truncated")
    del truncated.payload[-1]
    _rewrite(truncated)
    cases.append(truncated)

    trailing = _make_fixture(tmp_path / "trailing")
    trailing.payload.extend(b"\x00")
    _rewrite(trailing)
    cases.append(trailing)

    patterns = [
        "magic",
        "reserved",
        "header version",
        "header counts",
        "payload length",
        "payload length",
    ]
    for fixture, pattern in zip(cases, patterns):
        with pytest.raises(VerificationError, match=pattern):
            verify_envelope(
                fixture.root,
                expected_manifest_sha256=fixture.manifest_sha256,
            )


def test_rejects_logical_pair_mismatch_and_matches_canonical_demand_hash(
    tmp_path: Path,
) -> None:
    fixture = _make_fixture(tmp_path / "valid")
    receipt = verify_envelope(
        fixture.root,
        expected_manifest_sha256=fixture.manifest_sha256,
    )
    expected_record = {
        "schema": "waferqeq.qeq-logical-demand-graph",
        "version": 2,
        "status": "development-candidate-unactivated",
        "evidence_eligible": False,
        "frame_manifest_sha256": fixture.manifest_sha256,
        "basis": "current-frame-distinct-nonself-endpoint-pairs",
        "future_frame_access": False,
        "placement_applied": False,
        "image_multiplicity_collapsed": True,
        "payload_fields": ["search_direction_s", "search_direction_t"],
        "payload_scalar": "binary32",
        "payload_words_per_source": 2,
        "demands": [
            {"source_atom_id": 10, "consumer_atom_ids": [20]},
            {"source_atom_id": 20, "consumer_atom_ids": [10]},
        ],
    }
    assert receipt["logical_demand_graph_sha256"] == _sha256(
        _canonical(expected_record)
    )
    assert receipt["checks"]["demand_source_count"] == 2
    assert receipt["checks"]["directed_relation_count"] == 2

    mismatch = _make_fixture(tmp_path / "mismatch")
    mismatch.manifest["counts"]["logical_pairs"] = 0
    _rewrite(mismatch)
    with pytest.raises(VerificationError, match="logical_pairs disagrees"):
        verify_envelope(
            mismatch.root,
            expected_manifest_sha256=mismatch.manifest_sha256,
        )


def test_frozen_dense_cap_cannot_be_expanded(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    with pytest.raises(VerificationError, match="refuses N=2"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
            max_dense_atoms=1,
        )
    with pytest.raises(VerificationError, match="cannot expand"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
            max_dense_atoms=257,
        )


def test_matrix_inf_norm_uses_positive_zero_left_fold_order() -> None:
    matrix = np.array([[1.0e16, 1.0, 1.0], [3.0, 4.0, 5.0]])
    expected = 0.0
    for value in matrix[0]:
        expected = float(expected + abs(float(value)))
    assert _matrix_inf_norm_rne(matrix, "test matrix") == expected


def test_rejects_symlink_envelope_member_when_platform_permits(
    tmp_path: Path,
) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    external = tmp_path / "external-manifest.json"
    external.write_bytes((fixture.root / "manifest.json").read_bytes())
    (fixture.root / "manifest.json").unlink()
    try:
        (fixture.root / "manifest.json").symlink_to(external)
    except OSError as exc:
        pytest.skip(f"symlink creation is unavailable on this platform: {exc}")
    with pytest.raises(VerificationError, match="symbolic link|escapes"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def test_rejects_huge_origin_translation_attack(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    origin = float(2**60)
    _mutate_block(fixture, "cell_origin", _pack("f64be", [origin, 0.0, 0.0]))
    _mutate_block(
        fixture,
        "cell_matrix",
        _pack(
            "f64be",
            [1000.0, 0.0, 0.0, 0.0, 1000.0, 0.0, 0.0, 0.0, 1000.0],
        ),
    )
    _mutate_block(
        fixture,
        "position_wrapped",
        _pack(
            "f64be",
            [origin + 256.0, 1.0, 1.0, origin + 512.0, 1.0, 1.0],
        ),
    )
    _mutate_block(
        fixture,
        "edge_displacement_source",
        _pack("f64be", [300.0, 0.0, 0.0]),
    )
    fixture.manifest["operator"]["cutoff_upper_f64be"] = _f64_hex(500.0)
    _rewrite(fixture)
    with pytest.raises(VerificationError, match="32u L1 bound"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def test_receipt_binds_runtime_rounding_and_verifier_source(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    receipt = verify_envelope(
        fixture.root,
        expected_manifest_sha256=fixture.manifest_sha256,
    )
    closure = receipt["runtime_closure"]
    verifier_source = Path("tools/verify_qeq_operator_v2.py").read_bytes()
    assert closure["verifier_source_sha256"] == _sha256(verifier_source)
    assert closure["normative_spec_sha256"] == _sha256(
        Path("docs/paper/C0_QEQ_OPERATOR_INTERCHANGE_V2_2026-07-26.md").read_bytes()
    )
    assert closure["normative_schema_sha256"] == _sha256(
        Path("docs/paper/schemas/qeq-operator-frame-v2.schema.json").read_bytes()
    )
    assert closure["rounding_probe"] == "binary64-rne-ties-to-even-pass-v1"
    assert closure["bounded_fixture_atom_cap"] == 256
    assert closure["python_version"]
    assert closure["numpy_version"]
    assert closure["platform"]


def test_complete_standard_basis_comparison_is_bitwise(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    original = verifier_module._sparse_action_rne

    def one_ulp_mutation(
        eta: np.ndarray,
        edges: list[tuple[int, int, tuple[int, int, int], float]],
        id_to_index: dict[int, int],
        vector: np.ndarray,
    ) -> np.ndarray:
        result = original(eta, edges, id_to_index, vector)
        if np.array_equal(vector, np.array([1.0, 0.0], dtype=np.float64)):
            result = result.copy()
            result[1] = np.nextafter(result[1], np.inf)
        return result

    monkeypatch.setattr(verifier_module, "_sparse_action_rne", one_ulp_mutation)
    with pytest.raises(VerificationError, match="operator bits disagree"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def test_rejects_obsolete_translation_dependent_geometry_discriminator(
    tmp_path: Path,
) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    fixture.manifest["operator"]["edge_displacement_check"] = (
        "componentwise-exact-rational-32u-l1-bound-v1"
    )
    _rewrite(fixture)
    with pytest.raises(VerificationError, match="edge_displacement_check"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def test_rejects_nonfinite_reference_arithmetic_intermediate(
    tmp_path: Path,
) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    _mutate_block(fixture, "eta", _pack("f64be", [1.0e308, 1.0e308]))
    _mutate_block(
        fixture,
        "source_s_final",
        _pack("f64be", [1.0e308, 1.0e308]),
    )
    with pytest.raises(VerificationError, match="nonfinite binary64 intermediate"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def test_rejects_excessive_solver_tolerance(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    fixture.manifest["source_solver"]["tolerance_f64be"] = _f64_hex(100.0)
    _rewrite(fixture)
    with pytest.raises(VerificationError, match="0 < tolerance"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def test_one_matvec_requires_bit_identical_start_and_final(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    fixture.manifest["source_solver"]["matvecs_s"] = 1
    _rewrite(fixture)
    with pytest.raises(VerificationError, match="matvecs_s=1"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


@pytest.mark.parametrize("t_raw", [[0.5, 0.5], [0.0, -0.0]])
def test_t_denominator_must_be_strictly_negative_and_safe(
    tmp_path: Path,
    t_raw: list[float],
) -> None:
    fixture = _make_fixture(tmp_path / f"frame-{_pack('f64be', t_raw).hex()}")
    _mutate_block(fixture, "source_t_final_raw", _pack("f64be", t_raw))
    with pytest.raises(VerificationError, match="strictly negative"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def test_rejects_nonperiodic_out_of_primary_cell_attack(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    _mutate_block(fixture, "periodic", bytes([0, 1, 1]))
    _mutate_block(
        fixture,
        "position_wrapped",
        _pack("f64be", [20.0, 1.0, 1.0, 21.0, 1.0, 1.0]),
    )
    with pytest.raises(VerificationError, match="not canonically inside"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def test_rejects_underresolved_huge_periodic_cell(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    width = 1.0e16
    _mutate_block(
        fixture,
        "cell_matrix",
        _pack(
            "f64be",
            [width, 0.0, 0.0, 0.0, width, 0.0, 0.0, 0.0, width],
        ),
    )
    _mutate_block(
        fixture,
        "position_wrapped",
        _pack(
            "f64be",
            [width - 2.0, 1.0, 1.0, 1.0, 1.0, 1.0],
        ),
    )
    _mutate_block(fixture, "edge_image", _pack("i32be", [1, 0, 0]))
    _mutate_block(
        fixture,
        "edge_displacement_source",
        _pack("f64be", [3.0, 0.0, 0.0]),
    )
    with pytest.raises(VerificationError, match="underresolved"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def test_rejects_synthetic_and_lammps_provenance_aliases(tmp_path: Path) -> None:
    synthetic_lammps = _make_fixture(tmp_path / "synthetic-lammps")
    synthetic_lammps.manifest["source"]["engine"] = "LAMMPS"
    _rewrite(synthetic_lammps)
    with pytest.raises(VerificationError, match="source.engine"):
        verify_envelope(
            synthetic_lammps.root,
            expected_manifest_sha256=synthetic_lammps.manifest_sha256,
        )

    synthetic_commit = _make_fixture(tmp_path / "synthetic-commit")
    synthetic_commit.manifest["source"]["engine_commit_sha1"] = "2" * 40
    _rewrite(synthetic_commit)
    with pytest.raises(VerificationError, match="all-zero commit sentinel"):
        verify_envelope(
            synthetic_commit.root,
            expected_manifest_sha256=synthetic_commit.manifest_sha256,
        )

    synthetic_zero_hash = _make_fixture(tmp_path / "synthetic-zero-hash")
    synthetic_zero_hash.manifest["source"]["raw_frame_sha256"] = "0" * 64
    _rewrite(synthetic_zero_hash)
    with pytest.raises(VerificationError, match="nonzero content binding"):
        verify_envelope(
            synthetic_zero_hash.root,
            expected_manifest_sha256=synthetic_zero_hash.manifest_sha256,
        )

    exporter_zero_commit = _make_fixture(tmp_path / "exporter-zero-commit")
    _set_lammps_source(
        exporter_zero_commit,
        authority="exporter-explicit-integer-v2",
        version=2,
    )
    exporter_zero_commit.manifest["source"]["engine_commit_sha1"] = "0" * 40
    _rewrite(exporter_zero_commit)
    with pytest.raises(VerificationError, match="nonzero engine commit"):
        verify_envelope(
            exporter_zero_commit.root,
            expected_manifest_sha256=exporter_zero_commit.manifest_sha256,
        )


def test_accepts_diagonal_only_m0_and_derives_empty_demand_graph(
    tmp_path: Path,
) -> None:
    fixture = _make_fixture(tmp_path / "frame", images=[])
    receipt = verify_envelope(
        fixture.root,
        expected_manifest_sha256=fixture.manifest_sha256,
    )
    expected_record = {
        "schema": "waferqeq.qeq-logical-demand-graph",
        "version": 2,
        "status": "development-candidate-unactivated",
        "evidence_eligible": False,
        "frame_manifest_sha256": fixture.manifest_sha256,
        "basis": "current-frame-distinct-nonself-endpoint-pairs",
        "future_frame_access": False,
        "placement_applied": False,
        "image_multiplicity_collapsed": True,
        "payload_fields": ["search_direction_s", "search_direction_t"],
        "payload_scalar": "binary32",
        "payload_words_per_source": 2,
        "demands": [],
    }
    assert receipt["checks"]["operator_entries"] == 0
    assert receipt["checks"]["logical_pairs"] == 0
    assert receipt["checks"]["demand_source_count"] == 0
    assert receipt["checks"]["directed_relation_count"] == 0
    assert receipt["logical_demand_graph_sha256"] == _sha256(
        _canonical(expected_record)
    )


def test_accepts_restricted_triclinic_multi_axis_image_and_rejects_box_logic(
    tmp_path: Path,
) -> None:
    fixture = _make_fixture(tmp_path / "frame", cutoff=7.5)
    _mutate_block(
        fixture,
        "cell_matrix",
        _pack(
            "f64be",
            [10.0, 0.0, 0.0, 2.0, 9.0, 0.0, 1.0, 1.5, 8.0],
        ),
    )
    _mutate_block(
        fixture,
        "position_wrapped",
        _pack("f64be", [10.4, 8.4, 6.4, 2.6, 2.1, 1.6]),
    )
    _mutate_block(fixture, "edge_image", _pack("i32be", [1, 1, 1]))
    _mutate_block(
        fixture,
        "edge_displacement_source",
        _pack("f64be", [5.2, 4.2, 3.2]),
    )
    receipt = verify_envelope(
        fixture.root,
        expected_manifest_sha256=fixture.manifest_sha256,
    )
    assert receipt["checks"]["operator_entries"] == 1

    _mutate_block(
        fixture,
        "edge_displacement_source",
        _pack("f64be", [2.2, 2.7, 3.2]),
    )
    with pytest.raises(VerificationError, match="32u L1 bound"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def test_scalar_rne_gaussian_elimination_pivots_and_fails_closed() -> None:
    tied_pivots = np.array([[1.0, 0.0], [-1.0, 2.0]], dtype=np.float64)
    assert _select_partial_pivot_lowest_row(tied_pivots, 0) == 0

    factor = _cholesky_rne(np.array([[4.0, 2.0], [2.0, 3.0]], dtype=np.float64))
    assert _f64_hex(float(factor[0, 0])) == "4000000000000000"
    assert _f64_hex(float(factor[1, 0])) == "3ff0000000000000"
    assert _f64_hex(float(factor[1, 1])) == "3ff6a09e667f3bcd"
    assert _f64_hex(float(factor[0, 1])) == "0000000000000000"

    matrix = np.array([[0.0, 2.0], [1.0, 3.0]], dtype=np.float64)
    augmented_rhs = np.array(
        [[4.0, 1.0, 0.0], [5.0, 0.0, 1.0]],
        dtype=np.float64,
    )
    solutions = _gaussian_elimination_rne(matrix, augmented_rhs)
    assert np.array_equal(solutions[:, 0], np.array([-1.0, 2.0]))
    assert np.array_equal(
        solutions[:, 1:],
        np.array([[-1.5, 1.0], [0.5, 0.0]]),
    )

    singular = np.array([[1.0, 2.0], [2.0, 4.0]], dtype=np.float64)
    with pytest.raises(VerificationError, match="singular pivot"):
        _gaussian_elimination_rne(singular, np.ones((2, 1), dtype=np.float64))


def test_independent_verifier_source_has_no_numpy_linalg_dependency() -> None:
    source = Path("tools/verify_qeq_operator_v2.py").read_text(encoding="utf-8")
    assert "np.linalg" not in source


def test_large_envelope_passes_without_false_dense_qualification(
    tmp_path: Path,
) -> None:
    fixture = _make_large_diagonal_fixture(tmp_path / "frame", 257)
    receipt = verify_envelope(
        fixture.root,
        expected_manifest_sha256=fixture.manifest_sha256,
    )
    checks = receipt["checks"]
    assert checks["atoms"] == 257
    assert checks["sparse_dense_checked"] is False
    assert checks["sparse_dense_basis_count"] == 0
    assert checks["positive_definite_when_checked"] is None
    assert checks["cholesky_checked"] is False
    assert checks["direct_dense_checked"] is False
    assert checks["bounded_direct_dense_qualified"] is False
    assert checks["scalable_numerical_qualified"] is False
    assert checks["spd_certified"] is False
    assert checks["kkt_inverse_certified"] is False
    assert checks["operator_interval_assembly_algorithm"] is None
    assert checks["kkt_condition_inf_upper"] is None
    assert checks["source_direct_charge_difference_inf_upper"] is None
    assert checks["interval_arithmetic_algorithm"] is None
    assert checks["spd_certificate_algorithm"] is None
    assert checks["kkt_inverse_certificate_algorithm"] is None
    for field in (
        "kkt_right_inverse_residual_inf_upper",
        "kkt_inverse_norm_inf_upper",
        "source_kkt_residual_inf_upper",
        "source_kkt_beta_upper",
        "direct_kkt_residual_inf_upper",
        "source_state_forward_error_inf_upper",
        "direct_state_forward_error_inf_upper",
        "source_charge_forward_error_inf_upper",
        "direct_agreement_allowance_inf_upper",
    ):
        assert checks[field] is None
    assert checks["cholesky_algorithm"] is None
    assert checks["kkt_direct_algorithm"] is None


def test_accepts_both_lammps_source_authority_branches(tmp_path: Path) -> None:
    exporter = _make_fixture(tmp_path / "exporter")
    _set_lammps_source(
        exporter,
        authority="exporter-explicit-integer-v2",
        version=2,
    )
    exporter_receipt = verify_envelope(
        exporter.root,
        expected_manifest_sha256=exporter.manifest_sha256,
    )
    assert exporter_receipt["source_reconstruction_verified"] is False
    assert exporter_receipt["evidence_eligible"] is False

    diagnostic = _make_fixture(tmp_path / "diagnostic")
    _set_lammps_source(
        diagnostic,
        authority="displacement-derived-v1-diagnostic",
        version=1,
    )
    diagnostic_receipt = verify_envelope(
        diagnostic.root,
        expected_manifest_sha256=diagnostic.manifest_sha256,
    )
    assert diagnostic_receipt["source_reconstruction_verified"] is False
    assert diagnostic_receipt["evidence_eligible"] is False


@pytest.mark.parametrize(
    ("authority", "version", "incorrect_claim"),
    [
        ("synthetic-explicit-integer-v2", 2, False),
        ("exporter-explicit-integer-v2", 2, False),
        ("displacement-derived-v1-diagnostic", 1, True),
    ],
)
def test_rejects_authority_exact_representation_claim_mismatch(
    tmp_path: Path,
    authority: str,
    version: int,
    incorrect_claim: bool,
) -> None:
    fixture = _make_fixture(tmp_path / authority)
    if authority != "synthetic-explicit-integer-v2":
        _set_lammps_source(fixture, authority=authority, version=version)
    fixture.manifest["claim_boundary"]["source_exact_representation_candidate"] = (
        incorrect_claim
    )
    _rewrite(fixture)
    with pytest.raises(
        VerificationError,
        match="source_exact_representation_candidate",
    ):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def test_unhashable_image_authority_fails_closed_in_api_and_cli(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    fixture.manifest["source"]["image_authority"] = []
    _rewrite(fixture)
    with pytest.raises(VerificationError, match="image_authority must be a string"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )

    exit_code = main(
        [
            str(fixture.root),
            "--expected-manifest-sha256",
            fixture.manifest_sha256,
        ]
    )
    assert exit_code == 1
    stderr = capsys.readouterr().err
    assert "FAIL: source.image_authority must be a string" in stderr
    assert "Traceback" not in stderr


def test_rejects_symlinked_envelope_directory_when_platform_permits(
    tmp_path: Path,
) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    linked_root = tmp_path / "linked-frame"
    try:
        linked_root.symlink_to(fixture.root, target_is_directory=True)
    except (NotImplementedError, OSError) as exc:
        pytest.skip(f"directory symlink creation is unavailable: {exc}")
    with pytest.raises(
        VerificationError, match="directory must not be a symbolic link"
    ):
        verify_envelope(
            linked_root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def test_producer_envelope_and_demand_graph_interoperate_black_box(
    tmp_path: Path,
) -> None:
    independent_seed = _make_fixture(tmp_path / "independent-seed")
    manifest_bytes = (independent_seed.root / "manifest.json").read_bytes()
    payload_bytes = (independent_seed.root / "payload.bin").read_bytes()
    frame = parse_qeq_operator_frame_v2(
        manifest_bytes,
        payload_bytes,
        expected_manifest_sha256=independent_seed.manifest_sha256,
    )
    encoded = encode_qeq_operator_frame_v2(frame)

    producer_root = tmp_path / "producer-envelope"
    producer_root.mkdir()
    (producer_root / "manifest.json").write_bytes(encoded.manifest_bytes)
    (producer_root / "payload.bin").write_bytes(encoded.payload_bytes)
    receipt = verify_envelope(
        producer_root,
        expected_manifest_sha256=encoded.manifest_sha256,
    )

    producer_graph = derive_logical_demand_graph_v2(frame)
    assert encoded.manifest_bytes == manifest_bytes
    assert encoded.payload_bytes == payload_bytes
    assert receipt["logical_demand_graph_sha256"] == producer_graph.sha256
    assert receipt["logical_demand_graph_sha256"] == _sha256(
        producer_graph.canonical_bytes
    )
    assert receipt["checks"]["demand_source_count"] == len(producer_graph.demands)
    assert receipt["checks"]["directed_relation_count"] == sum(
        len(consumers) for _, consumers in producer_graph.demands
    )


def test_interval_ldlt_certificate_rejects_scalar_rne_false_positive() -> None:
    matrix = np.array(
        [
            [1.581660597569691e-06, 0.0014431719083032764],
            [0.0014431719083032764, 1.3168091562222473],
        ],
        dtype=np.float64,
    )
    factor = _cholesky_rne(matrix)
    assert _f64_hex(float(factor[1, 1])) == "3e50000000000000"
    with pytest.raises(VerificationError, match="positive pivot"):
        _outward_interval_ldlt_spd_certificate(matrix)
    nonsymmetric = [
        [(2.0, 2.0), (0.5, 0.5)],
        [(0.25, 0.25), (2.0, 2.0)],
    ]
    with pytest.raises(VerificationError, match="endpoint-wise symmetric"):
        _outward_interval_ldlt_spd_certificate(nonsymmetric)


def test_neumann_certificate_rejects_large_right_inverse_residual() -> None:
    h = np.array(
        [
            [
                5.999728513458548,
                0.33169722351183795,
                4.297929273709058,
                1.239099669904532,
                1.7388493296570111,
            ],
            [
                0.33169722351183795,
                0.018338004434477306,
                0.23761261926129223,
                0.06850408634987443,
                0.09613293225832495,
            ],
            [
                4.297929273709058,
                0.23761261926129223,
                3.0788386508437133,
                0.8876339541663685,
                1.2456316014529405,
            ],
            [
                1.239099669904532,
                0.06850408634987443,
                0.8876339541663685,
                0.25590624450979643,
                0.35911752099424477,
            ],
            [
                1.7388493296570111,
                0.09613293225832495,
                1.2456316014529405,
                0.35911752099424477,
                0.5039556347368263,
            ],
        ],
        dtype=np.float64,
    )
    kkt = np.zeros((6, 6), dtype=np.float64)
    kkt[:5, :5] = h
    kkt[:5, 5] = 1.0
    kkt[5, :5] = 1.0
    inverse = _gaussian_elimination_rne(kkt, np.eye(6, dtype=np.float64))
    with pytest.raises(VerificationError, match="cannot certify KKT inverse"):
        _outward_neumann_inverse_certificate(kkt, inverse)


def test_full_envelope_rejects_scalar_rne_false_spd_pass(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    _mutate_block(fixture, "chi", _pack("f64be", [1.0, 1.0]))
    _mutate_block(
        fixture,
        "eta",
        _pack("f64be", [0.6513720075790181, 1.3570804246368409]),
    )
    _mutate_block(fixture, "source_b_s", _pack("f64be", [-1.0, -1.0]))
    hostile_solution = [-3993838446500289.0, 2766955954249617.0]
    _mutate_block(
        fixture,
        "source_s_final",
        _pack("f64be", hostile_solution),
    )
    _mutate_block(
        fixture,
        "source_t_final_raw",
        _pack("f64be", hostile_solution),
    )
    _mutate_block(fixture, "source_charge", _pack("f64be", [0.0, 0.0]))
    _mutate_block(
        fixture,
        "edge_weight",
        _pack("f64be", [0.9401937037876213]),
    )
    fixture.manifest["dual_rhs"]["source_u_f64be"] = _f64_hex(1.0)
    _rewrite(fixture)

    with monkeypatch.context() as context:
        context.setattr(
            verifier_module,
            "_outward_interval_ldlt_spd_certificate",
            lambda _matrix: None,
        )
        unsafe_receipt = verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )
    assert unsafe_receipt["checks"]["bounded_direct_dense_qualified"] is True

    with pytest.raises(VerificationError, match="positive pivot"):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def _assert_fraction_interval_contains(
    interval: tuple[float, float],
    exact_lower: Fraction,
    exact_upper: Fraction,
) -> None:
    assert Fraction.from_float(interval[0]) <= exact_lower
    assert Fraction.from_float(interval[1]) >= exact_upper


def test_outward_scalar_interval_primitives_contain_exact_dyadic_results() -> None:
    minimum_subnormal = float.fromhex("0x0.0000000000001p-1022")
    values = [
        0.0,
        -0.0,
        minimum_subnormal,
        -minimum_subnormal,
        float.fromhex("0x1.0000000000000p-1022"),
        -float.fromhex("0x1.0000000000000p-1022"),
        1.0,
        -1.0,
        1.0e-300,
        -1.0e-300,
        1.0e100,
        -1.0e100,
    ]
    for left in values:
        for right in values:
            left_exact = Fraction.from_float(left)
            right_exact = Fraction.from_float(right)
            _assert_fraction_interval_contains(
                _interval_add((left, left), (right, right), "oracle add"),
                left_exact + right_exact,
                left_exact + right_exact,
            )
            _assert_fraction_interval_contains(
                _interval_subtract(
                    (left, left),
                    (right, right),
                    "oracle subtract",
                ),
                left_exact - right_exact,
                left_exact - right_exact,
            )
            _assert_fraction_interval_contains(
                _interval_multiply(
                    (left, left),
                    (right, right),
                    "oracle multiply",
                ),
                left_exact * right_exact,
                left_exact * right_exact,
            )
            if right != 0.0:
                quotient = left_exact / right_exact
                try:
                    quotient_interval = _interval_divide(
                        (left, left),
                        (right, right),
                        "oracle divide",
                    )
                except VerificationError:
                    maximum_exact = Fraction.from_float(
                        float.fromhex("0x1.fffffffffffffp+1023")
                    )
                    assert abs(quotient) >= maximum_exact
                else:
                    _assert_fraction_interval_contains(
                        quotient_interval,
                        quotient,
                        quotient,
                    )


def test_outward_four_corner_intervals_match_fraction_oracle() -> None:
    rng = np.random.default_rng(20260726)
    interval_cases = [
        ((-3.0, -1.0), (2.0, 5.0)),
        ((-4.0, 6.0), (-7.0, -0.5)),
        ((-4.0, 6.0), (0.5, 7.0)),
        ((-1.0e100, -1.0e99), (1.0e-100, 2.0e-100)),
    ]
    for _ in range(64):
        left = tuple(sorted(float(value) for value in rng.uniform(-100.0, 100.0, 2)))
        magnitude = sorted(float(value) for value in rng.uniform(0.25, 10.0, 2))
        if int(rng.integers(0, 2)) == 0:
            right = (magnitude[0], magnitude[1])
        else:
            right = (-magnitude[1], -magnitude[0])
        interval_cases.append((left, right))

    for left, right in interval_cases:
        left_fraction = tuple(Fraction.from_float(value) for value in left)
        right_fraction = tuple(Fraction.from_float(value) for value in right)
        addition = (
            left_fraction[0] + right_fraction[0],
            left_fraction[1] + right_fraction[1],
        )
        subtraction = (
            left_fraction[0] - right_fraction[1],
            left_fraction[1] - right_fraction[0],
        )
        products = [
            left_value * right_value
            for left_value in left_fraction
            for right_value in right_fraction
        ]
        quotients = [
            left_value / right_value
            for left_value in left_fraction
            for right_value in right_fraction
        ]
        _assert_fraction_interval_contains(
            _interval_add(left, right, "interval oracle add"),
            addition[0],
            addition[1],
        )
        _assert_fraction_interval_contains(
            _interval_subtract(left, right, "interval oracle subtract"),
            subtraction[0],
            subtraction[1],
        )
        _assert_fraction_interval_contains(
            _interval_multiply(left, right, "interval oracle multiply"),
            min(products),
            max(products),
        )
        _assert_fraction_interval_contains(
            _interval_divide(left, right, "interval oracle divide"),
            min(quotients),
            max(quotients),
        )

    with pytest.raises(VerificationError, match="contains zero"):
        _interval_divide((-1.0, 2.0), (-0.5, 0.5), "zero-crossing denominator")


def test_outward_row_and_dot_bounds_contain_fraction_oracle() -> None:
    minimum_subnormal = float.fromhex("0x0.0000000000001p-1022")
    matrix = np.array(
        [
            [1.0e16, 1.0, -1.0e16],
            [-0.0, minimum_subnormal, -minimum_subnormal],
            [-3.5, 2.25, 7.0],
        ],
        dtype=np.float64,
    )
    solution = np.array([1.0, 1.0, 1.0], dtype=np.float64)
    rhs = np.array([1.0, 0.0, -4.0], dtype=np.float64)

    lower, upper = _outward_matrix_inf_norm_bounds(matrix, "row oracle")
    exact_matrix_norm = max(
        sum(
            (abs(Fraction.from_float(float(value))) for value in row),
            Fraction(0),
        )
        for row in matrix
    )
    assert Fraction.from_float(lower) <= exact_matrix_norm
    assert Fraction.from_float(upper) >= exact_matrix_norm

    residual_upper = _outward_linear_residual_inf_upper(
        matrix,
        solution,
        rhs,
        "dot oracle",
    )
    exact_residual_norm = max(
        abs(
            sum(
                (
                    Fraction.from_float(float(coefficient))
                    * Fraction.from_float(float(state))
                    for coefficient, state in zip(row, solution)
                ),
                Fraction(0),
            )
            - Fraction.from_float(float(target))
        )
        for row, target in zip(matrix, rhs)
    )
    assert Fraction.from_float(residual_upper) >= exact_residual_norm

    maximum = float.fromhex("0x1.fffffffffffffp+1023")
    with pytest.raises(VerificationError, match="nonfinite"):
        _interval_add((maximum, maximum), (0.0, 0.0), "overflow add")
    with pytest.raises(VerificationError, match="nonfinite"):
        _interval_multiply((maximum, maximum), (1.0, 1.0), "overflow multiply")


def test_exact_operator_interval_encloses_opposite_determinant_multi_image_sum(
    tmp_path: Path,
) -> None:
    eta = np.array(
        [1.0000000000000002, 0.9999999999999999],
        dtype=np.float64,
    )
    second_weight = 2.0**-54
    edges = [
        (10, 20, (-1, 0, 0), 1.0),
        (10, 20, (0, 0, 0), second_weight),
    ]
    interval_h = _assemble_exact_operator_interval(
        2,
        eta,
        edges,
        {10: 0, 20: 1},
    )
    exact_weight = Fraction(1) + Fraction.from_float(second_weight)
    assert Fraction.from_float(interval_h[0][1][0]) <= exact_weight
    assert Fraction.from_float(interval_h[0][1][1]) >= exact_weight
    point_determinant = Fraction.from_float(float(eta[0])) * Fraction.from_float(
        float(eta[1])
    ) - Fraction(1)
    exact_determinant = (
        Fraction.from_float(float(eta[0])) * Fraction.from_float(float(eta[1]))
        - exact_weight * exact_weight
    )
    assert point_determinant > 0
    assert exact_determinant == Fraction(
        -9,
        324518553658426726783156020576256,
    )
    with pytest.raises(VerificationError, match="positive pivot"):
        _outward_interval_ldlt_spd_certificate(interval_h)

    fixture = _make_fixture(
        tmp_path / "frame",
        images=[(-1, 0, 0), (0, 0, 0)],
        cell_width=12.0,
        positions_x=(3.0, 9.0),
        cutoff=10.0,
    )
    _mutate_block(fixture, "periodic", _pack("u8", [1, 0, 0]))
    _mutate_block(fixture, "atomic_number", _pack("u16be", [1, 1]))
    _mutate_block(fixture, "chi", _pack("f64be", [1.0, 1.0]))
    _mutate_block(fixture, "eta", _pack("f64be", eta.tolist()))
    _mutate_block(fixture, "source_b_s", _pack("f64be", [-1.0, -1.0]))
    hostile_solution = [1.0, -2.0]
    for name in (
        "source_s_start",
        "source_t_start_raw",
        "source_s_final",
        "source_t_final_raw",
    ):
        _mutate_block(fixture, name, _pack("f64be", hostile_solution))
    _mutate_block(fixture, "source_charge", _pack("f64be", [0.0, 0.0]))
    _mutate_block(
        fixture,
        "edge_weight",
        _pack("f64be", [1.0, second_weight]),
    )
    fixture.manifest["dual_rhs"]["source_u_f64be"] = _f64_hex(1.0)
    fixture.manifest["source_solver"]["tolerance_f64be"] = _f64_hex(1.0e-8)
    fixture.manifest["source_solver"]["history_depth"] = 4
    fixture.manifest["source_solver"]["matvecs_s"] = 1
    fixture.manifest["source_solver"]["matvecs_t"] = 1
    _rewrite(fixture)

    with pytest.raises(
        VerificationError,
        match="Cholesky qualification failed|positive pivot",
    ):
        verify_envelope(
            fixture.root,
            expected_manifest_sha256=fixture.manifest_sha256,
        )


def test_all_certificate_consumers_receive_interval_operator(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _make_fixture(tmp_path / "frame")
    captured_h: list[Any] = []
    captured_kkt: list[Any] = []
    captured_norm_matrices: list[Any] = []
    captured_residual_matrices: list[Any] = []
    original_ldlt = verifier_module._outward_interval_ldlt_spd_certificate
    original_neumann = verifier_module._outward_neumann_inverse_certificate
    original_norm = verifier_module._outward_matrix_inf_norm_bounds
    original_residual = verifier_module._outward_linear_residual_inf_upper

    def capture_ldlt(matrix: Any) -> None:
        captured_h.append(matrix)
        original_ldlt(matrix)

    def capture_neumann(
        matrix: Any,
        inverse: np.ndarray,
    ) -> tuple[float, float, float]:
        captured_kkt.append(matrix)
        return original_neumann(matrix, inverse)

    def capture_norm(matrix: Any, label: str) -> tuple[float, float]:
        captured_norm_matrices.append(matrix)
        return original_norm(matrix, label)

    def capture_residual(
        matrix: Any,
        solution: np.ndarray,
        right_hand_side: np.ndarray,
        label: str,
    ) -> float:
        captured_residual_matrices.append(matrix)
        return original_residual(matrix, solution, right_hand_side, label)

    monkeypatch.setattr(
        verifier_module,
        "_outward_interval_ldlt_spd_certificate",
        capture_ldlt,
    )
    monkeypatch.setattr(
        verifier_module,
        "_outward_neumann_inverse_certificate",
        capture_neumann,
    )
    monkeypatch.setattr(
        verifier_module,
        "_outward_matrix_inf_norm_bounds",
        capture_norm,
    )
    monkeypatch.setattr(
        verifier_module,
        "_outward_linear_residual_inf_upper",
        capture_residual,
    )
    receipt = verify_envelope(
        fixture.root,
        expected_manifest_sha256=fixture.manifest_sha256,
    )
    assert receipt["checks"]["bounded_direct_dense_qualified"] is True
    assert captured_h and captured_kkt
    assert isinstance(captured_h[0][0][1], tuple)
    assert captured_kkt[0][0][1] == captured_h[0][0][1]
    assert any(matrix is captured_kkt[0] for matrix in captured_norm_matrices)
    assert len(captured_residual_matrices) == 2
    assert all(matrix is captured_kkt[0] for matrix in captured_residual_matrices)
