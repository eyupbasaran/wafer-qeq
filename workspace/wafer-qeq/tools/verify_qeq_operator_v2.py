#!/usr/bin/env python3
"""Independent verifier for the WaferQEq QEq operator-frame v2 envelope.

This module deliberately does not import the WaferQEq producer, parser,
canonicalizer, sparse-action helper, or geometry-legality helper.  It is a
second implementation of the frozen C0 interchange contract.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import re
import stat
import struct
import sys
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any, NoReturn

import numpy as np


MAGIC = b"WQEQOP2\x00"
HEADER_BYTES = 32
BOUNDED_FIXTURE_ATOM_CAP = 256
U64_MAX = (1 << 64) - 1
U32_MAX = (1 << 32) - 1
I64_MAX = (1 << 63) - 1
F64_EXP_MASK = 0x7FF0000000000000
F64_SIGN_MASK = 0x8000000000000000
F64_NEG_ONE_BITS = 0xBFF0000000000000
F64_POS_ZERO_BITS = 0
UNIT_ROUNDOFF = Fraction(1, 1 << 53)
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
SHA1_RE = re.compile(r"^[0-9a-f]{40}$")
F64_RE = re.compile(r"^[0-9a-f]{16}$")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class VerificationError(ValueError):
    """A fail-closed C0 verification error."""


class _DuplicateKeyError(ValueError):
    pass


class _FloatTokenError(ValueError):
    pass


class _IntegerTokenError(ValueError):
    pass


def _bounded_parse_int(token: str) -> int:
    if len(token.removeprefix("-")) > 20:
        raise _IntegerTokenError("JSON integer token exceeds 20 decimal digits")
    return int(token)


@dataclass(frozen=True)
class F64Array:
    bits: tuple[int, ...]
    values: tuple[float, ...]

    @property
    def exact(self) -> tuple[Fraction, ...]:
        return tuple(Fraction.from_float(value) for value in self.values)


@dataclass(frozen=True)
class DecodedPayload:
    n: int
    m: int
    arrays: dict[str, F64Array | tuple[int, ...]]


ARRAY_LAYOUT: tuple[tuple[str, str, tuple[int | str, ...]], ...] = (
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

DTYPE_BYTES = {
    "f64be": 8,
    "u8": 1,
    "u64be": 8,
    "u32be": 4,
    "u16be": 2,
    "i32be": 4,
}


def _fail(message: str) -> NoReturn:
    raise VerificationError(message)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _pairs_without_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _DuplicateKeyError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def _reject_float_token(token: str) -> NoReturn:
    raise _FloatTokenError(f"JSON floating-point token is forbidden: {token!r}")


def _read_stable_regular_file(path: Path) -> bytes:
    """Read one non-symlink regular file and detect path replacement."""

    try:
        before_path = path.lstat()
    except OSError as exc:
        _fail(f"cannot stat {path.name}: {exc}")
    if stat.S_ISLNK(before_path.st_mode):
        _fail(f"{path.name} must not be a symbolic link")
    if not stat.S_ISREG(before_path.st_mode):
        _fail(f"{path.name} must be a regular file")

    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        _fail(f"cannot open {path.name}: {exc}")
    try:
        opened_before = os.fstat(fd)
        chunks: list[bytes] = []
        while True:
            chunk = os.read(fd, 1024 * 1024)
            if not chunk:
                break
            chunks.append(chunk)
        opened_after = os.fstat(fd)
    finally:
        os.close(fd)

    try:
        after_path = path.lstat()
    except OSError as exc:
        _fail(f"{path.name} disappeared during validation: {exc}")

    stable_fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns")
    snapshots = (before_path, opened_before, opened_after, after_path)
    for field in stable_fields:
        if len({getattr(snapshot, field) for snapshot in snapshots}) != 1:
            _fail(f"{path.name} changed or was replaced during validation")
    if stat.S_ISLNK(after_path.st_mode) or not stat.S_ISREG(after_path.st_mode):
        _fail(f"{path.name} changed file type during validation")
    return b"".join(chunks)


def _runtime_closure() -> dict[str, str | int]:
    half_ulp_at_one = 2.0**-53
    one_up = struct.unpack(">d", (0x3FF0000000000001).to_bytes(8, "big"))[0]

    def word(value: float | np.float64) -> int:
        return struct.unpack(">Q", struct.pack(">d", float(value)))[0]

    python_even_down = word(float(1.0 + half_ulp_at_one))
    python_even_up = word(float(one_up + half_ulp_at_one))
    numpy_even_down = word(np.float64(1.0) + np.float64(half_ulp_at_one))
    numpy_even_up = word(np.float64(one_up) + np.float64(half_ulp_at_one))
    sequential_round = float(float(1.0e16 + 1.0) - 1.0e16)
    division_word = word(float(1.0 / 10.0))
    sqrt_word = word(math.sqrt(2.0))
    if not (
        sys.float_info.radix == 2
        and sys.float_info.mant_dig == 53
        and sys.float_info.rounds == 1
        and np.finfo(np.float64).nmant == 52
        and python_even_down == 0x3FF0000000000000
        and python_even_up == 0x3FF0000000000002
        and numpy_even_down == 0x3FF0000000000000
        and numpy_even_up == 0x3FF0000000000002
        and sequential_round == 0.0
        and division_word == 0x3FB999999999999A
        and sqrt_word == 0x3FF6A09E667F3BCD
    ):
        _fail(
            "runtime binary64 probe does not establish round-to-nearest, "
            "ties-to-even with separately materialized operations"
        )
    verifier_path = Path(__file__).resolve()
    repository_root = verifier_path.parents[1]
    verifier_source = _read_stable_regular_file(verifier_path)
    normative_spec = _read_stable_regular_file(
        repository_root
        / "docs"
        / "paper"
        / "C0_QEQ_OPERATOR_INTERCHANGE_V2_2026-07-26.md"
    )
    normative_schema = _read_stable_regular_file(
        repository_root
        / "docs"
        / "paper"
        / "schemas"
        / "qeq-operator-frame-v2.schema.json"
    )
    return {
        "verifier_source_sha256": _sha256(verifier_source),
        "normative_spec_sha256": _sha256(normative_spec),
        "normative_schema_sha256": _sha256(normative_schema),
        "python_implementation": platform.python_implementation(),
        "python_version": platform.python_version(),
        "numpy_version": np.__version__,
        "platform": platform.platform(),
        "rounding_probe": "binary64-rne-ties-to-even-pass-v1",
        "bounded_fixture_atom_cap": BOUNDED_FIXTURE_ATOM_CAP,
    }


def _read_envelope(envelope: Path) -> tuple[bytes, bytes]:
    try:
        envelope_stat = envelope.lstat()
    except OSError as exc:
        _fail(f"cannot stat envelope directory: {exc}")
    if stat.S_ISLNK(envelope_stat.st_mode):
        _fail("envelope directory must not be a symbolic link")
    try:
        root = envelope.resolve(strict=True)
    except OSError as exc:
        _fail(f"cannot resolve envelope directory: {exc}")
    if not root.is_dir():
        _fail("envelope path is not a directory")

    try:
        entries = list(root.iterdir())
    except OSError as exc:
        _fail(f"cannot enumerate envelope directory: {exc}")
    if {entry.name for entry in entries} != {"manifest.json", "payload.bin"}:
        _fail("envelope must contain exactly manifest.json and payload.bin")
    if len(entries) != 2:
        _fail("envelope contains duplicate or extra directory entries")

    manifest_path = root / "manifest.json"
    payload_path = root / "payload.bin"
    for path in (manifest_path, payload_path):
        if path.is_symlink():
            _fail(f"{path.name} must not be a symbolic link")
        try:
            resolved = path.resolve(strict=True)
        except OSError as exc:
            _fail(f"cannot resolve {path.name}: {exc}")
        if resolved.parent != root:
            _fail(f"{path.name} escapes the envelope directory")

    return (
        _read_stable_regular_file(manifest_path),
        _read_stable_regular_file(payload_path),
    )


def _parse_canonical_manifest(data: bytes) -> dict[str, Any]:
    try:
        text = data.decode("ascii")
    except UnicodeDecodeError as exc:
        _fail(f"manifest is not ASCII: {exc}")
    try:
        parsed = json.loads(
            text,
            object_pairs_hook=_pairs_without_duplicates,
            parse_int=_bounded_parse_int,
            parse_float=_reject_float_token,
            parse_constant=_reject_float_token,
        )
    except (
        _DuplicateKeyError,
        _FloatTokenError,
        _IntegerTokenError,
        json.JSONDecodeError,
        RecursionError,
    ) as exc:
        _fail(f"invalid manifest JSON: {exc}")
    if not isinstance(parsed, dict):
        _fail("manifest root must be an object")
    try:
        canonical = json.dumps(
            parsed,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii")
    except RecursionError as exc:
        _fail(f"invalid manifest JSON: {exc}")
    if data != canonical:
        _fail(
            "manifest bytes are not canonical compact sorted-key ASCII JSON "
            "without a terminal newline"
        )
    return parsed


def _expect_object(value: Any, keys: set[str], path: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        _fail(f"{path} must be an object")
    actual = set(value)
    missing = sorted(keys - actual)
    unknown = sorted(actual - keys)
    if missing or unknown:
        _fail(f"{path} has missing keys {missing} or unknown keys {unknown}")
    return value


def _expect_const(obj: dict[str, Any], key: str, expected: Any, path: str) -> None:
    if obj[key] != expected or type(obj[key]) is not type(expected):
        _fail(f"{path}.{key} must be exactly {expected!r}")


def _expect_int(
    value: Any,
    path: str,
    minimum: int = 0,
    maximum: int = U64_MAX,
) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        _fail(f"{path} must be an integer in [{minimum}, {maximum}]")
    return value


def _expect_hex(value: Any, pattern: re.Pattern[str], path: str) -> str:
    if not isinstance(value, str) or pattern.fullmatch(value) is None:
        _fail(f"{path} has an invalid lowercase hexadecimal encoding")
    return value


def _decode_f64_hex(value: Any, path: str) -> tuple[int, float]:
    text = _expect_hex(value, F64_RE, path)
    bits = int(text, 16)
    if bits & F64_EXP_MASK == F64_EXP_MASK:
        _fail(f"{path} is NaN or infinity")
    return bits, struct.unpack(">d", bits.to_bytes(8, "big"))[0]


def _expect_id(value: Any, path: str) -> str:
    if (
        not isinstance(value, str)
        or not 1 <= len(value) <= 128
        or ID_RE.fullmatch(value) is None
    ):
        _fail(f"{path} is not a valid identifier")
    return value


def _validate_manifest_contract(manifest: dict[str, Any]) -> tuple[int, int]:
    top_keys = {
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
    _expect_object(manifest, top_keys, "manifest")
    _expect_const(manifest, "schema", "waferqeq.qeq-operator-frame", "manifest")
    _expect_const(manifest, "version", 2, "manifest")
    _expect_const(
        manifest,
        "status",
        "development-candidate-unactivated",
        "manifest",
    )
    _expect_const(manifest, "evidence_eligible", False, "manifest")

    identity = _expect_object(
        manifest["identity"],
        {
            "group_id",
            "frame_id",
            "frame_index",
            "source_timestep",
            "case_partition",
            "previous_frame_manifest_sha256",
        },
        "identity",
    )
    _expect_id(identity["group_id"], "identity.group_id")
    _expect_id(identity["frame_id"], "identity.frame_id")
    _expect_int(identity["frame_index"], "identity.frame_index")
    _expect_int(identity["source_timestep"], "identity.source_timestep", 0, I64_MAX)
    _expect_const(
        identity,
        "case_partition",
        "unassigned-development",
        "identity",
    )
    previous = identity["previous_frame_manifest_sha256"]
    if previous != "":
        _expect_hex(previous, SHA256_RE, "identity.previous_frame_manifest_sha256")
    if (identity["frame_index"] == 0) != (previous == ""):
        _fail(
            "identity.previous_frame_manifest_sha256 must be empty exactly "
            "when frame_index is zero"
        )

    source = _expect_object(
        manifest["source"],
        {
            "engine",
            "engine_commit_sha1",
            "source_format",
            "source_format_version",
            "raw_frame_sha256",
            "producer_source_closure_sha256",
            "upstream_input_manifest_sha256",
            "acquisition_protocol_sha256",
            "qeq_style",
            "qeq_group",
            "mpi_ranks",
            "image_authority",
        },
        "source",
    )
    for key, expected in {"qeq_group": "all-atoms", "mpi_ranks": 1}.items():
        _expect_const(source, key, expected, "source")
    commit = _expect_hex(
        source["engine_commit_sha1"], SHA1_RE, "source.engine_commit_sha1"
    )
    source_format_version = _expect_int(
        source["source_format_version"],
        "source.source_format_version",
        1,
        U32_MAX,
    )
    source_hash_keys = (
        "raw_frame_sha256",
        "producer_source_closure_sha256",
        "upstream_input_manifest_sha256",
        "acquisition_protocol_sha256",
    )
    for key in source_hash_keys:
        digest = _expect_hex(source[key], SHA256_RE, f"source.{key}")
        if digest == "0" * 64:
            _fail(f"source.{key} must be a nonzero content binding")
    authority = source["image_authority"]
    if not isinstance(authority, str):
        _fail("source.image_authority must be a string")
    if authority not in {
        "synthetic-explicit-integer-v2",
        "exporter-explicit-integer-v2",
        "displacement-derived-v1-diagnostic",
    }:
        _fail("source.image_authority is not a registered v2 value")
    if authority == "synthetic-explicit-integer-v2":
        source_variant = {
            "engine": "SYNTHETIC",
            "source_format": "WAFERQEQ_SYNTHETIC_QEQ_SYSTEM",
            "qeq_style": "synthetic-qeq/reaxff-contract",
        }
        expected_source_format_version = 2
        if commit != "0" * 40:
            _fail("synthetic source requires the exact all-zero commit sentinel")
    else:
        source_variant = {
            "engine": "LAMMPS",
            "source_format": "WAFERQEQ_QEQ_SYSTEM",
            "qeq_style": "qeq/reaxff",
        }
        expected_source_format_version = (
            1 if authority == "displacement-derived-v1-diagnostic" else 2
        )
        if commit == "0" * 40:
            _fail("LAMMPS source requires a nonzero engine commit binding")
    for key, expected in source_variant.items():
        _expect_const(source, key, expected, "source")
    if source_format_version != expected_source_format_version:
        _fail(
            "diagnostic-v1 authority requires source format exactly 1 and "
            "explicit-integer-v2 authorities require format exactly 2"
        )
    units = _expect_object(manifest["units"], {"length", "energy", "charge"}, "units")
    for key, expected in {
        "length": "angstrom",
        "energy": "electron_volt",
        "charge": "elementary_charge",
    }.items():
        _expect_const(units, key, expected, "units")

    counts = _expect_object(
        manifest["counts"],
        {"atoms", "operator_entries", "logical_pairs"},
        "counts",
    )
    n = _expect_int(counts["atoms"], "counts.atoms", 1)
    m = _expect_int(counts["operator_entries"], "counts.operator_entries")
    _expect_int(counts["logical_pairs"], "counts.logical_pairs")

    cell = _expect_object(
        manifest["cell"],
        {
            "representation",
            "origin_array",
            "matrix_array",
            "periodic_array",
            "cutoff_safety",
        },
        "cell",
    )
    for key, expected in {
        "representation": "lammps-restricted-triclinic-row-vectors",
        "origin_array": "cell_origin",
        "matrix_array": "cell_matrix",
        "periodic_array": "periodic",
        "cutoff_safety": "exact-periodic-face-height-gt-cutoff-upper-v1",
    }.items():
        _expect_const(cell, key, expected, "cell")

    operator = _expect_object(
        manifest["operator"],
        {
            "representation",
            "diagonal_array",
            "edge_weight_array",
            "cutoff_lower_f64be",
            "cutoff_upper_f64be",
            "multiple_image_policy",
            "self_image_policy",
            "edge_order",
            "edge_displacement_check",
            "arithmetic_claim",
        },
        "operator",
    )
    for key, expected in {
        "representation": "symmetric-half-edge-explicit-image-v2",
        "diagonal_array": "eta",
        "edge_weight_array": "edge_weight",
        "multiple_image_policy": "preserve-separate",
        "self_image_policy": "reject",
        "edge_order": "lo-id-hi-id-image-lexicographic",
        "edge_displacement_check": (
            "componentwise-exact-rational-32u-cell-relative-l1-capped-v3"
        ),
        "arithmetic_claim": (
            "real-linear-operator-values-bit-exact-evaluation-order-not-claimed"
        ),
    }.items():
        _expect_const(operator, key, expected, "operator")
    _decode_f64_hex(operator["cutoff_lower_f64be"], "operator.cutoff_lower_f64be")
    _decode_f64_hex(operator["cutoff_upper_f64be"], "operator.cutoff_upper_f64be")

    dual_rhs = _expect_object(
        manifest["dual_rhs"],
        {
            "source_s",
            "source_t",
            "wafer_s",
            "wafer_t",
            "wafer_t_transform",
            "total_charge_f64be",
            "source_u_f64be",
            "source_u_rule",
            "charge_rule",
            "lambda_rule",
        },
        "dual_rhs",
    )
    for key, expected in {
        "source_s": "negative-chi",
        "source_t": "negative-one",
        "wafer_s": "negative-chi",
        "wafer_t": "positive-one",
        "wafer_t_transform": "binary64-sign-bit-xor",
        "total_charge_f64be": "0000000000000000",
        "source_u_rule": "source-u=(sum(s)-Q)/sum(t-raw)",
        "charge_rule": "q=s-source_u*t_raw=s-wafer_lambda*t_wafer",
        "lambda_rule": "wafer_lambda=-source_u",
    }.items():
        _expect_const(dual_rhs, key, expected, "dual_rhs")
    _decode_f64_hex(dual_rhs["source_u_f64be"], "dual_rhs.source_u_f64be")

    solver = _expect_object(
        manifest["source_solver"],
        {
            "tolerance_f64be",
            "max_iterations",
            "history_depth",
            "matvecs_s",
            "matvecs_t",
            "exit_rule",
        },
        "source_solver",
    )
    _, tolerance = _decode_f64_hex(
        solver["tolerance_f64be"], "source_solver.tolerance_f64be"
    )
    if not 0.0 < tolerance <= 1.0e-8:
        _fail(
            "source_solver.tolerance_f64be must satisfy 0 < tolerance <= binary64(1e-8)"
        )
    _expect_int(solver["max_iterations"], "source_solver.max_iterations", 1, U32_MAX)
    _expect_int(solver["history_depth"], "source_solver.history_depth", 1, U32_MAX)
    _expect_int(solver["matvecs_s"], "source_solver.matvecs_s", 1)
    _expect_int(solver["matvecs_t"], "source_solver.matvecs_t", 1)
    _expect_const(
        solver,
        "exit_rule",
        "matvecs-strictly-less-than-max-iterations",
        "source_solver",
    )

    payload = _expect_object(
        manifest["payload"],
        {"path", "bytes", "sha256", "layout", "arrays"},
        "payload",
    )
    _expect_const(payload, "path", "payload.bin", "payload")
    _expect_int(payload["bytes"], "payload.bytes", 131)
    _expect_hex(payload["sha256"], SHA256_RE, "payload.sha256")
    _expect_const(
        payload,
        "layout",
        "waferqeq.qeq-operator-frame-payload-v2",
        "payload",
    )
    arrays = payload["arrays"]
    if not isinstance(arrays, list) or len(arrays) != len(ARRAY_LAYOUT):
        _fail("payload.arrays must contain exactly 22 descriptors")
    for index, (descriptor, expected) in enumerate(zip(arrays, ARRAY_LAYOUT)):
        path = f"payload.arrays[{index}]"
        desc = _expect_object(
            descriptor,
            {"name", "dtype", "shape", "offset", "nbytes", "sha256"},
            path,
        )
        name, dtype, shape = expected
        _expect_const(desc, "name", name, path)
        _expect_const(desc, "dtype", dtype, path)
        if desc["shape"] != list(shape):
            _fail(f"{path}.shape must be exactly {list(shape)!r}")
        _expect_int(desc["offset"], f"{path}.offset")
        _expect_int(desc["nbytes"], f"{path}.nbytes")
        _expect_hex(desc["sha256"], SHA256_RE, f"{path}.sha256")

    claims = _expect_object(
        manifest["claim_boundary"],
        {
            "source_exact_representation_candidate",
            "source_reconstruction_verified",
            "chemistry_accuracy_claimed",
            "workload_partitioned",
            "simulator_used",
            "device_used",
        },
        "claim_boundary",
    )
    fixed_claims = {
        "source_exact_representation_candidate": (
            authority != "displacement-derived-v1-diagnostic"
        ),
        "source_reconstruction_verified": False,
        "chemistry_accuracy_claimed": False,
        "workload_partitioned": False,
        "simulator_used": False,
        "device_used": False,
    }
    for key, expected in fixed_claims.items():
        _expect_const(claims, key, expected, "claim_boundary")

    return n, m


def _shape_elements(shape: tuple[int | str, ...], n: int, m: int) -> int:
    count = 1
    for dimension in shape:
        if dimension == "N":
            count *= n
        elif dimension == "M":
            count *= m
        else:
            count *= dimension
    return count


def _decode_f64_block(block: bytes, name: str) -> F64Array:
    if len(block) % 8:
        _fail(f"{name} has a nonintegral f64 element count")
    bits: list[int] = []
    values: list[float] = []
    for (word,) in struct.iter_unpack(">Q", block):
        if word & F64_EXP_MASK == F64_EXP_MASK:
            _fail(f"{name} contains NaN or infinity")
        bits.append(word)
        values.append(struct.unpack(">d", word.to_bytes(8, "big"))[0])
    return F64Array(tuple(bits), tuple(values))


def _decode_integer_block(block: bytes, dtype: str) -> tuple[int, ...]:
    formats = {
        "u8": ">B",
        "u64be": ">Q",
        "u32be": ">I",
        "u16be": ">H",
        "i32be": ">i",
    }
    return tuple(value for (value,) in struct.iter_unpack(formats[dtype], block))


def _decode_payload(
    manifest: dict[str, Any],
    payload_bytes: bytes,
    n: int,
    m: int,
) -> DecodedPayload:
    expected_size = 131 + 118 * n + 60 * m
    if expected_size > U64_MAX:
        _fail("payload size arithmetic exceeds unsigned 64-bit range")
    if len(payload_bytes) != expected_size:
        _fail(
            f"payload length is {len(payload_bytes)}, expected exactly {expected_size}"
        )
    payload_manifest = manifest["payload"]
    if payload_manifest["bytes"] != expected_size:
        _fail("payload.bytes disagrees with counts and the closed layout")
    if _sha256(payload_bytes) != payload_manifest["sha256"]:
        _fail("complete payload SHA-256 mismatch")
    if len(payload_bytes) < HEADER_BYTES:
        _fail("payload is truncated before its header")
    magic, version, reserved, header_n, header_m = struct.unpack(
        ">8sIIQQ", payload_bytes[:HEADER_BYTES]
    )
    if magic != MAGIC:
        _fail("payload magic is not WQEQOP2\\0")
    if version != 2:
        _fail("payload header version is not 2")
    if reserved != 0:
        _fail("payload header reserved word is nonzero")
    if header_n != n or header_m != m:
        _fail("payload header counts disagree with manifest counts")

    decoded: dict[str, F64Array | tuple[int, ...]] = {}
    offset = HEADER_BYTES
    descriptors = payload_manifest["arrays"]
    for index, ((name, dtype, shape), descriptor) in enumerate(
        zip(ARRAY_LAYOUT, descriptors)
    ):
        element_count = _shape_elements(shape, n, m)
        nbytes = element_count * DTYPE_BYTES[dtype]
        if nbytes > U64_MAX or offset + nbytes > U64_MAX:
            _fail(f"payload descriptor {index} arithmetic overflows u64")
        if descriptor["offset"] != offset:
            _fail(f"payload descriptor {index} has a noncanonical offset")
        if descriptor["nbytes"] != nbytes:
            _fail(f"payload descriptor {index} has a noncanonical byte count")
        block = payload_bytes[offset : offset + nbytes]
        if len(block) != nbytes:
            _fail(f"payload block {name} is truncated")
        if _sha256(block) != descriptor["sha256"]:
            _fail(f"payload block {name} SHA-256 mismatch")
        if dtype == "f64be":
            decoded[name] = _decode_f64_block(block, name)
        else:
            decoded[name] = _decode_integer_block(block, dtype)
        offset += nbytes
    if offset != len(payload_bytes):
        _fail("payload has padding, an unhashed region, or trailing bytes")
    return DecodedPayload(n=n, m=m, arrays=decoded)


def _f64(payload: DecodedPayload, name: str) -> F64Array:
    value = payload.arrays[name]
    if not isinstance(value, F64Array):
        _fail(f"internal verifier type mismatch for {name}")
    return value


def _ints(payload: DecodedPayload, name: str) -> tuple[int, ...]:
    value = payload.arrays[name]
    if isinstance(value, F64Array):
        _fail(f"internal verifier type mismatch for {name}")
    return value


def _cross(
    left: tuple[Fraction, Fraction, Fraction],
    right: tuple[Fraction, Fraction, Fraction],
) -> tuple[Fraction, Fraction, Fraction]:
    return (
        left[1] * right[2] - left[2] * right[1],
        left[2] * right[0] - left[0] * right[2],
        left[0] * right[1] - left[1] * right[0],
    )


def _dot(left: tuple[Fraction, ...], right: tuple[Fraction, ...]) -> Fraction:
    return sum((a * b for a, b in zip(left, right)), Fraction(0))


def _validate_structural_and_geometry(
    manifest: dict[str, Any],
    payload: DecodedPayload,
) -> tuple[list[tuple[int, int, tuple[int, int, int], float]], int]:
    n = payload.n
    m = payload.m
    periodic = _ints(payload, "periodic")
    if any(value not in (0, 1) for value in periodic):
        _fail("periodic contains a value other than 0 or 1")

    atom_ids = _ints(payload, "atom_id")
    if any(atom_id <= 0 for atom_id in atom_ids):
        _fail("atom_id values must be positive")
    if any(a >= b for a, b in zip(atom_ids, atom_ids[1:])):
        _fail("atom_id values must be strictly increasing and unique")
    atom_types = _ints(payload, "atom_type")
    if any(value <= 0 for value in atom_types):
        _fail("atom_type values must be positive")
    atomic_numbers = _ints(payload, "atomic_number")
    if any(not 1 <= value <= 118 for value in atomic_numbers):
        _fail("atomic_number values must be in 1..118")
    chi_array = _f64(payload, "chi")
    eta_array = _f64(payload, "eta")
    gamma_array = _f64(payload, "gamma")
    if any(value <= 0.0 for value in eta_array.values):
        _fail("eta values must be strictly positive")
    if any(value <= 0.0 for value in gamma_array.values):
        _fail("gamma values must be strictly positive")
    type_mapping: dict[int, tuple[int, int, int, int]] = {}
    for index, atom_type in enumerate(atom_types):
        chemistry = (
            atomic_numbers[index],
            chi_array.bits[index],
            eta_array.bits[index],
            gamma_array.bits[index],
        )
        previous_chemistry = type_mapping.setdefault(atom_type, chemistry)
        if previous_chemistry != chemistry:
            _fail(
                "one atom_type maps to inconsistent atomic_number or "
                "bit-identical chi/eta/gamma values"
            )

    cell_array = _f64(payload, "cell_matrix")
    cell_values = cell_array.values
    cell_bits = cell_array.bits
    for index in (1, 2, 5):
        if cell_bits[index] != F64_POS_ZERO_BITS:
            _fail("restricted-triclinic structural zeros must be positive zero")
    if not (cell_values[0] > 0.0 and cell_values[4] > 0.0 and cell_values[8] > 0.0):
        _fail("restricted-triclinic xprd, yprd, and zprd must be positive")

    exact_cell_flat = cell_array.exact
    cell = (
        exact_cell_flat[0:3],
        exact_cell_flat[3:6],
        exact_cell_flat[6:9],
    )
    cross_bc = _cross(cell[1], cell[2])
    volume = _dot(cell[0], cross_bc)
    if volume <= 0:
        _fail("cell determinant must be positive")

    cutoff_lower_bits, cutoff_lower_value = _decode_f64_hex(
        manifest["operator"]["cutoff_lower_f64be"],
        "operator.cutoff_lower_f64be",
    )
    _, cutoff_upper_value = _decode_f64_hex(
        manifest["operator"]["cutoff_upper_f64be"],
        "operator.cutoff_upper_f64be",
    )
    cutoff_lower = Fraction.from_float(cutoff_lower_value)
    cutoff_upper = Fraction.from_float(cutoff_upper_value)
    if cutoff_lower_bits == F64_SIGN_MASK:
        _fail("cutoff_lower zero must use the positive-zero encoding")
    if not Fraction(0) <= cutoff_lower < cutoff_upper:
        _fail("cutoffs must satisfy 0 <= cutoff_lower < cutoff_upper")

    other_rows = ((1, 2), (2, 0), (0, 1))
    for axis, is_periodic in enumerate(periodic):
        if not is_periodic:
            continue
        first, second = other_rows[axis]
        face_normal = _cross(cell[first], cell[second])
        if not volume * volume > cutoff_upper * cutoff_upper * _dot(
            face_normal, face_normal
        ):
            _fail(
                f"periodic face-height gate fails for axis {axis}; "
                "strict equality is not accepted"
            )

    positions_flat = _f64(payload, "position_wrapped").exact
    positions = tuple(
        tuple(positions_flat[3 * index : 3 * index + 3]) for index in range(n)
    )
    origin = _f64(payload, "cell_origin").exact
    relative_positions = tuple(
        tuple(position[c] - origin[c] for c in range(3)) for position in positions
    )
    oriented_normals = (
        _cross(cell[1], cell[2]),
        _cross(cell[2], cell[0]),
        _cross(cell[0], cell[1]),
    )
    for atom_index, relative in enumerate(relative_positions):
        for axis in range(3):
            coordinate_numerator = _dot(relative, oriented_normals[axis])
            if not Fraction(0) <= coordinate_numerator < volume:
                _fail(
                    f"atom {atom_index} is not canonically inside the "
                    f"primary cell on axis {axis}"
                )
    id_to_index = {atom_id: index for index, atom_id in enumerate(atom_ids)}
    lo_ids = _ints(payload, "edge_lo_id")
    hi_ids = _ints(payload, "edge_hi_id")
    images_flat = _ints(payload, "edge_image")
    displacements_flat = _f64(payload, "edge_displacement_source").exact
    weights = _f64(payload, "edge_weight").values
    if any(weight <= 0.0 for weight in weights):
        _fail("edge_weight values must be strictly positive")

    edges: list[tuple[int, int, tuple[int, int, int], float]] = []
    previous_key: tuple[int, int, int, int, int] | None = None
    logical_pairs: set[tuple[int, int]] = set()
    for edge_index in range(m):
        lo_id = lo_ids[edge_index]
        hi_id = hi_ids[edge_index]
        if lo_id not in id_to_index or hi_id not in id_to_index:
            _fail(f"edge {edge_index} references an atom absent from atom_id")
        if lo_id >= hi_id:
            _fail(f"edge {edge_index} does not satisfy edge_lo_id < edge_hi_id")
        image = tuple(images_flat[3 * edge_index : 3 * edge_index + 3])
        for axis, coefficient in enumerate(image):
            if periodic[axis] == 0 and coefficient != 0:
                _fail(
                    f"edge {edge_index} has a nonzero image on nonperiodic axis {axis}"
                )
        key = (lo_id, hi_id, image[0], image[1], image[2])
        if previous_key is not None and key <= previous_key:
            if key == previous_key:
                _fail(f"edge {edge_index} duplicates a complete edge key")
            _fail("edge keys are not in strict canonical lexicographic order")
        previous_key = key

        lo_position = relative_positions[id_to_index[lo_id]]
        hi_position = relative_positions[id_to_index[hi_id]]
        exact_displacement: list[Fraction] = []
        source_displacement = tuple(
            displacements_flat[3 * edge_index : 3 * edge_index + 3]
        )
        for component in range(3):
            translated = sum(
                (Fraction(image[axis]) * cell[axis][component] for axis in range(3)),
                Fraction(0),
            )
            exact_component = (
                hi_position[component] - lo_position[component] + translated
            )
            exact_displacement.append(exact_component)
            l1_bound = (
                abs(hi_position[component])
                + abs(lo_position[component])
                + sum(
                    (
                        abs(Fraction(image[axis]) * cell[axis][component])
                        for axis in range(3)
                    ),
                    Fraction(0),
                )
            )
            scale = max(Fraction(1), l1_bound)
            allowed = 32 * UNIT_ROUNDOFF * scale
            resolution_cap = Fraction.from_float(
                struct.unpack(">d", bytes.fromhex("3ddb7cdfd9d7bdbb"))[0]
            )
            if allowed > resolution_cap:
                _fail(
                    f"edge {edge_index} displacement component {component} "
                    "is underresolved by the frozen 1e-10 angstrom cap"
                )
            if abs(source_displacement[component] - exact_component) > allowed:
                _fail(
                    f"edge {edge_index} displacement component {component} "
                    "exceeds the exact 32u L1 bound"
                )
        if _dot(source_displacement, source_displacement) > cutoff_upper * cutoff_upper:
            _fail(f"edge {edge_index} lies outside the inclusive upper cutoff")
        logical_pairs.add((lo_id, hi_id))
        edges.append((lo_id, hi_id, image, weights[edge_index]))

    if manifest["counts"]["logical_pairs"] != len(logical_pairs):
        _fail("counts.logical_pairs disagrees with current-frame endpoint pairs")
    return edges, len(logical_pairs)


def _require_finite(value: float, label: str) -> float:
    result = float(value)
    if not math.isfinite(result):
        _fail(f"nonfinite binary64 intermediate in {label}")
    return result


def _rne_product(left: float, right: float, label: str) -> float:
    return _require_finite(float(float(left) * float(right)), label)


def _rne_sum(left: float, right: float, label: str) -> float:
    return _require_finite(float(float(left) + float(right)), label)


def _rne_difference(left: float, right: float, label: str) -> float:
    return _require_finite(float(float(left) - float(right)), label)


def _rne_divide(numerator: float, denominator: float, label: str) -> float:
    if denominator == 0.0:
        _fail(f"zero denominator in {label}")
    return _require_finite(float(float(numerator) / float(denominator)), label)


def _left_fold(
    values: Any,
    label: str,
    *,
    absolute: bool = False,
) -> float:
    total = 0.0
    for index, value in enumerate(values):
        item = _require_finite(float(value), f"{label}[{index}]")
        if absolute:
            item = abs(item)
        total = _rne_sum(total, item, f"{label} left fold at {index}")
    return total


def _sparse_action_rne(
    eta: np.ndarray,
    edges: list[tuple[int, int, tuple[int, int, int], float]],
    id_to_index: dict[int, int],
    vector: np.ndarray,
) -> np.ndarray:
    result = np.empty(len(vector), dtype=np.float64)
    for index, (diagonal, value) in enumerate(zip(eta, vector)):
        result[index] = _rne_product(
            float(diagonal), float(value), f"Hx diagonal product {index}"
        )
    for edge_index, (lo_id, hi_id, _image, weight) in enumerate(edges):
        lo = id_to_index[lo_id]
        hi = id_to_index[hi_id]
        lo_product = _rne_product(
            weight, float(vector[hi]), f"Hx edge {edge_index} lo product"
        )
        result[lo] = _rne_sum(
            float(result[lo]), lo_product, f"Hx edge {edge_index} lo add"
        )
        hi_product = _rne_product(
            weight, float(vector[lo]), f"Hx edge {edge_index} hi product"
        )
        result[hi] = _rne_sum(
            float(result[hi]), hi_product, f"Hx edge {edge_index} hi add"
        )
    return result


def _vector_inf_norm(values: Any, label: str) -> float:
    maximum = 0.0
    for index, value in enumerate(values):
        finite = _require_finite(float(value), f"{label}[{index}]")
        maximum = max(maximum, abs(finite))
    return maximum


def _matrix_inf_norm_rne(matrix: np.ndarray, label: str) -> float:
    maximum = 0.0
    for row_index, row in enumerate(matrix):
        row_sum = _left_fold(row, f"{label} row {row_index}", absolute=True)
        maximum = max(maximum, row_sum)
    return maximum


def _matrix_vector_rne(
    matrix: np.ndarray,
    vector: np.ndarray,
    label: str,
) -> np.ndarray:
    result = np.empty(matrix.shape[0], dtype=np.float64)
    for row_index, row in enumerate(matrix):
        terms = [
            _rne_product(
                float(coefficient),
                float(vector[column_index]),
                f"{label} row {row_index} product {column_index}",
            )
            for column_index, coefficient in enumerate(row)
        ]
        result[row_index] = _left_fold(terms, f"{label} row {row_index}")
    return result


def _cholesky_rne(matrix: np.ndarray) -> np.ndarray:
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
        _fail("Cholesky input must be square")
    n = matrix.shape[0]
    factor = np.zeros((n, n), dtype=np.float64)
    for row in range(n):
        for column in range(row + 1):
            products: list[float] = []
            for inner in range(column):
                products.append(
                    _rne_product(
                        float(factor[row, inner]),
                        float(factor[column, inner]),
                        f"Cholesky ({row},{column}) product {inner}",
                    )
                )
            accumulated = _left_fold(
                products, f"Cholesky ({row},{column}) product fold"
            )
            remainder = _rne_difference(
                float(matrix[row, column]),
                accumulated,
                f"Cholesky ({row},{column}) remainder",
            )
            if row == column:
                if remainder <= 0.0:
                    _fail("bounded dense H Cholesky qualification failed")
                factor[row, column] = _require_finite(
                    math.sqrt(remainder),
                    f"Cholesky ({row},{column}) square root",
                )
            else:
                factor[row, column] = _rne_divide(
                    remainder,
                    float(factor[column, column]),
                    f"Cholesky ({row},{column}) division",
                )
    return factor


Interval = tuple[float, float]


def _outward_bound(value: float, direction: float, label: str) -> float:
    finite = _require_finite(value, label)
    bound = math.nextafter(finite, direction)
    return _require_finite(bound, f"{label} outward bound")


def _interval_add(
    left: Interval,
    right: Interval,
    label: str,
) -> Interval:
    lower = _outward_bound(
        float(left[0] + right[0]),
        -math.inf,
        f"{label} lower add",
    )
    upper = _outward_bound(
        float(left[1] + right[1]),
        math.inf,
        f"{label} upper add",
    )
    return lower, upper


def _interval_subtract(
    left: Interval,
    right: Interval,
    label: str,
) -> Interval:
    lower = _outward_bound(
        float(left[0] - right[1]),
        -math.inf,
        f"{label} lower subtract",
    )
    upper = _outward_bound(
        float(left[1] - right[0]),
        math.inf,
        f"{label} upper subtract",
    )
    return lower, upper


def _interval_multiply(
    left: Interval,
    right: Interval,
    label: str,
) -> Interval:
    lower_candidates: list[float] = []
    upper_candidates: list[float] = []
    for left_endpoint in left:
        for right_endpoint in right:
            product = _require_finite(
                float(left_endpoint * right_endpoint),
                f"{label} endpoint product",
            )
            lower_candidates.append(
                _outward_bound(product, -math.inf, f"{label} product lower")
            )
            upper_candidates.append(
                _outward_bound(product, math.inf, f"{label} product upper")
            )
    return min(lower_candidates), max(upper_candidates)


def _interval_divide(
    numerator: Interval,
    denominator: Interval,
    label: str,
) -> Interval:
    if denominator[0] <= 0.0 <= denominator[1]:
        _fail(f"{label} interval denominator contains zero")
    lower_candidates: list[float] = []
    upper_candidates: list[float] = []
    for numerator_endpoint in numerator:
        for denominator_endpoint in denominator:
            quotient = _require_finite(
                float(numerator_endpoint / denominator_endpoint),
                f"{label} endpoint quotient",
            )
            lower_candidates.append(
                _outward_bound(quotient, -math.inf, f"{label} quotient lower")
            )
            upper_candidates.append(
                _outward_bound(quotient, math.inf, f"{label} quotient upper")
            )
    return min(lower_candidates), max(upper_candidates)


IntervalMatrix = list[list[Interval]]
OutwardMatrix = np.ndarray | IntervalMatrix


def _outward_matrix_dimension(matrix: OutwardMatrix, label: str) -> int:
    if isinstance(matrix, np.ndarray):
        if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
            _fail(f"{label} must be square")
        return int(matrix.shape[0])
    if not isinstance(matrix, list) or not matrix:
        _fail(f"{label} must be a nonempty square interval matrix")
    n = len(matrix)
    if any(not isinstance(row, list) or len(row) != n for row in matrix):
        _fail(f"{label} must be a square interval matrix")
    return n


def _outward_matrix_entry(
    matrix: OutwardMatrix,
    row: int,
    column: int,
    label: str,
) -> Interval:
    raw = matrix[row, column] if isinstance(matrix, np.ndarray) else matrix[row][column]
    if isinstance(raw, tuple):
        if len(raw) != 2:
            _fail(f"{label} interval entry must have two endpoints")
        lower = _require_finite(float(raw[0]), f"{label} lower endpoint")
        upper = _require_finite(float(raw[1]), f"{label} upper endpoint")
        if lower > upper:
            _fail(f"{label} interval endpoints are reversed")
        return lower, upper
    value = _require_finite(float(raw), label)
    return value, value


def _outward_interval_ldlt_spd_certificate(matrix: OutwardMatrix) -> None:
    n = _outward_matrix_dimension(matrix, "interval LDLT input")
    for row in range(n):
        for column in range(row):
            lower = _outward_matrix_entry(
                matrix,
                row,
                column,
                f"interval LDLT symmetry ({row},{column})",
            )
            upper = _outward_matrix_entry(
                matrix,
                column,
                row,
                f"interval LDLT symmetry ({column},{row})",
            )
            if lower != upper:
                _fail("interval LDLT input must be endpoint-wise symmetric")
    zero: Interval = (0.0, 0.0)
    factor: list[list[Interval]] = [[zero for _ in range(n)] for _ in range(n)]
    diagonal: list[Interval] = [zero for _ in range(n)]
    for row in range(n):
        for column in range(row + 1):
            accumulated = zero
            for inner in range(column):
                factor_product = _interval_multiply(
                    factor[row][inner],
                    factor[column][inner],
                    f"interval LDLT ({row},{column}) factor product {inner}",
                )
                summand = _interval_multiply(
                    factor_product,
                    diagonal[inner],
                    f"interval LDLT ({row},{column}) diagonal product {inner}",
                )
                accumulated = _interval_add(
                    accumulated,
                    summand,
                    f"interval LDLT ({row},{column}) fold {inner}",
                )
            entry = _outward_matrix_entry(
                matrix,
                row,
                column,
                f"interval LDLT input ({row},{column})",
            )
            remainder = _interval_subtract(
                entry,
                accumulated,
                f"interval LDLT ({row},{column}) remainder",
            )
            if row == column:
                if remainder[0] <= 0.0:
                    _fail("outward interval LDLT cannot certify a positive pivot")
                diagonal[row] = remainder
                factor[row][row] = (1.0, 1.0)
            else:
                factor[row][column] = _interval_divide(
                    remainder,
                    diagonal[column],
                    f"interval LDLT ({row},{column}) division",
                )


def _outward_matrix_inf_norm_bounds(
    matrix: OutwardMatrix,
    label: str,
) -> Interval:
    n = _outward_matrix_dimension(matrix, label)
    lower = 0.0
    upper = 0.0
    for row in range(n):
        row_sum: Interval = (0.0, 0.0)
        for column in range(n):
            entry = _outward_matrix_entry(
                matrix,
                row,
                column,
                f"{label} ({row},{column})",
            )
            magnitude_lower = (
                0.0
                if entry[0] <= 0.0 <= entry[1]
                else min(abs(entry[0]), abs(entry[1]))
            )
            magnitude_upper = max(abs(entry[0]), abs(entry[1]))
            row_sum = _interval_add(
                row_sum,
                (magnitude_lower, magnitude_upper),
                f"{label} row {row} sum {column}",
            )
        lower = max(lower, row_sum[0])
        upper = max(upper, row_sum[1])
    return lower, upper


def _outward_linear_residual_inf_upper(
    matrix: OutwardMatrix,
    solution: np.ndarray,
    right_hand_side: np.ndarray,
    label: str,
) -> float:
    n = _outward_matrix_dimension(matrix, label)
    if solution.shape != (n,) or right_hand_side.shape != (n,):
        _fail(f"{label} has incompatible shapes")
    maximum = 0.0
    for row in range(n):
        action: Interval = (0.0, 0.0)
        for column in range(n):
            coefficient = _outward_matrix_entry(
                matrix,
                row,
                column,
                f"{label} coefficient ({row},{column})",
            )
            state = float(solution[column])
            product = _interval_multiply(
                coefficient,
                (state, state),
                f"{label} row {row} product {column}",
            )
            action = _interval_add(
                action,
                product,
                f"{label} row {row} fold {column}",
            )
        target = float(right_hand_side[row])
        residual = _interval_subtract(
            action,
            (target, target),
            f"{label} row {row} residual",
        )
        maximum = max(maximum, abs(residual[0]), abs(residual[1]))
    return maximum


def _outward_vector_difference_inf_upper(
    left: np.ndarray,
    right: np.ndarray,
    label: str,
) -> float:
    if left.ndim != 1 or right.shape != left.shape:
        _fail(f"{label} has incompatible shapes")
    maximum = 0.0
    for index, (left_value, right_value) in enumerate(zip(left, right)):
        difference = _interval_subtract(
            (float(left_value), float(left_value)),
            (float(right_value), float(right_value)),
            f"{label} difference {index}",
        )
        maximum = max(maximum, abs(difference[0]), abs(difference[1]))
    return maximum


def _outward_right_inverse_residual_inf_upper(
    matrix: OutwardMatrix,
    inverse: np.ndarray,
) -> float:
    n = _outward_matrix_dimension(matrix, "right-inverse certificate matrix")
    if inverse.shape != (n, n):
        _fail("right-inverse certificate has incompatible shapes")
    maximum = 0.0
    for row in range(n):
        row_sum: Interval = (0.0, 0.0)
        for column in range(n):
            action: Interval = (0.0, 0.0)
            for inner in range(n):
                left = _outward_matrix_entry(
                    matrix,
                    row,
                    inner,
                    f"right-inverse coefficient ({row},{inner})",
                )
                right = float(inverse[inner, column])
                product = _interval_multiply(
                    left,
                    (right, right),
                    f"right-inverse ({row},{column}) product {inner}",
                )
                action = _interval_add(
                    action,
                    product,
                    f"right-inverse ({row},{column}) fold {inner}",
                )
            identity = 1.0 if row == column else 0.0
            residual = _interval_subtract(
                (identity, identity),
                action,
                f"right-inverse ({row},{column}) residual",
            )
            magnitude_upper = max(abs(residual[0]), abs(residual[1]))
            row_sum = _interval_add(
                row_sum,
                (magnitude_upper, magnitude_upper),
                f"right-inverse row {row} norm {column}",
            )
        maximum = max(maximum, row_sum[1])
    return maximum


def _outward_neumann_inverse_certificate(
    matrix: OutwardMatrix,
    inverse: np.ndarray,
) -> tuple[float, float, float]:
    residual_upper = _outward_right_inverse_residual_inf_upper(matrix, inverse)
    if not residual_upper < 1.0:
        _fail("outward right-inverse residual cannot certify KKT inverse")
    denominator = _interval_subtract(
        (1.0, 1.0),
        (residual_upper, residual_upper),
        "Neumann inverse denominator",
    )[0]
    if denominator <= 0.0:
        _fail("outward Neumann inverse denominator is not positive")
    _, inverse_candidate_norm_upper = _outward_matrix_inf_norm_bounds(
        inverse,
        "KKT inverse candidate",
    )
    inverse_norm_upper = _interval_divide(
        (inverse_candidate_norm_upper, inverse_candidate_norm_upper),
        (denominator, denominator),
        "Neumann inverse norm",
    )[1]
    _, matrix_norm_upper = _outward_matrix_inf_norm_bounds(
        matrix,
        "KKT matrix",
    )
    condition_upper = _interval_multiply(
        (matrix_norm_upper, matrix_norm_upper),
        (inverse_norm_upper, inverse_norm_upper),
        "KKT condition upper bound",
    )[1]
    return residual_upper, inverse_norm_upper, condition_upper


def _select_partial_pivot_lowest_row(
    matrix: np.ndarray,
    pivot_column: int,
) -> int:
    pivot_row = pivot_column
    pivot_magnitude = abs(float(matrix[pivot_row, pivot_column]))
    for candidate_row in range(pivot_column + 1, matrix.shape[0]):
        candidate_magnitude = abs(float(matrix[candidate_row, pivot_column]))
        if candidate_magnitude > pivot_magnitude:
            pivot_row = candidate_row
            pivot_magnitude = candidate_magnitude
    return pivot_row


def _gaussian_elimination_rne(
    matrix: np.ndarray,
    right_hand_sides: np.ndarray,
) -> np.ndarray:
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
        _fail("Gaussian-elimination matrix must be square")
    n = matrix.shape[0]
    if right_hand_sides.ndim != 2 or right_hand_sides.shape[0] != n:
        _fail("Gaussian-elimination RHS has an incompatible shape")
    rhs_count = right_hand_sides.shape[1]
    augmented = np.empty((n, n + rhs_count), dtype=np.float64)
    for row in range(n):
        for column in range(n):
            augmented[row, column] = _require_finite(
                float(matrix[row, column]),
                f"Gaussian input matrix ({row},{column})",
            )
        for rhs_index in range(rhs_count):
            augmented[row, n + rhs_index] = _require_finite(
                float(right_hand_sides[row, rhs_index]),
                f"Gaussian input RHS ({row},{rhs_index})",
            )

    for pivot_column in range(n):
        pivot_row = _select_partial_pivot_lowest_row(augmented, pivot_column)
        pivot_magnitude = abs(float(augmented[pivot_row, pivot_column]))
        if pivot_magnitude == 0.0:
            _fail("scalar-RNE Gaussian elimination found a singular pivot")
        if pivot_row != pivot_column:
            saved = augmented[pivot_column, :].copy()
            augmented[pivot_column, :] = augmented[pivot_row, :]
            augmented[pivot_row, :] = saved
        pivot = float(augmented[pivot_column, pivot_column])
        for row in range(pivot_column + 1, n):
            multiplier = _rne_divide(
                float(augmented[row, pivot_column]),
                pivot,
                f"Gaussian multiplier ({row},{pivot_column})",
            )
            augmented[row, pivot_column] = 0.0
            for column in range(pivot_column + 1, n + rhs_count):
                product = _rne_product(
                    multiplier,
                    float(augmented[pivot_column, column]),
                    f"Gaussian eliminate ({row},{column}) product",
                )
                augmented[row, column] = _rne_difference(
                    float(augmented[row, column]),
                    product,
                    f"Gaussian eliminate ({row},{column}) subtract",
                )

    solutions = np.zeros((n, rhs_count), dtype=np.float64)
    for rhs_index in range(rhs_count):
        for row in range(n - 1, -1, -1):
            products = [
                _rne_product(
                    float(augmented[row, column]),
                    float(solutions[column, rhs_index]),
                    f"back substitute ({row},{rhs_index}) product {column}",
                )
                for column in range(row + 1, n)
            ]
            accumulated = _left_fold(
                products, f"back substitute ({row},{rhs_index}) product fold"
            )
            numerator = _rne_difference(
                float(augmented[row, n + rhs_index]),
                accumulated,
                f"back substitute ({row},{rhs_index}) numerator",
            )
            solutions[row, rhs_index] = _rne_divide(
                numerator,
                float(augmented[row, row]),
                f"back substitute ({row},{rhs_index}) division",
            )
    return solutions


def _kkt_direct_and_inverse_rne(
    matrix: np.ndarray,
    right_hand_side: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    n = matrix.shape[0]
    augmented_rhs = np.zeros((n, n + 1), dtype=np.float64)
    augmented_rhs[:, 0] = right_hand_side
    for index in range(n):
        augmented_rhs[index, index + 1] = 1.0
    solutions = _gaussian_elimination_rne(matrix, augmented_rhs)
    return solutions[:, 0], solutions[:, 1:]


def _residual_ratio(
    action: np.ndarray,
    rhs: np.ndarray,
    eta: np.ndarray,
    label: str,
) -> float:
    weighted_terms: list[float] = []
    rhs_terms: list[float] = []
    for index, (action_value, rhs_value, diagonal) in enumerate(zip(action, rhs, eta)):
        residual = _rne_difference(
            float(rhs_value), float(action_value), f"{label} residual {index}"
        )
        residual_square = _rne_product(
            residual, residual, f"{label} residual square {index}"
        )
        weighted_terms.append(
            _rne_divide(
                residual_square,
                float(diagonal),
                f"{label} residual square/eta {index}",
            )
        )
        rhs_terms.append(
            _rne_product(
                float(rhs_value), float(rhs_value), f"{label} rhs square {index}"
            )
        )
    numerator_squared = _left_fold(weighted_terms, f"{label} weighted residual")
    denominator_squared = _left_fold(rhs_terms, f"{label} rhs norm")
    if denominator_squared <= 0.0:
        _fail(f"{label} has a nonpositive RHS norm denominator")
    numerator = _require_finite(math.sqrt(numerator_squared), f"{label} sqrt numerator")
    denominator = _require_finite(
        math.sqrt(denominator_squared), f"{label} sqrt denominator"
    )
    return _rne_divide(numerator, denominator, f"{label} residual ratio")


def _assemble_operator_rows_rne(
    n: int,
    eta: np.ndarray,
    edges: list[tuple[int, int, tuple[int, int, int], float]],
    id_to_index: dict[int, int],
) -> list[dict[int, float]]:
    rows = [{index: float(eta[index])} for index in range(n)]
    for edge_index, (lo_id, hi_id, _image, weight) in enumerate(edges):
        lo = id_to_index[lo_id]
        hi = id_to_index[hi_id]
        rows[lo][hi] = _rne_sum(
            rows[lo].get(hi, 0.0),
            weight,
            f"operator row {lo} edge {edge_index} accumulation",
        )
        rows[hi][lo] = _rne_sum(
            rows[hi].get(lo, 0.0),
            weight,
            f"operator row {hi} edge {edge_index} accumulation",
        )
    return rows


def _assemble_exact_operator_interval(
    n: int,
    eta: np.ndarray,
    edges: list[tuple[int, int, tuple[int, int, int], float]],
    id_to_index: dict[int, int],
) -> IntervalMatrix:
    matrix = [[(0.0, 0.0) for _ in range(n)] for _ in range(n)]
    for index in range(n):
        diagonal = float(eta[index])
        matrix[index][index] = (diagonal, diagonal)
    for edge_index, (lo_id, hi_id, _image, weight) in enumerate(edges):
        lo = id_to_index[lo_id]
        hi = id_to_index[hi_id]
        enclosure = _interval_add(
            matrix[lo][hi],
            (weight, weight),
            f"exact operator edge {edge_index} interval assembly",
        )
        matrix[lo][hi] = enclosure
        matrix[hi][lo] = enclosure
    return matrix


def _kkt_action_from_rows_rne(
    operator_rows: list[dict[int, float]],
    charge: np.ndarray,
    wafer_lambda: float,
) -> np.ndarray:
    n = len(operator_rows)
    action = np.empty(n + 1, dtype=np.float64)
    for row_index, row in enumerate(operator_rows):
        products = [
            _rne_product(
                row[column],
                float(charge[column]),
                f"KKT sparse row {row_index} product {column}",
            )
            for column in sorted(row)
        ]
        h_action = _left_fold(products, f"KKT sparse row {row_index} fold")
        action[row_index] = _rne_sum(
            h_action,
            wafer_lambda,
            f"KKT sparse row {row_index} lambda add",
        )
    action[n] = _left_fold(charge, "KKT sparse constraint row")
    return action


def _kkt_matrix_inf_norm_from_rows_rne(
    operator_rows: list[dict[int, float]],
) -> float:
    maximum = 0.0
    for row_index, row in enumerate(operator_rows):
        coefficients = [row[column] for column in sorted(row)]
        coefficients.append(1.0)
        row_sum = _left_fold(
            coefficients,
            f"KKT sparse matrix norm row {row_index}",
            absolute=True,
        )
        maximum = max(maximum, row_sum)
    constraint_row_sum = _left_fold(
        (1.0 for _ in operator_rows),
        "KKT sparse matrix norm constraint row",
        absolute=True,
    )
    return max(maximum, constraint_row_sum)


def _validate_numerics(
    manifest: dict[str, Any],
    payload: DecodedPayload,
    edges: list[tuple[int, int, tuple[int, int, int], float]],
    *,
    max_dense_atoms: int,
) -> dict[str, float | int | bool | str | None]:
    n = payload.n
    bounded_qualification = n <= BOUNDED_FIXTURE_ATOM_CAP
    if bounded_qualification and n > max_dense_atoms:
        _fail(
            f"bounded independent dense check refuses N={n}; "
            f"caller maximum is {max_dense_atoms}"
        )
    atom_ids = _ints(payload, "atom_id")
    id_to_index = {atom_id: index for index, atom_id in enumerate(atom_ids)}
    eta = np.asarray(_f64(payload, "eta").values, dtype=np.float64)
    operator_rows = _assemble_operator_rows_rne(n, eta, edges, id_to_index)

    dense: np.ndarray | None = None
    dense_interval: IntervalMatrix | None = None
    if bounded_qualification:
        dense = np.diag(eta.copy())
        dense_interval = _assemble_exact_operator_interval(
            n,
            eta,
            edges,
            id_to_index,
        )
        for edge_index, (lo_id, hi_id, _image, weight) in enumerate(edges):
            lo = id_to_index[lo_id]
            hi = id_to_index[hi_id]
            dense[lo, hi] = _rne_sum(
                float(dense[lo, hi]), weight, f"dense edge {edge_index} lo-hi add"
            )
            dense[hi, lo] = _rne_sum(
                float(dense[hi, lo]), weight, f"dense edge {edge_index} hi-lo add"
            )
        if not np.array_equal(dense.view(np.uint64), dense.T.view(np.uint64)):
            _fail("independently assembled operator is not bitwise symmetric")
        _cholesky_rne(dense)
        _outward_interval_ldlt_spd_certificate(dense_interval)

        sparse_columns = np.empty((n, n), dtype=np.float64)
        for column in range(n):
            basis = np.zeros(n, dtype=np.float64)
            basis[column] = 1.0
            sparse_columns[:, column] = _sparse_action_rne(
                eta, edges, id_to_index, basis
            )
        if not np.array_equal(
            sparse_columns.view(np.uint64),
            dense.view(np.uint64),
        ):
            _fail("complete standard-basis sparse/dense operator bits disagree")

    chi_array = _f64(payload, "chi")
    if all(value == 0.0 for value in chi_array.values):
        _fail("chi must not be all numerical zero")
    b_s_array = _f64(payload, "source_b_s")
    b_t_array = _f64(payload, "source_b_t_raw")
    for index, (chi_bits, rhs_bits) in enumerate(zip(chi_array.bits, b_s_array.bits)):
        if rhs_bits != chi_bits ^ F64_SIGN_MASK:
            _fail(f"source_b_s[{index}] is not the sign-bit XOR of chi")
    for index, bits in enumerate(b_t_array.bits):
        if bits != F64_NEG_ONE_BITS:
            _fail(f"source_b_t_raw[{index}] is not exact binary64 -1")

    solver = manifest["source_solver"]
    max_iterations = solver["max_iterations"]
    if not (
        solver["matvecs_s"] < max_iterations and solver["matvecs_t"] < max_iterations
    ):
        _fail(
            "source convergence is false because each matvec count must be "
            "strictly less than max_iterations"
        )
    _, recorded_tolerance = _decode_f64_hex(
        solver["tolerance_f64be"], "source_solver.tolerance_f64be"
    )
    residual_limit = max(
        _rne_product(1.05, recorded_tolerance, "residual acceptance limit"),
        5.0e-14,
    )

    b_s = np.asarray(b_s_array.values, dtype=np.float64)
    b_t = np.asarray(b_t_array.values, dtype=np.float64)
    s_start_array = _f64(payload, "source_s_start")
    t_start_array = _f64(payload, "source_t_start_raw")
    s_final_array = _f64(payload, "source_s_final")
    t_final_array = _f64(payload, "source_t_final_raw")
    if solver["matvecs_s"] == 1 and s_start_array.bits != s_final_array.bits:
        _fail("matvecs_s=1 requires bit-identical source s start and final")
    if solver["matvecs_t"] == 1 and t_start_array.bits != t_final_array.bits:
        _fail("matvecs_t=1 requires bit-identical source t_raw start and final")
    s = np.asarray(s_final_array.values, dtype=np.float64)
    t_raw = np.asarray(t_final_array.values, dtype=np.float64)
    charge = np.asarray(_f64(payload, "source_charge").values, dtype=np.float64)
    denominator = _left_fold(t_raw, "t_raw denominator")
    denominator_l1 = _left_fold(t_raw, "t_raw denominator L1", absolute=True)
    unsafe_floor = _rne_product(
        2.0**-52,
        max(1.0, denominator_l1),
        "t_raw unsafe-denominator threshold",
    )
    if not denominator < -unsafe_floor:
        _fail("sum(t_raw) must be strictly negative and numerically safe")
    source_sum = _left_fold(s, "source s numerator")
    numerator = _rne_difference(source_sum, 0.0, "source s numerator minus Q")
    recomputed_u = _rne_divide(numerator, denominator, "source_u")
    recorded_u_bits, recorded_u = _decode_f64_hex(
        manifest["dual_rhs"]["source_u_f64be"],
        "dual_rhs.source_u_f64be",
    )
    recomputed_u_bits = struct.unpack(">Q", struct.pack(">d", recomputed_u))[0]
    if recorded_u_bits != recomputed_u_bits:
        _fail("dual_rhs.source_u_f64be is not the exact frozen source-u result")

    s_action = _sparse_action_rne(eta, edges, id_to_index, s)
    t_action = _sparse_action_rne(eta, edges, id_to_index, t_raw)
    rho_s = _residual_ratio(s_action, b_s, eta, "source s")
    rho_t = _residual_ratio(t_action, b_t, eta, "source t_raw")
    if rho_s > residual_limit:
        _fail(f"source s residual ratio exceeds {residual_limit:.17g}")
    if rho_t > residual_limit:
        _fail(f"source t_raw residual ratio exceeds {residual_limit:.17g}")

    reconstructed_charge = np.empty(n, dtype=np.float64)
    charge_errors: list[float] = []
    for index, (s_value, t_value, recorded_charge) in enumerate(zip(s, t_raw, charge)):
        product = _rne_product(
            recorded_u, float(t_value), f"charge reconstruction product {index}"
        )
        reconstructed_charge[index] = _rne_difference(
            float(s_value), product, f"charge reconstruction subtract {index}"
        )
        charge_errors.append(
            abs(
                _rne_difference(
                    float(reconstructed_charge[index]),
                    float(recorded_charge),
                    f"charge reconstruction error {index}",
                )
            )
        )
    charge_error = max(charge_errors, default=0.0)
    charge_scale = max(1.0, max((abs(float(value)) for value in charge), default=0.0))
    charge_limit = _rne_product(5.0e-12, charge_scale, "charge error limit")
    if charge_error > charge_limit:
        _fail("source charge reconstruction exceeds the frozen bound")

    charge_sum = _left_fold(charge, "source charge neutrality")
    charge_l1 = _left_fold(charge, "source charge neutrality L1", absolute=True)
    neutrality = abs(charge_sum)
    neutrality_limit = _rne_product(
        5.0e-12, max(1.0, charge_l1), "charge neutrality limit"
    )
    if neutrality > neutrality_limit:
        _fail("source_charge violates the neutral total-charge constraint")

    lambda_bits = recorded_u_bits ^ F64_SIGN_MASK
    wafer_lambda = struct.unpack(">d", lambda_bits.to_bytes(8, "big"))[0]
    kkt_rhs = np.concatenate((b_s, np.array([0.0], dtype=np.float64)))
    kkt_solution = np.concatenate((charge, np.array([wafer_lambda], dtype=np.float64)))
    kkt_action = _kkt_action_from_rows_rne(operator_rows, charge, wafer_lambda)
    kkt_residual = np.empty(n + 1, dtype=np.float64)
    for index, (action_value, c_value) in enumerate(zip(kkt_action, kkt_rhs)):
        kkt_residual[index] = _rne_difference(
            float(action_value), float(c_value), f"KKT residual subtract {index}"
        )
    residual_norm = _vector_inf_norm(kkt_residual, "KKT residual")
    matrix_norm = _kkt_matrix_inf_norm_from_rows_rne(operator_rows)
    solution_norm = _vector_inf_norm(kkt_solution, "KKT solution")
    rhs_norm = _vector_inf_norm(kkt_rhs, "KKT RHS")
    beta_denominator = _rne_sum(
        _rne_product(matrix_norm, solution_norm, "KKT beta matrix term"),
        rhs_norm,
        "KKT beta denominator",
    )
    if beta_denominator == 0.0:
        _fail("KKT beta denominator is zero")
    beta = _rne_divide(residual_norm, beta_denominator, "KKT backward error beta")
    beta_limit = max(
        _rne_product(8.0, residual_limit, "KKT backward-error limit"),
        5.0e-12,
    )
    if beta > beta_limit:
        _fail("KKT normwise backward error exceeds the frozen bound")

    kkt_right_inverse_residual_inf_upper: float | None = None
    kkt_inverse_norm_inf_upper: float | None = None
    kkt_condition_inf_upper: float | None = None
    source_kkt_residual_inf_upper: float | None = None
    source_kkt_beta_upper: float | None = None
    direct_kkt_residual_inf_upper: float | None = None
    source_state_forward_error_inf_upper: float | None = None
    direct_state_forward_error_inf_upper: float | None = None
    source_direct_charge_difference_inf_upper: float | None = None
    source_charge_forward_error_inf_upper: float | None = None
    direct_agreement_allowance_inf_upper: float | None = None
    if bounded_qualification:
        if dense is None or dense_interval is None:
            _fail("internal verifier error: missing bounded operator enclosure")
        kkt = np.zeros((n + 1, n + 1), dtype=np.float64)
        kkt[:n, :n] = dense
        kkt[:n, n] = 1.0
        kkt[n, :n] = 1.0
        kkt_interval: IntervalMatrix = [
            [(0.0, 0.0) for _ in range(n + 1)] for _ in range(n + 1)
        ]
        for row in range(n):
            for column in range(n):
                kkt_interval[row][column] = dense_interval[row][column]
            kkt_interval[row][n] = (1.0, 1.0)
            kkt_interval[n][row] = (1.0, 1.0)
        direct_kkt, kkt_inverse = _kkt_direct_and_inverse_rne(kkt, kkt_rhs)
        (
            kkt_right_inverse_residual_inf_upper,
            kkt_inverse_norm_inf_upper,
            kkt_condition_inf_upper,
        ) = _outward_neumann_inverse_certificate(kkt_interval, kkt_inverse)

        matrix_norm_lower, _ = _outward_matrix_inf_norm_bounds(
            kkt_interval,
            "KKT matrix beta certificate",
        )
        beta_matrix_term_lower = _interval_multiply(
            (matrix_norm_lower, matrix_norm_lower),
            (solution_norm, solution_norm),
            "KKT certified beta matrix term",
        )[0]
        beta_denominator_lower = _interval_add(
            (beta_matrix_term_lower, beta_matrix_term_lower),
            (rhs_norm, rhs_norm),
            "KKT certified beta denominator",
        )[0]
        if beta_denominator_lower <= 0.0:
            _fail("outward KKT beta denominator lower bound is not positive")
        source_kkt_residual_inf_upper = _outward_linear_residual_inf_upper(
            kkt_interval,
            kkt_solution,
            kkt_rhs,
            "source KKT certificate",
        )
        source_kkt_beta_upper = _interval_divide(
            (source_kkt_residual_inf_upper, source_kkt_residual_inf_upper),
            (beta_denominator_lower, beta_denominator_lower),
            "source KKT beta certificate",
        )[1]
        if source_kkt_beta_upper > beta_limit:
            _fail("outward KKT backward-error upper bound exceeds the frozen bound")
        condition_term_upper = _interval_multiply(
            _interval_multiply(
                (8.0, 8.0),
                (kkt_condition_inf_upper, kkt_condition_inf_upper),
                "condition gate 8*kappa",
            ),
            (source_kkt_beta_upper, source_kkt_beta_upper),
            "condition gate times beta",
        )[1]
        if condition_term_upper >= 0.25:
            _fail("bounded direct FP64 gate is numerically unsafe")

        direct_kkt_residual_inf_upper = _outward_linear_residual_inf_upper(
            kkt_interval,
            direct_kkt,
            kkt_rhs,
            "direct KKT certificate",
        )
        source_state_forward_error_inf_upper = _interval_multiply(
            (kkt_inverse_norm_inf_upper, kkt_inverse_norm_inf_upper),
            (source_kkt_residual_inf_upper, source_kkt_residual_inf_upper),
            "source KKT forward-error certificate",
        )[1]
        direct_state_forward_error_inf_upper = _interval_multiply(
            (kkt_inverse_norm_inf_upper, kkt_inverse_norm_inf_upper),
            (direct_kkt_residual_inf_upper, direct_kkt_residual_inf_upper),
            "direct KKT forward-error certificate",
        )[1]
        direct_q = direct_kkt[:n]
        source_direct_charge_difference_inf_upper = (
            _outward_vector_difference_inf_upper(
                charge,
                direct_q,
                "source/direct charge",
            )
        )
        source_charge_forward_error_inf_upper = _interval_add(
            (
                source_direct_charge_difference_inf_upper,
                source_direct_charge_difference_inf_upper,
            ),
            (
                direct_state_forward_error_inf_upper,
                direct_state_forward_error_inf_upper,
            ),
            "source charge forward-error triangle bound",
        )[1]
        direct_q_norm = _vector_inf_norm(direct_q, "direct charge")
        charge_scale_upper = _interval_add(
            (direct_q_norm, direct_q_norm),
            (
                direct_state_forward_error_inf_upper,
                direct_state_forward_error_inf_upper,
            ),
            "certified direct charge scale",
        )[1]
        charge_scale_upper = max(1.0, charge_scale_upper)
        allowance_factor = max(5.0e-12, condition_term_upper)
        direct_agreement_allowance_inf_upper = _interval_multiply(
            (allowance_factor, allowance_factor),
            (charge_scale_upper, charge_scale_upper),
            "certified direct agreement allowance",
        )[1]
        if direct_state_forward_error_inf_upper > direct_agreement_allowance_inf_upper:
            _fail("direct KKT forward-error certificate exceeds the allowance")
        if source_charge_forward_error_inf_upper > direct_agreement_allowance_inf_upper:
            _fail("source charge forward-error certificate exceeds the allowance")
    return {
        "atoms": n,
        "operator_entries": payload.m,
        "logical_pairs": manifest["counts"]["logical_pairs"],
        "source_u_recomputed": recomputed_u,
        "source_rho_s": rho_s,
        "source_rho_t_raw": rho_t,
        "residual_limit": residual_limit,
        "neutrality_abs_error": neutrality,
        "charge_reconstruction_max_abs_error": charge_error,
        "kkt_backward_error_beta": beta,
        "operator_interval_assembly_algorithm": (
            "binary64-outward-interval-qeq-assembly-distinct-image-v1"
            if bounded_qualification
            else None
        ),
        "interval_arithmetic_algorithm": (
            "binary64-nextafter-outward-scalar-interval-v1"
            if bounded_qualification
            else None
        ),
        "spd_certificate_algorithm": (
            "binary64-outward-interval-ldlt-positive-pivot-v1"
            if bounded_qualification
            else None
        ),
        "kkt_inverse_certificate_algorithm": (
            "binary64-outward-neumann-right-inverse-inf-v1"
            if bounded_qualification
            else None
        ),
        "spd_certified": bounded_qualification,
        "kkt_inverse_certified": bounded_qualification,
        "kkt_right_inverse_residual_inf_upper": (kkt_right_inverse_residual_inf_upper),
        "kkt_inverse_norm_inf_upper": kkt_inverse_norm_inf_upper,
        "kkt_condition_inf_upper": kkt_condition_inf_upper,
        "source_kkt_residual_inf_upper": source_kkt_residual_inf_upper,
        "source_kkt_beta_upper": source_kkt_beta_upper,
        "direct_kkt_residual_inf_upper": direct_kkt_residual_inf_upper,
        "source_state_forward_error_inf_upper": (source_state_forward_error_inf_upper),
        "direct_state_forward_error_inf_upper": (direct_state_forward_error_inf_upper),
        "source_direct_charge_difference_inf_upper": (
            source_direct_charge_difference_inf_upper
        ),
        "source_charge_forward_error_inf_upper": (
            source_charge_forward_error_inf_upper
        ),
        "direct_agreement_allowance_inf_upper": (direct_agreement_allowance_inf_upper),
        "operator_symmetric": True,
        "sparse_dense_checked": bounded_qualification,
        "sparse_dense_basis_count": n if bounded_qualification else 0,
        "positive_definite_when_checked": True if bounded_qualification else None,
        "cholesky_checked": bounded_qualification,
        "cholesky_algorithm": (
            "scalar-rne-cholesky-unpivoted-canonical-v1"
            if bounded_qualification
            else None
        ),
        "direct_dense_checked": bounded_qualification,
        "bounded_direct_dense_qualified": bounded_qualification,
        "scalable_numerical_qualified": False,
        "kkt_direct_algorithm": (
            "scalar-rne-gaussian-partial-pivot-low-row-tie-augmented-v1"
            if bounded_qualification
            else None
        ),
    }


def _derive_current_frame_demand_graph(
    manifest_sha256: str,
    atom_ids: tuple[int, ...],
    edges: list[tuple[int, int, tuple[int, int, int], float]],
) -> tuple[bytes, int, int]:
    neighbors: dict[int, set[int]] = {atom_id: set() for atom_id in atom_ids}
    for lo_id, hi_id, _image, _weight in edges:
        neighbors[lo_id].add(hi_id)
        neighbors[hi_id].add(lo_id)
    demands = [
        {
            "source_atom_id": atom_id,
            "consumer_atom_ids": sorted(neighbors[atom_id]),
        }
        for atom_id in atom_ids
        if neighbors[atom_id]
    ]
    directed_relation_count = sum(
        len(demand["consumer_atom_ids"]) for demand in demands
    )
    record = {
        "schema": "waferqeq.qeq-logical-demand-graph",
        "version": 2,
        "status": "development-candidate-unactivated",
        "evidence_eligible": False,
        "frame_manifest_sha256": manifest_sha256,
        "basis": "current-frame-distinct-nonself-endpoint-pairs",
        "future_frame_access": False,
        "placement_applied": False,
        "image_multiplicity_collapsed": True,
        "payload_fields": ["search_direction_s", "search_direction_t"],
        "payload_scalar": "binary32",
        "payload_words_per_source": 2,
        "demands": demands,
    }
    canonical = json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")
    return canonical, len(demands), directed_relation_count


def verify_envelope(
    envelope: str | os.PathLike[str],
    *,
    expected_manifest_sha256: str,
    max_dense_atoms: int = BOUNDED_FIXTURE_ATOM_CAP,
) -> dict[str, Any]:
    """Verify a v2 envelope's closed self-consistency against a caller digest.

    ``expected_manifest_sha256`` is deliberately mandatory.  A self-selected
    manifest digest cannot establish provenance or make the receipt
    authoritative; it only prevents accidental verification of a different
    frame than the caller named.
    """

    if (
        not isinstance(expected_manifest_sha256, str)
        or SHA256_RE.fullmatch(expected_manifest_sha256) is None
    ):
        _fail("expected_manifest_sha256 must be 64 lowercase hexadecimal digits")
    runtime_closure = _runtime_closure()
    if (
        type(max_dense_atoms) is not int
        or not 1 <= max_dense_atoms <= BOUNDED_FIXTURE_ATOM_CAP
    ):
        _fail(
            "max_dense_atoms must be in 1..256 and cannot expand the frozen "
            "bounded-fixture qualification cap"
        )

    manifest_bytes, payload_bytes = _read_envelope(Path(envelope))
    manifest_sha256 = _sha256(manifest_bytes)
    if manifest_sha256 != expected_manifest_sha256:
        _fail("manifest SHA-256 does not match the caller-supplied expected digest")
    manifest = _parse_canonical_manifest(manifest_bytes)
    n, m = _validate_manifest_contract(manifest)
    payload = _decode_payload(manifest, payload_bytes, n, m)
    edges, logical_pairs = _validate_structural_and_geometry(manifest, payload)
    numerical = _validate_numerics(
        manifest,
        payload,
        edges,
        max_dense_atoms=max_dense_atoms,
    )
    if logical_pairs != numerical["logical_pairs"]:
        _fail("internal verifier disagreement on logical-pair count")
    demand_bytes, demand_source_count, directed_relation_count = (
        _derive_current_frame_demand_graph(
            manifest_sha256,
            _ints(payload, "atom_id"),
            edges,
        )
    )
    if directed_relation_count != 2 * logical_pairs:
        _fail("independent demand derivation is not symmetric")
    numerical["demand_source_count"] = demand_source_count
    numerical["directed_relation_count"] = directed_relation_count
    final_manifest_bytes, final_payload_bytes = _read_envelope(Path(envelope))
    if final_manifest_bytes != manifest_bytes or final_payload_bytes != payload_bytes:
        _fail("envelope files changed or were replaced during validation")

    return {
        "schema": "waferqeq.qeq-operator-frame-verification-receipt",
        "version": 1,
        "status": "pass",
        "authoritative": False,
        "verification_scope": ("caller-digest-bound-envelope-self-consistency-only"),
        "expected_manifest_sha256_supplied": True,
        "expected_manifest_sha256_match": True,
        "expected_digest_provenance_verified": False,
        "manifest_sha256": manifest_sha256,
        "payload_sha256": _sha256(payload_bytes),
        "logical_demand_graph_sha256": _sha256(demand_bytes),
        "runtime_closure": runtime_closure,
        "source_reconstruction_verified": False,
        "source_matvec_count_reconstruction_verified": False,
        "source_history_reconstruction_verified": False,
        "evidence_eligible": False,
        "checks": numerical,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Independently verify a WaferQEq QEq operator-frame v2 envelope. "
            "A caller-supplied manifest digest is required, but this verifier "
            "does not establish the digest's external provenance."
        )
    )
    parser.add_argument("envelope", type=Path)
    parser.add_argument(
        "--expected-manifest-sha256",
        required=True,
        help="caller-supplied expected manifest SHA-256; provenance is not established",
    )
    parser.add_argument(
        "--max-dense-atoms",
        type=int,
        default=BOUNDED_FIXTURE_ATOM_CAP,
        help="fail rather than skip the mandatory independent dense check",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        receipt = verify_envelope(
            args.envelope,
            expected_manifest_sha256=args.expected_manifest_sha256,
            max_dense_atoms=args.max_dense_atoms,
        )
    except VerificationError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print(
        json.dumps(
            receipt,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
