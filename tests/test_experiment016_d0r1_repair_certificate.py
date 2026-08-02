from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CERTIFICATE = (
    REPO / "provenance/d0r1/exp016-d0r1-csl-identifier-repair-certificate-v1.json"
)


def _canonical(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def test_repair_certificate_is_canonical_closed_and_nonauthorizing() -> None:
    payload = CERTIFICATE.read_bytes()
    value = json.loads(payload)
    assert payload == _canonical(value) + b"\n"
    assert set(value) == {
        "authority",
        "campaign",
        "causal_classification",
        "identities",
        "normalization",
        "repair",
        "schema",
        "version",
    }
    assert value["schema"] == (
        "waferqeq.exp016.d0r1-csl-identifier-repair-certificate.v1"
    )
    assert value["version"] == 1
    assert set(value["authority"]) == {
        "chemistry_claim",
        "compile_promotion",
        "compiler_observation",
        "cycle_claim",
        "execution",
        "independent_scientific_result",
        "materialization",
        "performance_claim",
        "production_claim",
        "runtime_launch",
        "simulator_launch",
        "timing_analysis",
        "trusted_compile",
        "wse_launch",
    }
    assert not any(value["authority"].values())
    assert value["campaign"]["fresh_target_compiler_observation_performed"] is False
    assert value["causal_classification"] == {
        "compiler_observed": [
            {
                "declaration_line": 456,
                "diagnostic": "declaration shadows builtin type",
            }
        ],
        "statically_identified_same_class": [
            {"declaration_line": 640, "use_lines": [641]},
            {"declaration_line": 659, "use_lines": [660]},
        ],
    }


def test_repair_normalizes_exactly_to_consumed_d0_v3_bytes() -> None:
    value = json.loads(CERTIFICATE.read_bytes())
    identities = value["identities"]

    pe_record = identities["pe_source"]
    pe = (REPO / pe_record["path"]).read_bytes()
    assert len(pe) == pe_record["repaired_size_bytes"]
    assert hashlib.sha256(pe).hexdigest() == pe_record["repaired_sha256"]
    assert pe.count(b"action_direction") == 7
    pe_normalized = pe.replace(b"action_direction", b"direction")
    assert len(pe_normalized) == pe_record["normalized_size_bytes"]
    assert hashlib.sha256(pe_normalized).hexdigest() == pe_record["normalized_sha256"]

    candidate_record = identities["candidate_generator"]
    candidate = (REPO / candidate_record["path"]).read_bytes()
    assert len(candidate) == candidate_record["repaired_size_bytes"]
    assert hashlib.sha256(candidate).hexdigest() == candidate_record["repaired_sha256"]
    assert candidate.count(b"action_direction") == 14
    candidate_normalized = candidate.replace(b"action_direction", b"direction")
    candidate_normalized = candidate_normalized.replace(
        identities["pe_source"]["repaired_sha256"].encode("ascii"),
        identities["pe_source"]["normalized_sha256"].encode("ascii"),
    )
    assert len(candidate_normalized) == candidate_record["normalized_size_bytes"]
    assert (
        hashlib.sha256(candidate_normalized).hexdigest()
        == candidate_record["normalized_sha256"]
    )


def test_repair_preserves_image_and_device_program_identities() -> None:
    value = json.loads(CERTIFICATE.read_bytes())
    identities = value["identities"]
    assert identities["image_sha256"]["before"] == identities["image_sha256"]["after"]
    assert (
        identities["device_program_sha256"]["before"]
        == identities["device_program_sha256"]["after"]
    )
    assert value["repair"] == {
        "latent_occurrences_repaired_systematically": True,
        "rule": (
            "Rename every Experiment016 CSL local binding exactly named direction "
            "to action_direction and update only its bound uses and deterministic "
            "generator anchors."
        ),
        "semantic_or_algorithm_change_intended": False,
    }
