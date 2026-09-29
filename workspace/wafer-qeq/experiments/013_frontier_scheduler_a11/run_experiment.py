#!/usr/bin/env python3
'''Recompute and fail-closed replay the fixed-tree A1.1 evidence seal.'''

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from typing import Any


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CORPUS = REPO / 'experiments/010_cmps_exact_corpus'
M4_EXPERIMENT = REPO / 'experiments/006_cho105_sparse_wse'
COMPILER_EXPERIMENT = REPO / 'experiments/008_wse_schedule_compiler'
M4_EXACT_EVIDENCE = (
    REPO / 'experiments/009_exact_schedule_oracle/evidence/m4-fixed-tree-19'
)
A1_EVIDENCE = (
    REPO / 'experiments/012_frontier_scheduler_a1/evidence/a1-evidence.json'
)
DATASET = REPO / 'data/generated/lammps-reaxff-cho105-exact-v1'
EVIDENCE = HERE / 'evidence/a11-evidence.json'

for import_path in (REPO / 'src', M4_EXPERIMENT, COMPILER_EXPERIMENT):
    if str(import_path) not in sys.path:
        sys.path.insert(0, str(import_path))

import m4_import  # noqa: E402
import m4_sparse_schedule as m4  # noqa: E402
import preprocess  # noqa: E402
from waferqeq_compiler.codec import (  # noqa: E402
    decode_abstract_profile_bytes,
    decode_schedule_bytes,
)
from waferqeq_compiler.frontier_v2 import ADMISSION_POLICIES  # noqa: E402
from waferqeq_compiler.ir import (  # noqa: E402
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ValueDemand,
    WorkloadIR,
    abstract_profile_sha256,
    schedule_sha256,
    workload_sha256,
)
from waferqeq_compiler.precedence import (  # noqa: E402
    fixed_batch_precedence_certificate_sha256,
    verify_fixed_batch_precedence_certificate,
)
from waferqeq_compiler.scalable_v2 import (  # noqa: E402
    A11_SELECTION_OBJECTIVE,
    A11_SELECTION_SCOPE,
    A11SearchConfig,
    a11_search_configuration_record,
    compile_fixed_trees_a11,
)
from waferqeq_compiler.search_audit import fixed_tree_set_sha256  # noqa: E402
from waferqeq_compiler.verify import verify_schedule  # noqa: E402


SCHEMA = 'waferqeq.frontier-scheduler-a11-evidence'
VERSION = 2
EVIDENCE_SELECTION_SCOPE = A11_SELECTION_SCOPE
EXPECTED_M4_SELECTED_SCHEDULE_SHA256 = (
    '84003bbc426b75d4ee6acac5bb843153cb069527f54c20b652e15218c51eae9b'
)
EXPECTED_M4_PRECEDENCE_CERTIFICATE_SHA256 = (
    '41ee7bd605ae1e9fab00c376a97b98ed33c67819062eb2c34f4ccb0c957ac34a'
)
EXPECTED_CROSS_HORIZON_SCHEDULE_SHA256 = (
    '245fbe3a63ee63ea6976f00b3f9bc6749b4d89bffe2b71aad1f51559ad66f37f'
)
FROZEN_A1_EVIDENCE_SHA256 = (
    '20e4ca052222dfe66e6f91e5d520d4d110ad67d6a3d700e7a7945cf0b408fde7'
)
FROZEN_CORPUS_MANIFEST_SHA256 = (
    '74cb9795ceb3d80327b5176780dfef69e9ba25f6e07540095cb5b6ab87a846c1'
)
FROZEN_CORPUS_SUMMARY_SHA256 = (
    '077c3f9b4583ff203913a2f645e79c5ff8f9e2a5d300dec6d0499ca135c810c1'
)
FROZEN_CORPUS_CONTENT_SHA256 = (
    '115a16b0711b1212f78c21fd287fcf864c7baa97deaf9aba88c31c095ff8af3d'
)
FROZEN_CORPUS_CASE_SET_SHA256 = (
    '9306710f435025939d9061094a34f6b1d5069b655845c3a83f5813d7ff6be9f1'
)
FROZEN_M4_EVIDENCE_MANIFEST_SHA256 = (
    'fb80d460a92f9959be429595d658522634621f51e225a4fea6a9107264a7ea64'
)
FROZEN_DATASET_FILES = {
    'arrays.npz': '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83',
    'manifest.json': '2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b',
    'source-evidence.npz': '9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74',
}
FROZEN_M4_LEGACY_FINGERPRINT = (
    '8dab953f6ba2feb7e2dcbd2b999004932a98422ff0533021110641b6c2e510d3'
)
FROZEN_M4_WORKLOAD_SHA256 = (
    'ea3da5aa6eeb30799174f02e2a4343d7d76db987d3edff9d967a6c188074d15f'
)
FROZEN_M4_PROFILE_SHA256 = (
    'fc3536b1a8105d633fbbaf8f40020e6294fc45cc781fbfd4c25afceeda386964'
)
FROZEN_M4_TREE_SET_SHA256 = (
    'b3e0150bf03d6ff40ce510f3603094583600183512b182ec0543ffdb6d1499e7'
)


class ExperimentDrift(AssertionError):
    '''Raised before evidence is accepted when any bound input or claim drifts.'''


def canonical_bytes(record: Any) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=True,
        allow_nan=False,
    ).encode('ascii')


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ExperimentDrift(f'duplicate JSON field {key!r}')
        result[key] = value
    return result


def _parse_json(payload: bytes, context: str) -> dict[str, Any]:
    try:
        decoded = payload.decode('ascii')
    except UnicodeDecodeError as error:
        raise ExperimentDrift(f'{context} is not ASCII') from error
    try:
        record = json.loads(decoded, object_pairs_hook=_strict_object)
    except json.JSONDecodeError as error:
        raise ExperimentDrift(f'{context} is invalid JSON') from error
    if not isinstance(record, dict):
        raise ExperimentDrift(f'{context} is not a JSON object')
    return record


def _load_canonical_json(path: Path) -> dict[str, Any]:
    payload = path.read_bytes()
    record = _parse_json(payload, path.as_posix())
    canonical = canonical_bytes(record)
    if payload not in (canonical, canonical + b'\n'):
        raise ExperimentDrift(f'{path.name} bytes are not canonical')
    return record


def _require_equal(context: str, observed: object, expected: object) -> None:
    if observed != expected:
        raise ExperimentDrift(
            f'{context} drifted: observed={observed!r}, expected={expected!r}'
        )


def _safe_manifest_path(base: Path, relative: object) -> Path:
    if not isinstance(relative, str) or not relative:
        raise ExperimentDrift('manifest path must be a nonempty string')
    target = (base / relative).resolve()
    if not target.is_relative_to(base.resolve()):
        raise ExperimentDrift(f'manifest path escapes input root: {relative}')
    return target


