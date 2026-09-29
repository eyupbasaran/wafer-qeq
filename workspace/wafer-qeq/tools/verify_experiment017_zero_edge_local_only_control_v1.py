#!/usr/bin/env python3
"""Independently verify the analytic Experiment 017 local-only controls."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import argparse
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "experiments" / "017_a2_critical_pair_development"
MANIFEST_PATH = EXPERIMENT / "zero_edge_local_only_control_manifest_v1.json"
RECEIPT_PATH = (
    EXPERIMENT / "zero_edge_local_only_control_verification_v1.json"
)
MANIFEST_FILE_SHA256 = (
    "ca7a1d27f83c4f21c84ed7d6d30bc24b9f72acb7a869d7943d0d75b3b13087ed"
)
MANIFEST_SHA256 = (
    "14ed7e229ac622c19ee3fe7223beeb715ab461b3a80beb8a71544b031942cc74"
)
SCHEMA = "waferqeq.experiment017-zero-edge-local-only-control-manifest"
VERSION = 1
CASE_SIZES = (2, 8, 32)
ARM_ORDER = ("C-topology-aware", "A-collective-baseline")
MAX_BYTES = 1_000_000


class ControlVerificationError(ValueError):
    """Raised when an analytic control invariant fails."""


def canonical_json_bytes(value: object) -> bytes:
    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeError) as error:
        raise ControlVerificationError(
            "value is not canonical JSON compatible"
        ) from error


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_record(value: object) -> str:
    return sha256_bytes(canonical_json_bytes(value))


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ControlVerificationError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_float(_text: str) -> float:
    raise ControlVerificationError("floating-point JSON is forbidden")


def _reject_constant(_text: str) -> object:
    raise ControlVerificationError("non-finite JSON is forbidden")


def _fraction(numerator: int, denominator: int) -> dict[str, int]:
    if denominator <= 0:
        raise ControlVerificationError("invalid fraction denominator")
    divisor = abs(math.gcd(numerator, denominator))
    return {
        "denominator": denominator // divisor,
        "numerator": numerator // divisor,
    }


def _as_fraction(value: Mapping[str, Any]) -> Fraction:
    if set(value) != {"denominator", "numerator"}:
        raise ControlVerificationError("fraction keys changed")
    numerator = value["numerator"]
    denominator = value["denominator"]
    if type(numerator) is not int or type(denominator) is not int:
        raise ControlVerificationError("fraction type changed")
    observed = Fraction(numerator, denominator)
    if _fraction(observed.numerator, observed.denominator) != value:
        raise ControlVerificationError("fraction is not reduced")
    return observed


def _case(size: int) -> dict[str, Any]:
    chi = [-1 if index % 2 == 0 else 1 for index in range(size)]
    body = {
        "active_participant_pes": [4],
        "atom_count": size,
        "atom_to_pe": [4] * size,
        "case_id": f"local-qeq-n{size:02d}-one-active-pe",
        "directed_communication_edges": [],
        "exact_reference": {
            "charges": [_fraction(-value, 3) for value in chi],
            "energy": _fraction(-size, 6),
            "kkt_multiplier": _fraction(0, 1),
            "scaled_kkt_backward_error": _fraction(0, 1),
            "total_charge": _fraction(0, 1),
        },
        "logical_mesh": {"height": 3, "width": 3},
        "operator": {
            "electronegativity": chi,
            "hardness_matrix": {
                "diagonal": _fraction(4, 1),
                "off_diagonal": _fraction(1, 1),
                "representation": "dense-constant-diagonal-and-off-diagonal",
            },
            "smallest_eigenvalue": _fraction(3, 1),
            "target_total_charge": _fraction(0, 1),
        },
        "prespecified_communication_counters": {
            "launched_batches": 0,
            "maximum_directed_link_batches": 0,
            "occupied_communication_epochs": 0,
            "payload_word_hops": 0,
            "transit_resident_words": 0,
        },
    }
    result = dict(body)
    result["case_sha256"] = sha256_record(body)
    return result


def _compile_record(case: Mapping[str, Any], arm_index: int) -> dict[str, Any]:
    arm_id = ARM_ORDER[arm_index]
    body = {
        "active_participant_pes": [4],
        "arm_id": arm_id,
        "arm_index": arm_index,
        "case_id": case["case_id"],
        "case_sha256": case["case_sha256"],
        "compile_required": True,
        "correctness_control": True,
        "expected_directed_communication_edge_count": 0,
        "expected_launched_batch_count": 0,
        "route_policy": (
            "waferqeq-topology-aware-v1"
            if arm_id == "C-topology-aware"
            else "sdk-collective-baseline-single-participant-v1"
        ),
        "same_descriptor_engine_required": True,
        "scientific_bits_and_stopping_rule_must_match_across_arms": True,
        "timing_eligible": False,
    }
    result = dict(body)
    result["record_sha256"] = sha256_record(body)
    return result


def _expected() -> dict[str, Any]:
    cases = [_case(size) for size in CASE_SIZES]
    records = [
        _compile_record(case, arm_index)
        for case in cases
        for arm_index in range(len(ARM_ORDER))
    ]
    body = {
        "analytic_derivation": {
            "charge_constraint": "sum_i(q_i)=0",
            "energy": "0.5*q^T*H*q+chi^T*q",
            "hessian_identity_on_charge_zero_subspace": (
                "H*q=3*q because H has diagonal 4, off-diagonal 1, "
                "and sum_i(q_i)=0"
            ),
            "solution": "q_i=-chi_i/3",
            "verification_requirements": [
                "exact-rational-total-charge-is-zero",
                "exact-rational-KKT-residual-is-zero",
                "exact-energy-is-minus-atom-count-over-six",
                "all-five-communication-counters-are-zero",
                "both-arms-return-identical-scientific-bits-and-stop-status",
            ],
        },
        "arm_order": list(ARM_ORDER),
        "cases": cases,
        "claim_boundary": {
            "chemistry_representativeness_claimed": False,
            "compiler_executed": False,
            "fabric_simulator_executed": False,
            "local_compute_cycles_predicted": False,
            "optimizer_or_campaign_outcomes_used": False,
            "physical_wse3_executed": False,
            "timing_or_speed_claimed": False,
        },
        "compile_records": records,
        "complete_population_rule": {
            "all_case_arm_cross_product_records_required": True,
            "arm_count": 2,
            "case_count": 3,
            "control_record_count": 6,
            "deletion_or_replacement_after_outcomes_forbidden": True,
            "fixture_specific_source_algorithm_allowed": False,
            "source_engine_requirement": (
                "the same descriptor engine and ABI used for every nonzero "
                "line, branch, and congested Experiment 017 fixture"
            ),
        },
        "control_role": (
            "analytic no-communication negative control for compile, runtime, "
            "readback, arm-equivalence, and counter-zero assertions"
        ),
        "schema": SCHEMA,
        "status": "outcome-free-zero-edge-local-only-control-population-frozen",
        "version": VERSION,
    }
    return {
        "manifest": body,
        "manifest_sha256": sha256_record(body),
        "manifest_sha256_scope": (
            "sha256-of-canonical-ascii-json-of-manifest-field-v1"
        ),
    }


def _verify_algebra(case: Mapping[str, Any]) -> None:
    size = case["atom_count"]
    chi = case["operator"]["electronegativity"]
    charges = [
        _as_fraction(value) for value in case["exact_reference"]["charges"]
    ]
    if len(chi) != size or len(charges) != size or sum(charges) != 0:
        raise ControlVerificationError("charge vector or constraint changed")
    diagonal = _as_fraction(case["operator"]["hardness_matrix"]["diagonal"])
    off_diagonal = _as_fraction(
        case["operator"]["hardness_matrix"]["off_diagonal"]
    )
    multiplier = _as_fraction(case["exact_reference"]["kkt_multiplier"])
    hq = [
        diagonal * charges[index]
        + off_diagonal * (sum(charges) - charges[index])
        for index in range(size)
    ]
    residual = [
        hq[index] + Fraction(chi[index]) + multiplier
        for index in range(size)
    ]
    if any(value != 0 for value in residual):
        raise ControlVerificationError("exact KKT residual is nonzero")
    energy = (
        Fraction(1, 2)
        * sum(charges[index] * hq[index] for index in range(size))
        + sum(Fraction(chi[index]) * charges[index] for index in range(size))
    )
    if energy != _as_fraction(case["exact_reference"]["energy"]):
        raise ControlVerificationError("exact energy changed")
    if (
        case["directed_communication_edges"] != []
        or set(case["prespecified_communication_counters"].values()) != {0}
        or set(case["atom_to_pe"]) != {4}
        or case["active_participant_pes"] != [4]
    ):
        raise ControlVerificationError("zero-edge mapping changed")


def verify() -> dict[str, Any]:
    if MANIFEST_PATH.is_symlink() or not MANIFEST_PATH.is_file():
        raise ControlVerificationError("manifest is not a regular file")
    raw = MANIFEST_PATH.read_bytes()
    if not raw or len(raw) > MAX_BYTES:
        raise ControlVerificationError("manifest violates byte limits")
    if sha256_bytes(raw) != MANIFEST_FILE_SHA256:
        raise ControlVerificationError("manifest file digest changed")
    try:
        observed = json.loads(
            raw.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ControlVerificationError("manifest JSON is invalid") from error
    if raw != canonical_json_bytes(observed) + b"\n":
        raise ControlVerificationError("manifest is not canonical JSON")
    expected = _expected()
    if observed != expected:
        raise ControlVerificationError("manifest reconstruction mismatch")
    if (
        observed["manifest_sha256"] != MANIFEST_SHA256
        or sha256_record(observed["manifest"]) != MANIFEST_SHA256
    ):
        raise ControlVerificationError("manifest self-digest changed")
    for case in observed["manifest"]["cases"]:
        _verify_algebra(case)
    return {
        "checks": {
            "all_case_arm_records_reconstructed": True,
            "analytic_energy_verified": True,
            "exact_kkt_and_charge_verified": True,
            "no_outcomes_or_execution_claimed": True,
            "zero_edge_mapping_and_counters_verified": True,
        },
        "control_record_count": 6,
        "manifest_file_sha256": MANIFEST_FILE_SHA256,
        "manifest_sha256": MANIFEST_SHA256,
        "schema": (
            "waferqeq.experiment017-zero-edge-local-only-control-verification"
        ),
        "status": "verified",
        "verifier_source_sha256": sha256_bytes(Path(__file__).read_bytes()),
        "version": VERSION,
    }


def _write_no_clobber(path: Path, value: Mapping[str, Any]) -> None:
    data = canonical_json_bytes(value) + b"\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != data:
            raise ControlVerificationError(
                "verification receipt exists with different bytes"
            )
        return
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--receipt", type=Path, default=RECEIPT_PATH)
    arguments = parser.parse_args(argv)
    try:
        receipt = verify()
        _write_no_clobber(arguments.receipt.resolve(), receipt)
    except (OSError, ControlVerificationError) as error:
        raise SystemExit(f"zero-edge control verification failed: {error}")
    print(canonical_json_bytes(receipt).decode("ascii"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
