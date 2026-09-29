"""Canonical development-only sparse QEq operator interchange, version 2.

This module is deliberately self-contained.  It does not acquire chemistry,
read envelopes from the filesystem, or import either source reconstruction
implementation.  It only validates, encodes, parses, and numerically checks
an already materialized synthetic/development frame.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
import hashlib
import json
import math
import re
import struct
from typing import Any, NoReturn

import numpy as np
from numpy.typing import ArrayLike, NDArray


MAGIC = b"WQEQOP2\0"
VERSION = 2
HEADER_BYTES = 32
SCHEMA = "waferqeq.qeq-operator-frame"
STATUS = "development-candidate-unactivated"
DEMAND_GRAPH_SCHEMA = "waferqeq.qeq-logical-demand-graph"
PAYLOAD_LAYOUT = "waferqeq.qeq-operator-frame-payload-v2"
DENSE_QUALIFICATION_MAX_ATOMS = 256
_INTERVAL_ARITHMETIC_ALGORITHM = "binary64-nextafter-outward-scalar-interval-v1"
_OPERATOR_INTERVAL_ASSEMBLY_ALGORITHM = (
    "binary64-outward-interval-qeq-assembly-distinct-image-v1"
)
_SPD_CERTIFICATE_ALGORITHM = "binary64-outward-interval-ldlt-positive-pivot-v1"
_KKT_INVERSE_CERTIFICATE_ALGORITHM = "binary64-outward-neumann-right-inverse-inf-v1"
_U64_MAX = (1 << 64) - 1
_U32_MAX = (1 << 32) - 1
_I32_MIN = -(1 << 31)
_I32_MAX = (1 << 31) - 1
_TIMESTEP_MAX = (1 << 63) - 1
_SIGN_MASK = np.uint64(1 << 63)
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
_SHA1_RE = re.compile(r"^[0-9a-f]{40}$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_F64_HEX_RE = re.compile(r"^[0-9a-f]{16}$")

FloatArray = NDArray[np.float64]
UInt64Array = NDArray[np.uint64]
UInt32Array = NDArray[np.uint32]
UInt16Array = NDArray[np.uint16]
UInt8Array = NDArray[np.uint8]
Int32Array = NDArray[np.int32]
Interval = tuple[np.float64, np.float64]
IntervalMatrix = list[list[Interval]]


class QEqOperatorV2Error(ValueError):
    """A closed-contract validation failure for QEq operator interchange v2."""


def _fail(message: str) -> NoReturn:
    raise QEqOperatorV2Error(message)


def _is_int(value: object) -> bool:
    return isinstance(value, (int, np.integer)) and not isinstance(
        value, (bool, np.bool_)
    )


def _checked_int(
    value: object,
    *,
    name: str,
    minimum: int,
    maximum: int,
) -> int:
    if not _is_int(value):
        _fail(f"{name} must be an integer")
    result = int(value)
    if result < minimum or result > maximum:
        _fail(f"{name} is outside its permitted integer range")
    return result


def _validate_digest(value: object, *, name: str, sha1: bool = False) -> str:
    if not isinstance(value, str):
        _fail(f"{name} must be a lowercase hexadecimal string")
    pattern = _SHA1_RE if sha1 else _SHA256_RE
    if pattern.fullmatch(value) is None:
        _fail(f"{name} is not a canonical {'SHA-1' if sha1 else 'SHA-256'}")
    return value


def _validate_identifier(value: object, *, name: str) -> str:
    if (
        not isinstance(value, str)
        or not 1 <= len(value) <= 128
        or _ID_RE.fullmatch(value) is None
    ):
        _fail(f"{name} is not a canonical v2 identifier")
    return value


def _f64_scalar(value: object, *, name: str) -> float:
    if type(value) is not float and not isinstance(value, np.float64):
        _fail(f"{name} must be an explicit binary64 scalar")
    result = float(value)
    if not math.isfinite(result):
        _fail(f"{name} must be finite")
    return result


def _f64_bits(value: float | np.float64) -> int:
    return struct.unpack(">Q", struct.pack(">d", float(value)))[0]


def _f64_hex(value: float | np.float64) -> str:
    return struct.pack(">d", float(value)).hex()


def _f64_from_hex(value: object, *, name: str) -> float:
    if not isinstance(value, str) or _F64_HEX_RE.fullmatch(value) is None:
        _fail(f"{name} must be exactly 16 lowercase hexadecimal characters")
    result = struct.unpack(">d", bytes.fromhex(value))[0]
    if not math.isfinite(result):
        _fail(f"{name} must encode a finite binary64 value")
    return result


def _sign_xor_scalar(value: float | np.float64) -> float:
    bits = _f64_bits(value) ^ (1 << 63)
    return struct.unpack(">d", struct.pack(">Q", bits))[0]


def _immutable_array(value: NDArray[Any]) -> NDArray[Any]:
    contiguous = np.ascontiguousarray(value)
    backing = contiguous.tobytes(order="C")
    return np.frombuffer(backing, dtype=contiguous.dtype).reshape(contiguous.shape)


def _sign_xor_array(value: FloatArray) -> FloatArray:
    result = np.array(value, dtype=np.float64, copy=True)
    result.view(np.uint64)[:] ^= _SIGN_MASK
    return _immutable_array(result)


def _same_f64_bits(left: FloatArray, right: FloatArray) -> bool:
    return bool(
        left.shape == right.shape
        and np.array_equal(left.view(np.uint64), right.view(np.uint64))
    )


def _float_array(value: ArrayLike, shape: tuple[int, ...], *, name: str) -> FloatArray:
    raw = np.asarray(value)
    if raw.dtype != np.dtype(np.float64):
        _fail(f"{name} must be supplied explicitly as binary64 values")
    result = np.array(raw, dtype=np.float64, copy=True)
    if result.shape != shape:
        _fail(f"{name} must have shape {shape}")
    if not np.all(np.isfinite(result)):
        _fail(f"{name} must contain only finite binary64 values")
    return _immutable_array(result)


def _integer_array(
    value: ArrayLike,
    shape: tuple[int, ...],
    *,
    name: str,
    dtype: np.dtype[Any],
    minimum: int,
    maximum: int,
    allow_bool: bool = False,
) -> NDArray[Any]:
    raw = np.asarray(value)
    if raw.shape != shape:
        _fail(f"{name} must have shape {shape}")
    converted: list[int] = []
    for item in raw.flat:
        if allow_bool and isinstance(item, (bool, np.bool_)):
            integer = int(item)
        else:
            integer = _checked_int(
                item,
                name=f"{name} element",
                minimum=minimum,
                maximum=maximum,
            )
        if integer < minimum or integer > maximum:
            _fail(f"{name} contains an out-of-range integer")
        converted.append(integer)
    result = np.array(converted, dtype=dtype).reshape(shape)
    return _immutable_array(result)


def _fraction(value: float | np.float64) -> Fraction:
    return Fraction.from_float(float(value))


def _cross(
    left: tuple[Fraction, Fraction, Fraction],
    right: tuple[Fraction, Fraction, Fraction],
) -> tuple[Fraction, Fraction, Fraction]:
    return (
        left[1] * right[2] - left[2] * right[1],
        left[2] * right[0] - left[0] * right[2],
        left[0] * right[1] - left[1] * right[0],
    )


def _dot(
    left: tuple[Fraction, Fraction, Fraction],
    right: tuple[Fraction, Fraction, Fraction],
) -> Fraction:
    return left[0] * right[0] + left[1] * right[1] + left[2] * right[2]


def _finite_reference(value: np.float64, *, operation: str) -> np.float64:
    if not np.isfinite(value):
        _fail(f"nonfinite reference binary64 intermediate in {operation}")
    return value


def _rn_add(left: np.float64, right: np.float64, *, operation: str) -> np.float64:
    with np.errstate(over="ignore", invalid="ignore"):
        value = np.float64(left + right)
    return _finite_reference(value, operation=operation)


def _rn_sub(left: np.float64, right: np.float64, *, operation: str) -> np.float64:
    with np.errstate(over="ignore", invalid="ignore"):
        value = np.float64(left - right)
    return _finite_reference(value, operation=operation)


def _rn_mul(left: np.float64, right: np.float64, *, operation: str) -> np.float64:
    with np.errstate(over="ignore", invalid="ignore"):
        value = np.float64(left * right)
    return _finite_reference(value, operation=operation)


def _rn_div(left: np.float64, right: np.float64, *, operation: str) -> np.float64:
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        value = np.float64(left / right)
    return _finite_reference(value, operation=operation)


def _rn_sqrt(value: np.float64, *, operation: str) -> np.float64:
    with np.errstate(invalid="ignore"):
        result = np.float64(np.sqrt(value))
    return _finite_reference(result, operation=operation)


def _leftfold(values: ArrayLike, *, absolute: bool, operation: str) -> np.float64:
    accumulator = np.float64(0.0)
    for raw in np.asarray(values, dtype=np.float64).flat:
        term = np.float64(abs(raw)) if absolute else np.float64(raw)
        accumulator = _rn_add(accumulator, term, operation=operation)
    return accumulator


@dataclass(frozen=True, slots=True)
class FrameIdentityV2:
    """Stable group/frame identity and backward manifest link."""

    group_id: str
    frame_id: str
    frame_index: int
    source_timestep: int
    previous_frame_manifest_sha256: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "group_id", _validate_identifier(self.group_id, name="group_id")
        )
        object.__setattr__(
            self, "frame_id", _validate_identifier(self.frame_id, name="frame_id")
        )
        frame_index = _checked_int(
            self.frame_index,
            name="frame_index",
            minimum=0,
            maximum=_U64_MAX,
        )
        timestep = _checked_int(
            self.source_timestep,
            name="source_timestep",
            minimum=0,
            maximum=_TIMESTEP_MAX,
        )
        previous = self.previous_frame_manifest_sha256
        if previous != "":
            previous = _validate_digest(previous, name="previous_frame_manifest_sha256")
        if (frame_index == 0) != (previous == ""):
            _fail("previous manifest digest must be empty iff frame_index is zero")
        object.__setattr__(self, "frame_index", frame_index)
        object.__setattr__(self, "source_timestep", timestep)
        object.__setattr__(self, "previous_frame_manifest_sha256", previous)


@dataclass(frozen=True, slots=True)
class SourceBindingV2:
    """Closed provenance binding for one development source frame."""

    engine_commit_sha1: str
    source_format_version: int
    raw_frame_sha256: str
    producer_source_closure_sha256: str
    upstream_input_manifest_sha256: str
    acquisition_protocol_sha256: str
    image_authority: str

    def __post_init__(self) -> None:
        commit = _validate_digest(
            self.engine_commit_sha1, name="engine_commit_sha1", sha1=True
        )
        version = _checked_int(
            self.source_format_version,
            name="source_format_version",
            minimum=1,
            maximum=_U32_MAX,
        )
        for name in (
            "raw_frame_sha256",
            "producer_source_closure_sha256",
            "upstream_input_manifest_sha256",
            "acquisition_protocol_sha256",
        ):
            digest = _validate_digest(getattr(self, name), name=name)
            if digest == "0" * 64:
                _fail(f"{name} must be a nonzero content hash")
            object.__setattr__(self, name, digest)
        authorities = {
            "synthetic-explicit-integer-v2",
            "exporter-explicit-integer-v2",
            "displacement-derived-v1-diagnostic",
        }
        if self.image_authority not in authorities:
            _fail("image_authority is not admitted by v2")
        synthetic = self.image_authority == "synthetic-explicit-integer-v2"
        diagnostic = self.image_authority == "displacement-derived-v1-diagnostic"
        required_version = 1 if diagnostic else 2
        if version != required_version:
            _fail("image authority is inconsistent with source format version")
        if synthetic:
            if commit != "0" * 40:
                _fail("synthetic source requires the all-zero commit sentinel")
        elif commit == "0" * 40:
            _fail("LAMMPS source requires a nonzero engine commit")
        object.__setattr__(self, "engine_commit_sha1", commit)
        object.__setattr__(self, "source_format_version", version)


@dataclass(frozen=True, slots=True)
class QEqOperatorFrameV2:
    """Immutable in-memory representation of one sparse operator frame."""

    identity: FrameIdentityV2
    source: SourceBindingV2
    cell_origin: ArrayLike
    cell_matrix: ArrayLike
    periodic: ArrayLike
    atom_id: ArrayLike
    atom_type: ArrayLike
    atomic_number: ArrayLike
    position_wrapped: ArrayLike
    chi: ArrayLike
    eta: ArrayLike
    gamma: ArrayLike
    source_b_s: ArrayLike
    source_b_t_raw: ArrayLike
    source_s_start: ArrayLike
    source_t_start_raw: ArrayLike
    source_s_final: ArrayLike
    source_t_final_raw: ArrayLike
    source_charge: ArrayLike
    edge_lo_id: ArrayLike
    edge_hi_id: ArrayLike
    edge_image: ArrayLike
    edge_displacement_source: ArrayLike
    edge_weight: ArrayLike
    cutoff_lower: float
    cutoff_upper: float
    source_u: float
    solver_tolerance: float
    max_iterations: int
    history_depth: int
    matvecs_s: int
    matvecs_t: int

    def __post_init__(self) -> None:
        if not isinstance(self.identity, FrameIdentityV2):
            _fail("identity must be FrameIdentityV2")
        if not isinstance(self.source, SourceBindingV2):
            _fail("source must be SourceBindingV2")

        raw_atom_id = np.asarray(self.atom_id)
        if raw_atom_id.ndim != 1 or raw_atom_id.size == 0:
            _fail("atom_id must be a nonempty one-dimensional array")
        n_atoms = int(raw_atom_id.size)
        raw_edge_lo = np.asarray(self.edge_lo_id)
        if raw_edge_lo.ndim != 1:
            _fail("edge_lo_id must be one-dimensional")
        n_edges = int(raw_edge_lo.size)

        float_shapes = {
            "cell_origin": (3,),
            "cell_matrix": (3, 3),
            "position_wrapped": (n_atoms, 3),
            "chi": (n_atoms,),
            "eta": (n_atoms,),
            "gamma": (n_atoms,),
            "source_b_s": (n_atoms,),
            "source_b_t_raw": (n_atoms,),
            "source_s_start": (n_atoms,),
            "source_t_start_raw": (n_atoms,),
            "source_s_final": (n_atoms,),
            "source_t_final_raw": (n_atoms,),
            "source_charge": (n_atoms,),
            "edge_displacement_source": (n_edges, 3),
            "edge_weight": (n_edges,),
        }
        for name, shape in float_shapes.items():
            object.__setattr__(
                self, name, _float_array(getattr(self, name), shape, name=name)
            )

        integer_specs = {
            "periodic": ((3,), np.dtype(np.uint8), 0, 1, True),
            "atom_id": (
                (n_atoms,),
                np.dtype(np.uint64),
                1,
                _U64_MAX,
                False,
            ),
            "atom_type": (
                (n_atoms,),
                np.dtype(np.uint32),
                1,
                _U32_MAX,
                False,
            ),
            "atomic_number": (
                (n_atoms,),
                np.dtype(np.uint16),
                1,
                118,
                False,
            ),
            "edge_lo_id": (
                (n_edges,),
                np.dtype(np.uint64),
                1,
                _U64_MAX,
                False,
            ),
            "edge_hi_id": (
                (n_edges,),
                np.dtype(np.uint64),
                1,
                _U64_MAX,
                False,
            ),
            "edge_image": (
                (n_edges, 3),
                np.dtype(np.int32),
                _I32_MIN,
                _I32_MAX,
                False,
            ),
        }
        for name, (shape, dtype, minimum, maximum, allow_bool) in integer_specs.items():
            object.__setattr__(
                self,
                name,
                _integer_array(
                    getattr(self, name),
                    shape,
                    name=name,
                    dtype=dtype,
                    minimum=minimum,
                    maximum=maximum,
                    allow_bool=allow_bool,
                ),
            )

        for name in (
            "cutoff_lower",
            "cutoff_upper",
            "source_u",
            "solver_tolerance",
        ):
            object.__setattr__(self, name, _f64_scalar(getattr(self, name), name=name))
        for name, minimum, maximum in (
            ("max_iterations", 1, _U32_MAX),
            ("history_depth", 1, _U32_MAX),
            ("matvecs_s", 1, _U64_MAX),
            ("matvecs_t", 1, _U64_MAX),
        ):
            object.__setattr__(
                self,
                name,
                _checked_int(
                    getattr(self, name),
                    name=name,
                    minimum=minimum,
                    maximum=maximum,
                ),
            )
        _validate_frame_structure(self)

    @property
    def n_atoms(self) -> int:
        return int(self.atom_id.size)

    @property
    def n_operator_entries(self) -> int:
        return int(self.edge_lo_id.size)

    @property
    def n_logical_pairs(self) -> int:
        return len(
            {
                (int(lo), int(hi))
                for lo, hi in zip(self.edge_lo_id, self.edge_hi_id, strict=True)
            }
        )


@dataclass(frozen=True, slots=True, init=False)
class EncodedQEqOperatorFrameV2:
    """Output-only canonical bytes and hashes returned by the v2 encoder."""

    manifest_bytes: bytes
    payload_bytes: bytes
    manifest_sha256: str
    payload_sha256: str

    def __init__(self, *args: object, **kwargs: object) -> None:
        _fail("EncodedQEqOperatorFrameV2 is output-only; use the v2 encoder")


def _make_encoded_frame(
    manifest_bytes: bytes,
    payload_bytes: bytes,
) -> EncodedQEqOperatorFrameV2:
    manifest = bytes(manifest_bytes)
    payload = bytes(payload_bytes)
    result = object.__new__(EncodedQEqOperatorFrameV2)
    object.__setattr__(result, "manifest_bytes", manifest)
    object.__setattr__(result, "payload_bytes", payload)
    object.__setattr__(result, "manifest_sha256", hashlib.sha256(manifest).hexdigest())
    object.__setattr__(result, "payload_sha256", hashlib.sha256(payload).hexdigest())
    return result


@dataclass(frozen=True, slots=True)
class LogicalDemandGraphV2:
    """Current-frame, image-collapsed logical communication demands."""

    frame: QEqOperatorFrameV2 = field(repr=False, compare=False)
    frame_manifest_sha256: str
    demands: tuple[tuple[int, tuple[int, ...]], ...]

    def __post_init__(self) -> None:
        if not isinstance(self.frame, QEqOperatorFrameV2):
            _fail("logical demand graph must bind QEqOperatorFrameV2")
        frame_hash = _validate_digest(
            self.frame_manifest_sha256, name="frame_manifest_sha256"
        )
        normalized: list[tuple[int, tuple[int, ...]]] = []
        previous_source = -1
        for source, consumers in self.demands:
            source_id = _checked_int(
                source, name="source_atom_id", minimum=1, maximum=_U64_MAX
            )
            if source_id <= previous_source:
                _fail("demand sources must be strictly increasing")
            consumer_tuple = tuple(
                _checked_int(
                    value,
                    name="consumer_atom_id",
                    minimum=1,
                    maximum=_U64_MAX,
                )
                for value in consumers
            )
            if not consumer_tuple:
                _fail("demand source must have at least one consumer")
            if tuple(sorted(set(consumer_tuple))) != consumer_tuple:
                _fail("demand consumers must be strictly increasing and unique")
            if source_id in consumer_tuple:
                _fail("logical demands must not retain self traffic")
            normalized.append((source_id, consumer_tuple))
            previous_source = source_id
        object.__setattr__(self, "frame_manifest_sha256", frame_hash)
        object.__setattr__(self, "demands", tuple(normalized))
        self._validate_frame_binding()

    def _validate_frame_binding(self) -> None:
        encoded = encode_qeq_operator_frame_v2(self.frame)
        if encoded.manifest_sha256 != self.frame_manifest_sha256:
            _fail("logical demand graph frame-manifest binding is inconsistent")
        expected = _expected_adjacency(self.frame)
        if self.demands != expected:
            _fail("logical demands do not exactly match the bound frame adjacency")
        atom_ids = {int(value) for value in self.frame.atom_id}
        for source, consumers in self.demands:
            if source not in atom_ids or any(
                value not in atom_ids for value in consumers
            ):
                _fail("logical demand references an atom absent from its bound frame")

    @property
    def canonical_bytes(self) -> bytes:
        return encode_logical_demand_graph_v2(self)

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.canonical_bytes).hexdigest()


@dataclass(frozen=True, slots=True)
class SourceNumericalReportV2:
    """Noncanonical diagnostic report for the frozen reference replay."""

    frame_manifest_sha256: str
    sparse_dense_checked: bool | None
    dense_reference_checked: bool | None
    source_u_recomputed: float
    source_u_abs_error: float
    source_rho_s: float
    source_rho_t_raw: float
    charge_reconstruction_max_abs_error: float
    neutrality_abs_error: float
    kkt_stationarity_inf: float
    kkt_backward_error: float
    direct_charge_max_abs_error: float | None
    direct_inverse_candidate_norm_product_replay: float | None
    interval_arithmetic_algorithm: str | None
    operator_interval_assembly_algorithm: str | None
    spd_certificate_algorithm: str | None
    kkt_inverse_certificate_algorithm: str | None
    spd_certified: bool
    kkt_inverse_certified: bool
    kkt_right_inverse_residual_inf_upper: float | None
    kkt_inverse_norm_inf_upper: float | None
    kkt_condition_inf_upper: float | None
    source_kkt_residual_inf_upper: float | None
    source_kkt_beta_upper: float | None
    direct_kkt_residual_inf_upper: float | None
    source_state_forward_error_inf_upper: float | None
    direct_state_forward_error_inf_upper: float | None
    source_direct_charge_difference_inf_upper: float | None
    source_charge_forward_error_inf_upper: float | None
    direct_agreement_allowance_inf_upper: float | None
    operator_symmetric: bool
    positive_definite_when_checked: bool | None
    source_converged_s: bool
    source_converged_t: bool
    envelope_numerically_conformant: bool
    bounded_direct_dense_qualified: bool
    scalable_numerical_qualified: bool
    failure_reasons: tuple[str, ...]
    cholesky_algorithm: str | None
    direct_algorithm: str | None
    matvec_count_history_reconstruction_verified: bool = False
    source_reconstruction_verified: bool = False
    evidence_eligible: bool = False

    def __post_init__(self) -> None:
        _validate_digest(self.frame_manifest_sha256, name="frame_manifest_sha256")
        if self.source_reconstruction_verified or self.evidence_eligible:
            _fail("diagnostic report cannot strengthen the v2 claim boundary")
        if self.matvec_count_history_reconstruction_verified:
            _fail("v2 does not authenticate source matvec/history reconstruction")
        if self.cholesky_algorithm not in (
            None,
            "scalar-rne-cholesky-unpivoted-canonical-v1",
        ):
            _fail("unexpected bounded Cholesky replay algorithm identifier")
        if self.direct_algorithm not in (
            None,
            "scalar-rne-gaussian-partial-pivot-low-row-tie-augmented-v1",
        ):
            _fail("unexpected bounded direct replay algorithm identifier")
        if self.interval_arithmetic_algorithm not in (
            None,
            _INTERVAL_ARITHMETIC_ALGORITHM,
        ):
            _fail("unexpected outward interval arithmetic algorithm identifier")
        if self.operator_interval_assembly_algorithm not in (
            None,
            _OPERATOR_INTERVAL_ASSEMBLY_ALGORITHM,
        ):
            _fail("unexpected operator interval assembly algorithm identifier")
        if self.spd_certificate_algorithm not in (
            None,
            _SPD_CERTIFICATE_ALGORITHM,
        ):
            _fail("unexpected SPD certificate algorithm identifier")
        if self.kkt_inverse_certificate_algorithm not in (
            None,
            _KKT_INVERSE_CERTIFICATE_ALGORITHM,
        ):
            _fail("unexpected KKT inverse certificate algorithm identifier")
        if (
            type(self.spd_certified) is not bool
            or type(self.kkt_inverse_certified) is not bool
        ):
            _fail("certificate flags must be booleans")

        if self.scalable_numerical_qualified:
            _fail("C0 never claims scalable numerical qualification")

        optional_metrics = (
            self.direct_charge_max_abs_error,
            self.direct_inverse_candidate_norm_product_replay,
            self.kkt_right_inverse_residual_inf_upper,
            self.kkt_inverse_norm_inf_upper,
            self.kkt_condition_inf_upper,
            self.source_kkt_residual_inf_upper,
            self.source_kkt_beta_upper,
            self.direct_kkt_residual_inf_upper,
            self.source_state_forward_error_inf_upper,
            self.direct_state_forward_error_inf_upper,
            self.source_direct_charge_difference_inf_upper,
            self.source_charge_forward_error_inf_upper,
            self.direct_agreement_allowance_inf_upper,
        )
        for value in optional_metrics:
            if value is not None and (not math.isfinite(value) or value < 0.0):
                _fail("numerical report optional metric is invalid")

        certificate_metrics = (
            self.kkt_inverse_norm_inf_upper,
            self.kkt_condition_inf_upper,
            self.source_kkt_residual_inf_upper,
            self.source_kkt_beta_upper,
            self.direct_kkt_residual_inf_upper,
            self.source_state_forward_error_inf_upper,
            self.direct_state_forward_error_inf_upper,
            self.source_direct_charge_difference_inf_upper,
            self.source_charge_forward_error_inf_upper,
            self.direct_agreement_allowance_inf_upper,
        )
        if self.interval_arithmetic_algorithm is None:
            if (
                self.operator_interval_assembly_algorithm is not None
                or self.spd_certificate_algorithm is not None
                or self.kkt_inverse_certificate_algorithm is not None
                or self.spd_certified
                or self.kkt_inverse_certified
                or self.kkt_right_inverse_residual_inf_upper is not None
                or any(value is not None for value in certificate_metrics)
                or self.cholesky_algorithm is not None
                or self.direct_algorithm is not None
                or self.sparse_dense_checked is not None
                or self.dense_reference_checked is not None
                or self.positive_definite_when_checked is not None
            ):
                _fail("above-cap report contains bounded certificate state")
        else:
            if self.positive_definite_when_checked != self.spd_certified:
                _fail(
                    "bounded positive-definite field must equal the SPD certificate flag"
                )
            if (
                self.operator_interval_assembly_algorithm
                != _OPERATOR_INTERVAL_ASSEMBLY_ALGORITHM
                or self.spd_certificate_algorithm != _SPD_CERTIFICATE_ALGORITHM
                or self.cholesky_algorithm is None
                or self.sparse_dense_checked is None
            ):
                _fail("bounded report lacks its SPD certificate closure")
        if self.spd_certified and self.spd_certificate_algorithm is None:
            _fail("SPD certificate flag lacks its algorithm identifier")
        if self.kkt_inverse_certificate_algorithm is None:
            if (
                self.kkt_inverse_certified
                or self.kkt_right_inverse_residual_inf_upper is not None
                or any(value is not None for value in certificate_metrics)
            ):
                _fail("KKT inverse certificate state lacks its algorithm identifier")
        if self.kkt_inverse_certified:
            if (
                not self.spd_certified
                or self.kkt_inverse_certificate_algorithm is None
                or self.kkt_right_inverse_residual_inf_upper is None
                or not self.kkt_right_inverse_residual_inf_upper < 1.0
                or any(value is None for value in certificate_metrics)
            ):
                _fail("KKT inverse certificate flag lacks its complete proof state")

            assert self.source_direct_charge_difference_inf_upper is not None
            assert self.source_charge_forward_error_inf_upper is not None
            assert self.direct_state_forward_error_inf_upper is not None
            if (
                self.source_charge_forward_error_inf_upper
                < self.source_direct_charge_difference_inf_upper
                or self.source_charge_forward_error_inf_upper
                < self.direct_state_forward_error_inf_upper
            ):
                _fail("source charge forward bound violates its triangle inequality")
        if self.dense_reference_checked is True and (
            not self.spd_certified or not self.kkt_inverse_certified
        ):
            _fail("dense qualification passed without both certificates")
        if self.bounded_direct_dense_qualified and (
            self.cholesky_algorithm is None
            or self.direct_algorithm is None
            or self.sparse_dense_checked is not True
            or self.dense_reference_checked is not True
            or not self.spd_certified
            or not self.kkt_inverse_certified
            or not self.operator_symmetric
        ):
            _fail("bounded qualification flag lacks its required checks")
        if self.bounded_direct_dense_qualified:
            assert self.direct_state_forward_error_inf_upper is not None
            assert self.source_charge_forward_error_inf_upper is not None
            assert self.direct_agreement_allowance_inf_upper is not None
            if (
                self.direct_state_forward_error_inf_upper
                > self.direct_agreement_allowance_inf_upper
                or self.source_charge_forward_error_inf_upper
                > self.direct_agreement_allowance_inf_upper
            ):
                _fail("bounded qualification exceeds its certified allowance")

        finite_metrics = (
            self.source_u_recomputed,
            self.source_u_abs_error,
            self.source_rho_s,
            self.source_rho_t_raw,
            self.charge_reconstruction_max_abs_error,
            self.neutrality_abs_error,
            self.kkt_stationarity_inf,
            self.kkt_backward_error,
        )
        if not all(math.isfinite(value) for value in finite_metrics):
            _fail("numerical report contains a nonfinite required metric")
        if any(value < 0.0 for value in finite_metrics[1:]):
            _fail("numerical report error metrics must be nonnegative")
        if self.envelope_numerically_conformant != (not self.failure_reasons):
            _fail("numerical report conformance flag disagrees with failures")
        if any(
            not isinstance(reason, str) or not reason for reason in self.failure_reasons
        ):
            _fail("numerical report failure reasons must be nonempty strings")


def _probe_binary64_rne() -> None:
    one = np.float64(1.0)
    half_ulp = np.float64(2.0**-53)
    with np.errstate(over="ignore", invalid="ignore"):
        tie_even_down = np.float64(one + half_ulp)
        tie_even_up = np.float64(one + np.float64(3.0) * half_ulp)
    if _f64_bits(tie_even_down) != _f64_bits(1.0):
        _fail("ambient arithmetic is not binary64 round-to-nearest ties-to-even")
    if _f64_bits(tie_even_up) != _f64_bits(1.0 + 2.0**-51):
        _fail("ambient arithmetic is not binary64 round-to-nearest ties-to-even")


def _cell_exact(
    frame: QEqOperatorFrameV2,
) -> tuple[
    tuple[
        tuple[Fraction, Fraction, Fraction],
        tuple[Fraction, Fraction, Fraction],
        tuple[Fraction, Fraction, Fraction],
    ],
    Fraction,
    tuple[
        tuple[Fraction, Fraction, Fraction],
        tuple[Fraction, Fraction, Fraction],
        tuple[Fraction, Fraction, Fraction],
    ],
]:
    rows = tuple(
        tuple(_fraction(frame.cell_matrix[row, column]) for column in range(3))
        for row in range(3)
    )
    a, b, c = rows
    cofactors = (_cross(b, c), _cross(c, a), _cross(a, b))
    volume = _dot(a, cofactors[0])
    return rows, volume, cofactors


def _reference_source_u(frame: QEqOperatorFrameV2) -> tuple[np.float64, np.float64]:
    _probe_binary64_rne()
    sum_s = _leftfold(
        frame.source_s_final,
        absolute=False,
        operation="leftfold(source_s_final)",
    )
    sum_t = _leftfold(
        frame.source_t_final_raw,
        absolute=False,
        operation="leftfold(source_t_final_raw)",
    )
    absolute_t = _leftfold(
        frame.source_t_final_raw,
        absolute=True,
        operation="leftfold(abs(source_t_final_raw))",
    )
    scale = np.float64(max(np.float64(1.0), absolute_t))
    unsafe_limit = _rn_mul(
        np.float64(2.0**-52),
        scale,
        operation="source t denominator safety limit",
    )
    if not sum_t < -unsafe_limit:
        _fail("source t denominator must be safely and strictly negative")
    numerator = _rn_sub(
        sum_s,
        np.float64(0.0),
        operation="source_u numerator",
    )
    source_u = _rn_div(numerator, sum_t, operation="source_u division")
    return source_u, sum_t


def _validate_frame_structure(frame: QEqOperatorFrameV2) -> None:
    if frame.atom_id.size > 1 and np.any(frame.atom_id[1:] <= frame.atom_id[:-1]):
        _fail("atom_id must be positive and strictly increasing")
    if not np.any(frame.chi != 0.0):
        _fail("chi must contain at least one numerically nonzero element")
    if np.any(frame.eta <= 0.0):
        _fail("eta must be strictly positive")
    if np.any(frame.gamma <= 0.0):
        _fail("gamma must be strictly positive")
    if not 0.0 < frame.solver_tolerance <= 1.0e-8:
        _fail("solver_tolerance must satisfy 0 < tolerance <= binary64(1e-8)")
    if frame.matvecs_s >= frame.max_iterations:
        _fail("source s solve did not converge before max_iterations")
    if frame.matvecs_t >= frame.max_iterations:
        _fail("source t solve did not converge before max_iterations")
    if frame.matvecs_s == 1 and not _same_f64_bits(
        frame.source_s_start, frame.source_s_final
    ):
        _fail("one-matvec s solve requires bit-identical start and final")
    if frame.matvecs_t == 1 and not _same_f64_bits(
        frame.source_t_start_raw, frame.source_t_final_raw
    ):
        _fail("one-matvec t solve requires bit-identical start and final")

    if frame.cutoff_lower == 0.0 and _f64_bits(frame.cutoff_lower) != 0:
        _fail("zero cutoff_lower must use positive-zero binary64 bits")
    if frame.cutoff_lower < 0.0 or frame.cutoff_upper <= frame.cutoff_lower:
        _fail("require finite 0 <= cutoff_lower < cutoff_upper")

    matrix = frame.cell_matrix
    for row, column in ((0, 1), (0, 2), (1, 2)):
        if _f64_bits(matrix[row, column]) != 0:
            _fail("restricted-triclinic structural zeros must be positive zero")
    if np.any(np.diag(matrix) <= 0.0):
        _fail("restricted-triclinic diagonal lengths must be positive")

    rows, volume, cofactors = _cell_exact(frame)
    if volume <= 0:
        _fail("cell determinant must be positive")
    cutoff = _fraction(frame.cutoff_upper)
    for axis in range(3):
        if int(frame.periodic[axis]) == 1:
            face_normal = cofactors[axis]
            if volume * volume <= cutoff * cutoff * _dot(face_normal, face_normal):
                _fail("periodic face height must be strictly greater than cutoff")

    origin = tuple(_fraction(value) for value in frame.cell_origin)
    relative_positions: list[tuple[Fraction, Fraction, Fraction]] = []
    for atom_index in range(frame.n_atoms):
        displacement = tuple(
            _fraction(frame.position_wrapped[atom_index, component]) - origin[component]
            for component in range(3)
        )
        relative_positions.append(displacement)
        for axis in range(3):
            fractional_numerator = _dot(displacement, cofactors[axis])
            if fractional_numerator < 0 or fractional_numerator >= volume:
                _fail("position_wrapped is not in the canonical primary cell")

    parameters_by_type: dict[int, tuple[int, int, int, int]] = {}
    for index in range(frame.n_atoms):
        atom_type = int(frame.atom_type[index])
        parameters = (
            int(frame.atomic_number[index]),
            _f64_bits(frame.chi[index]),
            _f64_bits(frame.eta[index]),
            _f64_bits(frame.gamma[index]),
        )
        previous = parameters_by_type.setdefault(atom_type, parameters)
        if previous != parameters:
            _fail("same atom_type must have bit-identical chemistry parameters")

    expected_b_s = _sign_xor_array(frame.chi)
    if not _same_f64_bits(frame.source_b_s, expected_b_s):
        _fail("source_b_s must be the sign-bit XOR of chi")
    negative_one_bits = _f64_bits(-1.0)
    if any(_f64_bits(value) != negative_one_bits for value in frame.source_b_t_raw):
        _fail("every source_b_t_raw element must be exact binary64 -1")

    atom_indices = {int(atom_id): index for index, atom_id in enumerate(frame.atom_id)}
    previous_key: tuple[int, int, int, int, int] | None = None
    epsilon_factor = Fraction(32, 2**53)
    displacement_cap = _fraction(
        struct.unpack(">d", bytes.fromhex("3ddb7cdfd9d7bdbb"))[0]
    )
    cutoff_squared = cutoff * cutoff
    for edge_index in range(frame.n_operator_entries):
        lo = int(frame.edge_lo_id[edge_index])
        hi = int(frame.edge_hi_id[edge_index])
        image = tuple(int(value) for value in frame.edge_image[edge_index])
        key = (lo, hi, image[0], image[1], image[2])
        if lo >= hi:
            _fail("operator edges must have canonical lo_id < hi_id endpoints")
        if lo not in atom_indices or hi not in atom_indices:
            _fail("operator edge references an unknown atom_id")
        if previous_key is not None and key <= previous_key:
            _fail("operator edge keys must be strictly increasing and unique")
        previous_key = key
        for axis in range(3):
            if int(frame.periodic[axis]) == 0 and image[axis] != 0:
                _fail("nonperiodic edge image component must be zero")
        if frame.edge_weight[edge_index] <= 0.0:
            _fail("edge_weight must be strictly positive")

        lo_index = atom_indices[lo]
        hi_index = atom_indices[hi]
        source_squared = Fraction(0)
        for component in range(3):
            lo_coordinate = relative_positions[lo_index][component]
            hi_coordinate = relative_positions[hi_index][component]
            image_terms = tuple(
                Fraction(image[axis]) * rows[axis][component] for axis in range(3)
            )
            exact = (
                hi_coordinate
                - lo_coordinate
                + image_terms[0]
                + image_terms[1]
                + image_terms[2]
            )
            source = _fraction(frame.edge_displacement_source[edge_index, component])
            l1_scale = max(
                Fraction(1),
                abs(hi_coordinate)
                + abs(lo_coordinate)
                + sum((abs(term) for term in image_terms), Fraction(0)),
            )
            allowed = epsilon_factor * l1_scale
            if allowed > displacement_cap:
                _fail("edge displacement resolvability bound exceeds binary64(1e-10)")
            if abs(source - exact) > allowed:
                _fail("edge source displacement exceeds the exact-rational bound")
            source_squared += source * source
        if source_squared > cutoff_squared:
            _fail("edge source displacement lies outside cutoff_upper")

    source_u, _ = _reference_source_u(frame)
    if _f64_bits(source_u) != _f64_bits(frame.source_u):
        _fail("source_u bits do not equal the frozen reference left-fold result")


def source_rhs_f64(frame: QEqOperatorFrameV2) -> FloatArray:
    """Return source RHS columns ``[-chi, -1]`` with payload bits retained."""

    if not isinstance(frame, QEqOperatorFrameV2):
        _fail("frame must be QEqOperatorFrameV2")
    return _immutable_array(np.column_stack((frame.source_b_s, frame.source_b_t_raw)))


def wafer_rhs_f64(frame: QEqOperatorFrameV2) -> FloatArray:
    """Return normalized WaferQEq RHS columns by exact sign-bit XOR."""

    source = source_rhs_f64(frame)
    second = _sign_xor_array(source[:, 1])
    return _immutable_array(np.column_stack((source[:, 0], second)))


def wafer_initial_auxiliary_f64(frame: QEqOperatorFrameV2) -> FloatArray:
    """Return ``[s_start, -t_start_raw]`` using an exact sign-bit transform."""

    return _immutable_array(
        np.column_stack(
            (frame.source_s_start, _sign_xor_array(frame.source_t_start_raw))
        )
    )


def wafer_source_auxiliary_f64(frame: QEqOperatorFrameV2) -> FloatArray:
    """Return final normalized ``[s, -t_raw]`` auxiliary columns."""

    return _immutable_array(
        np.column_stack(
            (frame.source_s_final, _sign_xor_array(frame.source_t_final_raw))
        )
    )


def _reference_apply(frame: QEqOperatorFrameV2, x: FloatArray) -> FloatArray:
    if x.ndim == 1:
        result = np.empty(frame.n_atoms, dtype=np.float64)
        for index in range(frame.n_atoms):
            result[index] = _rn_mul(
                np.float64(frame.eta[index]),
                np.float64(x[index]),
                operation="reference Hx diagonal product",
            )
        atom_indices = {
            int(atom_id): index for index, atom_id in enumerate(frame.atom_id)
        }
        for edge_index in range(frame.n_operator_entries):
            lo = atom_indices[int(frame.edge_lo_id[edge_index])]
            hi = atom_indices[int(frame.edge_hi_id[edge_index])]
            weight = np.float64(frame.edge_weight[edge_index])
            lo_term = _rn_mul(
                weight,
                np.float64(x[hi]),
                operation="reference Hx edge product",
            )
            result[lo] = _rn_add(
                np.float64(result[lo]),
                lo_term,
                operation="reference Hx edge accumulation",
            )
            hi_term = _rn_mul(
                weight,
                np.float64(x[lo]),
                operation="reference Hx edge product",
            )
            result[hi] = _rn_add(
                np.float64(result[hi]),
                hi_term,
                operation="reference Hx edge accumulation",
            )
        return result

    columns = [
        _reference_apply(frame, np.asarray(x[:, column], dtype=np.float64))
        for column in range(x.shape[1])
    ]
    return np.column_stack(columns)


def apply_operator_f64(
    frame: QEqOperatorFrameV2,
    x: ArrayLike,
) -> FloatArray:
    """Apply the sparse symmetric operator in frozen reference edge order."""

    vector = np.asarray(x, dtype=np.float64)
    if vector.ndim == 1:
        if vector.shape != (frame.n_atoms,):
            _fail("operator input must have shape (N,) or (N,K)")
    elif vector.ndim == 2:
        if vector.shape[0] != frame.n_atoms:
            _fail("operator input must have shape (N,) or (N,K)")
    else:
        _fail("operator input must have shape (N,) or (N,K)")
    if not np.all(np.isfinite(vector)):
        _fail("operator input must contain only finite binary64 values")
    return _immutable_array(_reference_apply(frame, vector))


def _assemble_dense_reference(frame: QEqOperatorFrameV2) -> FloatArray:
    dense = np.zeros((frame.n_atoms, frame.n_atoms), dtype=np.float64)
    dense[np.diag_indices(frame.n_atoms)] = frame.eta
    atom_indices = {int(atom_id): index for index, atom_id in enumerate(frame.atom_id)}
    for edge_index in range(frame.n_operator_entries):
        lo = atom_indices[int(frame.edge_lo_id[edge_index])]
        hi = atom_indices[int(frame.edge_hi_id[edge_index])]
        weight = np.float64(frame.edge_weight[edge_index])
        dense[lo, hi] = _rn_add(
            np.float64(dense[lo, hi]),
            weight,
            operation="dense H edge accumulation",
        )
        dense[hi, lo] = _rn_add(
            np.float64(dense[hi, lo]),
            weight,
            operation="dense H edge accumulation",
        )
    return dense


def _dense_matvec_reference(matrix: FloatArray, vector: FloatArray) -> FloatArray:
    result = np.empty(matrix.shape[0], dtype=np.float64)
    for row in range(matrix.shape[0]):
        accumulator = np.float64(0.0)
        for column in range(matrix.shape[1]):
            product = _rn_mul(
                np.float64(matrix[row, column]),
                np.float64(vector[column]),
                operation="dense reference matrix-vector product",
            )
            accumulator = _rn_add(
                accumulator,
                product,
                operation="dense reference row left-fold",
            )
        result[row] = accumulator
    return result


def _row_sum_inf_norm(matrix: FloatArray, *, operation: str) -> np.float64:
    maximum = np.float64(0.0)
    for row in range(matrix.shape[0]):
        row_sum = _leftfold(
            matrix[row],
            absolute=True,
            operation=f"{operation} row left-fold",
        )
        maximum = np.float64(max(maximum, row_sum))
    return maximum


def _validate_interval(value: Interval, *, operation: str) -> Interval:
    lower = np.float64(value[0])
    upper = np.float64(value[1])
    if not np.isfinite(lower) or not np.isfinite(upper) or lower > upper:
        _fail(f"{operation} received an invalid finite interval")
    return lower, upper


def _outward_bound(
    rounded: np.float64,
    direction: np.float64,
    *,
    operation: str,
) -> np.float64:
    if not np.isfinite(rounded):
        _fail(f"nonfinite intermediate in {operation}")
    with np.errstate(over="ignore", under="ignore", invalid="ignore"):
        expanded = np.float64(np.nextafter(rounded, direction))
    if not np.isfinite(expanded):
        _fail(f"nonfinite outward bound in {operation}")
    return expanded


def _outward_binary_bounds(
    left: np.float64,
    right: np.float64,
    *,
    operator: str,
    operation: str,
) -> Interval:
    with np.errstate(divide="ignore", invalid="ignore", over="ignore", under="ignore"):
        if operator == "+":
            rounded = np.float64(left + right)
        elif operator == "-":
            rounded = np.float64(left - right)
        elif operator == "*":
            rounded = np.float64(left * right)
        elif operator == "/":
            rounded = np.float64(left / right)
        else:  # pragma: no cover - closed private dispatch
            _fail("unknown outward interval operation")
    return (
        _outward_bound(
            rounded,
            np.float64(-np.inf),
            operation=f"{operation} lower",
        ),
        _outward_bound(
            rounded,
            np.float64(np.inf),
            operation=f"{operation} upper",
        ),
    )


def _interval_add(left: Interval, right: Interval, *, operation: str) -> Interval:
    left = _validate_interval(left, operation=operation)
    right = _validate_interval(right, operation=operation)
    lower = _outward_binary_bounds(
        left[0],
        right[0],
        operator="+",
        operation=operation,
    )[0]
    upper = _outward_binary_bounds(
        left[1],
        right[1],
        operator="+",
        operation=operation,
    )[1]
    return lower, upper


def _interval_subtract(
    left: Interval,
    right: Interval,
    *,
    operation: str,
) -> Interval:
    left = _validate_interval(left, operation=operation)
    right = _validate_interval(right, operation=operation)
    lower = _outward_binary_bounds(
        left[0],
        right[1],
        operator="-",
        operation=operation,
    )[0]
    upper = _outward_binary_bounds(
        left[1],
        right[0],
        operator="-",
        operation=operation,
    )[1]
    return lower, upper


def _interval_multiply(
    left: Interval,
    right: Interval,
    *,
    operation: str,
) -> Interval:
    left = _validate_interval(left, operation=operation)
    right = _validate_interval(right, operation=operation)
    candidates = [
        _outward_binary_bounds(
            left_value,
            right_value,
            operator="*",
            operation=operation,
        )
        for left_value in left
        for right_value in right
    ]
    return (
        min(candidate[0] for candidate in candidates),
        max(candidate[1] for candidate in candidates),
    )


def _interval_divide(
    numerator: Interval,
    denominator: Interval,
    *,
    operation: str,
) -> Interval:
    numerator = _validate_interval(numerator, operation=operation)
    denominator = _validate_interval(denominator, operation=operation)
    if denominator[0] <= 0.0 <= denominator[1]:
        _fail(f"{operation} denominator interval contains zero")
    candidates = [
        _outward_binary_bounds(
            numerator_value,
            denominator_value,
            operator="/",
            operation=operation,
        )
        for numerator_value in numerator
        for denominator_value in denominator
    ]
    return (
        min(candidate[0] for candidate in candidates),
        max(candidate[1] for candidate in candidates),
    )


def _singleton_interval_matrix(matrix: FloatArray) -> IntervalMatrix:
    if matrix.ndim != 2:
        _fail("singleton interval input must be a matrix")
    if not np.all(np.isfinite(matrix)):
        _fail("singleton interval input must be finite")
    return [
        [
            (np.float64(matrix[row, column]), np.float64(matrix[row, column]))
            for column in range(matrix.shape[1])
        ]
        for row in range(matrix.shape[0])
    ]


def _assemble_interval_operator(frame: QEqOperatorFrameV2) -> IntervalMatrix:
    size = frame.n_atoms
    zero: Interval = (np.float64(0.0), np.float64(0.0))
    matrix: IntervalMatrix = [[zero for _ in range(size)] for _ in range(size)]
    for index in range(size):
        eta = np.float64(frame.eta[index])
        matrix[index][index] = (eta, eta)
    atom_indices = {int(atom_id): index for index, atom_id in enumerate(frame.atom_id)}
    for edge_index in range(frame.n_operator_entries):
        lo = atom_indices[int(frame.edge_lo_id[edge_index])]
        hi = atom_indices[int(frame.edge_hi_id[edge_index])]
        weight = np.float64(frame.edge_weight[edge_index])
        singleton = (weight, weight)
        matrix[lo][hi] = _interval_add(
            matrix[lo][hi],
            singleton,
            operation=f"interval H edge accumulation {edge_index} lo-hi",
        )
        matrix[hi][lo] = _interval_add(
            matrix[hi][lo],
            singleton,
            operation=f"interval H edge accumulation {edge_index} hi-lo",
        )
    return matrix


def _kkt_interval_matrix(operator: IntervalMatrix) -> IntervalMatrix:
    size = len(operator)
    if any(len(row) != size for row in operator):
        _fail("interval H must be square")
    zero: Interval = (np.float64(0.0), np.float64(0.0))
    one: Interval = (np.float64(1.0), np.float64(1.0))
    matrix: IntervalMatrix = [[zero for _ in range(size + 1)] for _ in range(size + 1)]
    for row in range(size):
        for column in range(size):
            matrix[row][column] = _validate_interval(
                operator[row][column],
                operation=f"interval KKT H ({row},{column})",
            )
        matrix[row][size] = one
        matrix[size][row] = one
    return matrix


def _validate_square_interval_matrix(
    matrix: IntervalMatrix,
    *,
    operation: str,
) -> int:
    size = len(matrix)
    if any(len(row) != size for row in matrix):
        _fail(f"{operation} input must be square")
    for row in range(size):
        for column in range(size):
            _validate_interval(
                matrix[row][column],
                operation=f"{operation} ({row},{column})",
            )
    return size


def _outward_interval_ldlt_spd_certificate(matrix: IntervalMatrix) -> None:
    size = _validate_square_interval_matrix(matrix, operation="interval LDLT")
    for row in range(size):
        for column in range(size):
            if matrix[row][column] != matrix[column][row]:
                _fail("interval LDLT input must be exactly symmetric")
    zero: Interval = (np.float64(0.0), np.float64(0.0))
    one: Interval = (np.float64(1.0), np.float64(1.0))
    lower: list[list[Interval]] = [[zero for _ in range(size)] for _ in range(size)]
    diagonal: list[Interval] = [zero for _ in range(size)]
    for row in range(size):
        for column in range(row + 1):
            accumulator = zero
            for inner in range(column):
                factor_product = _interval_multiply(
                    lower[row][inner],
                    lower[column][inner],
                    operation=f"interval LDLT ({row},{column}) factor product {inner}",
                )
                summand = _interval_multiply(
                    factor_product,
                    diagonal[inner],
                    operation=f"interval LDLT ({row},{column}) diagonal product {inner}",
                )
                accumulator = _interval_add(
                    accumulator,
                    summand,
                    operation=f"interval LDLT ({row},{column}) fold {inner}",
                )
            remainder = _interval_subtract(
                matrix[row][column],
                accumulator,
                operation=f"interval LDLT ({row},{column}) remainder",
            )
            if row == column:
                if remainder[0] <= 0.0:
                    _fail("outward interval LDLT cannot certify a positive pivot")
                diagonal[row] = remainder
                lower[row][row] = one
            else:
                lower[row][column] = _interval_divide(
                    remainder,
                    diagonal[column],
                    operation=f"interval LDLT ({row},{column}) division",
                )


def _interval_absolute_bounds(value: Interval, *, operation: str) -> Interval:
    lower, upper = _validate_interval(value, operation=operation)
    if lower <= 0.0 <= upper:
        return np.float64(0.0), np.float64(max(abs(lower), abs(upper)))
    return (
        np.float64(min(abs(lower), abs(upper))),
        np.float64(max(abs(lower), abs(upper))),
    )


def _outward_interval_matrix_inf_norm_bounds(
    matrix: IntervalMatrix,
    *,
    operation: str,
) -> Interval:
    size = _validate_square_interval_matrix(matrix, operation=operation)
    lower = np.float64(0.0)
    upper = np.float64(0.0)
    for row_index in range(size):
        row_sum: Interval = (np.float64(0.0), np.float64(0.0))
        for column_index in range(size):
            magnitude = _interval_absolute_bounds(
                matrix[row_index][column_index],
                operation=f"{operation} magnitude ({row_index},{column_index})",
            )
            row_sum = _interval_add(
                row_sum,
                magnitude,
                operation=f"{operation} row {row_index} sum {column_index}",
            )
        lower = np.float64(max(lower, row_sum[0]))
        upper = np.float64(max(upper, row_sum[1]))
    return lower, upper


def _outward_matrix_inf_norm_bounds(
    matrix: FloatArray,
    *,
    operation: str,
) -> Interval:
    return _outward_interval_matrix_inf_norm_bounds(
        _singleton_interval_matrix(matrix),
        operation=operation,
    )


def _outward_linear_residual_inf_upper(
    matrix: IntervalMatrix,
    solution: FloatArray,
    rhs: FloatArray,
    *,
    operation: str,
) -> np.float64:
    size = _validate_square_interval_matrix(matrix, operation=operation)
    if solution.shape != (size,) or rhs.shape != (size,):
        _fail(f"{operation} has incompatible shapes")
    maximum = np.float64(0.0)
    for row in range(size):
        action: Interval = (np.float64(0.0), np.float64(0.0))
        for column in range(size):
            state_value = np.float64(solution[column])
            product = _interval_multiply(
                matrix[row][column],
                (state_value, state_value),
                operation=f"{operation} row {row} product {column}",
            )
            action = _interval_add(
                action,
                product,
                operation=f"{operation} row {row} fold {column}",
            )
        target = np.float64(rhs[row])
        residual = _interval_subtract(
            action,
            (target, target),
            operation=f"{operation} row {row} residual",
        )
        maximum = np.float64(max(maximum, abs(residual[0]), abs(residual[1])))
    return maximum


def _outward_right_inverse_residual_inf_upper(
    matrix: IntervalMatrix,
    inverse: FloatArray,
) -> np.float64:
    size = _validate_square_interval_matrix(
        matrix,
        operation="right-inverse certificate",
    )
    if inverse.shape != (size, size):
        _fail("right-inverse certificate has incompatible shapes")
    maximum = np.float64(0.0)
    for row in range(size):
        row_sum: Interval = (np.float64(0.0), np.float64(0.0))
        for column in range(size):
            action: Interval = (np.float64(0.0), np.float64(0.0))
            for inner in range(size):
                inverse_value = np.float64(inverse[inner, column])
                product = _interval_multiply(
                    matrix[row][inner],
                    (inverse_value, inverse_value),
                    operation=f"right-inverse ({row},{column}) product {inner}",
                )
                action = _interval_add(
                    action,
                    product,
                    operation=f"right-inverse ({row},{column}) fold {inner}",
                )
            identity = np.float64(1.0 if row == column else 0.0)
            residual = _interval_subtract(
                (identity, identity),
                action,
                operation=f"right-inverse ({row},{column}) residual",
            )
            magnitude_upper = np.float64(max(abs(residual[0]), abs(residual[1])))
            row_sum = _interval_add(
                row_sum,
                (magnitude_upper, magnitude_upper),
                operation=f"right-inverse row {row} norm {column}",
            )
        maximum = np.float64(max(maximum, row_sum[1]))
    return maximum


def _outward_neumann_inverse_certificate(
    matrix: IntervalMatrix,
    inverse: FloatArray,
) -> tuple[np.float64, np.float64 | None, np.float64 | None]:
    residual_upper = _outward_right_inverse_residual_inf_upper(matrix, inverse)
    if not residual_upper < 1.0:
        return residual_upper, None, None
    denominator_lower = _interval_subtract(
        (np.float64(1.0), np.float64(1.0)),
        (residual_upper, residual_upper),
        operation="Neumann inverse denominator",
    )[0]
    if denominator_lower <= 0.0:
        return residual_upper, None, None
    inverse_candidate_norm_upper = _outward_matrix_inf_norm_bounds(
        inverse,
        operation="KKT inverse candidate norm",
    )[1]
    inverse_norm_upper = _interval_divide(
        (inverse_candidate_norm_upper, inverse_candidate_norm_upper),
        (denominator_lower, denominator_lower),
        operation="Neumann inverse norm",
    )[1]
    matrix_norm_upper = _outward_interval_matrix_inf_norm_bounds(
        matrix,
        operation="interval KKT matrix norm",
    )[1]
    condition_upper = _interval_multiply(
        (matrix_norm_upper, matrix_norm_upper),
        (inverse_norm_upper, inverse_norm_upper),
        operation="KKT condition upper bound",
    )[1]
    return residual_upper, inverse_norm_upper, condition_upper


def _outward_vector_difference_inf_upper(
    left: FloatArray,
    right: FloatArray,
    *,
    operation: str,
) -> np.float64:
    if left.shape != right.shape or left.ndim != 1:
        _fail(f"{operation} has incompatible vector shapes")
    maximum = np.float64(0.0)
    for index in range(left.size):
        difference = _interval_subtract(
            (np.float64(left[index]), np.float64(left[index])),
            (np.float64(right[index]), np.float64(right[index])),
            operation=f"{operation} element {index}",
        )
        maximum = np.float64(max(maximum, abs(difference[0]), abs(difference[1])))
    return maximum


def _scalar_rne_cholesky(matrix: FloatArray) -> FloatArray:
    size = matrix.shape[0]
    lower = np.zeros_like(matrix)
    for row in range(size):
        for column in range(row + 1):
            accumulator = np.float64(0.0)
            for inner in range(column):
                product = _rn_mul(
                    np.float64(lower[row, inner]),
                    np.float64(lower[column, inner]),
                    operation="scalar Cholesky product",
                )
                accumulator = _rn_add(
                    accumulator,
                    product,
                    operation="scalar Cholesky left-fold",
                )
            remainder = _rn_sub(
                np.float64(matrix[row, column]),
                accumulator,
                operation="scalar Cholesky remainder",
            )
            if row == column:
                if remainder <= 0.0:
                    _fail("bounded dense H is not positive definite")
                lower[row, column] = _rn_sqrt(
                    remainder, operation="scalar Cholesky square root"
                )
            else:
                lower[row, column] = _rn_div(
                    remainder,
                    np.float64(lower[column, column]),
                    operation="scalar Cholesky division",
                )
    return lower


def _partial_pivot_solve_and_inverse(
    matrix: FloatArray,
    rhs: FloatArray,
) -> tuple[FloatArray, FloatArray]:
    size = matrix.shape[0]
    coefficients = np.array(matrix, dtype=np.float64, copy=True)
    augmented_rhs = np.empty((size, size + 1), dtype=np.float64)
    augmented_rhs[:, 0] = rhs
    augmented_rhs[:, 1:] = np.eye(size, dtype=np.float64)

    for pivot_column in range(size):
        pivot_row = pivot_column
        pivot_abs = abs(np.float64(coefficients[pivot_row, pivot_column]))
        for candidate in range(pivot_column + 1, size):
            candidate_abs = abs(np.float64(coefficients[candidate, pivot_column]))
            if candidate_abs > pivot_abs:
                pivot_abs = candidate_abs
                pivot_row = candidate
        if pivot_abs == 0.0 or not np.isfinite(pivot_abs):
            _fail("deterministic KKT elimination found a singular pivot")
        if pivot_row != pivot_column:
            coefficients[[pivot_column, pivot_row], :] = coefficients[
                [pivot_row, pivot_column], :
            ]
            augmented_rhs[[pivot_column, pivot_row], :] = augmented_rhs[
                [pivot_row, pivot_column], :
            ]

        pivot = np.float64(coefficients[pivot_column, pivot_column])
        for row in range(pivot_column + 1, size):
            factor = _rn_div(
                np.float64(coefficients[row, pivot_column]),
                pivot,
                operation="deterministic elimination factor",
            )
            coefficients[row, pivot_column] = np.float64(0.0)
            for column in range(pivot_column + 1, size):
                product = _rn_mul(
                    factor,
                    np.float64(coefficients[pivot_column, column]),
                    operation="deterministic elimination product",
                )
                coefficients[row, column] = _rn_sub(
                    np.float64(coefficients[row, column]),
                    product,
                    operation="deterministic elimination subtraction",
                )
            for rhs_column in range(size + 1):
                product = _rn_mul(
                    factor,
                    np.float64(augmented_rhs[pivot_column, rhs_column]),
                    operation="deterministic RHS elimination product",
                )
                augmented_rhs[row, rhs_column] = _rn_sub(
                    np.float64(augmented_rhs[row, rhs_column]),
                    product,
                    operation="deterministic RHS elimination subtraction",
                )

    solutions = np.zeros_like(augmented_rhs)
    for rhs_column in range(size + 1):
        for row in range(size - 1, -1, -1):
            accumulator = np.float64(0.0)
            for column in range(row + 1, size):
                product = _rn_mul(
                    np.float64(coefficients[row, column]),
                    np.float64(solutions[column, rhs_column]),
                    operation="deterministic back-substitution product",
                )
                accumulator = _rn_add(
                    accumulator,
                    product,
                    operation="deterministic back-substitution left-fold",
                )
            numerator = _rn_sub(
                np.float64(augmented_rhs[row, rhs_column]),
                accumulator,
                operation="deterministic back-substitution numerator",
            )
            solutions[row, rhs_column] = _rn_div(
                numerator,
                np.float64(coefficients[row, row]),
                operation="deterministic back-substitution division",
            )
    return solutions[:, 0], solutions[:, 1:]


def _residual_metrics(
    frame: QEqOperatorFrameV2,
    rhs: FloatArray,
    solution: FloatArray,
) -> tuple[np.float64, np.float64]:
    action = _reference_apply(frame, solution)
    residual = np.empty(frame.n_atoms, dtype=np.float64)
    raw_terms = np.empty(frame.n_atoms, dtype=np.float64)
    scaled_terms = np.empty(frame.n_atoms, dtype=np.float64)
    denominator_terms = np.empty(frame.n_atoms, dtype=np.float64)
    for index in range(frame.n_atoms):
        residual[index] = _rn_sub(
            np.float64(rhs[index]),
            np.float64(action[index]),
            operation="dual residual subtraction",
        )
        square = _rn_mul(
            np.float64(residual[index]),
            np.float64(residual[index]),
            operation="dual residual square",
        )
        raw_terms[index] = square
        scaled_terms[index] = _rn_div(
            square,
            np.float64(frame.eta[index]),
            operation="dual preconditioned residual term",
        )
        denominator_terms[index] = _rn_mul(
            np.float64(rhs[index]),
            np.float64(rhs[index]),
            operation="dual RHS square",
        )
    raw_sum = _leftfold(
        raw_terms, absolute=False, operation="dual residual l2 square left-fold"
    )
    numerator = _leftfold(
        scaled_terms,
        absolute=False,
        operation="dual scaled residual numerator left-fold",
    )
    denominator = _leftfold(
        denominator_terms,
        absolute=False,
        operation="dual scaled residual denominator left-fold",
    )
    if denominator <= 0.0:
        _fail("dual scaled residual denominator must be positive")
    residual_l2 = _rn_sqrt(raw_sum, operation="dual residual l2 square root")
    rho = _rn_div(
        _rn_sqrt(numerator, operation="dual scaled residual numerator root"),
        _rn_sqrt(denominator, operation="dual scaled residual denominator root"),
        operation="dual scaled residual ratio",
    )
    return residual_l2, rho


def _kkt_rows(
    frame: QEqOperatorFrameV2,
) -> tuple[list[dict[int, np.float64]], np.float64]:
    rows: list[dict[int, np.float64]] = [
        {index: np.float64(frame.eta[index]), frame.n_atoms: np.float64(1.0)}
        for index in range(frame.n_atoms)
    ]
    rows.append(
        {index: np.float64(1.0) for index in range(frame.n_atoms)}
        | {frame.n_atoms: np.float64(0.0)}
    )
    atom_indices = {int(atom_id): index for index, atom_id in enumerate(frame.atom_id)}
    for edge_index in range(frame.n_operator_entries):
        lo = atom_indices[int(frame.edge_lo_id[edge_index])]
        hi = atom_indices[int(frame.edge_hi_id[edge_index])]
        weight = np.float64(frame.edge_weight[edge_index])
        rows[lo][hi] = _rn_add(
            rows[lo].get(hi, np.float64(0.0)),
            weight,
            operation="sparse KKT H assembly",
        )
        rows[hi][lo] = _rn_add(
            rows[hi].get(lo, np.float64(0.0)),
            weight,
            operation="sparse KKT H assembly",
        )
    norm = np.float64(0.0)
    for row in rows:
        row_sum = np.float64(0.0)
        for column in sorted(row):
            row_sum = _rn_add(
                row_sum,
                np.float64(abs(row.get(column, np.float64(0.0)))),
                operation="sparse KKT infinity row norm",
            )
        norm = np.float64(max(norm, row_sum))
    return rows, norm


def _evaluate_numerical(
    frame: QEqOperatorFrameV2,
    *,
    frame_manifest_sha256: str,
    dense_atom_limit: int,
) -> tuple[SourceNumericalReportV2, tuple[str, ...]]:
    _probe_binary64_rne()
    failures: list[str] = []
    source_u, _ = _reference_source_u(frame)
    source_u_error = float(
        abs(
            _rn_sub(
                source_u,
                np.float64(frame.source_u),
                operation="source_u report difference",
            )
        )
    )
    s_l2, s_rho = _residual_metrics(frame, frame.source_b_s, frame.source_s_final)
    t_l2, t_rho = _residual_metrics(
        frame, frame.source_b_t_raw, frame.source_t_final_raw
    )
    residual_limit = np.float64(
        max(
            _rn_mul(
                np.float64(1.05),
                np.float64(frame.solver_tolerance),
                operation="source residual limit",
            ),
            np.float64(5.0e-14),
        )
    )
    converged_s = bool(s_rho <= residual_limit)
    converged_t = bool(t_rho <= residual_limit)
    if not converged_s:
        failures.append("source s residual exceeds residual_limit")
    if not converged_t:
        failures.append("source t residual exceeds residual_limit")

    reconstructed = np.empty(frame.n_atoms, dtype=np.float64)
    charge_error = np.float64(0.0)
    charge_scale = np.float64(1.0)
    for index in range(frame.n_atoms):
        product = _rn_mul(
            source_u,
            np.float64(frame.source_t_final_raw[index]),
            operation="charge reconstruction product",
        )
        reconstructed[index] = _rn_sub(
            np.float64(frame.source_s_final[index]),
            product,
            operation="charge reconstruction subtraction",
        )
        difference = abs(
            _rn_sub(
                np.float64(reconstructed[index]),
                np.float64(frame.source_charge[index]),
                operation="charge reconstruction error",
            )
        )
        charge_error = np.float64(max(charge_error, difference))
        charge_scale = np.float64(
            max(charge_scale, abs(np.float64(frame.source_charge[index])))
        )
    charge_limit = _rn_mul(
        np.float64(5.0e-12),
        charge_scale,
        operation="charge reconstruction limit",
    )
    if charge_error > charge_limit:
        failures.append("source charge reconstruction exceeds its limit")

    charge_sum = _leftfold(
        frame.source_charge,
        absolute=False,
        operation="neutrality charge left-fold",
    )
    charge_l1 = _leftfold(
        frame.source_charge,
        absolute=True,
        operation="neutrality absolute-charge left-fold",
    )
    neutrality_limit = _rn_mul(
        np.float64(5.0e-12),
        np.float64(max(np.float64(1.0), charge_l1)),
        operation="neutrality limit",
    )
    neutrality_error = np.float64(abs(charge_sum))
    if neutrality_error > neutrality_limit:
        failures.append("source charge violates neutral total charge")

    kkt_rows, kkt_norm = _kkt_rows(frame)
    wafer_lambda = np.float64(_sign_xor_scalar(source_u))
    state = np.concatenate((frame.source_charge, [wafer_lambda]))
    rhs = np.concatenate((frame.source_b_s, [np.float64(0.0)]))
    residual = np.empty(frame.n_atoms + 1, dtype=np.float64)
    for row_index, row in enumerate(kkt_rows):
        accumulator = np.float64(0.0)
        for column in sorted(row):
            product = _rn_mul(
                row.get(column, np.float64(0.0)),
                np.float64(state[column]),
                operation="KKT matrix-vector product",
            )
            accumulator = _rn_add(
                accumulator,
                product,
                operation="KKT row left-fold",
            )
        residual[row_index] = _rn_sub(
            accumulator,
            np.float64(rhs[row_index]),
            operation="KKT residual subtraction",
        )
    stationarity_inf = np.float64(
        max(abs(value) for value in residual[: frame.n_atoms])
    )
    residual_inf = np.float64(max(abs(value) for value in residual))
    state_inf = np.float64(max(abs(value) for value in state))
    rhs_inf = np.float64(max(abs(value) for value in rhs))
    beta_denominator = _rn_add(
        _rn_mul(
            kkt_norm,
            state_inf,
            operation="KKT backward-error denominator product",
        ),
        rhs_inf,
        operation="KKT backward-error denominator sum",
    )
    if beta_denominator <= 0.0:
        _fail("KKT backward-error denominator must be positive")
    beta = _rn_div(
        residual_inf,
        beta_denominator,
        operation="KKT backward error",
    )
    kkt_limit = np.float64(
        max(
            _rn_mul(
                np.float64(8.0),
                residual_limit,
                operation="KKT residual-derived limit",
            ),
            np.float64(5.0e-12),
        )
    )
    if beta > kkt_limit:
        failures.append("KKT backward error exceeds kkt_limit")

    sparse_dense: bool | None = None
    dense_checked: bool | None = None
    symmetric = True
    positive_definite: bool | None = None
    direct_error: float | None = None
    inverse_candidate_product_replay: float | None = None
    interval_arithmetic_algorithm: str | None = None
    operator_interval_assembly_algorithm: str | None = None
    spd_certificate_algorithm: str | None = None
    kkt_inverse_certificate_algorithm: str | None = None
    spd_certified = False
    kkt_inverse_certified = False
    right_inverse_residual_upper: float | None = None
    inverse_norm_upper: float | None = None
    condition_inf_upper: float | None = None
    source_residual_upper: float | None = None
    source_beta_upper: float | None = None
    direct_residual_upper: float | None = None
    source_forward_error_upper: float | None = None
    direct_forward_error_upper: float | None = None
    source_direct_difference_upper: float | None = None
    source_charge_forward_error_upper: float | None = None
    direct_agreement_allowance_upper: float | None = None
    cholesky_algorithm: str | None = None
    direct_algorithm: str | None = None
    if frame.n_atoms <= dense_atom_limit:
        interval_arithmetic_algorithm = _INTERVAL_ARITHMETIC_ALGORITHM
        operator_interval_assembly_algorithm = _OPERATOR_INTERVAL_ASSEMBLY_ALGORITHM
        spd_certificate_algorithm = _SPD_CERTIFICATE_ALGORITHM
        dense = _assemble_dense_reference(frame)
        interval_h = _assemble_interval_operator(frame)
        symmetric = bool(np.array_equal(dense.view(np.uint64), dense.T.view(np.uint64)))
        sparse_dense = True
        for column in range(frame.n_atoms):
            basis = np.zeros(frame.n_atoms, dtype=np.float64)
            basis[column] = np.float64(1.0)
            sparse_action = _reference_apply(frame, basis)
            dense_action = _dense_matvec_reference(dense, basis)
            if not np.array_equal(
                sparse_action.view(np.uint64), dense_action.view(np.uint64)
            ):
                sparse_dense = False
                break
        if not sparse_dense:
            failures.append("standard-basis sparse/dense actions differ bitwise")

        cholesky_algorithm = "scalar-rne-cholesky-unpivoted-canonical-v1"
        scalar_cholesky_ok = True
        try:
            _scalar_rne_cholesky(dense)
        except QEqOperatorV2Error:
            scalar_cholesky_ok = False
            failures.append("bounded dense H failed scalar-RNE Cholesky replay")

        try:
            _outward_interval_ldlt_spd_certificate(interval_h)
        except QEqOperatorV2Error:
            failures.append(
                "exact payload H failed outward interval LDLT SPD certificate"
            )
        else:
            spd_certified = True
        positive_definite = spd_certified
        dense_checked = False

        if scalar_cholesky_ok and spd_certified:
            size = frame.n_atoms + 1
            kkt = np.zeros((size, size), dtype=np.float64)
            kkt[: frame.n_atoms, : frame.n_atoms] = dense
            kkt[: frame.n_atoms, frame.n_atoms] = np.float64(1.0)
            kkt[frame.n_atoms, : frame.n_atoms] = np.float64(1.0)
            interval_kkt = _kkt_interval_matrix(interval_h)
            direct_algorithm = (
                "scalar-rne-gaussian-partial-pivot-low-row-tie-augmented-v1"
            )
            kkt_inverse_certificate_algorithm = _KKT_INVERSE_CERTIFICATE_ALGORITHM
            try:
                direct_state, inverse = _partial_pivot_solve_and_inverse(kkt, rhs)
            except QEqOperatorV2Error:
                failures.append("bounded direct scalar-RNE replay failed")
            else:
                inverse_norm = _row_sum_inf_norm(
                    inverse,
                    operation="deterministic KKT inverse infinity norm",
                )
                candidate_norm_product = _rn_mul(
                    kkt_norm,
                    inverse_norm,
                    operation="inverse-candidate norm product replay",
                )
                inverse_candidate_product_replay = float(candidate_norm_product)

                direct_max = np.float64(0.0)
                for index in range(frame.n_atoms):
                    direct_max = np.float64(
                        max(
                            direct_max,
                            abs(
                                _rn_sub(
                                    np.float64(frame.source_charge[index]),
                                    np.float64(direct_state[index]),
                                    operation="direct charge difference replay",
                                )
                            ),
                        )
                    )
                direct_error = float(direct_max)

                try:
                    (
                        certified_residual,
                        certified_inverse_norm,
                        certified_condition,
                    ) = _outward_neumann_inverse_certificate(interval_kkt, inverse)
                    right_inverse_residual_upper = float(certified_residual)
                    if certified_inverse_norm is None or certified_condition is None:
                        failures.append(
                            "outward right-inverse residual cannot certify KKT inverse"
                        )
                    else:
                        inverse_norm_upper = float(certified_inverse_norm)
                        condition_inf_upper = float(certified_condition)
                        kkt_inverse_certified = True

                        matrix_norm_lower = _outward_interval_matrix_inf_norm_bounds(
                            interval_kkt,
                            operation="KKT beta matrix norm",
                        )[0]
                        beta_matrix_term_lower = _interval_multiply(
                            (matrix_norm_lower, matrix_norm_lower),
                            (state_inf, state_inf),
                            operation="KKT certified beta matrix term",
                        )[0]
                        beta_denominator_lower = _interval_add(
                            (beta_matrix_term_lower, beta_matrix_term_lower),
                            (rhs_inf, rhs_inf),
                            operation="KKT certified beta denominator",
                        )[0]
                        if beta_denominator_lower <= 0.0:
                            _fail(
                                "outward KKT beta denominator lower bound is not positive"
                            )

                        source_residual = _outward_linear_residual_inf_upper(
                            interval_kkt,
                            state,
                            rhs,
                            operation="source KKT certificate",
                        )
                        source_residual_upper = float(source_residual)
                        certified_beta = _interval_divide(
                            (source_residual, source_residual),
                            (beta_denominator_lower, beta_denominator_lower),
                            operation="source KKT beta certificate",
                        )[1]
                        source_beta_upper = float(certified_beta)
                        condition_term_upper = _interval_multiply(
                            _interval_multiply(
                                (np.float64(8.0), np.float64(8.0)),
                                (certified_condition, certified_condition),
                                operation="certified condition gate 8*kappa",
                            ),
                            (certified_beta, certified_beta),
                            operation="certified condition gate times beta",
                        )[1]

                        direct_residual = _outward_linear_residual_inf_upper(
                            interval_kkt,
                            direct_state,
                            rhs,
                            operation="direct KKT certificate",
                        )
                        direct_residual_upper = float(direct_residual)
                        source_forward = _interval_multiply(
                            (certified_inverse_norm, certified_inverse_norm),
                            (source_residual, source_residual),
                            operation="source KKT forward-error certificate",
                        )[1]
                        direct_forward = _interval_multiply(
                            (certified_inverse_norm, certified_inverse_norm),
                            (direct_residual, direct_residual),
                            operation="direct KKT forward-error certificate",
                        )[1]
                        source_forward_error_upper = float(source_forward)
                        direct_forward_error_upper = float(direct_forward)

                        observed_difference = _outward_vector_difference_inf_upper(
                            frame.source_charge,
                            np.asarray(direct_state[: frame.n_atoms], dtype=np.float64),
                            operation="source/direct charge difference certificate",
                        )
                        source_direct_difference_upper = float(observed_difference)
                        source_charge_forward = _interval_add(
                            (observed_difference, observed_difference),
                            (direct_forward, direct_forward),
                            operation="source charge forward-error certificate",
                        )[1]
                        source_charge_forward_error_upper = float(source_charge_forward)

                        direct_charge_norm = np.float64(
                            max(
                                (
                                    abs(np.float64(value))
                                    for value in direct_state[: frame.n_atoms]
                                ),
                                default=np.float64(0.0),
                            )
                        )
                        charge_scale_sum_upper = _interval_add(
                            (direct_charge_norm, direct_charge_norm),
                            (direct_forward, direct_forward),
                            operation="certified direct charge scale",
                        )[1]
                        charge_scale_upper = np.float64(
                            max(np.float64(1.0), charge_scale_sum_upper)
                        )
                        allowance_factor = np.float64(
                            max(np.float64(5.0e-12), condition_term_upper)
                        )
                        allowance = _interval_multiply(
                            (allowance_factor, allowance_factor),
                            (charge_scale_upper, charge_scale_upper),
                            operation="certified direct agreement allowance",
                        )[1]
                        direct_agreement_allowance_upper = float(allowance)

                        dense_checked = True
                        if certified_beta > kkt_limit:
                            dense_checked = False
                            failures.append(
                                "outward KKT backward-error upper bound exceeds kkt_limit"
                            )
                        if condition_term_upper >= np.float64(0.25):
                            dense_checked = False
                            failures.append(
                                "bounded certified condition gate is ill-conditioned"
                            )
                        if direct_forward > allowance:
                            dense_checked = False
                            failures.append(
                                "direct state forward-error upper bound exceeds allowance"
                            )
                        if source_charge_forward > allowance:
                            dense_checked = False
                            failures.append(
                                "source charge forward-error upper bound exceeds allowance"
                            )
                except QEqOperatorV2Error:
                    kkt_inverse_certified = False
                    inverse_norm_upper = None
                    condition_inf_upper = None
                    source_residual_upper = None
                    source_beta_upper = None
                    direct_residual_upper = None
                    source_forward_error_upper = None
                    direct_forward_error_upper = None
                    source_direct_difference_upper = None
                    source_charge_forward_error_upper = None
                    direct_agreement_allowance_upper = None
                    failures.append("bounded outward certificate arithmetic failed")

    report = SourceNumericalReportV2(
        frame_manifest_sha256=frame_manifest_sha256,
        sparse_dense_checked=sparse_dense,
        dense_reference_checked=dense_checked,
        source_u_recomputed=float(source_u),
        source_u_abs_error=source_u_error,
        source_rho_s=float(s_rho),
        source_rho_t_raw=float(t_rho),
        charge_reconstruction_max_abs_error=float(charge_error),
        neutrality_abs_error=float(neutrality_error),
        kkt_stationarity_inf=float(stationarity_inf),
        kkt_backward_error=float(beta),
        direct_charge_max_abs_error=direct_error,
        direct_inverse_candidate_norm_product_replay=inverse_candidate_product_replay,
        interval_arithmetic_algorithm=interval_arithmetic_algorithm,
        operator_interval_assembly_algorithm=operator_interval_assembly_algorithm,
        spd_certificate_algorithm=spd_certificate_algorithm,
        kkt_inverse_certificate_algorithm=kkt_inverse_certificate_algorithm,
        spd_certified=spd_certified,
        kkt_inverse_certified=kkt_inverse_certified,
        kkt_right_inverse_residual_inf_upper=right_inverse_residual_upper,
        kkt_inverse_norm_inf_upper=inverse_norm_upper,
        kkt_condition_inf_upper=condition_inf_upper,
        source_kkt_residual_inf_upper=source_residual_upper,
        source_kkt_beta_upper=source_beta_upper,
        direct_kkt_residual_inf_upper=direct_residual_upper,
        source_state_forward_error_inf_upper=source_forward_error_upper,
        direct_state_forward_error_inf_upper=direct_forward_error_upper,
        source_direct_charge_difference_inf_upper=source_direct_difference_upper,
        source_charge_forward_error_inf_upper=source_charge_forward_error_upper,
        direct_agreement_allowance_inf_upper=direct_agreement_allowance_upper,
        operator_symmetric=symmetric,
        positive_definite_when_checked=positive_definite,
        source_converged_s=converged_s,
        source_converged_t=converged_t,
        envelope_numerically_conformant=not failures,
        bounded_direct_dense_qualified=bool(
            sparse_dense is True
            and dense_checked is True
            and spd_certified
            and kkt_inverse_certified
        ),
        scalable_numerical_qualified=False,
        failure_reasons=tuple(failures),
        cholesky_algorithm=cholesky_algorithm,
        direct_algorithm=direct_algorithm,
    )
    return report, tuple(failures)


_BLOCK_SPECS: tuple[
    tuple[str, str, tuple[str | int, ...], str],
    ...,
] = (
    ("cell_origin", "f64be", (3,), ">f8"),
    ("cell_matrix", "f64be", (3, 3), ">f8"),
    ("periodic", "u8", (3,), "u1"),
    ("atom_id", "u64be", ("N",), ">u8"),
    ("atom_type", "u32be", ("N",), ">u4"),
    ("atomic_number", "u16be", ("N",), ">u2"),
    ("position_wrapped", "f64be", ("N", 3), ">f8"),
    ("chi", "f64be", ("N",), ">f8"),
    ("eta", "f64be", ("N",), ">f8"),
    ("gamma", "f64be", ("N",), ">f8"),
    ("source_b_s", "f64be", ("N",), ">f8"),
    ("source_b_t_raw", "f64be", ("N",), ">f8"),
    ("source_s_start", "f64be", ("N",), ">f8"),
    ("source_t_start_raw", "f64be", ("N",), ">f8"),
    ("source_s_final", "f64be", ("N",), ">f8"),
    ("source_t_final_raw", "f64be", ("N",), ">f8"),
    ("source_charge", "f64be", ("N",), ">f8"),
    ("edge_lo_id", "u64be", ("M",), ">u8"),
    ("edge_hi_id", "u64be", ("M",), ">u8"),
    ("edge_image", "i32be", ("M", 3), ">i4"),
    ("edge_displacement_source", "f64be", ("M", 3), ">f8"),
    ("edge_weight", "f64be", ("M",), ">f8"),
)


def _realized_shape(
    symbolic_shape: tuple[str | int, ...],
    n_atoms: int,
    n_edges: int,
) -> tuple[int, ...]:
    return tuple(
        n_atoms if value == "N" else n_edges if value == "M" else int(value)
        for value in symbolic_shape
    )


def _canonical_json(record: object) -> bytes:
    try:
        return json.dumps(
            record,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeError) as exc:
        raise QEqOperatorV2Error("record is not canonical-JSON serializable") from exc


def _payload_and_descriptors(
    frame: QEqOperatorFrameV2,
) -> tuple[bytes, list[dict[str, object]]]:
    n_atoms = frame.n_atoms
    n_edges = frame.n_operator_entries
    header = struct.pack(">8sIIQQ", MAGIC, VERSION, 0, n_atoms, n_edges)
    blocks: list[bytes] = []
    descriptors: list[dict[str, object]] = []
    offset = HEADER_BYTES
    for name, dtype_name, symbolic_shape, storage_dtype in _BLOCK_SPECS:
        array = np.asarray(getattr(frame, name))
        expected_shape = _realized_shape(symbolic_shape, n_atoms, n_edges)
        if array.shape != expected_shape:
            _fail(f"internal block shape drift for {name}")
        block = np.asarray(array, dtype=np.dtype(storage_dtype)).tobytes(order="C")
        blocks.append(block)
        descriptors.append(
            {
                "name": name,
                "dtype": dtype_name,
                "shape": list(symbolic_shape),
                "offset": offset,
                "nbytes": len(block),
                "sha256": hashlib.sha256(block).hexdigest(),
            }
        )
        offset += len(block)
    expected_bytes = 131 + 118 * n_atoms + 60 * n_edges
    if offset != expected_bytes:
        _fail("internal payload layout byte count drift")
    return header + b"".join(blocks), descriptors


def _source_manifest_record(source: SourceBindingV2) -> dict[str, object]:
    synthetic = source.image_authority == "synthetic-explicit-integer-v2"
    if synthetic:
        engine = "SYNTHETIC"
        source_format = "WAFERQEQ_SYNTHETIC_QEQ_SYSTEM"
        qeq_style = "synthetic-qeq/reaxff-contract"
    else:
        engine = "LAMMPS"
        source_format = "WAFERQEQ_QEQ_SYSTEM"
        qeq_style = "qeq/reaxff"
    return {
        "engine": engine,
        "engine_commit_sha1": source.engine_commit_sha1,
        "source_format": source_format,
        "source_format_version": source.source_format_version,
        "raw_frame_sha256": source.raw_frame_sha256,
        "producer_source_closure_sha256": (source.producer_source_closure_sha256),
        "upstream_input_manifest_sha256": (source.upstream_input_manifest_sha256),
        "acquisition_protocol_sha256": source.acquisition_protocol_sha256,
        "qeq_style": qeq_style,
        "qeq_group": "all-atoms",
        "mpi_ranks": 1,
        "image_authority": source.image_authority,
    }


def _manifest_record(
    frame: QEqOperatorFrameV2,
    payload: bytes,
    descriptors: list[dict[str, object]],
) -> dict[str, object]:
    return {
        "schema": SCHEMA,
        "version": VERSION,
        "status": STATUS,
        "evidence_eligible": False,
        "identity": {
            "group_id": frame.identity.group_id,
            "frame_id": frame.identity.frame_id,
            "frame_index": frame.identity.frame_index,
            "source_timestep": frame.identity.source_timestep,
            "case_partition": "unassigned-development",
            "previous_frame_manifest_sha256": (
                frame.identity.previous_frame_manifest_sha256
            ),
        },
        "source": _source_manifest_record(frame.source),
        "units": {
            "length": "angstrom",
            "energy": "electron_volt",
            "charge": "elementary_charge",
        },
        "counts": {
            "atoms": frame.n_atoms,
            "operator_entries": frame.n_operator_entries,
            "logical_pairs": frame.n_logical_pairs,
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
            "cutoff_lower_f64be": _f64_hex(frame.cutoff_lower),
            "cutoff_upper_f64be": _f64_hex(frame.cutoff_upper),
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
            "source_u_f64be": _f64_hex(frame.source_u),
            "source_u_rule": "source-u=(sum(s)-Q)/sum(t-raw)",
            "charge_rule": "q=s-source_u*t_raw=s-wafer_lambda*t_wafer",
            "lambda_rule": "wafer_lambda=-source_u",
        },
        "source_solver": {
            "tolerance_f64be": _f64_hex(frame.solver_tolerance),
            "max_iterations": frame.max_iterations,
            "history_depth": frame.history_depth,
            "matvecs_s": frame.matvecs_s,
            "matvecs_t": frame.matvecs_t,
            "exit_rule": "matvecs-strictly-less-than-max-iterations",
        },
        "payload": {
            "path": "payload.bin",
            "bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
            "layout": PAYLOAD_LAYOUT,
            "arrays": descriptors,
        },
        "claim_boundary": {
            "source_exact_representation_candidate": (
                frame.source.image_authority != "displacement-derived-v1-diagnostic"
            ),
            "source_reconstruction_verified": False,
            "chemistry_accuracy_claimed": False,
            "workload_partitioned": False,
            "simulator_used": False,
            "device_used": False,
        },
    }


def _encode_unchecked(frame: QEqOperatorFrameV2) -> EncodedQEqOperatorFrameV2:
    payload, descriptors = _payload_and_descriptors(frame)
    manifest = _canonical_json(_manifest_record(frame, payload, descriptors))
    return _make_encoded_frame(manifest, payload)


def verify_source_solution_v2(
    frame: QEqOperatorFrameV2,
    *,
    dense_atom_limit: int = DENSE_QUALIFICATION_MAX_ATOMS,
) -> SourceNumericalReportV2:
    """Replay the frozen numerical protocol and return a diagnostic report."""

    if dense_atom_limit != DENSE_QUALIFICATION_MAX_ATOMS:
        _fail("v2 dense qualification atom cap is frozen at exactly 256")
    encoded = _encode_unchecked(frame)
    report, _ = _evaluate_numerical(
        frame,
        frame_manifest_sha256=encoded.manifest_sha256,
        dense_atom_limit=dense_atom_limit,
    )
    return report


def encode_qeq_operator_frame_v2(
    frame: QEqOperatorFrameV2,
) -> EncodedQEqOperatorFrameV2:
    """Encode a numerically conforming frame as canonical JSON plus payload."""

    if not isinstance(frame, QEqOperatorFrameV2):
        _fail("frame must be QEqOperatorFrameV2")
    encoded = _encode_unchecked(frame)
    _, failures = _evaluate_numerical(
        frame,
        frame_manifest_sha256=encoded.manifest_sha256,
        dense_atom_limit=DENSE_QUALIFICATION_MAX_ATOMS,
    )
    if failures:
        _fail("frame failed numerical qualification: " + "; ".join(failures))
    return encoded


def _duplicate_rejecting_object(
    pairs: list[tuple[str, object]],
) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            _fail(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_json_float(token: str) -> NoReturn:
    _fail(f"JSON floating-point token is forbidden: {token}")


def _parse_json_int(token: str) -> int:
    if len(token.lstrip("-")) > 20:
        _fail("JSON integer token exceeds the v2 u64 lexical bound")
    try:
        value = int(token, 10)
    except (ValueError, OverflowError) as exc:
        raise QEqOperatorV2Error("invalid JSON integer token") from exc
    if value < 0 or value > _U64_MAX:
        _fail("JSON integer token is outside the v2 u64 range")
    return value


def _strict_json_load(manifest_bytes: bytes) -> dict[str, object]:
    try:
        text = bytes(manifest_bytes).decode("ascii")
    except (UnicodeDecodeError, TypeError, ValueError) as exc:
        raise QEqOperatorV2Error("manifest must be ASCII bytes") from exc
    try:
        record = json.loads(
            text,
            object_pairs_hook=_duplicate_rejecting_object,
            parse_float=_reject_json_float,
            parse_int=_parse_json_int,
            parse_constant=_reject_json_float,
        )
    except QEqOperatorV2Error:
        raise
    except (json.JSONDecodeError, ValueError, TypeError, RecursionError) as exc:
        raise QEqOperatorV2Error("manifest is not valid strict JSON") from exc
    if not isinstance(record, dict):
        _fail("manifest root must be an object")
    if _canonical_json(record) != manifest_bytes:
        _fail("manifest bytes are not canonical compact ASCII JSON")
    return record


def _object_field(
    record: dict[str, object],
    name: str,
) -> dict[str, object]:
    value = record.get(name)
    if not isinstance(value, dict):
        _fail(f"manifest {name} must be an object")
    return value


def _read_payload_arrays(
    payload: bytes,
    n_atoms: int,
    n_edges: int,
) -> dict[str, NDArray[Any]]:
    arrays: dict[str, NDArray[Any]] = {}
    offset = HEADER_BYTES
    native_dtypes = {
        "f64be": np.dtype(np.float64),
        "u8": np.dtype(np.uint8),
        "u64be": np.dtype(np.uint64),
        "u32be": np.dtype(np.uint32),
        "u16be": np.dtype(np.uint16),
        "i32be": np.dtype(np.int32),
    }
    for name, dtype_name, symbolic_shape, storage_dtype in _BLOCK_SPECS:
        shape = _realized_shape(symbolic_shape, n_atoms, n_edges)
        count = math.prod(shape)
        itemsize = np.dtype(storage_dtype).itemsize
        nbytes = count * itemsize
        end = offset + nbytes
        if end < offset or end > len(payload):
            _fail(f"payload block {name} exceeds payload bounds")
        block = payload[offset:end]
        storage = np.frombuffer(block, dtype=np.dtype(storage_dtype), count=count)
        native = np.array(storage, dtype=native_dtypes[dtype_name], copy=True)
        arrays[name] = _immutable_array(native.reshape(shape))
        offset = end
    if offset != len(payload):
        _fail("payload has trailing or unhashed bytes")
    return arrays


def parse_qeq_operator_frame_v2(
    manifest_bytes: bytes,
    payload_bytes: bytes,
    *,
    expected_manifest_sha256: str | None = None,
) -> QEqOperatorFrameV2:
    """Strictly parse and fully requalify a canonical v2 frame envelope."""

    manifest = bytes(manifest_bytes)
    payload = bytes(payload_bytes)
    actual_manifest_hash = hashlib.sha256(manifest).hexdigest()
    if expected_manifest_sha256 is not None:
        expected = _validate_digest(
            expected_manifest_sha256, name="expected_manifest_sha256"
        )
        if actual_manifest_hash != expected:
            _fail("manifest SHA-256 does not match the expected digest")
    record = _strict_json_load(manifest)
    expected_top_keys = {
        "schema",
        "version",
        "status",
        "evidence_eligible",
        "identity",
        "source",
        "units",
        "counts",
        "cell",
        "operator",
        "dual_rhs",
        "source_solver",
        "payload",
        "claim_boundary",
    }
    if set(record) != expected_top_keys:
        _fail("manifest top-level field set is not exactly v2")

    counts = _object_field(record, "counts")
    n_atoms = _checked_int(
        counts.get("atoms"),
        name="counts.atoms",
        minimum=1,
        maximum=_U64_MAX,
    )
    n_edges = _checked_int(
        counts.get("operator_entries"),
        name="counts.operator_entries",
        minimum=0,
        maximum=_U64_MAX,
    )
    expected_payload_bytes = 131 + 118 * n_atoms + 60 * n_edges
    if expected_payload_bytes > _U64_MAX:
        _fail("payload size arithmetic exceeds u64")
    if len(payload) != expected_payload_bytes:
        _fail("payload byte length does not match counts")
    if len(payload) < HEADER_BYTES:
        _fail("payload is truncated before its header")
    magic, version, reserved, header_atoms, header_edges = struct.unpack(
        ">8sIIQQ", payload[:HEADER_BYTES]
    )
    if magic != MAGIC or version != VERSION or reserved != 0:
        _fail("payload header magic/version/reserved is invalid")
    if header_atoms != n_atoms or header_edges != n_edges:
        _fail("payload header counts disagree with manifest counts")

    arrays = _read_payload_arrays(payload, n_atoms, n_edges)
    identity_record = _object_field(record, "identity")
    source_record = _object_field(record, "source")
    operator_record = _object_field(record, "operator")
    dual_record = _object_field(record, "dual_rhs")
    solver_record = _object_field(record, "source_solver")
    identity = FrameIdentityV2(
        group_id=identity_record.get("group_id"),
        frame_id=identity_record.get("frame_id"),
        frame_index=identity_record.get("frame_index"),
        source_timestep=identity_record.get("source_timestep"),
        previous_frame_manifest_sha256=identity_record.get(
            "previous_frame_manifest_sha256"
        ),
    )
    source = SourceBindingV2(
        engine_commit_sha1=source_record.get("engine_commit_sha1"),
        source_format_version=source_record.get("source_format_version"),
        raw_frame_sha256=source_record.get("raw_frame_sha256"),
        producer_source_closure_sha256=source_record.get(
            "producer_source_closure_sha256"
        ),
        upstream_input_manifest_sha256=source_record.get(
            "upstream_input_manifest_sha256"
        ),
        acquisition_protocol_sha256=source_record.get("acquisition_protocol_sha256"),
        image_authority=source_record.get("image_authority"),
    )
    frame = QEqOperatorFrameV2(
        identity=identity,
        source=source,
        **arrays,
        cutoff_lower=_f64_from_hex(
            operator_record.get("cutoff_lower_f64be"),
            name="operator.cutoff_lower_f64be",
        ),
        cutoff_upper=_f64_from_hex(
            operator_record.get("cutoff_upper_f64be"),
            name="operator.cutoff_upper_f64be",
        ),
        source_u=_f64_from_hex(
            dual_record.get("source_u_f64be"),
            name="dual_rhs.source_u_f64be",
        ),
        solver_tolerance=_f64_from_hex(
            solver_record.get("tolerance_f64be"),
            name="source_solver.tolerance_f64be",
        ),
        max_iterations=solver_record.get("max_iterations"),
        history_depth=solver_record.get("history_depth"),
        matvecs_s=solver_record.get("matvecs_s"),
        matvecs_t=solver_record.get("matvecs_t"),
    )
    encoded = encode_qeq_operator_frame_v2(frame)
    if encoded.manifest_bytes != manifest:
        _fail("manifest field tree, descriptors, or hashes are not exactly canonical")
    if encoded.payload_bytes != payload:
        _fail("payload does not round-trip bit exactly")
    return frame


def _expected_adjacency(
    frame: QEqOperatorFrameV2,
) -> tuple[tuple[int, tuple[int, ...]], ...]:
    adjacency: dict[int, set[int]] = {}
    for lo_raw, hi_raw in zip(frame.edge_lo_id, frame.edge_hi_id, strict=True):
        lo = int(lo_raw)
        hi = int(hi_raw)
        adjacency.setdefault(lo, set()).add(hi)
        adjacency.setdefault(hi, set()).add(lo)
    return tuple(
        (source, tuple(sorted(consumers)))
        for source, consumers in sorted(adjacency.items())
    )


def derive_logical_demand_graph_v2(
    frame: QEqOperatorFrameV2,
) -> LogicalDemandGraphV2:
    """Derive only this frame's distinct endpoint-pair communication graph."""

    encoded = encode_qeq_operator_frame_v2(frame)
    return LogicalDemandGraphV2(
        frame=frame,
        frame_manifest_sha256=encoded.manifest_sha256,
        demands=_expected_adjacency(frame),
    )