def _source_records() -> list[dict[str, object]]:
    relative_paths = (
        'experiments/006_cho105_sparse_wse/m4_sparse_schedule.py',
        'experiments/006_cho105_sparse_wse/preprocess.py',
        'experiments/008_wse_schedule_compiler/m4_import.py',
        'experiments/013_frontier_scheduler_a11/run_experiment.py',
        'src/waferqeq/__init__.py',
        'src/waferqeq/chemistry.py',
        'src/waferqeq/direct.py',
        'src/waferqeq/lammps_export.py',
        'src/waferqeq/observables.py',
        'src/waferqeq/pcg.py',
        'src/waferqeq/problem.py',
        'src/waferqeq/solution.py',
        'src/waferqeq_compiler/__init__.py',
        'src/waferqeq_compiler/batch_bounds.py',
        'src/waferqeq_compiler/bmatching.py',
        'src/waferqeq_compiler/bounds.py',
        'src/waferqeq_compiler/codec.py',
        'src/waferqeq_compiler/exact_fixed_tree.py',
        'src/waferqeq_compiler/frontier.py',
        'src/waferqeq_compiler/frontier_v2.py',
        'src/waferqeq_compiler/ir.py',
        'src/waferqeq_compiler/oracle.py',
        'src/waferqeq_compiler/packing.py',
        'src/waferqeq_compiler/precedence.py',
        'src/waferqeq_compiler/scalable_v2.py',
        'src/waferqeq_compiler/search_audit.py',
        'src/waferqeq_compiler/verify.py',
    )
    return [
        {
            'path': relative_path,
            'bytes': (REPO / relative_path).stat().st_size,
            'sha256': file_sha256(REPO / relative_path),
        }
        for relative_path in relative_paths
    ]


def _load_bound_a1_evidence() -> dict[str, Any]:
    _require_equal(
        'Experiment 012 v3 evidence SHA-256',
        file_sha256(A1_EVIDENCE),
        FROZEN_A1_EVIDENCE_SHA256,
    )
    record = _load_canonical_json(A1_EVIDENCE)
    _require_equal(
        'Experiment 012 schema',
        record.get('schema'),
        'waferqeq.frontier-scheduler-a1-evidence',
    )
    _require_equal('Experiment 012 version', record.get('version'), 3)
    _require_equal('Experiment 012 status', record.get('status'), 'verified')
    return record


def _verify_corpus_inputs() -> tuple[dict[str, Any], dict[str, Any]]:
    manifest_path = CORPUS / 'manifest.json'
    summary_path = CORPUS / 'summary.json'
    _require_equal(
        'frozen corpus manifest SHA-256',
        file_sha256(manifest_path),
        FROZEN_CORPUS_MANIFEST_SHA256,
    )
    _require_equal(
        'frozen corpus summary SHA-256',
        file_sha256(summary_path),
        FROZEN_CORPUS_SUMMARY_SHA256,
    )
    manifest = _load_canonical_json(manifest_path)
    summary = _load_canonical_json(summary_path)
    _require_equal(
        'frozen corpus content SHA-256',
        manifest.get('content_sha256'),
        FROZEN_CORPUS_CONTENT_SHA256,
    )
    _require_equal(
        'frozen corpus case-set SHA-256',
        summary.get('case_record_set_sha256'),
        FROZEN_CORPUS_CASE_SET_SHA256,
    )
    _require_equal('frozen corpus case count', manifest.get('case_count'), 65)
    _require_equal('frozen optimal count', summary.get('optimal_count'), 50)
    _require_equal('frozen infeasible count', summary.get('infeasible_count'), 11)
    _require_equal('frozen capped count', summary.get('capped_count'), 4)
    return manifest, summary


def _load_corpus_case(entry: dict[str, Any]) -> dict[str, Any]:
    path = _safe_manifest_path(CORPUS, entry.get('path'))
    record = _load_canonical_json(path)
    _require_equal('case ID', record.get('case_id'), entry.get('case_id'))
    _require_equal(
        f'{path.name} record SHA-256',
        hashlib.sha256(canonical_bytes(record)).hexdigest(),
        entry.get('record_sha256'),
    )
    _require_equal(
        f'{path.name} input SHA-256',
        hashlib.sha256(canonical_bytes(record.get('input'))).hexdigest(),
        entry.get('input_sha256'),
    )
    _require_equal(
        f'{path.name} classification',
        record.get('outcome', {}).get('classification'),
        entry.get('classification'),
    )
    return record


def _primitive_audit_record(audit: object) -> dict[str, object]:
    return {
        'packing_algorithm': getattr(audit, 'packing_algorithm'),
        'packing_call_count': getattr(audit, 'packing_call_count'),
        'packing_exact_mode_call_count': getattr(
            audit, 'packing_exact_mode_call_count'
        ),
        'packing_complete_exact_frontier_call_count': getattr(
            audit, 'packing_complete_exact_frontier_call_count'
        ),
        'packing_fallback_call_count': getattr(
            audit, 'packing_fallback_call_count'
        ),
        'packing_selected_payload_optimal_call_count': getattr(
            audit, 'packing_selected_payload_optimal_call_count'
        ),
        'packing_candidate_truncation_count': getattr(
            audit, 'packing_candidate_truncation_count'
        ),
        'packing_fallback_reasons': list(
            getattr(audit, 'packing_fallback_reasons')
        ),
        'admission_policy': getattr(audit, 'admission_policy'),
        'admission_objective_algorithmically_exact': getattr(
            audit, 'admission_objective_algorithmically_exact'
        ),
        'bmatching_stages_algorithmically_exact': getattr(
            audit, 'bmatching_stages_algorithmically_exact'
        ),
        'admission_slot_count': getattr(audit, 'admission_slot_count'),
        'admission_candidate_count': getattr(
            audit, 'admission_candidate_count'
        ),
        'admission_selected_count': getattr(audit, 'admission_selected_count'),
        'bmatching_algorithm': getattr(audit, 'bmatching_algorithm'),
        'bmatching_primitive_call_count': getattr(
            audit, 'bmatching_primitive_call_count'
        ),
        'greedy_admission_call_count': getattr(
            audit, 'greedy_admission_call_count'
        ),
        'global_horizon_optimality_claimed': getattr(
            audit, 'global_horizon_optimality_claimed'
        ),
        'global_batch_count_optimality_claimed': getattr(
            audit, 'global_batch_count_optimality_claimed'
        ),
    }


def _attempt_record(attempt: object) -> dict[str, object]:
    return {
        'attempt_index': getattr(attempt, 'attempt_index'),
        'requested_horizon': getattr(attempt, 'requested_horizon'),
        'admission_policy': getattr(attempt, 'admission_policy'),
        'status': getattr(attempt, 'status'),
        'failure_kind': getattr(attempt, 'failure_kind'),
        'epoch_count': getattr(attempt, 'epoch_count'),
        'batch_count': getattr(attempt, 'batch_count'),
        'used_step_count': getattr(attempt, 'used_step_count'),
        'schedule_sha256': getattr(attempt, 'schedule_sha256'),
        'primitive_audit': _primitive_audit_record(
            getattr(attempt, 'primitive_audit')
        ),
    }


def _algorithm_configuration_record() -> dict[str, object]:
    record = a11_search_configuration_record(A11SearchConfig())
    _require_equal(
        'A1.1 configured selection objective',
        record.get('selection_objective'),
        A11_SELECTION_OBJECTIVE,
    )
    _require_equal(
        'A1.1 configured selection scope',
        record.get('selection_scope'),
        A11_SELECTION_SCOPE,
    )
    return {
        **record,
        'selection_optimality_beyond_explicitly_evaluated_bounded_portfolio_claimed': False,
    }


