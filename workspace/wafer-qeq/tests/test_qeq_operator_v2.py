from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
import hashlib
import json
import struct
from typing import Any

import numpy as np
import pytest

import tools.verify_qeq_operator_v2 as independent_verifier
import waferqeq_interchange.qeq_operator_v2 as qop
from waferqeq_interchange.qeq_operator_v2 import (
    DENSE_QUALIFICATION_MAX_ATOMS,
    EncodedQEqOperatorFrameV2,
    FrameIdentityV2,
    LogicalDemandGraphV2,
    QEqOperatorFrameV2,
    QEqOperatorV2Error,
    SourceBindingV2,
    apply_operator_f64,
    derive_logical_demand_graph_v2,
    encode_logical_demand_graph_v2,
    encode_qeq_operator_frame_v2,
    parse_qeq_operator_frame_v2,
    source_rhs_f64,
    verify_source_solution_v2,
    wafer_initial_auxiliary_f64,
    wafer_rhs_f64,
    wafer_source_auxiliary_f64,
)


def _sha256(label: str) -> str:
    return hashlib.sha256(label.encode("ascii")).hexdigest()


def _source(
    authority: str = "synthetic-explicit-integer-v2",
) -> SourceBindingV2:
    synthetic = authority == "synthetic-explicit-integer-v2"
    diagnostic = authority == "displacement-derived-v1-diagnostic"
    return SourceBindingV2(
        engine_commit_sha1="0" * 40 if synthetic else "1" * 40,
        source_format_version=1 if diagnostic else 2,
        raw_frame_sha256=_sha256("raw-frame"),
        producer_source_closure_sha256=_sha256("producer-closure"),
        upstream_input_manifest_sha256=_sha256("input-manifest"),
        acquisition_protocol_sha256=_sha256("protocol"),
        image_authority=authority,
    )


def _base_arguments() -> dict[str, Any]:
    smallest_subnormal = np.nextafter(np.float64(0.0), np.float64(1.0))
    return {
        "identity": FrameIdentityV2("synthetic-group", "frame-000000", 0, 0),
        "source": _source(),
        "cell_origin": np.array([-0.0, 0.0, 0.0]),
        "cell_matrix": np.diag([12.0, 12.0, 12.0]),
        "periodic": np.array([1, 1, 1], dtype=np.uint8),
        "atom_id": np.array([1, 2], dtype=np.uint64),
        "atom_type": np.array([1, 1], dtype=np.uint32),
        "atomic_number": np.array([1, 1], dtype=np.uint16),
        "position_wrapped": np.array([[1.0, 1.0, 1.0], [7.0, 1.0, 1.0]]),
        "chi": np.array([5.0, 5.0]),
        "eta": np.array([4.0, 4.0]),
        "gamma": np.array([smallest_subnormal, smallest_subnormal]),
        "source_b_s": np.array([-5.0, -5.0]),
        "source_b_t_raw": np.array([-1.0, -1.0]),
        "source_s_start": np.array([-1.0, -1.0]),
        "source_t_start_raw": np.array([-0.2, -0.2]),
        "source_s_final": np.array([-1.0, -1.0]),
        "source_t_final_raw": np.array([-0.2, -0.2]),
        "source_charge": np.array([0.0, -0.0]),
        "edge_lo_id": np.array([1, 1], dtype=np.uint64),
        "edge_hi_id": np.array([2, 2], dtype=np.uint64),
        "edge_image": np.array([[-1, 0, 0], [0, 0, 0]], dtype=np.int32),
        "edge_displacement_source": np.array([[-6.0, -0.0, 0.0], [6.0, 0.0, -0.0]]),
        "edge_weight": np.array([0.5, 0.5]),
        "cutoff_lower": 0.0,
        "cutoff_upper": 10.0,
        "source_u": 5.0,
        "solver_tolerance": 1.0e-8,
        "max_iterations": 10,
        "history_depth": 4,
        "matvecs_s": 1,
        "matvecs_t": 1,
    }


def _frame(**overrides: Any) -> QEqOperatorFrameV2:
    arguments = _base_arguments()
    arguments.update(overrides)
    return QEqOperatorFrameV2(**arguments)


def _manifest(encoded: EncodedQEqOperatorFrameV2) -> dict[str, Any]:
    return json.loads(encoded.manifest_bytes)


def _bits(values: np.ndarray[Any]) -> np.ndarray[Any]:
    return np.asarray(values, dtype=np.float64).view(np.uint64)


def test_encoded_envelope_dataclass_is_output_only() -> None:
    with pytest.raises(QEqOperatorV2Error, match="output-only"):
        EncodedQEqOperatorFrameV2(
            manifest_bytes=b"garbage",
            payload_bytes=b"x",
            manifest_sha256=hashlib.sha256(b"garbage").hexdigest(),
            payload_sha256=hashlib.sha256(b"x").hexdigest(),
        )