def encode_logical_demand_graph_v2(graph: LogicalDemandGraphV2) -> bytes:
    """Encode a frame-bound logical demand graph as canonical ASCII JSON."""

    if not isinstance(graph, LogicalDemandGraphV2):
        _fail("graph must be LogicalDemandGraphV2")
    graph._validate_frame_binding()
    record = {
        "schema": DEMAND_GRAPH_SCHEMA,
        "version": VERSION,
        "status": STATUS,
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
            {
                "source_atom_id": source,
                "consumer_atom_ids": list(consumers),
            }
            for source, consumers in graph.demands
        ],
    }
    return _canonical_json(record)


__all__ = [
    "DENSE_QUALIFICATION_MAX_ATOMS",
    "EncodedQEqOperatorFrameV2",
    "FrameIdentityV2",
    "LogicalDemandGraphV2",
    "QEqOperatorFrameV2",
    "QEqOperatorV2Error",
    "SourceBindingV2",
    "SourceNumericalReportV2",
    "apply_operator_f64",
    "derive_logical_demand_graph_v2",
    "encode_logical_demand_graph_v2",
    "encode_qeq_operator_frame_v2",
    "parse_qeq_operator_frame_v2",
    "source_rhs_f64",
    "verify_source_solution_v2",
    "wafer_initial_auxiliary_f64",
    "wafer_rhs_f64",
    "wafer_source_auxiliary_f64",
]