def _result_record(result: object, profile: AbstractProfile) -> dict[str, object]:
    if (
        getattr(result, 'status') != 'feasible'
        or getattr(result, 'schedule') is None
        or getattr(result, 'verification') is None
        or getattr(result, 'precedence_certificate') is None
        or getattr(result, 'precedence_report') is None
    ):
        raise ExperimentDrift('A1.1 produced no independently verified incumbent')
    schedule = getattr(result, 'schedule')
    report = verify_schedule(schedule, profile=profile)
    stored_report = getattr(result, 'verification')
    _require_equal('independent verification replay', report, stored_report)
    lower_bounds = getattr(result, 'lower_bounds')
    batch_bounds = getattr(result, 'batch_lower_bounds')
    precedence = getattr(result, 'precedence_report')
    certificate = getattr(result, 'precedence_certificate')
    try:
        replayed_precedence = verify_fixed_batch_precedence_certificate(
            schedule,
            certificate,
        )
    except (TypeError, ValueError) as error:
        raise ExperimentDrift(
            'independent precedence certificate replay failed'
        ) from error
    _require_equal(
        'independent precedence report replay',
        replayed_precedence,
        precedence,
    )
    attempts = [_attempt_record(attempt) for attempt in getattr(result, 'attempts')]
    selected_digest = schedule_sha256(schedule)
    certificate_digest = fixed_batch_precedence_certificate_sha256(certificate)
    for context, observed, expected in (
        ('precedence certificate schedule digest', certificate.schedule_sha256, selected_digest),
        ('replayed precedence schedule digest', replayed_precedence.schedule_sha256, selected_digest),
        ('stored precedence schedule digest', precedence.schedule_sha256, selected_digest),
        ('replayed precedence certificate digest', replayed_precedence.certificate_sha256, certificate_digest),
        ('stored precedence certificate digest', precedence.certificate_sha256, certificate_digest),
    ):
        _require_equal(context, observed, expected)
    selected_attempts = [
        attempt
        for attempt in attempts
        if attempt['status'] == 'feasible'
        and attempt['schedule_sha256'] == selected_digest
        and attempt['admission_policy']
        == getattr(result, 'selected_admission_policy')
    ]
    _require_equal('unique selected A1.1 policy arm', len(selected_attempts), 1)
    _require_equal(
        'A1.1 result selection objective',
        getattr(result, 'selection_objective'),
        A11_SELECTION_OBJECTIVE,
    )
    _require_equal(
        'A1.1 result selection scope',
        getattr(result, 'selection_scope'),
        A11_SELECTION_SCOPE,
    )
    selected_tree_digest = fixed_tree_set_sha256(
        schedule.workload,
        schedule.trees,
    )
    selected_workload_digest = workload_sha256(schedule.workload)
    selected_profile_digest = abstract_profile_sha256(profile)
    for context, observed, expected in (
        (
            'epoch lower-bound workload digest',
            lower_bounds.workload_sha256,
            selected_workload_digest,
        ),
        (
            'epoch lower-bound profile digest',
            lower_bounds.abstract_profile_sha256,
            selected_profile_digest,
        ),
        (
            'epoch lower-bound fixed-tree digest',
            lower_bounds.fixed_tree_set_sha256,
            selected_tree_digest,
        ),
        (
            'fixed-tree pre-schedule epoch-bound schedule digest',
            lower_bounds.schedule_sha256,
            None,
        ),
    ):
        _require_equal(context, observed, expected)
    for context, observed, expected in (
        ('batch lower-bound workload digest', batch_bounds.workload_sha256, selected_workload_digest),
        ('batch lower-bound profile ID', batch_bounds.abstract_profile_id, profile.profile_id),
        ('batch lower-bound profile digest', batch_bounds.abstract_profile_sha256, selected_profile_digest),
        ('batch lower-bound fixed-tree digest', batch_bounds.fixed_tree_set_sha256, selected_tree_digest),
        ('batch lower-bound capacity', batch_bounds.max_batch_words, profile.max_batch_words),
    ):
        _require_equal(context, observed, expected)
    return {
        'status': getattr(result, 'status'),
        'stop_reason': getattr(result, 'stop_reason'),
        'selection_objective': getattr(result, 'selection_objective'),
        'selection_scope': getattr(result, 'selection_scope'),
        'bounded_evaluated_portfolio_selection_optimality_claimed': getattr(
            result,
            'claim_boundary',
        ).bounded_evaluated_portfolio_selection_optimality_claimed,
        'selection_optimality_beyond_explicitly_evaluated_bounded_portfolio_claimed': False,
        'selected_requested_horizon': getattr(
            result, 'selected_requested_horizon'
        ),
        'first_feasible_requested_horizon': getattr(
            result, 'first_feasible_requested_horizon'
        ),
        'last_evaluated_requested_horizon': getattr(
            result, 'last_evaluated_requested_horizon'
        ),
        'search_horizon_cap': getattr(result, 'search_horizon_cap'),
        'search_horizon_cap_reason': getattr(
            result, 'search_horizon_cap_reason'
        ),
        'secondary_slack_horizons': getattr(
            result, 'secondary_slack_horizons'
        ),
        'secondary_horizon_target': getattr(
            result, 'secondary_horizon_target'
        ),
        'secondary_horizon_window_status': getattr(
            result, 'secondary_horizon_window_status'
        ),
        'operation_count': getattr(result, 'operation_count'),
        'selected_admission_policy': getattr(
            result, 'selected_admission_policy'
        ),
        'matched_epoch_lower_bound': getattr(
            result, 'matched_epoch_lower_bound'
        ),
        'lower_bound_epochs': lower_bounds.minimum_abstract_profile_epochs,
        'epoch_lower_bound': {
            'workload_sha256': lower_bounds.workload_sha256,
            'abstract_profile_sha256': lower_bounds.abstract_profile_sha256,
            'fixed_tree_set_sha256': lower_bounds.fixed_tree_set_sha256,
            'schedule_sha256': lower_bounds.schedule_sha256,
            'dilation_epochs': lower_bounds.dilation_epoch_bound,
            'axis_cut_epochs': lower_bounds.axis_cut_epoch_bound,
            'singleton_cut_epochs': lower_bounds.singleton_cut_epoch_bound,
            'source_injection_epochs': (
                lower_bounds.source_injection_epoch_bound
            ),
            'receiver_acceptance_epochs': (
                lower_bounds.receiver_acceptance_epoch_bound
            ),
            'fixed_link_epochs': lower_bounds.fixed_link_epoch_bound,
            'minimum_abstract_profile_epochs': (
                lower_bounds.minimum_abstract_profile_epochs
            ),
        },
        'epoch_count': report.epoch_count,
        'batch_count': report.batch_count,
        'used_step_count': report.used_step_count,
        'maximum_batch_words': report.maximum_batch_words,
        'maximum_resident_words': report.maximum_resident_words_on_one_pe,
        'precedence_epochs': precedence.minimum_causal_epochs,
        'schedule_sha256': selected_digest,
        'precedence_certificate_sha256': certificate_digest,
        'precedence_report': {
            'schedule_sha256': precedence.schedule_sha256,
            'certificate_sha256': precedence.certificate_sha256,
            'scope': precedence.scope,
            'batch_count': precedence.batch_count,
            'dependency_edge_count': precedence.dependency_edge_count,
            'path_batch_ids': list(precedence.path_batch_ids),
            'path_length_batches': precedence.path_length_batches,
            'minimum_causal_epochs': precedence.minimum_causal_epochs,
            'independently_replayed': True,
        },
        'batch_lower_bounds': {
            'scope': batch_bounds.scope,
            'derivation': batch_bounds.derivation,
            'workload_sha256': batch_bounds.workload_sha256,
            'abstract_profile_id': batch_bounds.abstract_profile_id,
            'abstract_profile_sha256': batch_bounds.abstract_profile_sha256,
            'fixed_tree_set_sha256': batch_bounds.fixed_tree_set_sha256,
            'max_batch_words': batch_bounds.max_batch_words,
            'value_count': batch_bounds.value_count,
            'tree_edge_operation_count': (
                batch_bounds.tree_edge_operation_count
            ),
            'global_volume': batch_bounds.global_volume_batch_lower_bound,
            'sum_directed_link': (
                batch_bounds.sum_directed_link_batch_lower_bound
            ),
            'strongest': batch_bounds.strongest_batch_count_lower_bound,
            'directed_link_count': batch_bounds.directed_link_count,
            'total_transfer_payload_words': (
                batch_bounds.total_transfer_payload_words
            ),
            'directed_links': [
                {
                    'link': list(link.link),
                    'value_ids': list(link.value_ids),
                    'tree_edge_operation_count': (
                        link.tree_edge_operation_count
                    ),
                    'payload_words': link.payload_words,
                    'batch_volume_lower_bound': (
                        link.batch_volume_lower_bound
                    ),
                }
                for link in batch_bounds.directed_links
            ],
            'oversized_tree_edge_operation_count': (
                batch_bounds.oversized_tree_edge_operation_count
            ),
            'oversized_value_ids': list(batch_bounds.oversized_value_ids),
            'all_tree_edge_payloads_fit_one_batch': (
                batch_bounds.all_tree_edge_payloads_fit_one_batch
            ),
            'claim_boundary': {
                'verified_fixed_trees': (
                    batch_bounds.claim_boundary.verified_fixed_trees
                ),
                'abstract_profile_only': (
                    batch_bounds.claim_boundary.abstract_profile_only
                ),
                'conditional_batch_count_lower_bound': (
                    batch_bounds.claim_boundary.conditional_batch_count_lower_bound
                ),
                'batch_count_optimality_claimed': (
                    batch_bounds.claim_boundary.batch_count_optimality_claimed
                ),
                'schedule_feasibility_claimed': (
                    batch_bounds.claim_boundary.schedule_feasibility_claimed
                ),
                'epoch_or_slot_feasibility_claimed': (
                    batch_bounds.claim_boundary.epoch_or_slot_feasibility_claimed
                ),
                'device_legality_claimed': (
                    batch_bounds.claim_boundary.device_legality_claimed
                ),
                'physical_performance_claimed': (
                    batch_bounds.claim_boundary.physical_performance_claimed
                ),
            },
        },
        'selected_primitive_audit': selected_attempts[0]['primitive_audit'],
        'attempt_count': len(attempts),
        'attempts': attempts,
    }


