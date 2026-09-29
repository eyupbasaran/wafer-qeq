#!/usr/bin/env python3
"""Combine six independently verified Gate E-A geometry records."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


GEOMETRIES: dict[str, tuple[int, int, int]] = {
    "r1": (3, 35, 51),
    "r2": (35, 3, 51),
    "r3": (5, 21, 51),
    "r4": (21, 5, 51),
    "r5": (7, 15, 51),
    "r6": (15, 7, 50),
}
RECIPROCAL_PAIRS = (("r1", "r2"), ("r3", "r4"), ("r5", "r6"))
FROZEN_ABI_SHA256 = (
    "cadd91275be55e97081eb487bb6c7e1d951218591ecaae8e37acad3a125e09cc"
)
FROZEN_HOST_QUALIFICATION_SHA256 = (
    "7b8abe3ec7538a1f2c9e02a76f06e93155d6cb87370f534dc2bb937685148207"
)
FROZEN_PREREGISTRATION_AMENDMENT_SHA256 = (
    "a19571cc1e5970b58c6ad8c76d3593bf46dc87b6a3017fba93ade0e744947ea4"
)
FROZEN_PREREGISTRATION_AMENDMENT_2_SHA256 = (
    "407d0e1acf35da5e16c1920c9aab77c4f9b775c91d28d9b11173322d8a552ef6"
)
FROZEN_PREREGISTRATION_AMENDMENT_3_SHA256 = (
    "a3f9aae42f9165704773eaee0f4436e8188f65ee8d0f425a0750426b72761f2b"
)
FROZEN_MODEL_SHA256 = (
    "22b100f20f973b72f5d5001b040becc65c7926fd49ec0c25b56109be8a7a0611"
)
FROZEN_SCHEDULE_SHA256 = (
    "fbf2eccd519fbe9ce7b780db5607dcd11bf23dda76f6aa54c3af7c8f06433369"
)
FROZEN_SDK_ARTIFACT_SHA256 = (
    "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
)
FROZEN_CSLC_PATH = "/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc"


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def _read_json_snapshot(path: Path) -> tuple[dict[str, object], bytes, str]:
    if path.is_symlink():
        raise AssertionError(f"campaign input must not be a symlink: {path}")
    resolved = path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(resolved)
    snapshot = resolved.read_bytes()
    text = snapshot.decode("utf-8")
    decoder = json.JSONDecoder()
    value, end = decoder.raw_decode(text)
    if text[end:].strip() or not isinstance(value, dict):
        raise AssertionError(f"{resolved} is not one unique JSON object")
    return value, snapshot, _sha256_bytes(snapshot)


def _validate_frozen_sources(root: Path) -> dict[str, str]:
    expected = {
        "M3_GEOMETRY_BATCHING_ABI.md": FROZEN_ABI_SHA256,
        "M3_GEOMETRY_BATCHING_PREREGISTRATION_AMENDMENT_1.md": (
            FROZEN_PREREGISTRATION_AMENDMENT_SHA256
        ),
        "M3_GEOMETRY_BATCHING_PREREGISTRATION_AMENDMENT_2.md": (
            FROZEN_PREREGISTRATION_AMENDMENT_2_SHA256
        ),
        "M3_GEOMETRY_BATCHING_PREREGISTRATION_AMENDMENT_3.md": (
            FROZEN_PREREGISTRATION_AMENDMENT_3_SHA256
        ),
        "M3_GEOMETRY_BATCHING_HOST_QUALIFICATION.json": (
            FROZEN_HOST_QUALIFICATION_SHA256
        ),
        "m3_geometry_batching_model.py": FROZEN_MODEL_SHA256,
        "m3_geometry_batching_schedule.json": FROZEN_SCHEDULE_SHA256,
    }
    observed = {name: _sha256_file(root / name) for name in expected}
    if observed != expected:
        raise AssertionError(f"frozen campaign sources differ: {observed}")
    return observed


def _summary(values: list[int], *, require_positive: bool = True) -> dict[str, object]:
    if len(values) != 3 or any(type(value) is not int for value in values):
        raise AssertionError("timing vector must contain three integer values")
    integers = [int(value) for value in values]
    if require_positive and any(value <= 0 for value in integers):
        raise AssertionError("timing vector contains an invalid integer value")
    ordered = sorted(integers)
    return {
        "individual": integers,
        "median": ordered[1],
        "minimum": ordered[0],
        "maximum": ordered[2],
        "identical": ordered[0] == ordered[2],
    }


def _validate_endpoint(
    label: str, endpoint: dict[str, object], values: dict[str, list[int]]
) -> dict[str, int]:
    if set(values) != {"control", "split", "batched"}:
        raise AssertionError(f"{label} raw arm set differs")
    expected_arms = {arm: _summary(items) for arm, items in values.items()}
    if endpoint.get("arms") != expected_arms:
        raise AssertionError(f"{label} arm summaries differ from block timestamps")
    definitions = {
        "split_minus_control": ("split", "control"),
        "batched_minus_split": ("batched", "split"),
        "batched_minus_control": ("batched", "control"),
    }
    expected_pairs = {
        name: _summary(
            [left - right for left, right in zip(values[a], values[b])],
            require_positive=False,
        )
        for name, (a, b) in definitions.items()
    }
    if endpoint.get("paired_delta_cycles") != expected_pairs:
        raise AssertionError(f"{label} paired deltas differ from aligned blocks")
    medians = {name: int(item["median"]) for name, item in expected_pairs.items()}
    if endpoint.get("median_deltas") != medians:
        raise AssertionError(f"{label} median deltas differ")
    percentages = [
        100.0 * (batched - split) / split
        for batched, split in zip(values["batched"], values["split"])
    ]
    if endpoint.get("split_denominator_percentage_change") != {
        "definition": "100*(B-S)/S; negative means batched is faster",
        "individual": percentages,
        "median": sorted(percentages)[1],
    }:
        raise AssertionError(f"{label} split-denominator percentages differ")
    split_control = medians["split_minus_control"]
    suppressed = endpoint.get("interpretation_suppressed_due_to_timing_drift") is True
    if suppressed:
        if "recovered_fraction_split_control_denominator" in endpoint:
            raise AssertionError(f"{label} suppressed recovered fraction is present")
    elif split_control > 0:
        if endpoint.get("recovered_fraction_split_control_denominator") != (
            -medians["batched_minus_split"] / split_control
        ):
            raise AssertionError(f"{label} recovered fraction differs")
    elif "recovered_fraction_split_control_denominator" in endpoint:
        raise AssertionError(f"{label} recovered fraction is ineligible")
    return medians


def _expected_schedule(root: Path) -> list[dict[str, object]]:
    schedule_path = root / "m3_geometry_batching_schedule.json"
    schedule = json.loads(schedule_path.read_text(encoding="utf-8"))
    entries: list[dict[str, object]] = []
    for block in schedule["blocks"]:
        for geometry_id in block["geometry_order"]:
            for arm in block["arm_order"]:
                entries.append(
                    {
                        "index": len(entries) + 1,
                        "block": block["block"],
                        "geometry_id": geometry_id,
                        "arm": arm,
                        "invocation_id": (
                            f"block-{block['block']}-{geometry_id}-{arm}"
                        ),
                    }
                )
    if len(entries) != 54 or schedule.get("invocation_count") != 54:
        raise AssertionError("frozen campaign schedule does not expand to 54")
    return entries


def _validate_compile_provenance(
    geometry_id: str, provenance: dict[str, object]
) -> None:
    width, height, _ = GEOMETRIES[geometry_id]
    expected_params = {
        "width": width,
        "height": height,
        "N": 105,
        "MAX_DEGREE": 66,
        "REDUCE_COLOR_ID": 8,
        "REPLACE_INTERVAL": 8,
        "MAX_GATHER_RECORDS": 128,
    }
    if provenance.get("compile_parameters") != expected_params:
        raise AssertionError(f"{geometry_id} compile parameters differ")
    command = provenance.get("compile_command", {})
    argv = command.get("argv")
    if not isinstance(argv, list) or len(argv) != 13:
        raise AssertionError(f"{geometry_id} compile argv differs")
    expected_except_output = [
        FROZEN_CSLC_PATH,
        "./layout_m3_geometry_batching.csl",
        "--arch=wse3",
        f"--fabric-dims={width + 7},{height + 2}",
        "--fabric-offsets=4,1",
        (
            f"--params=width:{width},height:{height},N:105,MAX_DEGREE:66,"
            "REDUCE_COLOR_ID:8,REPLACE_INTERVAL:8,MAX_GATHER_RECORDS:128"
        ),
        "--memcpy",
        "--channels=1",
        "--width-west-buf=0",
        "--width-east-buf=0",
        "-o",
    ]
    if argv[:11] != expected_except_output or argv[12] != "--out-routes":
        raise AssertionError(f"{geometry_id} compile flags/fabric differ")
    output = Path(str(argv[11]))
    if output.name != geometry_id or output.parent.name != "compiled":
        raise AssertionError(f"{geometry_id} compiled output identity differs")
    if (
        command.get("architecture") != "wse3"
        or command.get("fabric_dimensions") != [width + 7, height + 2]
        or command.get("fabric_offsets") != [4, 1]
        or command.get("memcpy_enabled") is not True
        or command.get("channels") != 1
        or command.get("west_buffer_width") != 0
        or command.get("east_buffer_width") != 0
        or command.get("routes_emitted") is not True
    ):
        raise AssertionError(f"{geometry_id} compile receipt fields differ")


def _validate_geometry_record(
    geometry_id: str,
    result: dict[str, object],
    verification: dict[str, object],
    result_sha256: str,
) -> dict[str, object]:
    width, height, gathers = GEOMETRIES[geometry_id]
    result_status = result.get("status")
    if (
        result.get("experiment")
        != "006_cho105_sparse_wse_m3_geometry_batching_full_solve"
        or result.get("target") != "wse3-fabric-simulator"
        or result.get("geometry_id") != geometry_id
        or result.get("rectangle") != [width, height]
        or result.get("dataset_id") != "lammps-reaxff-cho105-exact-v1"
        or result.get("source_timestep") != 0
        or result.get("n_atoms") != 105
        or result_status not in {"passed", "inconclusive"}
        or result.get("correctness_and_provenance_status") != "passed"
        or result.get("expected_gather_count") != gathers
    ):
        raise AssertionError(f"{geometry_id} result identity/status differs")
    measurement = result.get("measurement", {})
    deterministic = result_status == "passed"
    if deterministic:
        timing_identity_ok = (
            measurement.get("performance_interpreted") is True
            and measurement.get("timing_status") == "deterministic"
        )
    else:
        timing_identity_ok = (
            measurement.get("performance_interpreted") is False
            and measurement.get("timing_status") == "inconclusive"
        )
    if not timing_identity_ok or measurement.get(
        "physical_wse3_speedup_inferred"
    ) is not False:
        raise AssertionError(f"{geometry_id} timing eligibility differs")

    blocks = result.get("blocks", {})
    if set(blocks) != {"a", "b", "c"}:
        raise AssertionError(f"{geometry_id} block set differs")
    full_values = {arm: [] for arm in ("control", "split", "batched")}
    gather_values = {arm: [] for arm in ("control", "split", "batched")}
    per_event_values = {arm: [] for arm in ("control", "split", "batched")}
    for block in ("a", "b", "c"):
        block_record = blocks[block]
        if (
            block_record.get("all_pairwise_scientific_trace_bitwise_equal")
            is not True
            or block_record.get("first_mismatch") is not None
            or set(block_record.get("path_audits", {}))
            != {"control", "split", "batched"}
        ):
            raise AssertionError(f"{geometry_id} block {block} parity differs")
        timestamps = block_record.get("timestamps", {})
        if set(timestamps) != {"control", "split", "batched"}:
            raise AssertionError(f"{geometry_id} block {block} timestamps differ")
        for arm in ("control", "split", "batched"):
            timing = timestamps[arm]
            event_values = timing.get("per_event_envelope_cycles")
            if (
                timing.get("gather_count") != gathers
                or not isinstance(event_values, list)
                or len(event_values) != gathers
                or any(type(value) is not int or value <= 0 for value in event_values)
                or timing.get("sum_event_envelope_cycles") != sum(event_values)
                or type(timing.get("whole_envelope_cycles")) is not int
                or timing.get("whole_envelope_cycles") <= 0
                or timing.get("per_pe_containment") is not True
                or timing.get("per_pe_ordered_nonoverlap") is not True
                or timing.get("unused_records_bitwise_zero") is not True
            ):
                raise AssertionError(
                    f"{geometry_id} block {block} {arm} timing trace differs"
                )
            gather_values[arm].append(int(timing["sum_event_envelope_cycles"]))
            full_values[arm].append(int(timing["whole_envelope_cycles"]))
            per_event_values[arm].append(list(event_values))

    full_endpoint = measurement.get("full_solve_cycles", {})
    gather_endpoint = measurement.get("sum_gather_envelope_cycles", {})
    _validate_endpoint("full-solve", full_endpoint, full_values)
    gather_medians = _validate_endpoint("gather-sum", gather_endpoint, gather_values)
    numerator = gather_medians["batched_minus_split"]
    endpoint = measurement.get(
        "primary_batched_minus_split_cycles_per_gather", {}
    )
    if (
        endpoint.get("denominator_implemented_gathers") != gathers
        or endpoint.get("numerator_batched_minus_split_cycles") != numerator
        or float(endpoint.get("cycles_per_implemented_gather"))
        != numerator / gathers
        or endpoint.get("batching_benefits_this_geometry")
        is not (numerator < 0)
        or endpoint.get("eligible_for_campaign_primary") is not deterministic
    ):
        raise AssertionError(f"{geometry_id} normalized primary is inconsistent")
    if (not deterministic) and endpoint.get(
        "interpretation_suppressed_due_to_timing_drift"
    ) is not True:
        raise AssertionError(f"{geometry_id} inconclusive primary is not suppressed")
    expected_vectors = [
        [
            batched - split
            for batched, split in zip(
                per_event_values["batched"][block_index],
                per_event_values["split"][block_index],
            )
        ]
        for block_index in range(3)
    ]
    flat_event_deltas = [value for vector in expected_vectors for value in vector]
    sign_counts = {
        "negative": sum(value < 0 for value in flat_event_deltas),
        "zero": sum(value == 0 for value in flat_event_deltas),
        "positive": sum(value > 0 for value in flat_event_deltas),
    }
    if measurement.get("per_event_batched_minus_split_sign_diagnostic") != {
        "definition": "per-event corrected-envelope B-S; descriptive only",
        "paired_vectors_by_block_abc": expected_vectors,
        "sign_counts": sign_counts,
        "all_events_batched_faster": (
            sign_counts["zero"] == 0 and sign_counts["positive"] == 0
        ),
        "events_treated_as_independent_samples": False,
    }:
        raise AssertionError(f"{geometry_id} per-event sign diagnostic differs")
    removed_per_gather = 105 * (height - 1)
    removed_per_solve = gathers * removed_per_gather
    paired_bs = [
        batched - split
        for batched, split in zip(gather_values["batched"], gather_values["split"])
    ]
    if measurement.get("cycles_saved_per_removed_source_counted_launch") != {
        "definition": (
            "(G_S-G_B)/(K*N*(height-1)); descriptive ratio for the complete "
            "batching package, not a pure launch coefficient"
        ),
        "removed_source_counted_launches_per_gather": removed_per_gather,
        "removed_source_counted_launches_per_solve": removed_per_solve,
        "individual_by_block_abc": [
            -delta / removed_per_solve for delta in paired_bs
        ],
        "paired_median_cycles_saved_per_removed_launch": (
            -numerator / removed_per_solve
        ),
    }:
        raise AssertionError(f"{geometry_id} per-removed-launch ratio differs")

    replications = result.get("replications", {})
    expected_names = {
        f"{block}_{arm}"
        for block in ("a", "b", "c")
        for arm in ("control", "split", "batched")
    }
    invocation_ids = replications.get("invocation_ids", {})
    schedule_indices = replications.get("global_schedule_indices", {})
    capture_files = result.get("provenance", {}).get("capture_files", {})
    if (
        replications.get("block_count") != 3
        or replications.get("replications_per_arm") != 3
        or replications.get("separate_cs_python_arm_invocations") != 9
        or set(invocation_ids) != expected_names
        or set(schedule_indices) != expected_names
        or set(capture_files) != expected_names
    ):
        raise AssertionError(f"{geometry_id} retained invocation evidence differs")
    schedule_lookup = {
        item["invocation_id"]: int(item["index"])
        for item in _expected_schedule(Path(__file__).resolve().parent)
    }
    for name in expected_names:
        block, arm = name.split("_", maxsplit=1)
        expected_id = f"block-{block}-{geometry_id}-{arm}"
        digest = capture_files[name]
        if (
            invocation_ids[name] != expected_id
            or schedule_indices[name] != schedule_lookup[expected_id]
            or not isinstance(digest, str)
            or len(digest) != 64
        ):
            raise AssertionError(f"{geometry_id} invocation {name} differs")
    replication_arms = replications.get("arms", {})
    if set(replication_arms) != {"control", "split", "batched"}:
        raise AssertionError(f"{geometry_id} replication arms differ")
    for arm, replication in replication_arms.items():
        expected_deterministic = (
            len(set(full_values[arm])) == 1 and len(set(gather_values[arm])) == 1
        )
        if (
            replication.get("replication_count") != 3
            or replication.get("full_solve_cycles") != full_values[arm]
            or replication.get("sum_gather_cycles") != gather_values[arm]
            or replication.get("timing_deterministic") is not expected_deterministic
        ):
            raise AssertionError(f"{geometry_id} {arm} replication record differs")
    if deterministic is not all(
        item.get("timing_deterministic") is True
        for item in replication_arms.values()
    ):
        raise AssertionError(f"{geometry_id} aggregate timing status differs")

    traffic = result.get("traffic", {})
    if (
        traffic.get("rectangle") != [width, height]
        or traffic.get("observed_gather_p_calls") != gathers
        or traffic.get("exact_word_hops_per_gather") != 21_840
        or traffic.get("exact_arms_payload_word_hops_identical") is not True
        or traffic.get("split", {}).get("payload_word_hops")
        != traffic.get("batched", {}).get("payload_word_hops")
    ):
        raise AssertionError(f"{geometry_id} traffic record is inconsistent")
    provenance = result.get("provenance", {})
    _validate_compile_provenance(geometry_id, provenance)
    qualification = provenance.get("untimed_qualification_evidence", {})
    if (
        qualification.get("status")
        != "qualification-and-verification-passed"
        or qualification.get("untimed_policy", {}).get("device_timer_enabled")
        is not False
        or qualification.get("untimed_policy", {}).get("cycle_values_emitted")
        is not False
    ):
        raise AssertionError(f"{geometry_id} untimed qualification evidence differs")
    if (
        verification.get("experiment")
        != "006_cho105_sparse_wse_m3_geometry_batching_result_verification"
        or verification.get("target") != "wse3-fabric-simulator"
        or verification.get("geometry_id") != geometry_id
        or verification.get("rectangle") != [width, height]
        or verification.get("verified_result_sha256") != result_sha256
        or verification.get("comparison")
        != (
            "byte-exact fresh-process regeneration using the same audited "
            "implementation"
        )
        or verification.get("status") != "verification-passed"
    ):
        raise AssertionError(f"{geometry_id} verification record is inconsistent")
    return {
        "rectangle": [width, height],
        "gather_count": gathers,
        "batched_minus_split_sum_gather_cycles": numerator,
        "batched_minus_split_cycles_per_gather": numerator / gathers,
        "eligible_for_campaign_primary": deterministic,
        "batching_benefits_geometry": (numerator < 0) if deterministic else None,
        "full_solve_cycles": full_endpoint,
        "sum_gather_envelope_cycles": gather_endpoint,
        "traffic": traffic,
        "invocation_ids": invocation_ids,
        "schedule_indices": schedule_indices,
        "result_sha256": result_sha256,
        "verification_status": "verification-passed",
    }


def combine(
    result_paths: dict[str, Path], verification_paths: dict[str, Path]
) -> dict[str, object]:
    if set(result_paths) != set(GEOMETRIES) or set(verification_paths) != set(
        GEOMETRIES
    ):
        raise ValueError("campaign combination requires all six geometries")
    root = Path(__file__).resolve().parent
    frozen_sources = _validate_frozen_sources(root)
    loaded_results = {
        geometry_id: _read_json_snapshot(path)
        for geometry_id, path in result_paths.items()
    }
    loaded_verifications = {
        geometry_id: _read_json_snapshot(path)
        for geometry_id, path in verification_paths.items()
    }
    geometries = {
        geometry_id: _validate_geometry_record(
            geometry_id,
            loaded_results[geometry_id][0],
            loaded_verifications[geometry_id][0],
            loaded_results[geometry_id][2],
        )
        for geometry_id in GEOMETRIES
    }

    invariant_fields = ("dataset_id", "source_timestep", "n_atoms", "settings")
    first = loaded_results["r1"][0]
    first_provenance = first.get("provenance", {})
    common_provenance_fields = (
        "sources",
        "inputs",
        "sdk_artifact_sha256",
        "sdk_artifact_path_label",
        "pre_run_manifest_sha256",
    )
    compiled_tree_hashes: set[str] = set()
    for geometry_id, (record, _, _) in loaded_results.items():
        for field in invariant_fields:
            if record.get(field) != first.get(field):
                raise AssertionError(
                    f"{geometry_id} campaign invariant {field} differs"
                )
        provenance = record.get("provenance", {})
        for field in common_provenance_fields:
            if provenance.get(field) != first_provenance.get(field):
                raise AssertionError(
                    f"{geometry_id} common campaign provenance {field} differs"
                )
        sources = provenance.get("sources", {})
        required_source_hashes = {
            "abi_sha256": FROZEN_ABI_SHA256,
            "preregistration_amendment_sha256": (
                FROZEN_PREREGISTRATION_AMENDMENT_SHA256
            ),
            "preregistration_amendment_2_sha256": (
                FROZEN_PREREGISTRATION_AMENDMENT_2_SHA256
            ),
            "preregistration_amendment_3_sha256": (
                FROZEN_PREREGISTRATION_AMENDMENT_3_SHA256
            ),
            "host_qualification_sha256": FROZEN_HOST_QUALIFICATION_SHA256,
            "geometry_model_sha256": FROZEN_MODEL_SHA256,
            "schedule_sha256": FROZEN_SCHEDULE_SHA256,
        }
        if any(
            sources.get(key) != value
            for key, value in required_source_hashes.items()
        ):
            raise AssertionError(f"{geometry_id} frozen source provenance differs")
        if sources.get("campaign_combiner_sha256") != _sha256_file(
            Path(__file__).resolve()
        ):
            raise AssertionError(f"{geometry_id} campaign combiner hash differs")
        if provenance.get("sdk_artifact_sha256") != FROZEN_SDK_ARTIFACT_SHA256:
            raise AssertionError(f"{geometry_id} SDK artifact digest differs")
        compiled_digest = provenance.get("compiled_tree_sha256")
        if not isinstance(compiled_digest, str) or len(compiled_digest) != 64:
            raise AssertionError(f"{geometry_id} compiled-tree digest differs")
        compiled_tree_hashes.add(compiled_digest)
    if len(compiled_tree_hashes) != len(GEOMETRIES):
        raise AssertionError("campaign does not contain six distinct compiled trees")

    expected_schedule = _expected_schedule(root)
    observed_schedule: list[dict[str, object] | None] = [None] * 54
    for geometry_id, item in geometries.items():
        for name, index in item["schedule_indices"].items():
            block, arm = name.split("_", maxsplit=1)
            ledger_item = {
                "index": index,
                "block": block,
                "geometry_id": geometry_id,
                "arm": arm,
                "invocation_id": item["invocation_ids"][name],
            }
            if not 1 <= index <= 54 or observed_schedule[index - 1] is not None:
                raise AssertionError("campaign schedule index is duplicated/out of range")
            observed_schedule[index - 1] = ledger_item
    if observed_schedule != expected_schedule:
        raise AssertionError("campaign invocation ledger differs from frozen schedule")

    normalized = {
        geometry_id: float(item["batched_minus_split_cycles_per_gather"])
        for geometry_id, item in geometries.items()
    }
    inconclusive_geometries = [
        geometry_id
        for geometry_id, item in geometries.items()
        if item["eligible_for_campaign_primary"] is not True
    ]
    all_primary_eligible = not inconclusive_geometries
    if all_primary_eligible:
        worst_geometry: str | None = max(normalized, key=normalized.__getitem__)
        worst_value: float | None = normalized[worst_geometry]
        primary_supported: bool | None = worst_value < 0.0
        primary_outcome = (
            "supported_all_six_geometries"
            if primary_supported
            else "unsupported_or_reversed_in_at_least_one_geometry"
        )
    else:
        worst_geometry = None
        worst_value = None
        primary_supported = None
        primary_outcome = "inconclusive_due_to_timing_drift"
    orientation_contrasts = {
        f"{tall}_minus_{wide}": (
            normalized[tall] - normalized[wide]
            if geometries[tall]["eligible_for_campaign_primary"]
            and geometries[wide]["eligible_for_campaign_primary"]
            else None
        )
        for tall, wide in RECIPROCAL_PAIRS
    }
    arm_specific_transpose = {
        f"{tall}_minus_{wide}": {
            endpoint: {
                arm: (
                    geometries[tall][endpoint]["arms"][arm]["median"]
                    - geometries[wide][endpoint]["arms"][arm]["median"]
                    if geometries[tall]["eligible_for_campaign_primary"]
                    and geometries[wide]["eligible_for_campaign_primary"]
                    else None
                )
                for arm in ("control", "split", "batched")
            }
            for endpoint in ("full_solve_cycles", "sum_gather_envelope_cycles")
        }
        for tall, wide in RECIPROCAL_PAIRS
    }
    result_file_hashes = {
        geometry_id: loaded_results[geometry_id][2]
        for geometry_id in GEOMETRIES
    }
    verification_file_hashes = {
        geometry_id: loaded_verifications[geometry_id][2]
        for geometry_id in GEOMETRIES
    }
    return {
        "schema": "waferqeq-m3-geometry-batching-campaign-result-v1",
        "experiment": "006_cho105_sparse_wse_m3_geometry_batching_campaign",
        "target": "wse3-fabric-simulator",
        "dataset_id": first["dataset_id"],
        "source_timestep": first["source_timestep"],
        "n_atoms": first["n_atoms"],
        "settings": first["settings"],
        "geometry_count": 6,
        "retained_arm_invocation_count": len(expected_schedule),
        "retained_invocation_ledger": expected_schedule,
        "geometries": geometries,
        "primary": {
            "definition": "D_worst=max_r median_b[(G_B-G_S)/K_r]",
            "values_cycles_per_implemented_gather": normalized,
            "worst_geometry": worst_geometry,
            "D_worst_cycles_per_implemented_gather": worst_value,
            "support_rule": "D_worst < 0",
            "universal_finite_grid_benefit_supported": primary_supported,
            "all_six_geometries_timing_eligible": all_primary_eligible,
            "inconclusive_geometries": inconclusive_geometries,
            "outcome": primary_outcome,
        },
        "secondary_orientation_contrasts_tall_minus_wide": (
            orientation_contrasts
        ),
        "secondary_arm_specific_transpose_cycles_tall_minus_wide": (
            arm_specific_transpose
        ),
        "inference_policy": {
            "rectangles_treated_as_statistical_replicates": False,
            "blocks_treated_as_physical_samples": False,
            "events_treated_as_independent_samples": False,
            "p_values_or_confidence_intervals_reported": False,
        },
        "provenance": {
            "frozen_sources": frozen_sources,
            "schedule_sha256": FROZEN_SCHEDULE_SHA256,
            "common_pre_run_manifest_sha256": first_provenance[
                "pre_run_manifest_sha256"
            ],
            "common_sdk_artifact_sha256": first_provenance[
                "sdk_artifact_sha256"
            ],
            "common_sources": first_provenance["sources"],
            "common_inputs": first_provenance["inputs"],
            "per_geometry_result_files": result_file_hashes,
            "per_geometry_verification_files": verification_file_hashes,
            "all_geometry_results_byte_exact_regenerated_in_fresh_processes": True,
        },
        "claim_boundary": (
            "Finite CHO105 frame-zero six-rectangle WSE-3 Fabric Simulator "
            "campaign only. Within each rectangle, C/S/B scientific bits and "
            "exact-arm payload word-hops are audited. Cross-rectangle trends "
            "are descriptive geometry generalization, not statistical "
            "replication or a pure task/route/message coefficient. This is not "
            "physical WSE-3, trajectory, chemistry-family, system-size, "
            "full-wafer, energy, power, or asymptotic evidence."
        ),
        "correctness_and_provenance_status": "passed",
        "status": "passed" if all_primary_eligible else "inconclusive",
    }


def _pretty_bytes(record: dict[str, object]) -> bytes:
    return (json.dumps(record, indent=2, sort_keys=True) + "\n").encode("utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    parser.add_argument("--verify-result", type=Path)
    for geometry_id in GEOMETRIES:
        parser.add_argument(f"--{geometry_id}-result", type=Path, required=True)
        parser.add_argument(
            f"--{geometry_id}-verification", type=Path, required=True
        )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result_paths = {
        geometry_id: getattr(args, f"{geometry_id}_result")
        for geometry_id in GEOMETRIES
    }
    verification_paths = {
        geometry_id: getattr(args, f"{geometry_id}_verification")
        for geometry_id in GEOMETRIES
    }
    record = combine(result_paths, verification_paths)
    if args.verify_result is not None:
        existing, snapshot, digest = _read_json_snapshot(args.verify_result)
        if existing != record or snapshot != _pretty_bytes(record):
            raise AssertionError(
                "campaign result is not byte-exactly equal to regeneration"
            )
        verification = {
            "experiment": (
                "006_cho105_sparse_wse_m3_geometry_batching_campaign_"
                "verification"
            ),
            "target": "wse3-fabric-simulator",
            "verified_result_sha256": digest,
            "comparison": "byte-exact regenerated campaign JSON",
            "status": "verification-passed",
        }
        print(
            "RESULT_JSON="
            + json.dumps(verification, sort_keys=True, separators=(",", ":"))
        )
        return
    if args.output is None:
        raise ValueError("combination mode requires --output")
    rendered = _pretty_bytes(record)
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as handle:
        handle.write(rendered)
    print("RESULT_JSON=" + json.dumps(record, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
