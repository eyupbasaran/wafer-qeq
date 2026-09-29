#!/usr/bin/env python3
"""Adversarial no-network checks for the attempt-009 Q7 failure closure."""

from __future__ import annotations

import copy
import importlib.util
import json
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any

ROOT = Path(__file__).resolve().parent
VERIFIER = ROOT / (
    "verify_m4_run002_q7_attempt009_prior_attempt007_post_builder_record_"
    "canonicalization_failure_closure.py"
)
CLOSURE = ROOT / (
    "m4_run002_q7_attempt009_prior_attempt007_post_builder_record_"
    "canonicalization_failure_closure_v1.json"
)


def load_verifier() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "attempt009_closure_verifier", VERIFIER
    )
    if spec is None or spec.loader is None:
        raise AssertionError("could not load verifier")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def expect_failure(action: Callable[[], Any], label: str, module: ModuleType) -> None:
    try:
        action()
    except module.VerificationError:
        return
    raise AssertionError(f"adversary was accepted: {label}")


def semantic_mutations(module: ModuleType) -> int:
    mutations: list[tuple[str, Callable[[dict[str, Any]], None]]] = [
        ("unknown", lambda value: value.__setitem__("unexpected", None)),
        ("missing", lambda value: value.pop("claim_boundary")),
        ("artifact", lambda value: value.__setitem__("artifact_id", "wrong")),
        (
            "namespace-type",
            lambda value: value["attempt"]["qualification_namespace"].__setitem__(
                "attempt", True
            ),
        ),
        (
            "authority",
            lambda value: value["authority"].__setitem__("compile_authorized", True),
        ),
        (
            "placeholder-history",
            lambda value: value["construction_history"]["placeholder"].__setitem__(
                "bytes", 3
            ),
        ),
        (
            "causal-honesty",
            lambda value: value["failure"]["causal_interpretation"].__setitem__(
                "actual_remote_record_exact_bytes_captured", True
            ),
        ),
        (
            "source-anchor",
            lambda value: value["frozen_inputs"]["historical_producer"].__setitem__(
                "one_shot_literal_line", 1620
            ),
        ),
        (
            "run002-results-path",
            lambda value: value["observation"][
                "attempt009_preflight_absences_established_before_failure"
            ].__setitem__(
                "run002_results_root",
                "/home/ubuntu/wafer-qeq/results/m4-v2-run-002",
            ),
        ),
        (
            "transcript",
            lambda value: value["invocation"]["raw_stdout"].__setitem__(
                "sha256", "0" * 64
            ),
        ),
        (
            "write-boundary",
            lambda value: value["observation"][
                "explicit_attempt009_namespace_creation_boundary"
            ].__setitem__("first_explicit_attempt009_creation_reached", True),
        ),
        (
            "remote-reauth",
            lambda value: value["observation"].__setitem__(
                "current_remote_state_reauthenticated_after_failure", True
            ),
        ),
        (
            "stage",
            lambda value: value["stage_accounting"].__setitem__(
                "compiler_executed", True
            ),
        ),
        ("status", lambda value: value.__setitem__("status", "verified")),
        ("version-type", lambda value: value.__setitem__("version", True)),
    ]
    for label, mutate in mutations:
        candidate = copy.deepcopy(module.EXPECTED_RECORD)
        mutate(candidate)
        expect_failure(
            lambda candidate=candidate: module.validate_record(candidate), label, module
        )
    return len(mutations)


def parser_adversaries(module: ModuleType) -> int:
    cases = [
        ("duplicate", b'{"a":1,"a":2}\n'),
        ("nan", b'{"a":NaN}\n'),
        ("infinity", b'{"a":Infinity}\n'),
        ("float", b'{"a":1.0}\n'),
        ("crlf", b'{"a":1}\r\n'),
        ("nul", b'{"a":1}\x00\n'),
        ("non-ascii", b'{"a":"\xff"}\n'),
        ("compact-not-indented", b'{"a":1}\n'),
        ("missing-lf", b'{\n  "a": 1\n}'),
        ("unsorted", b'{\n  "b": 1,\n  "a": 2\n}\n'),
    ]
    for label, payload in cases:
        expect_failure(
            lambda payload=payload, label=label: module.strict_json(payload, label),
            label,
            module,
        )
    return len(cases)


def canonical_semantic_adversaries(module: ModuleType) -> int:
    count = 0
    for label, candidate in (
        ("canonical-unknown", {**copy.deepcopy(module.EXPECTED_RECORD), "z": 1}),
        (
            "canonical-missing",
            {
                key: value
                for key, value in copy.deepcopy(module.EXPECTED_RECORD).items()
                if key != "status"
            },
        ),
    ):
        payload = module.canonical(candidate)
        parsed = module.strict_json(payload, label)
        expect_failure(
            lambda parsed=parsed: module.validate_record(parsed), label, module
        )
        count += 1
    return count


def source_line_adversaries(module: ModuleType) -> int:
    payloads = {
        name: module._stable_read(ROOT / name, size, digest)
        for name, (size, digest) in module.SOURCE_IDENTITIES.items()
    }
    module.validate_source_payloads(payloads)
    materialized_name = "q7-attempt009-one-connection-driver-v1.materialized-v1.sh"
    producer_name = "m4-run002-q4-qualify-9c920868-attempt-007.sh"
    cases = (
        (
            "source-run002-definition-line",
            materialized_name,
            84,
            b'readonly RUN002_RESULTS="${ROOT}/results/m4-v2-run-002"',
            b'readonly RUN002_RESULTS="${ROOT}/results/not-m4-v2-run-002"',
        ),
        (
            "source-producer-order-line",
            producer_name,
            1621,
            b'printf \'{"observed_date_utc":"%s","observation_scope":',
            b'printf \'{"observed_date_CHANGED":"%s","observation_scope":',
        ),
    )
    for label, name, line_number, old, new in cases:
        lines = payloads[name].splitlines()
        if line_number > len(lines) or old not in lines[line_number - 1]:
            raise AssertionError(f"source adversary line anchor differs: {label}")
        lines[line_number - 1] = lines[line_number - 1].replace(old, new, 1)
        candidate = dict(payloads)
        candidate[name] = b"\n".join(lines)
        expect_failure(
            lambda candidate=candidate: module.validate_source_payloads(candidate),
            label,
            module,
        )
    return len(cases)


def main() -> int:
    module = load_verifier()
    baseline = module.verify_closure(CLOSURE)
    if baseline["causal_source_files_reauthenticated"]:
        raise AssertionError(
            "baseline replay unexpectedly claims source reauthentication"
        )
    source_baseline = module.verify_closure(CLOSURE, ROOT)
    if not source_baseline["causal_source_files_reauthenticated"]:
        raise AssertionError("source-backed replay did not report reauthentication")
    if json.loads(module.canonical(module.EXPECTED_RECORD)) != module.EXPECTED_RECORD:
        raise AssertionError("expected record canonical round trip differs")
    semantic = semantic_mutations(module)
    parser = parser_adversaries(module)
    canonical_semantic = canonical_semantic_adversaries(module)
    source_line = source_line_adversaries(module)
    print(
        "ATTEMPT009_FAILURE_CLOSURE_ADVERSARIAL_OK "
        f"semantic={semantic} parser={parser} canonical_semantic={canonical_semantic} "
        f"source_line={source_line}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