def _run_optimal_case(
    record: dict[str, Any],
    entry: dict[str, Any],
) -> dict[str, object]:
    input_record = record['input']
    outcome = record['outcome']
    case_id_value = record['case_id']
    profile = decode_abstract_profile_bytes(
        canonical_bytes(input_record['abstract_profile'])
    )
    oracle_schedule = decode_schedule_bytes(
        canonical_bytes(outcome['oracle']['schedule'])
    )
    _require_equal(
        f'{case_id_value} workload digest',
        workload_sha256(oracle_schedule.workload),
        input_record['workload_sha256'],
    )
    _require_equal(
        f'{case_id_value} profile digest',
        abstract_profile_sha256(profile),
        input_record['abstract_profile_sha256'],
    )
    _require_equal(
        f'{case_id_value} oracle schedule digest',
        schedule_sha256(oracle_schedule),
        outcome['oracle']['schedule_sha256'],
    )
    result = compile_fixed_trees_a11(
        oracle_schedule.workload,
        oracle_schedule.trees,
        profile,
    )
    result_record = _result_record(result, profile)
    exact_epochs = outcome['optimal_epoch_count']
    _require_equal(
        f'{case_id_value} A1.1 exact epoch match',
        result_record['epoch_count'],
        exact_epochs,
    )
    return {
        'case_id': case_id_value,
        'family': input_record['family'],
        'tags': input_record['tags'],
        'case_record_sha256': entry['record_sha256'],
        'input_sha256': entry['input_sha256'],
        'workload_sha256': workload_sha256(oracle_schedule.workload),
        'abstract_profile_sha256': abstract_profile_sha256(profile),
        'abstract_profile_id': profile.profile_id,
        'max_batch_words': profile.max_batch_words,
        'fixed_tree_set_sha256': fixed_tree_set_sha256(
            oracle_schedule.workload,
            oracle_schedule.trees,
        ),
        'exact_epoch_count': exact_epochs,
        'a11': result_record,
        'epoch_gap': result_record['epoch_count'] - exact_epochs,
    }


def _primitive_totals(
    results: list[dict[str, object]],
) -> dict[str, object]:
    policy_counts: Counter[str] = Counter()
    status_counts: Counter[str] = Counter()
    fallback_reasons: Counter[str] = Counter()
    totals: Counter[str] = Counter()
    fields = (
        'packing_call_count',
        'packing_exact_mode_call_count',
        'packing_complete_exact_frontier_call_count',
        'packing_fallback_call_count',
        'packing_selected_payload_optimal_call_count',
        'packing_candidate_truncation_count',
        'admission_slot_count',
        'admission_candidate_count',
        'admission_selected_count',
        'bmatching_primitive_call_count',
        'greedy_admission_call_count',
    )
    for result in results:
        a11 = result['a11']
        assert isinstance(a11, dict)
        selected_policy = a11['selected_admission_policy']
        assert isinstance(selected_policy, str)
        policy_counts[selected_policy] += 1
        attempts = a11['attempts']
        assert isinstance(attempts, list)
        for attempt in attempts:
            assert isinstance(attempt, dict)
            status = attempt['status']
            assert isinstance(status, str)
            status_counts[status] += 1
            audit = attempt['primitive_audit']
            assert isinstance(audit, dict)
            for field in fields:
                value = audit[field]
                assert isinstance(value, int)
                totals[field] += value
            reasons = audit['packing_fallback_reasons']
            assert isinstance(reasons, list)
            fallback_reasons.update(reasons)
    return {
        'selected_policy_counts': dict(sorted(policy_counts.items())),
        'attempt_status_counts': dict(sorted(status_counts.items())),
        'packing_fallback_reason_counts': dict(sorted(fallback_reasons.items())),
        **{field: totals[field] for field in fields},
    }