def test_canonical_round_trip_layout_hashes_and_bit_preservation() -> None:
    frame = _frame()
    encoded = encode_qeq_operator_frame_v2(frame)
    manifest = _manifest(encoded)

    assert len(encoded.payload_bytes) == 131 + 118 * 2 + 60 * 2
    assert encoded.payload_bytes[:8] == b"WQEQOP2\0"
    assert struct.unpack(">IIQQ", encoded.payload_bytes[8:32]) == (2, 0, 2, 2)
    assert encoded.manifest_bytes == json.dumps(
        manifest,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")
    assert not encoded.manifest_bytes.endswith(b"\n")
    assert encoded.manifest_sha256 == hashlib.sha256(encoded.manifest_bytes).hexdigest()
    assert encoded.payload_sha256 == hashlib.sha256(encoded.payload_bytes).hexdigest()

    arrays = manifest["payload"]["arrays"]
    assert [descriptor["name"] for descriptor in arrays][5] == "atomic_number"
    assert [descriptor["shape"] for descriptor in arrays][3:7] == [
        ["N"],
        ["N"],
        ["N"],
        ["N", 3],
    ]
    assert arrays[17]["shape"] == ["M"]
    assert arrays[19]["shape"] == ["M", 3]
    assert arrays[-1]["offset"] + arrays[-1]["nbytes"] == len(encoded.payload_bytes)
    for descriptor in arrays:
        begin = descriptor["offset"]
        end = begin + descriptor["nbytes"]
        assert (
            descriptor["sha256"]
            == hashlib.sha256(encoded.payload_bytes[begin:end]).hexdigest()
        )

    parsed = parse_qeq_operator_frame_v2(
        encoded.manifest_bytes,
        encoded.payload_bytes,
        expected_manifest_sha256=encoded.manifest_sha256,
    )
    assert np.array_equal(_bits(parsed.cell_origin), _bits(frame.cell_origin))
    assert np.array_equal(_bits(parsed.gamma), _bits(frame.gamma))
    assert np.array_equal(_bits(parsed.source_charge), _bits(frame.source_charge))
    assert np.array_equal(
        _bits(parsed.edge_displacement_source),
        _bits(frame.edge_displacement_source),
    )
    assert encode_qeq_operator_frame_v2(parsed) == encoded


def test_sparse_action_sign_bit_apis_and_bytes_backed_immutability() -> None:
    frame = _frame()
    np.testing.assert_array_equal(apply_operator_f64(frame, [2.0, 3.0]), [11.0, 14.0])
    np.testing.assert_array_equal(
        apply_operator_f64(frame, [[2.0, -1.0], [3.0, 4.0]]),
        [[11.0, 0.0], [14.0, 15.0]],
    )
    np.testing.assert_array_equal(source_rhs_f64(frame), [[-5.0, -1.0]] * 2)
    np.testing.assert_array_equal(wafer_rhs_f64(frame), [[-5.0, 1.0]] * 2)
    np.testing.assert_array_equal(wafer_initial_auxiliary_f64(frame), [[-1.0, 0.2]] * 2)
    np.testing.assert_array_equal(wafer_source_auxiliary_f64(frame), [[-1.0, 0.2]] * 2)
    assert np.array_equal(
        _bits(wafer_source_auxiliary_f64(frame)[:, 1]),
        _bits(frame.source_t_final_raw) ^ np.uint64(1 << 63),
    )

    for array in (
        frame.chi,
        frame.atom_id,
        frame.edge_image,
        source_rhs_f64(frame),
        wafer_rhs_f64(frame),
        wafer_initial_auxiliary_f64(frame),
        wafer_source_auxiliary_f64(frame),
    ):
        assert not array.flags.writeable
        with pytest.raises(ValueError):
            array.flags.writeable = True


def test_numerical_report_uses_frozen_scalar_algorithms_and_claim_boundary() -> None:
    report = verify_source_solution_v2(_frame())
    assert report.envelope_numerically_conformant
    assert report.bounded_direct_dense_qualified
    assert not report.scalable_numerical_qualified
    assert report.failure_reasons == ()
    assert report.source_u_recomputed == 5.0
    assert report.source_rho_s == 0.0
    assert report.source_rho_t_raw == 0.0
    assert report.charge_reconstruction_max_abs_error == 0.0
    assert report.neutrality_abs_error == 0.0
    assert report.kkt_backward_error == 0.0
    assert report.direct_charge_max_abs_error == 0.0
    assert report.sparse_dense_checked is True
    assert report.dense_reference_checked is True
    assert report.positive_definite_when_checked is True
    assert report.cholesky_algorithm == "scalar-rne-cholesky-unpivoted-canonical-v1"
    assert (
        report.direct_algorithm
        == "scalar-rne-gaussian-partial-pivot-low-row-tie-augmented-v1"
    )
    assert (
        report.interval_arithmetic_algorithm
        == "binary64-nextafter-outward-scalar-interval-v1"
    )
    assert (
        report.operator_interval_assembly_algorithm
        == "binary64-outward-interval-qeq-assembly-distinct-image-v1"
    )
    assert (
        report.spd_certificate_algorithm
        == "binary64-outward-interval-ldlt-positive-pivot-v1"
    )
    assert (
        report.kkt_inverse_certificate_algorithm
        == "binary64-outward-neumann-right-inverse-inf-v1"
    )
    assert report.spd_certified
    assert report.kkt_inverse_certified
    assert report.kkt_right_inverse_residual_inf_upper is not None
    assert report.kkt_right_inverse_residual_inf_upper < 1.0
    assert report.kkt_inverse_norm_inf_upper is not None
    assert report.kkt_condition_inf_upper is not None
    assert report.direct_inverse_candidate_norm_product_replay is not None
    assert (
        report.kkt_condition_inf_upper
        >= report.direct_inverse_candidate_norm_product_replay
    )
    assert report.source_kkt_residual_inf_upper is not None
    assert report.source_kkt_beta_upper is not None
    assert report.direct_kkt_residual_inf_upper is not None
    assert report.source_state_forward_error_inf_upper is not None
    assert report.direct_state_forward_error_inf_upper is not None
    assert report.source_direct_charge_difference_inf_upper is not None
    assert report.source_charge_forward_error_inf_upper is not None
    assert report.direct_agreement_allowance_inf_upper is not None
    assert (
        report.direct_state_forward_error_inf_upper
        <= report.direct_agreement_allowance_inf_upper
    )
    assert (
        report.source_charge_forward_error_inf_upper
        <= report.direct_agreement_allowance_inf_upper
    )
    assert not report.matvec_count_history_reconstruction_verified
    assert not report.source_reconstruction_verified
    assert not report.evidence_eligible
    with pytest.raises(QEqOperatorV2Error, match="claim boundary"):
        replace(report, evidence_eligible=True)


@pytest.mark.parametrize(
    ("authority", "engine", "source_format", "style", "version"),
    [
        (
            "synthetic-explicit-integer-v2",
            "SYNTHETIC",
            "WAFERQEQ_SYNTHETIC_QEQ_SYSTEM",
            "synthetic-qeq/reaxff-contract",
            2,
        ),
        (
            "exporter-explicit-integer-v2",
            "LAMMPS",
            "WAFERQEQ_QEQ_SYSTEM",
            "qeq/reaxff",
            2,
        ),
        (
            "displacement-derived-v1-diagnostic",
            "LAMMPS",
            "WAFERQEQ_QEQ_SYSTEM",
            "qeq/reaxff",
            1,
        ),
    ],
)
def test_all_three_source_provenance_branches_round_trip(
    authority: str,
    engine: str,
    source_format: str,
    style: str,
    version: int,
) -> None:
    frame = _frame(source=_source(authority))
    encoded = encode_qeq_operator_frame_v2(frame)
    source = _manifest(encoded)["source"]
    assert source["engine"] == engine
    assert source["source_format"] == source_format
    assert source["qeq_style"] == style
    assert source["source_format_version"] == version
    assert "producer_source_closure_sha256" in source
    assert "exporter_source_closure_sha256" not in source
    claim = _manifest(encoded)["claim_boundary"]
    expected_candidate = authority != "displacement-derived-v1-diagnostic"
    assert claim["source_exact_representation_candidate"] is expected_candidate
    mutated = _manifest(encoded)
    mutated["claim_boundary"][
        "source_exact_representation_candidate"
    ] = not expected_candidate
    mutated_bytes = json.dumps(mutated, sort_keys=True, separators=(",", ":")).encode(
        "ascii"
    )
    with pytest.raises(QEqOperatorV2Error):
        parse_qeq_operator_frame_v2(mutated_bytes, encoded.payload_bytes)
    parsed = parse_qeq_operator_frame_v2(encoded.manifest_bytes, encoded.payload_bytes)
    assert parsed.source.image_authority == authority


def test_demand_graph_collapses_images_only_after_operator_validation() -> None:
    frame = _frame()
    graph = derive_logical_demand_graph_v2(frame)
    assert graph.demands == ((1, (2,)), (2, (1,)))
    record = json.loads(encode_logical_demand_graph_v2(graph))
    assert record == {
        "schema": "waferqeq.qeq-logical-demand-graph",
        "version": 2,
        "status": "development-candidate-unactivated",
        "evidence_eligible": False,
        "frame_manifest_sha256": graph.frame_manifest_sha256,
        "basis": "current-frame-distinct-nonself-endpoint-pairs",
        "future_frame_access": False,
        "placement_applied": False,
        "image_multiplicity_collapsed": True,
        "payload_fields": ["search_direction_s", "search_direction_t"],
        "payload_scalar": "binary32",
        "payload_words_per_source": 2,
        "demands": [
            {"source_atom_id": 1, "consumer_atom_ids": [2]},
            {"source_atom_id": 2, "consumer_atom_ids": [1]},
        ],
    }

    for forged in (
        (),
        ((1, (2,)),),
        ((1, (2, 3)), (2, (1,)), (3, (1,))),
    ):
        with pytest.raises(QEqOperatorV2Error):
            LogicalDemandGraphV2(
                frame=frame,
                frame_manifest_sha256=graph.frame_manifest_sha256,
                demands=forged,
            )
    with pytest.raises(QEqOperatorV2Error, match="binding"):
        LogicalDemandGraphV2(
            frame=frame,
            frame_manifest_sha256="f" * 64,
            demands=graph.demands,
        )


def test_zero_edge_frame_has_empty_hashed_blocks_and_empty_demand_graph() -> None:
    frame = _frame(
        eta=[5.0, 5.0],
        edge_lo_id=np.array([], dtype=np.uint64),
        edge_hi_id=np.array([], dtype=np.uint64),
        edge_image=np.empty((0, 3), dtype=np.int32),
        edge_displacement_source=np.empty((0, 3), dtype=np.float64),
        edge_weight=np.array([], dtype=np.float64),
    )
    encoded = encode_qeq_operator_frame_v2(frame)
    manifest = _manifest(encoded)
    assert len(encoded.payload_bytes) == 131 + 118 * 2
    assert manifest["counts"]["operator_entries"] == 0
    assert manifest["counts"]["logical_pairs"] == 0
    empty_hash = hashlib.sha256(b"").hexdigest()
    for descriptor in manifest["payload"]["arrays"][17:]:
        assert descriptor["nbytes"] == 0
        assert descriptor["sha256"] == empty_hash
    graph = derive_logical_demand_graph_v2(frame)
    assert graph.demands == ()
    assert json.loads(encode_logical_demand_graph_v2(graph))["demands"] == []


def _skew_frame_arguments() -> dict[str, Any]:
    cell = np.array([[12.0, 0.0, 0.0], [2.0, 12.0, 0.0], [1.0, 3.0, 12.0]])
    fractional = np.array([[0.01, 0.99, 0.2], [0.99, 0.01, 0.2]])
    positions = fractional @ cell
    image = np.array([[-1, 1, 0]], dtype=np.int32)
    displacement = positions[1] - positions[0] + image[0] @ cell
    return {
        "cell_matrix": cell,
        "position_wrapped": positions,
        "edge_lo_id": np.array([1], dtype=np.uint64),
        "edge_hi_id": np.array([2], dtype=np.uint64),
        "edge_image": image,
        "edge_displacement_source": displacement.reshape(1, 3),
        "edge_weight": np.array([1.0]),
        "cutoff_upper": 8.0,
    }


def test_skew_cell_exact_reciprocal_wrapping_and_multi_axis_image() -> None:
    frame = _frame(**_skew_frame_arguments())
    encoded = encode_qeq_operator_frame_v2(frame)
    parsed = parse_qeq_operator_frame_v2(encoded.manifest_bytes, encoded.payload_bytes)
    np.testing.assert_array_equal(parsed.edge_image, [[-1, 1, 0]])
    np.testing.assert_allclose(
        parsed.edge_displacement_source, [[-0.2, 0.24, 0.0]], atol=2e-15
    )

    naive = _skew_frame_arguments()
    positions = naive["position_wrapped"]
    naive["edge_displacement_source"] = (
        positions[1] - positions[0] + np.array([-12.0, 12.0, 0.0])
    ).reshape(1, 3)
    with pytest.raises(QEqOperatorV2Error, match="displacement"):
        _frame(**naive)


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        (
            {"edge_hi_id": np.array([1, 2], dtype=np.uint64)},
            "lo_id < hi_id",
        ),
        (
            {"edge_image": np.array([[-1, 0, 0], [-1, 0, 0]], dtype=np.int32)},
            "strictly increasing",
        ),
        (
            {
                "edge_lo_id": np.array([2, 1], dtype=np.uint64),
                "edge_hi_id": np.array([1, 2], dtype=np.uint64),
            },
            "lo_id < hi_id",
        ),
        (
            {
                "periodic": np.array([0, 1, 1], dtype=np.uint8),
                "edge_image": np.array([[-1, 0, 0], [0, 0, 0]], dtype=np.int32),
            },
            "nonperiodic",
        ),
        ({"edge_weight": [0.0, 0.5]}, "strictly positive"),
        (
            {
                "edge_displacement_source": np.array(
                    [[-5.99, 0.0, 0.0], [6.0, 0.0, 0.0]]
                )
            },
            "displacement",
        ),
        (
            {"edge_displacement_source": [[-11.0, 0.0, 0.0], [6.0, 0.0, 0.0]]},
            "displacement",
        ),
        ({"cutoff_lower": -0.0}, "positive-zero"),
        ({"solver_tolerance": 1.0000001e-8}, "tolerance"),
        ({"chi": [0.0, -0.0], "source_b_s": [-0.0, 0.0]}, "nonzero"),
        (
            {"source_s_start": [0.0, 0.0]},
            "one-matvec s",
        ),
        (
            {
                "source_t_start_raw": [0.2, 0.2],
                "source_t_final_raw": [0.2, 0.2],
                "source_u": -5.0,
            },
            "strictly negative",
        ),
        (
            {
                "atom_type": np.array([1, 1], dtype=np.uint32),
                "atomic_number": np.array([1, 2], dtype=np.uint16),
            },
            "same atom_type",
        ),
        (
            {"position_wrapped": [[-0.01, 1.0, 1.0], [7.0, 1.0, 1.0]]},
            "primary cell",
        ),
        (
            {"cell_matrix": np.diag([10.0, 12.0, 12.0])},
            "face height",
        ),
    ],
)
def test_structural_and_numerical_mutations_fail_closed(
    overrides: dict[str, Any], message: str
) -> None:
    with pytest.raises(QEqOperatorV2Error, match=message):
        _frame(**overrides)


