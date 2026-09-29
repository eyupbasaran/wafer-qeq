#!/usr/bin/env python3
"""Build the analytic zero-edge/local-only Experiment 017 controls.

The controls are fixed without optimizer, compiler, simulator, runtime, or
campaign outcomes.  Every atom is mapped to one active PE.  The analytic QEq
operator has diagonal 4, off-diagonal 1, alternating electronegativity -1/+1,
and total charge zero.  Its exact solution is therefore +1/3,-1/3,... .
"""

from __future__ import annotations

from collections.abc import Sequence
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "zero_edge_local_only_control_manifest_v1.json"
)
SCHEMA = "waferqeq.experiment017-zero-edge-local-only-control-manifest"
VERSION = 1
CASE_SIZES = (2, 8, 32)
ARM_ORDER = ("C-topology-aware", "A-collective-baseline")


class ControlBuildError(ValueError):
    """Raised when the fixed analytic control construction fails."""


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
        raise ControlBuildError("value is not canonical JSON compatible") from error


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_record(value: object) -> str:
    return sha256_bytes(canonical_json_bytes(value))


def _reduced_fraction(numerator: int, denominator: int) -> dict[str, int]:
    if denominator <= 0:
        raise ControlBuildError("fraction denominator must be positive")
    divisor = abs(math.gcd(numerator, denominator))
    return {
        "denominator": denominator // divisor,
        "numerator": numerator // divisor,
    }


def _case(size: int) -> dict[str, Any]:
    if size <= 0 or size % 2:
        raise ControlBuildError("control sizes must be positive and even")
    electronegativity = [-1 if index % 2 == 0 else 1 for index in range(size)]
    exact_charges = [
        _reduced_fraction(-value, 3) for value in electronegativity
    ]
    body = {
        "active_participant_pes": [4],
        "atom_count": size,
        "atom_to_pe": [4] * size,
        "case_id": f"local-qeq-n{size:02d}-one-active-pe",
        "directed_communication_edges": [],
        "exact_reference": {
            "charges": exact_charges,
            "energy": _reduced_fraction(-size, 6),
            "kkt_multiplier": _reduced_fraction(0, 1),
            "scaled_kkt_backward_error": _reduced_fraction(0, 1),
            "total_charge": _reduced_fraction(0, 1),
        },
        "logical_mesh": {"height": 3, "width": 3},
        "operator": {
            "electronegativity": electronegativity,
            "hardness_matrix": {
                "diagonal": _reduced_fraction(4, 1),
                "off_diagonal": _reduced_fraction(1, 1),
                "representation": "dense-constant-diagonal-and-off-diagonal",
            },
            "smallest_eigenvalue": _reduced_fraction(3, 1),
            "target_total_charge": _reduced_fraction(0, 1),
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


def _compile_record(case: dict[str, Any], arm_index: int) -> dict[str, Any]:
    arm_id = ARM_ORDER[arm_index]
    body = {
        "active_participant_pes": list(case["active_participant_pes"]),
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


def build_manifest() -> dict[str, Any]:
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
            "arm_count": len(ARM_ORDER),
            "case_count": len(cases),
            "control_record_count": len(records),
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


def write_manifest(path: Path) -> dict[str, Any]:
    value = build_manifest()
    data = canonical_json_bytes(value) + b"\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != data:
            raise ControlBuildError("control manifest exists with different bytes")
        return value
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
    return value


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    arguments = parser.parse_args(argv)
    try:
        value = write_manifest(arguments.output.resolve())
    except (OSError, ControlBuildError) as error:
        raise SystemExit(f"zero-edge control build failed: {error}")
    print(
        canonical_json_bytes(
            {
                "case_count": len(value["manifest"]["cases"]),
                "control_record_count": len(value["manifest"]["compile_records"]),
                "manifest_sha256": value["manifest_sha256"],
                "status": "zero-edge-control-built",
            }
        ).decode("ascii")
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