def _run_corpus() -> dict[str, object]:
    manifest, summary = _verify_corpus_inputs()
    entries = manifest.get('entries')
    if not isinstance(entries, list) or len(entries) != 65:
        raise ExperimentDrift('frozen corpus manifest entries drifted')
    case_ids = [entry.get('case_id') for entry in entries]
    if case_ids != sorted(set(case_ids)):
        raise ExperimentDrift('frozen corpus case IDs are not canonical')
    classifications: Counter[str] = Counter()
    optimal_results: list[dict[str, object]] = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise ExperimentDrift('frozen corpus entry is not an object')
        record = _load_corpus_case(entry)
        classification = record['outcome']['classification']
        classifications[classification] += 1
        if classification == 'optimal':
            optimal_results.append(_run_optimal_case(record, entry))
    expected_counts = {'capped': 4, 'infeasible': 11, 'optimal': 50}
    _require_equal(
        'frozen corpus classification counts',
        dict(sorted(classifications.items())),
        expected_counts,
    )
    gaps = [result['epoch_gap'] for result in optimal_results]
    _require_equal('A1.1 exact-match count', gaps.count(0), 50)
    return {
        'corpus_id': manifest['corpus_id'],
        'manifest_file_sha256': FROZEN_CORPUS_MANIFEST_SHA256,
        'summary_file_sha256': FROZEN_CORPUS_SUMMARY_SHA256,
        'content_sha256': manifest['content_sha256'],
        'case_record_set_sha256': summary['case_record_set_sha256'],
        'classification_counts': expected_counts,
        'evaluated_optimal_case_count': len(optimal_results),
        'verified_incumbent_count': len(optimal_results),
        'exact_epoch_match_count': gaps.count(0),
        'maximum_epoch_gap': max(gaps, default=None),
        'primitive_totals_all_attempts': _primitive_totals(optimal_results),
        'cases': optimal_results,
    }


def _verify_dataset() -> list[dict[str, object]]:
    observed_names = sorted(
        path.name for path in DATASET.iterdir() if path.is_file()
    )
    _require_equal(
        'frozen M4 dataset file set',
        observed_names,
        sorted(FROZEN_DATASET_FILES),
    )
    records = []
    for name, expected_digest in sorted(FROZEN_DATASET_FILES.items()):
        path = DATASET / name
        _require_equal(
            f'frozen dataset {name} SHA-256',
            file_sha256(path),
            expected_digest,
        )
        records.append(
            {'file': name, 'bytes': path.stat().st_size, 'sha256': expected_digest}
        )
    manifest = _parse_json(
        (DATASET / 'manifest.json').read_bytes(),
        'frozen chemistry manifest',
    )
    _require_equal(
        'dataset payload declaration',
        manifest.get('payload_sha256'),
        FROZEN_DATASET_FILES['arrays.npz'],
    )
    _require_equal(
        'dataset source-evidence declaration',
        manifest.get('source_evidence', {}).get('payload_sha256'),
        FROZEN_DATASET_FILES['source-evidence.npz'],
    )
    return records


def _verify_m4_exact_evidence() -> dict[str, object]:
    manifest_path = M4_EXACT_EVIDENCE / 'manifest.json'
    _require_equal(
        'frozen M4 exact evidence manifest SHA-256',
        file_sha256(manifest_path),
        FROZEN_M4_EVIDENCE_MANIFEST_SHA256,
    )
    manifest = _load_canonical_json(manifest_path)
    entries = manifest.get('entries')
    if not isinstance(entries, list) or not entries:
        raise ExperimentDrift('frozen M4 evidence entries are absent')
    for entry in entries:
        if not isinstance(entry, dict):
            raise ExperimentDrift('frozen M4 evidence entry is not an object')
        path = _safe_manifest_path(M4_EXACT_EVIDENCE, entry.get('file'))
        _require_equal(
            f'frozen M4 evidence size {path.name}',
            path.stat().st_size,
            entry.get('bytes'),
        )
        _require_equal(
            f'frozen M4 evidence SHA-256 {path.name}',
            file_sha256(path),
            entry.get('sha256'),
        )
    attempt = _load_canonical_json(M4_EXACT_EVIDENCE / 'attempt.json')
    witness = attempt.get('witness', {})
    _require_equal('frozen M4 exact status', attempt.get('status'), 'exact-19')
    _require_equal('frozen M4 exact epochs', witness.get('exact_epoch_objective'), 19)
    _require_equal('frozen M4 witness batches', witness.get('batch_count'), 1406)
    _require_equal(
        'frozen M4 independent epoch lower bound',
        attempt.get('optimality_cross_check', {}).get(
            'independent_lower_bound_epochs'
        ),
        19,
    )
    return {
        'manifest_file_sha256': FROZEN_M4_EVIDENCE_MANIFEST_SHA256,
        'status': 'exact-19',
        'objective': 'minimum-contiguous-occupied-epoch-count',
        'exact_epoch_count': 19,
        'epoch_optimal_witness_batch_count': 1406,
        'epoch_optimal_schedule_sha256': witness.get('schedule_sha256'),
        'batch_count_optimality_claimed': False,
        'independent_lower_bound_epochs': 19,
    }