def test_huge_cell_and_huge_origin_translation_attacks_are_rejected() -> None:
    huge = 1.0e16
    one_edge = {
        "edge_lo_id": np.array([1], dtype=np.uint64),
        "edge_hi_id": np.array([2], dtype=np.uint64),
        "edge_image": np.array([[0, 0, 0]], dtype=np.int32),
        "edge_displacement_source": np.array([[1.0, 0.0, 0.0]]),
        "edge_weight": np.array([1.0]),
    }
    with pytest.raises(QEqOperatorV2Error, match="resolvability"):
        _frame(
            **one_edge,
            cell_matrix=np.diag([huge, 12.0, 12.0]),
            position_wrapped=[
                [5.0e15, 1.0, 1.0],
                [5.0e15, 1.0, 1.0],
            ],
        )
    with pytest.raises(QEqOperatorV2Error, match="displacement"):
        _frame(
            **one_edge,
            cell_origin=[huge, 0.0, 0.0],
            position_wrapped=[[huge, 1.0, 1.0], [huge, 1.0, 1.0]],
        )


def test_noncanonical_manifest_payload_and_expected_hash_mutations_reject() -> None:
    encoded = encode_qeq_operator_frame_v2(_frame())
    with pytest.raises(QEqOperatorV2Error, match="expected digest"):
        parse_qeq_operator_frame_v2(
            encoded.manifest_bytes,
            encoded.payload_bytes,
            expected_manifest_sha256="f" * 64,
        )
    with pytest.raises(QEqOperatorV2Error, match="canonical"):
        parse_qeq_operator_frame_v2(
            b" " + encoded.manifest_bytes, encoded.payload_bytes
        )
    duplicate = encoded.manifest_bytes.replace(
        b'"version":2', b'"version":2,"version":2', 1
    )
    with pytest.raises(QEqOperatorV2Error, match="duplicate"):
        parse_qeq_operator_frame_v2(duplicate, encoded.payload_bytes)
    float_token = encoded.manifest_bytes.replace(b'"version":2', b'"version":2.0', 1)
    with pytest.raises(QEqOperatorV2Error, match="floating-point"):
        parse_qeq_operator_frame_v2(float_token, encoded.payload_bytes)

    unknown = _manifest(encoded)
    unknown["unexpected"] = True
    unknown_bytes = json.dumps(unknown, sort_keys=True, separators=(",", ":")).encode(
        "ascii"
    )
    with pytest.raises(QEqOperatorV2Error, match="field set"):
        parse_qeq_operator_frame_v2(unknown_bytes, encoded.payload_bytes)

    payload = bytearray(encoded.payload_bytes)
    payload[-1] ^= 1
    with pytest.raises(QEqOperatorV2Error):
        parse_qeq_operator_frame_v2(encoded.manifest_bytes, bytes(payload))