def _run_m4(a1_evidence: dict[str, Any]) -> dict[str, object]:
    dataset_files = _verify_dataset()
    exact_reference = _verify_m4_exact_evidence()
    prepared = preprocess.prepare_frame(DATASET, timestep=0)
    legacy = m4.build_sparse_schedule(prepared)
    legacy_fingerprint = m4.schedule_fingerprint(legacy)
    _require_equal(
        'frozen M4 legacy fingerprint',
        legacy_fingerprint,
        FROZEN_M4_LEGACY_FINGERPRINT,
    )
    incumbent = m4_import.import_m4_sparse_schedule(
        legacy,
        legacy_fingerprint=legacy_fingerprint,
        dataset_id=prepared.trajectory.dataset_id,
    )
    profile = m4_import.M4_ABSTRACT_PROFILE
    legacy_report = verify_schedule(incumbent, profile=profile)
    for context, observed, expected in (
        (
            'M4 workload SHA-256',
            workload_sha256(incumbent.workload),
            FROZEN_M4_WORKLOAD_SHA256,
        ),
        (
            'M4 profile SHA-256',
            abstract_profile_sha256(profile),
            FROZEN_M4_PROFILE_SHA256,
        ),
        (
            'M4 tree-set SHA-256',
            fixed_tree_set_sha256(incumbent.workload, incumbent.trees),
            FROZEN_M4_TREE_SET_SHA256,
        ),
        ('M4 legacy epochs', legacy_report.epoch_count, 20),
        ('M4 legacy batches', legacy_report.batch_count, 2017),
    ):
        _require_equal(context, observed, expected)
    bound_m4 = a1_evidence['frozen_m4']
    _require_equal('bound A1 epochs', bound_m4['a1']['epoch_count'], 19)
    _require_equal('bound A1 batches', bound_m4['a1']['batch_count'], 2084)
    _require_equal(
        'bound epoch-optimal witness batches',
        bound_m4['epoch_optimal_fixed_tree_reference'][
            'epoch_optimal_witness_batch_count'
        ],
        1406,
    )
    _require_equal(
        'bound witness batch optimality exclusion',
        bound_m4['epoch_optimal_fixed_tree_reference'][
            'batch_count_optimality_claimed'
        ],
        False,
    )
    result = compile_fixed_trees_a11(
        incumbent.workload,
        incumbent.trees,
        profile,
    )
    a11 = _result_record(result, profile)
    _require_equal('M4 A1.1 operation count', a11['operation_count'], 6288)
    _require_equal('M4 A1.1 epochs', a11['epoch_count'], 19)
    _require_equal('M4 A1.1 batches', a11['batch_count'], 962)
    _require_equal('M4 A1.1 used steps', a11['used_step_count'], 33)
    _require_equal(
        'M4 A1.1 selected schedule SHA-256',
        a11['schedule_sha256'],
        EXPECTED_M4_SELECTED_SCHEDULE_SHA256,
    )
    _require_equal(
        'M4 A1.1 precedence certificate SHA-256',
        a11['precedence_certificate_sha256'],
        EXPECTED_M4_PRECEDENCE_CERTIFICATE_SHA256,
    )
    _require_equal(
        'M4 A1.1 matched epoch lower bound',
        a11['matched_epoch_lower_bound'],
        True,
    )
    _require_equal(
        'M4 global batch lower bound',
        a11['batch_lower_bounds']['global_volume'],
        420,
    )
    _require_equal(
        'M4 per-link batch lower bound',
        a11['batch_lower_bounds']['sum_directed_link'],
        590,
    )
    attempts = a11['attempts']
    _require_equal('M4 policy-horizon attempt count', len(attempts), 10)
    _require_equal(
        'M4 policy-horizon policy identities',
        tuple(attempt['admission_policy'] for attempt in attempts),
        ADMISSION_POLICIES * 5,
    )
    _require_equal(
        'M4 evaluated policy horizons',
        tuple(attempt['requested_horizon'] for attempt in attempts),
        tuple(horizon for horizon in range(19, 24) for _ in ADMISSION_POLICIES),
    )
    _require_equal(
        'M4 selected policy',
        a11['selected_admission_policy'],
        'reverse-urgency-greedy-admission-v1',
    )
    for context, observed, expected in (
        ('M4 selected requested horizon', a11['selected_requested_horizon'], 19),
        ('M4 first feasible horizon', a11['first_feasible_requested_horizon'], 19),
        ('M4 last evaluated horizon', a11['last_evaluated_requested_horizon'], 23),
        ('M4 secondary slack horizons', a11['secondary_slack_horizons'], 4),
        ('M4 secondary horizon target', a11['secondary_horizon_target'], 23),
        ('M4 secondary window status', a11['secondary_horizon_window_status'], 'completed'),
        ('M4 stop reason', a11['stop_reason'], 'bounded-secondary-window-completed'),
    ):
        _require_equal(context, observed, expected)
    horizon_nineteen = [
        attempt for attempt in attempts if attempt['requested_horizon'] == 19
    ]
    _require_equal(
        'M4 horizon-19 policy-arm batches',
        tuple(attempt['batch_count'] for attempt in horizon_nineteen),
        (975, 962),
    )
    return {
        'dataset_id': prepared.trajectory.dataset_id,
        'dataset_files': dataset_files,
        'legacy_fingerprint_sha256': legacy_fingerprint,
        'workload_sha256': workload_sha256(incumbent.workload),
        'abstract_profile_sha256': abstract_profile_sha256(profile),
        'abstract_profile_id': profile.profile_id,
        'max_batch_words': profile.max_batch_words,
        'fixed_tree_set_sha256': fixed_tree_set_sha256(
            incumbent.workload, incumbent.trees
        ),
        'fixed_workload': True,
        'fixed_placement': True,
        'fixed_trees': True,
        'value_edge_operation_count': 6288,
        'a11': a11,
        'policy_horizon_attempts': attempts,
        'policy_arm_count': len(ADMISSION_POLICIES),
        'evaluated_horizons': list(range(19, 24)),
        'evaluated_horizon_count': 5,
        'policy_horizon_attempt_count': len(attempts),
        'references': {
            'experiment012_v3_evidence_sha256': FROZEN_A1_EVIDENCE_SHA256,
            'a1': {'epoch_count': 19, 'batch_count': 2084},
            'legacy': {'epoch_count': 20, 'batch_count': 2017},
            'epoch_optimal_fixed_tree_reference': exact_reference,
        },
        'batch_comparisons': {
            'a11_batch_count': 962,
            'a1_batch_count': 2084,
            'a11_fewer_batches_than_a1': 1122,
            'legacy_batch_count': 2017,
            'a11_fewer_batches_than_legacy': 1055,
            'epoch_optimal_witness_batch_count': 1406,
            'a11_fewer_batches_than_epoch_optimal_witness': 444,
            'epoch_optimal_witness_is_batch_optimum': False,
            'global_volume_batch_lower_bound': 420,
            'sum_directed_link_batch_lower_bound': 590,
            'a11_minus_strongest_batch_lower_bound': 372,
            'batch_optimality_gap_closed': False,
            'ratio_to_strongest_lower_bound': {
                'numerator': 962,
                'denominator': 590,
                'floating_point_value_recorded': False,
            },
        },
    }


def _single_edge_fixture(
    label: str,
    *,
    width: int,
    height: int,
    endpoints: tuple[tuple[int, int], ...],
    payload_words: tuple[int, ...],
    maximum_batch_words: int,
) -> tuple[WorkloadIR, tuple[MulticastTree, ...], AbstractProfile]:
    demands = tuple(
        ValueDemand(value_id, sender, tuple(sorted((sender, receiver))), words)
        for value_id, ((sender, receiver), words) in enumerate(
            zip(endpoints, payload_words, strict=True)
        )
    )
    trees = tuple(
        MulticastTree(
            value_id,
            sender,
            tuple(sorted((sender, receiver))),
            ((sender, receiver),),
        )
        for value_id, (sender, receiver) in enumerate(endpoints)
    )
    workload = WorkloadIR(MeshSpec(width, height), demands, label)
    profile = AbstractProfile(
        profile_id=label,
        slots_per_epoch=1,
        max_batch_words=maximum_batch_words,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=1000,
        resource_capacities=(
            ('receiver:recv0', 1),
            ('sender:send0', 1),
        ),
    )
    return workload, trees, profile


def _run_adversary(
    *,
    case_id: str,
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
    exact_epochs: int,
    a1_epochs: int,
    a1_batches: int,
    proof: str,
) -> dict[str, object]:
    result = compile_fixed_trees_a11(workload, trees, profile)
    a11 = _result_record(result, profile)
    _require_equal(f'{case_id} A1.1 epochs', a11['epoch_count'], exact_epochs)
    return {
        'case_id': case_id,
        'input': {
            'workload_sha256': workload_sha256(workload),
            'abstract_profile_sha256': abstract_profile_sha256(profile),
            'abstract_profile_id': profile.profile_id,
            'max_batch_words': profile.max_batch_words,
            'fixed_tree_set_sha256': fixed_tree_set_sha256(workload, trees),
        },
        'exact_fixed_tree_epoch_count': exact_epochs,
        'exactness_proof': proof,
        'a1_reference': {
            'experiment012_v3_evidence_sha256': FROZEN_A1_EVIDENCE_SHA256,
            'epoch_count': a1_epochs,
            'batch_count': a1_batches,
        },
        'a11': a11,
        'closed_a1_epoch_gap': a1_epochs - exact_epochs,
        'a11_epoch_gap': a11['epoch_count'] - exact_epochs,
        'global_scheduler_optimality_claimed': False,
    }


def _run_adversaries(a1_evidence: dict[str, Any]) -> dict[str, object]:
    bound_cases = {
        case['case_id']: case
        for case in a1_evidence['known_adversaries']['cases']
    }
    _require_equal(
        'bound adversary IDs',
        tuple(sorted(bound_cases)),
        ('edge-gap', 'packing-gap'),
    )
    edge_endpoints = (
        (3, 0),
        (3, 4),
        (2, 1),
        (4, 5),
        (0, 3),
        (4, 3),
        (2, 1),
        (4, 5),
        (0, 3),
        (2, 5),
    )
    edge_workload, edge_trees, edge_profile = _single_edge_fixture(
        'edge-gap',
        width=3,
        height=2,
        endpoints=edge_endpoints,
        payload_words=(1,) * len(edge_endpoints),
        maximum_batch_words=1,
    )
    edge_a1 = bound_cases['edge-gap']['a1_observation']
    _require_equal('bound edge-gap A1 epochs', edge_a1['epoch_count'], 4)
    _require_equal('bound edge-gap A1 batches', edge_a1['batch_count'], 10)
    edge_sources = Counter(sender for sender, _ in edge_endpoints)
    edge_receivers = Counter(receiver for _, receiver in edge_endpoints)
    _require_equal('edge-gap source lower bound', max(edge_sources.values()), 3)
    _require_equal('edge-gap receiver lower bound', max(edge_receivers.values()), 3)
    edge = _run_adversary(
        case_id='edge-gap',
        workload=edge_workload,
        trees=edge_trees,
        profile=edge_profile,
        exact_epochs=3,
        a1_epochs=4,
        a1_batches=10,
        proof=(
            'source and receiver congestion lower-bound three epochs; the '
            'independently replayed A1.1 schedule uses three epochs'
        ),
    )
    packing_payloads = (6, 5, 3, 2, 2, 2)
    packing_endpoints = ((0, 1),) * len(packing_payloads)
    packing_workload, packing_trees, packing_profile = _single_edge_fixture(
        'packing-gap',
        width=2,
        height=1,
        endpoints=packing_endpoints,
        payload_words=packing_payloads,
        maximum_batch_words=10,
    )
    packing_a1 = bound_cases['packing-gap']['a1_observation']
    _require_equal('bound packing-gap A1 epochs', packing_a1['epoch_count'], 3)
    _require_equal('bound packing-gap A1 batches', packing_a1['batch_count'], 3)
    _require_equal('packing-gap total words', sum(packing_payloads), 20)
    packing = _run_adversary(
        case_id='packing-gap',
        workload=packing_workload,
        trees=packing_trees,
        profile=packing_profile,
        exact_epochs=2,
        a1_epochs=3,
        a1_batches=3,
        proof=(
            'twenty words require two ten-word link batches; the independently '
            'replayed A1.1 schedule uses two epochs and two batches'
        ),
    )
    _require_equal('packing-gap A1.1 batches', packing['a11']['batch_count'], 2)
    return {
        'case_count': 2,
        'purpose': (
            'Replay the two sealed A1 counterexamples as mandatory A1.1 '
            'regressions and record the local primitive accounting.'
        ),
        'cases': [edge, packing],
        'both_a1_epoch_gaps_closed': True,
    }


def _cross_horizon_regression_fixture() -> tuple[
    WorkloadIR,
    tuple[MulticastTree, ...],
    AbstractProfile,
]:
    demands = (
        (3, (0, 1, 2, 3, 5, 7), 4),
        (7, (7,), 1),
        (2, (2,), 5),
        (3, (0, 1, 2, 3, 6, 7), 5),
        (5, (0, 1, 2, 3, 4, 5, 6, 7), 2),
        (1, (0, 1, 2, 3, 4, 5, 6, 7), 5),
    )
    edges = (
        ((1, 0), (2, 1), (3, 2), (3, 7), (5, 4), (6, 5), (7, 6)),
        ((0, 4), (1, 0), (5, 1), (6, 2), (6, 5), (7, 3), (7, 6)),
        ((0, 4), (1, 0), (1, 5), (2, 1), (2, 3), (2, 6), (3, 7)),
        ((0, 4), (1, 0), (1, 5), (2, 1), (3, 2), (3, 7), (5, 6)),
        ((1, 0), (1, 2), (2, 3), (5, 1), (5, 4), (5, 6), (6, 7)),
        ((0, 4), (1, 0), (1, 2), (1, 5), (2, 3), (5, 6), (6, 7)),
    )
    workload = WorkloadIR(
        MeshSpec(4, 2),
        tuple(
            ValueDemand(value_id, root, terminals, payload)
            for value_id, (root, terminals, payload) in enumerate(demands)
        ),
        'cross-horizon-secondary-gap',
    )
    trees = tuple(
        MulticastTree(value_id, root, terminals, edges[value_id])
        for value_id, (root, terminals, _) in enumerate(demands)
    )
    profile = AbstractProfile(
        profile_id='cross-horizon-secondary-gap',
        slots_per_epoch=2,
        max_batch_words=10,
        max_outgoing_batches_per_pe_slot=2,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=10**9,
        resource_capacities=(('receiver:r', 1), ('sender:s', 2)),
    )
    return workload, trees, profile