def _rn_leftfold(values: np.ndarray[Any]) -> np.float64:
    accumulator = np.float64(0.0)
    for value in values:
        accumulator = np.float64(accumulator + np.float64(value))
    return accumulator


def test_above_dense_cap_retains_structural_and_sparse_functionality(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    n_atoms = DENSE_QUALIFICATION_MAX_ATOMS + 1
    s = np.full(n_atoms, -1.0)
    t = np.full(n_atoms, -0.2)
    source_u = np.float64(_rn_leftfold(s) / _rn_leftfold(t))
    charge = np.array(
        [np.float64(s_i - np.float64(source_u * t_i)) for s_i, t_i in zip(s, t)]
    )
    frame = _frame(
        cell_matrix=np.diag([12.0, 12.0, 12.0]),
        periodic=np.array([0, 0, 0], dtype=np.uint8),
        atom_id=np.arange(1, n_atoms + 1, dtype=np.uint64),
        atom_type=np.ones(n_atoms, dtype=np.uint32),
        atomic_number=np.ones(n_atoms, dtype=np.uint16),
        position_wrapped=np.zeros((n_atoms, 3), dtype=np.float64),
        chi=np.full(n_atoms, 5.0),
        eta=np.full(n_atoms, 5.0),
        gamma=np.ones(n_atoms),
        source_b_s=np.full(n_atoms, -5.0),
        source_b_t_raw=np.full(n_atoms, -1.0),
        source_s_start=s,
        source_t_start_raw=t,
        source_s_final=s,
        source_t_final_raw=t,
        source_charge=charge,
        edge_lo_id=np.array([], dtype=np.uint64),
        edge_hi_id=np.array([], dtype=np.uint64),
        edge_image=np.empty((0, 3), dtype=np.int32),
        edge_displacement_source=np.empty((0, 3), dtype=np.float64),
        edge_weight=np.array([], dtype=np.float64),
        source_u=float(source_u),
    )
    np.testing.assert_array_equal(
        apply_operator_f64(frame, np.ones(n_atoms)), np.full(n_atoms, 5.0)
    )

    def forbidden_dense(*args: object, **kwargs: object) -> None:
        raise AssertionError("dense qualification ran above its cap")

    monkeypatch.setattr(qop, "_assemble_dense_reference", forbidden_dense)
    monkeypatch.setattr(qop, "_scalar_rne_cholesky", forbidden_dense)
    monkeypatch.setattr(qop, "_partial_pivot_solve_and_inverse", forbidden_dense)
    report = verify_source_solution_v2(frame)
    assert report.sparse_dense_checked is None
    assert report.dense_reference_checked is None
    assert report.positive_definite_when_checked is None
    assert report.spd_certified is False
    assert report.kkt_inverse_certified is False
    assert report.interval_arithmetic_algorithm is None
    assert report.operator_interval_assembly_algorithm is None
    assert report.spd_certificate_algorithm is None
    assert report.kkt_inverse_certificate_algorithm is None
    assert report.kkt_right_inverse_residual_inf_upper is None
    assert report.kkt_inverse_norm_inf_upper is None
    assert report.kkt_condition_inf_upper is None
    assert report.source_kkt_residual_inf_upper is None
    assert report.source_kkt_beta_upper is None
    assert report.direct_kkt_residual_inf_upper is None
    assert report.source_state_forward_error_inf_upper is None
    assert report.direct_state_forward_error_inf_upper is None
    assert report.source_direct_charge_difference_inf_upper is None
    assert report.source_charge_forward_error_inf_upper is None
    assert report.direct_agreement_allowance_inf_upper is None
    assert report.envelope_numerically_conformant
    assert not report.bounded_direct_dense_qualified
    assert not report.scalable_numerical_qualified
    assert report.cholesky_algorithm is None
    assert report.direct_algorithm is None
    assert encode_qeq_operator_frame_v2(frame).payload_bytes


def test_scalar_rne_dense_algorithms_match_independent_verifier_bitwise() -> None:
    spd = np.array(
        [[4.0, 1.0, 0.5], [1.0, 3.0, 0.25], [0.5, 0.25, 2.0]],
        dtype=np.float64,
    )
    producer_factor = qop._scalar_rne_cholesky(spd)
    verifier_factor = independent_verifier._cholesky_rne(spd)
    assert np.array_equal(_bits(producer_factor), _bits(verifier_factor))

    # The first pivot column has three equal-magnitude candidates.  The
    # frozen lowest-row tie rule must retain row zero in both implementations.
    kkt = np.array(
        [[1.0, -1.0, 1.0], [-1.0, 2.0, 1.0], [1.0, 1.0, 0.0]],
        dtype=np.float64,
    )
    rhs = np.array([1.0, -2.0, 0.0], dtype=np.float64)
    producer_solution, producer_inverse = qop._partial_pivot_solve_and_inverse(kkt, rhs)
    verifier_solution, verifier_inverse = (
        independent_verifier._kkt_direct_and_inverse_rne(kkt, rhs)
    )
    assert np.array_equal(_bits(producer_solution), _bits(verifier_solution))
    assert np.array_equal(_bits(producer_inverse), _bits(verifier_inverse))


def test_input_scalars_and_arrays_reject_bool_text_and_nonfinite_values() -> None:
    with pytest.raises(QEqOperatorV2Error, match="binary64"):
        _frame(cutoff_upper=True)
    with pytest.raises(QEqOperatorV2Error, match="binary64"):
        _frame(cutoff_upper=2**53 + 1)
    with pytest.raises(QEqOperatorV2Error, match="binary64"):
        _frame(chi=["5", "5"])
    with pytest.raises(QEqOperatorV2Error, match="binary64"):
        _frame(chi=np.array([5.0, 5.0], dtype=np.float32))
    if np.dtype(np.longdouble) != np.dtype(np.float64):
        with pytest.raises(QEqOperatorV2Error, match="binary64"):
            _frame(chi=np.array([5.0, 5.0], dtype=np.longdouble))
    with pytest.raises(QEqOperatorV2Error, match="finite"):
        _frame(edge_weight=[0.5, np.inf])


def _fraction64(value: float | np.float64) -> Fraction:
    return Fraction.from_float(float(value))


def _exact_interval_result(
    operator: str,
    left: tuple[float, float],
    right: tuple[float, float],
) -> tuple[Fraction, Fraction]:
    left_exact = tuple(_fraction64(value) for value in left)
    right_exact = tuple(_fraction64(value) for value in right)
    if operator == "+":
        return left_exact[0] + right_exact[0], left_exact[1] + right_exact[1]
    if operator == "-":
        return left_exact[0] - right_exact[1], left_exact[1] - right_exact[0]
    if operator == "*":
        candidates = tuple(
            left_value * right_value
            for left_value in left_exact
            for right_value in right_exact
        )
    elif operator == "/":
        candidates = tuple(
            left_value / right_value
            for left_value in left_exact
            for right_value in right_exact
        )
    else:
        raise AssertionError("unknown exact interval oracle operation")
    return min(candidates), max(candidates)


def test_outward_interval_primitives_contain_fraction_oracle() -> None:
    tiny = float(np.nextafter(np.float64(0.0), np.float64(1.0)))
    cases = {
        "+": [
            ((-3.0, -1.0), (2.0, 4.0)),
            ((-0.0, 0.0), (-0.0, 0.0)),
            ((tiny, tiny), (tiny, tiny)),
            ((1.0, 1.0), (-1.0, -1.0)),
        ],
        "-": [
            ((-3.0, 2.0), (-4.0, -1.0)),
            ((-0.0, 0.0), (-0.0, 0.0)),
            ((tiny, tiny), (-tiny, -tiny)),
            ((1.0, 1.0), (1.0, 1.0)),
        ],
        "*": [
            ((-3.0, 2.0), (-4.0, 5.0)),
            ((-0.0, 0.0), (-7.0, 9.0)),
            ((-tiny, tiny), (tiny, 2.0 * tiny)),
            ((-1.0, 1.0), (0.0, 0.0)),
        ],
        "/": [
            ((-3.0, 2.0), (1.0, 4.0)),
            ((-3.0, 2.0), (-4.0, -1.0)),
            ((-0.0, 0.0), (1.0, 2.0)),
            ((tiny, 2.0 * tiny), (2.0, 4.0)),
        ],
    }
    implementations = {
        "+": qop._interval_add,
        "-": qop._interval_subtract,
        "*": qop._interval_multiply,
        "/": qop._interval_divide,
    }
    for operator, operator_cases in cases.items():
        for left, right in operator_cases:
            lower, upper = implementations[operator](
                left,
                right,
                operation=f"Fraction oracle {operator}",
            )
            exact_lower, exact_upper = _exact_interval_result(operator, left, right)
            assert _fraction64(lower) <= exact_lower
            assert _fraction64(upper) >= exact_upper

    for denominator in ((-1.0, 0.0), (-0.0, 1.0), (-tiny, tiny)):
        with pytest.raises(QEqOperatorV2Error, match="contains zero"):
            qop._interval_divide(
                (1.0, 2.0),
                denominator,
                operation="zero-containing divisor",
            )


def test_outward_interval_primitives_fail_closed_near_overflow() -> None:
    maximum = float(np.finfo(np.float64).max)
    operations = (
        (qop._interval_add, (maximum, maximum), (maximum, maximum)),
        (qop._interval_subtract, (maximum, maximum), (-maximum, -maximum)),
        (qop._interval_multiply, (maximum, maximum), (2.0, 2.0)),
        (qop._interval_divide, (maximum, maximum), (0.5, 0.5)),
    )
    for implementation, left, right in operations:
        with pytest.raises(QEqOperatorV2Error, match="nonfinite"):
            implementation(left, right, operation="near-overflow certificate")


def test_outward_interval_fail_closed_is_independent_of_global_numpy_errstate() -> None:
    maximum = float(np.finfo(np.float64).max)
    previous = np.seterr(all="raise")
    try:
        with pytest.raises(QEqOperatorV2Error, match="nonfinite"):
            qop._interval_add(
                (maximum, maximum),
                (0.0, 0.0),
                operation="global NumPy errstate isolation",
            )
    finally:
        np.seterr(**previous)


def test_interval_ldlt_rejects_exact_indefinite_scalar_cholesky_pass() -> None:
    matrix = np.array(
        [
            [1.581660597569691e-06, 0.0014431719083032764],
            [0.0014431719083032764, 1.3168091562222473],
        ],
        dtype=np.float64,
    )
    determinant = (
        _fraction64(matrix[0, 0]) * _fraction64(matrix[1, 1])
        - _fraction64(matrix[0, 1]) ** 2
    )
    assert determinant < 0
    factor = qop._scalar_rne_cholesky(matrix)
    assert _bits(factor)[1, 1] == np.uint64(0x3E50000000000000)
    with pytest.raises(QEqOperatorV2Error, match="positive pivot"):
        qop._outward_interval_ldlt_spd_certificate(
            qop._singleton_interval_matrix(matrix)
        )


def test_false_spd_frame_fails_bounded_certificate_and_encoding() -> None:
    hostile_solution = np.array(
        [-3993838446500289.0, 2766955954249617.0],
        dtype=np.float64,
    )
    frame = _frame(
        periodic=np.array([0, 0, 0], dtype=np.uint8),
        atom_type=np.array([1, 2], dtype=np.uint32),
        position_wrapped=np.array([[1.0, 1.0, 1.0], [2.0, 1.0, 1.0]]),
        chi=np.array([1.0, 1.0]),
        eta=np.array([0.6513720075790181, 1.3570804246368409]),
        gamma=np.ones(2),
        source_b_s=np.array([-1.0, -1.0]),
        source_b_t_raw=np.array([-1.0, -1.0]),
        source_s_start=hostile_solution,
        source_t_start_raw=hostile_solution,
        source_s_final=hostile_solution,
        source_t_final_raw=hostile_solution,
        source_charge=np.zeros(2),
        edge_lo_id=np.array([1], dtype=np.uint64),
        edge_hi_id=np.array([2], dtype=np.uint64),
        edge_image=np.array([[0, 0, 0]], dtype=np.int32),
        edge_displacement_source=np.array([[1.0, 0.0, 0.0]]),
        edge_weight=np.array([0.9401937037876213]),
        source_u=1.0,
    )
    qop._scalar_rne_cholesky(qop._assemble_dense_reference(frame))
    report = verify_source_solution_v2(frame)
    assert not report.envelope_numerically_conformant
    assert not report.spd_certified
    assert report.positive_definite_when_checked is False
    assert not report.kkt_inverse_certified
    assert not report.bounded_direct_dense_qualified
    assert report.spd_certificate_algorithm == (
        "binary64-outward-interval-ldlt-positive-pivot-v1"
    )
    assert any(
        "interval LDLT SPD certificate" in reason for reason in report.failure_reasons
    )
    with pytest.raises(QEqOperatorV2Error, match="interval LDLT SPD certificate"):
        encode_qeq_operator_frame_v2(frame)


def test_exact_operator_interval_assembly_binds_distinct_image_sum(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    auxiliary = np.array([1.0, -2.0])
    frame = _frame(
        cell_origin=np.zeros(3),
        cell_matrix=np.diag([12.0, 12.0, 12.0]),
        periodic=np.array([1, 0, 0], dtype=np.uint8),
        atom_type=np.array([1, 2], dtype=np.uint32),
        position_wrapped=np.array([[3.0, 1.0, 1.0], [9.0, 1.0, 1.0]]),
        chi=np.ones(2),
        eta=np.array([1.0000000000000002, 0.9999999999999999]),
        gamma=np.ones(2),
        source_b_s=-np.ones(2),
        source_b_t_raw=-np.ones(2),
        source_s_start=auxiliary,
        source_t_start_raw=auxiliary,
        source_s_final=auxiliary,
        source_t_final_raw=auxiliary,
        source_charge=np.zeros(2),
        edge_lo_id=np.array([1, 1], dtype=np.uint64),
        edge_hi_id=np.array([2, 2], dtype=np.uint64),
        edge_image=np.array([[-1, 0, 0], [0, 0, 0]], dtype=np.int32),
        edge_displacement_source=np.array([[-6.0, 0.0, 0.0], [6.0, 0.0, 0.0]]),
        edge_weight=np.array([1.0, 2.0**-54]),
        source_u=1.0,
    )
    point_dense = qop._assemble_dense_reference(frame)
    interval_h = qop._assemble_interval_operator(frame)
    exact_weight = Fraction(1) + Fraction(1, 2**54)
    assert _bits(point_dense)[0, 1] == np.uint64(0x3FF0000000000000)
    assert _fraction64(interval_h[0][1][0]) <= exact_weight
    assert _fraction64(interval_h[0][1][1]) >= exact_weight
    assert interval_h[0][1] != (
        np.float64(point_dense[0, 1]),
        np.float64(point_dense[0, 1]),
    )

    captured: list[qop.IntervalMatrix] = []
    original = qop._outward_interval_ldlt_spd_certificate

    def capture_ldlt(matrix: qop.IntervalMatrix) -> None:
        captured.append(matrix)
        original(matrix)

    monkeypatch.setattr(qop, "_outward_interval_ldlt_spd_certificate", capture_ldlt)
    report = verify_source_solution_v2(frame)
    assert captured == [interval_h]
    assert not report.spd_certified
    assert not report.envelope_numerically_conformant


def test_every_certificate_consumer_receives_exact_operator_intervals(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    frame = _frame()
    expected_h = qop._assemble_interval_operator(frame)
    expected_kkt = qop._kkt_interval_matrix(expected_h)
    captured_ldlt: list[qop.IntervalMatrix] = []
    captured_neumann: list[qop.IntervalMatrix] = []
    captured_norms: dict[str, qop.IntervalMatrix] = {}
    captured_residuals: dict[str, qop.IntervalMatrix] = {}
    original_ldlt = qop._outward_interval_ldlt_spd_certificate
    original_neumann = qop._outward_neumann_inverse_certificate
    original_norm = qop._outward_interval_matrix_inf_norm_bounds
    original_residual = qop._outward_linear_residual_inf_upper

    def capture_ldlt(matrix: qop.IntervalMatrix) -> None:
        captured_ldlt.append(matrix)
        original_ldlt(matrix)

    def capture_neumann(
        matrix: qop.IntervalMatrix,
        inverse: np.ndarray[Any],
    ) -> tuple[np.float64, np.float64 | None, np.float64 | None]:
        captured_neumann.append(matrix)
        return original_neumann(matrix, inverse)

    def capture_norm(
        matrix: qop.IntervalMatrix,
        *,
        operation: str,
    ) -> qop.Interval:
        captured_norms[operation] = matrix
        return original_norm(matrix, operation=operation)

    def capture_residual(
        matrix: qop.IntervalMatrix,
        solution: np.ndarray[Any],
        rhs: np.ndarray[Any],
        *,
        operation: str,
    ) -> np.float64:
        captured_residuals[operation] = matrix
        return original_residual(matrix, solution, rhs, operation=operation)

    monkeypatch.setattr(qop, "_outward_interval_ldlt_spd_certificate", capture_ldlt)
    monkeypatch.setattr(qop, "_outward_neumann_inverse_certificate", capture_neumann)
    monkeypatch.setattr(qop, "_outward_interval_matrix_inf_norm_bounds", capture_norm)
    monkeypatch.setattr(qop, "_outward_linear_residual_inf_upper", capture_residual)
    report = verify_source_solution_v2(frame)
    assert report.bounded_direct_dense_qualified
    assert captured_ldlt == [expected_h]
    assert captured_neumann == [expected_kkt]
    assert captured_norms["interval KKT matrix norm"] == expected_kkt
    assert captured_norms["KKT beta matrix norm"] == expected_kkt
    assert captured_residuals["source KKT certificate"] == expected_kkt
    assert captured_residuals["direct KKT certificate"] == expected_kkt


def test_neumann_certificate_rejects_large_exact_right_inverse_residual() -> None:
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
    _, inverse = qop._partial_pivot_solve_and_inverse(
        kkt,
        np.concatenate((-np.ones(5), [0.0])),
    )
    interval_kkt = qop._singleton_interval_matrix(kkt)
    residual_upper, inverse_norm_upper, condition_upper = (
        qop._outward_neumann_inverse_certificate(interval_kkt, inverse)
    )
    exact_residual_norm = max(
        (
            sum(
                (
                    abs(
                        Fraction(int(row == column))
                        - sum(
                            (
                                _fraction64(kkt[row, inner])
                                * _fraction64(inverse[inner, column])
                                for inner in range(6)
                            ),
                            Fraction(0),
                        )
                    )
                    for column in range(6)
                ),
                Fraction(0),
            )
            for row in range(6)
        )
    )
    assert _fraction64(residual_upper) >= exact_residual_norm
    assert residual_upper > 1.0
    assert inverse_norm_upper is None
    assert condition_upper is None


def test_numerical_report_certificate_cross_field_invariants() -> None:
    report = verify_source_solution_v2(_frame())
    with pytest.raises(QEqOperatorV2Error, match="positive-definite"):
        replace(report, spd_certified=False)
    with pytest.raises(QEqOperatorV2Error, match="inverse certificate"):
        replace(report, kkt_right_inverse_residual_inf_upper=1.0)
    assert report.direct_inverse_candidate_norm_product_replay is not None
    with pytest.raises(QEqOperatorV2Error, match="complete proof state"):
        replace(report, kkt_condition_inf_upper=None)
    assert report.source_direct_charge_difference_inf_upper is not None
    with pytest.raises(QEqOperatorV2Error, match="triangle inequality"):
        replace(
            report,
            source_charge_forward_error_inf_upper=(
                report.source_direct_charge_difference_inf_upper / 2.0
            ),
        )
    with pytest.raises(QEqOperatorV2Error, match="certified allowance"):
        replace(report, direct_agreement_allowance_inf_upper=0.0)
    with pytest.raises(QEqOperatorV2Error, match="assembly algorithm"):
        replace(report, operator_interval_assembly_algorithm="wrong")