def _run_cross_horizon_regression() -> dict[str, object]:
    workload, trees, profile = _cross_horizon_regression_fixture()
    for context, observed, expected in (
        (
            'cross-horizon workload SHA-256',
            workload_sha256(workload),
            '1d228a405b5b4a2031abc3742e7c243cb87d3032f675bf91cc56073342715fab',
        ),
        (
            'cross-horizon profile SHA-256',
            abstract_profile_sha256(profile),
            'fa2a9d59223f79cb45f2e89947a8956affe65de5a022814acde025351c0a0ebd',
        ),
        (
            'cross-horizon fixed-tree SHA-256',
            fixed_tree_set_sha256(workload, trees),
            '73007788544655a5ea7d17e24fd2ac2507cea4d9766f024af888b11576c7e7ba',
        ),
    ):
        _require_equal(context, observed, expected)
    result = compile_fixed_trees_a11(workload, trees, profile)
    a11 = _result_record(result, profile)
    for context, observed, expected in (
        ('cross-horizon epoch lower bound', a11['lower_bound_epochs'], 5),
        ('cross-horizon selected epochs', a11['epoch_count'], 5),
        ('cross-horizon selected batches', a11['batch_count'], 29),
        ('cross-horizon selected used steps', a11['used_step_count'], 8),
        ('cross-horizon selected horizon', a11['selected_requested_horizon'], 6),
        ('cross-horizon first feasible horizon', a11['first_feasible_requested_horizon'], 5),
        ('cross-horizon last evaluated horizon', a11['last_evaluated_requested_horizon'], 9),
        ('cross-horizon secondary target', a11['secondary_horizon_target'], 9),
        ('cross-horizon window status', a11['secondary_horizon_window_status'], 'completed'),
        ('cross-horizon attempt count', a11['attempt_count'], 10),
        ('cross-horizon selected schedule SHA-256', a11['schedule_sha256'], EXPECTED_CROSS_HORIZON_SCHEDULE_SHA256),
    ):
        _require_equal(context, observed, expected)
    attempts = a11['attempts']
    horizon_five = [
        attempt for attempt in attempts if attempt['requested_horizon'] == 5
    ]
    horizon_six = [
        attempt for attempt in attempts if attempt['requested_horizon'] == 6
    ]
    _require_equal(
        'cross-horizon h5 batch counts',
        tuple(attempt['batch_count'] for attempt in horizon_five),
        (30, 30),
    )
    _require_equal(
        'cross-horizon h6 batch counts',
        tuple(attempt['batch_count'] for attempt in horizon_six),
        (29, 29),
    )
    return {
        'case_id': 'seed903781-case88-cross-horizon-secondary-gap',
        'origin': {
            'seed': 903781,
            'case_index': 88,
            'fixture_is_explicit_and_hash_bound': True,
        },
        'input': {
            'workload_sha256': workload_sha256(workload),
            'abstract_profile_sha256': abstract_profile_sha256(profile),
            'fixed_tree_set_sha256': fixed_tree_set_sha256(workload, trees),
        },
        'a11': a11,
        'first_feasible_horizon_observation': {
            'requested_horizon': 5,
            'occupied_epochs': 5,
            'batch_count': 30,
            'used_step_count': 8,
        },
        'selected_secondary_horizon_observation': {
            'requested_horizon': 6,
            'occupied_epochs': 5,
            'batch_count': 29,
            'used_step_count': 8,
            'schedule_sha256': EXPECTED_CROSS_HORIZON_SCHEDULE_SHA256,
        },
        'secondary_window_saved_batches': 1,
        'general_or_unbounded_optimality_claimed': False,
    }


def build_evidence() -> dict[str, object]:
    '''Recompute deterministic evidence without recording wall-clock timing.'''

    a1_evidence = _load_bound_a1_evidence()
    return {
        'schema': SCHEMA,
        'version': VERSION,
        'kind': 'frontier-scheduler-a11-evidence',
        'status': 'verified',
        'supersedes': {
            'version': 1,
            'evidence_sha256': (
                '54d7ffdc590464d92b8642f7dbc6662fa9c24ac08d36fe6d5a07675073616d26'
            ),
            'prior_seal_is_valid_for_current_claims': False,
            'reasons': [
                'machine-specific runtime metadata removed from canonical evidence',
                'selection objective scoped to explicitly evaluated bounded portfolio',
                'bounded-horizon portfolio contract corrected before resealing',
            ],
        },
        'algorithm_configuration': _algorithm_configuration_record(),
        'claim_boundary': {
            'abstract_profile_only': True,
            'fixed_workload_placement_and_trees': True,
            'host_scheduler_and_independent_abstract_verifier_only': True,
            'heuristic_failure_proves_infeasibility': False,
            'global_variable_tree_optimality_claimed': False,
            'general_horizon_optimality_claimed': False,
            'all_configured_horizon_optimality_claimed': False,
            'selection_optimality_beyond_explicitly_evaluated_portfolio_claimed': False,
            'general_batch_count_optimality_claimed': False,
            'm4_fixed_tree_epoch_optimality_established': True,
            'm4_batch_count_optimality_claimed': False,
            'epoch_optimal_witness_batch_count_is_batch_optimum': False,
            'batch_lower_bounds_conditioned_on_frozen_fixed_trees': True,
            'frozen_corpus_exact_epoch_matches_generalize': False,
            'local_primitive_claims_imply_global_optimum': False,
            'chemistry_accuracy_or_scientific_result_claimed': False,
            'csl_image_legality_claimed': False,
            'fabric_simulator_execution_claimed': False,
            'physical_wse_execution_or_performance_claimed': False,
            'host_timing_is_performance_datum': False,
        },
        'timing_policy': {
            'elapsed_seconds_in_canonical_evidence': False,
            'runner_stdout_timing_is_diagnostic_only': True,
        },
        'source_files': _source_records(),
        'bound_inputs': {
            'experiment012_v3': {
                'path': (
                    'experiments/012_frontier_scheduler_a1/evidence/'
                    'a1-evidence.json'
                ),
                'sha256': FROZEN_A1_EVIDENCE_SHA256,
                'schema': a1_evidence['schema'],
                'version': a1_evidence['version'],
            },
        },
        'frozen_exact_corpus': _run_corpus(),
        'known_adversaries': _run_adversaries(a1_evidence),
        'cross_horizon_regression': _run_cross_horizon_regression(),
        'frozen_m4': _run_m4(a1_evidence),
    }


def encode_evidence_bytes(record: dict[str, object]) -> bytes:
    return canonical_bytes(record) + b'\n'


def verify_evidence_bytes(observed: bytes, expected: bytes) -> None:
    if observed != expected:
        raise ExperimentDrift(
            'canonical A1.1 evidence bytes drifted: '
            f'observed_sha256={hashlib.sha256(observed).hexdigest()}, '
            f'expected_sha256={hashlib.sha256(expected).hexdigest()}'
        )


def _write_evidence(payload: bytes) -> None:
    EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
    temporary = EVIDENCE.with_suffix('.json.tmp')
    temporary.write_bytes(payload)
    os.replace(temporary, EVIDENCE)


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Write or verify deterministic A1.1 frontier evidence.'
    )
    parser.add_argument(
        '--write',
        action='store_true',
        help='write canonical evidence after all frozen checks pass',
    )
    arguments = parser.parse_args()
    started = time.perf_counter()
    try:
        record = build_evidence()
        payload = encode_evidence_bytes(record)
        if arguments.write:
            _write_evidence(payload)
            action = 'written'
        else:
            if not EVIDENCE.is_file():
                raise ExperimentDrift('canonical A1.1 evidence file is absent')
            verify_evidence_bytes(EVIDENCE.read_bytes(), payload)
            action = 'verified'
    except ExperimentDrift as error:
        print(
            json.dumps(
                {'status': 'failed-closed', 'error': str(error)},
                sort_keys=True,
            ),
            file=sys.stderr,
        )
        return 2
    elapsed = time.perf_counter() - started
    print(
        json.dumps(
            {
                'status': action,
                'evidence_sha256': hashlib.sha256(payload).hexdigest(),
                'optimal_corpus_cases': 50,
                'exact_epoch_matches': 50,
                'm4_epochs': 19,
                'm4_batches': 962,
                'diagnostic_host_elapsed_seconds': round(elapsed, 6),
                'host_timing_is_performance_datum': False,
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
