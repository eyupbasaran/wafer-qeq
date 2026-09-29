#!/usr/bin/env python3
'''Reproduce and fail-closed check the fixed-tree A1 frontier evidence.'''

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
DATASET = REPO / 'data/generated/lammps-reaxff-cho105-exact-v1'
EVIDENCE = HERE / 'evidence/a1-evidence.json'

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
from waferqeq_compiler.frontier import (  # noqa: E402
    attempt_fixed_tree_horizon,
)
from waferqeq_compiler.ir import (  # noqa: E402
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ScheduleIR,
    TransferBatch,
    ValueDemand,
    WorkloadIR,
    abstract_profile_sha256,
    schedule_sha256,
    workload_sha256,
)
from waferqeq_compiler.precedence import (  # noqa: E402
    fixed_batch_precedence_certificate_sha256,
)
from waferqeq_compiler.scalable import compile_fixed_trees  # noqa: E402
from waferqeq_compiler.search_audit import (  # noqa: E402
    fixed_tree_set_sha256,
    search_audit_sha256,
)
from waferqeq_compiler.verify import verify_schedule  # noqa: E402


SCHEMA = 'waferqeq.frontier-scheduler-a1-evidence'
VERSION = 3
SUPERSEDED_V2_EVIDENCE_SHA256 = (
    '60f2fdedf1afad32d639323e39a0a942fd3543c29da0ea4a1b2ee953b315414b'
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
EXPECTED_M4_SCHEDULE_SHA256 = (
    '5fc702f09107de22b79dfb757e1ef897714b594cd5c57173a9bdbc4aa3ecdf90'
)
EXPECTED_M4_PRECEDENCE_SHA256 = (
    '5522aca867e265b341c7a0c40578b56a2454cb410be3b7515253b0e1bc54f639'
)
EXPECTED_M4_AUDIT_SHA256 = (
    '5e401ae1a375981bb0b1847e15c58eebad81ad3598b5cf7cbb9bf6a40079ba9c'
)
EDGE_GAP_WORKLOAD_SHA256 = (
    '4805254db73352559e3ced61f72f5e55751303da9045c686d356af1d29a0e206'
)
EDGE_GAP_PROFILE_SHA256 = (
    '884c4744e023e522f9447da18d4f27e2cb4574d6ebf4dd1f42c5bbcc50898114'
)
EDGE_GAP_TREE_SET_SHA256 = (
    '68b9aad0b4feaa162375ec41859a146a69c12091cec3b277f72df99dc0f7d22f'
)
EDGE_GAP_A1_SCHEDULE_SHA256 = (
    '856458ea14a0ea5d7be23e9a3fefaad409d7e8cef76f53573d328c7ec2bef33a'
)
EDGE_GAP_A1_AUDIT_SHA256 = (
    'f7863c466833cf2b6524553da2aa84a037b23b9a48109f17f93b1b9036695abe'
)
EDGE_GAP_WITNESS_SHA256 = (
    '6565a77d6b00b20ee8fb46c6424fc16b555595f91c93691aa7474cc4d60a8ff8'
)
PACKING_GAP_WORKLOAD_SHA256 = (
    '96c0c432e04e57cf092e7eae7a9cac4683256ed33985e5bda21d570d6b3c5240'
)
PACKING_GAP_PROFILE_SHA256 = (
    '5fb103883765a30d640fe48d5837318759559e6ddde99b2561913895f3fe034a'
)
PACKING_GAP_TREE_SET_SHA256 = (
    'dfc6aae697e16e57ab567b4a457733a0d509ff4039dc2832617585031e7c5f0f'
)
PACKING_GAP_A1_SCHEDULE_SHA256 = (
    '5e85af3d3ac606ea02dd217b560775dd2bb77eea212d3333a6bbb60091357bee'
)
PACKING_GAP_A1_AUDIT_SHA256 = (
    'ff7b5ec5f30bad5d31675345b524129912c26b1f9d67c115bd864f7353b8cca1'
)
PACKING_GAP_WITNESS_SHA256 = (
    '7592ca5c9c91dffbc14ca428196980104be9114ec460f7702e50424768be1b2e'
)


class ExperimentDrift(AssertionError):
    '''Raised before a result is accepted when frozen bytes or claims drift.'''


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


def _safe_manifest_path(base: Path, relative: str) -> Path:
    if not isinstance(relative, str) or not relative:
        raise ExperimentDrift('manifest path must be nonempty')
    target = (base / relative).resolve()
    if not target.is_relative_to(base.resolve()):
        raise ExperimentDrift(f'manifest path escapes input root: {relative}')
    return target


def _source_records() -> list[dict[str, object]]:
    relative_paths = (
        'experiments/006_cho105_sparse_wse/m4_sparse_schedule.py',
        'experiments/006_cho105_sparse_wse/preprocess.py',
        'experiments/008_wse_schedule_compiler/m4_import.py',
        'experiments/012_frontier_scheduler_a1/run_experiment.py',
        'src/waferqeq/__init__.py',
        'src/waferqeq/chemistry.py',
        'src/waferqeq/direct.py',
        'src/waferqeq/lammps_export.py',
        'src/waferqeq/observables.py',
        'src/waferqeq/pcg.py',
        'src/waferqeq/problem.py',
        'src/waferqeq/solution.py',
        'src/waferqeq_compiler/__init__.py',
        'src/waferqeq_compiler/bounds.py',
        'src/waferqeq_compiler/codec.py',
        'src/waferqeq_compiler/exact_fixed_tree.py',
        'src/waferqeq_compiler/frontier.py',
        'src/waferqeq_compiler/ir.py',
        'src/waferqeq_compiler/oracle.py',
        'src/waferqeq_compiler/precedence.py',
        'src/waferqeq_compiler/scalable.py',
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

    result = compile_fixed_trees(
        oracle_schedule.workload,
        oracle_schedule.trees,
        profile,
    )
    if (
        result.status != 'feasible'
        or result.schedule is None
        or result.verification is None
        or result.precedence_certificate is None
        or result.precedence_report is None
    ):
        raise ExperimentDrift(
            f'{case_id_value} produced no verified A1 incumbent'
        )
    exact_epochs = outcome['optimal_epoch_count']
    _require_equal(
        f'{case_id_value} A1 exact epoch match',
        result.verification.epoch_count,
        exact_epochs,
    )
    return {
        'case_id': record['case_id'],
        'family': input_record['family'],
        'tags': input_record['tags'],
        'case_record_sha256': entry['record_sha256'],
        'input_sha256': entry['input_sha256'],
        'workload_sha256': workload_sha256(oracle_schedule.workload),
        'abstract_profile_sha256': abstract_profile_sha256(profile),
        'fixed_tree_set_sha256': fixed_tree_set_sha256(
            oracle_schedule.workload,
            oracle_schedule.trees,
        ),
        'exact_epoch_count': exact_epochs,
        'a1': {
            'status': result.status,
            'epoch_count': result.verification.epoch_count,
            'epoch_gap': result.verification.epoch_count - exact_epochs,
            'batch_count': result.verification.batch_count,
            'used_step_count': result.verification.used_step_count,
            'maximum_batch_words': result.verification.maximum_batch_words,
            'matched_lower_bound': result.matched_lower_bound,
            'lower_bound_epochs': result.audit.lower_bound_epochs,
            'precedence_epochs': (
                result.precedence_report.minimum_causal_epochs
            ),
            'schedule_sha256': schedule_sha256(result.schedule),
            'precedence_certificate_sha256': (
                fixed_batch_precedence_certificate_sha256(
                    result.precedence_certificate
                )
            ),
            'search_audit_sha256': search_audit_sha256(result.audit),
            'search_stop_reason': result.audit.stop_reason,
        },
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
    gaps = [result['a1']['epoch_gap'] for result in optimal_results]
    _require_equal('A1 exact-match count', gaps.count(0), 50)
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
    _require_equal('frozen M4 exact status', attempt.get('status'), 'exact-19')
    witness = attempt.get('witness', {})
    _require_equal('frozen M4 exact epochs', witness.get('exact_epoch_objective'), 19)
    _require_equal(
        'frozen M4 epoch-optimal witness batches',
        witness.get('batch_count'),
        1406,
    )
    _require_equal(
        'frozen M4 independent lower bound',
        attempt.get('optimality_cross_check', {}).get(
            'independent_lower_bound_epochs'
        ),
        19,
    )
    return {
        'manifest_file_sha256': FROZEN_M4_EVIDENCE_MANIFEST_SHA256,
        'status': attempt['status'],
        'objective': 'minimum-contiguous-occupied-epoch-count',
        'exact_epoch_count': witness['exact_epoch_objective'],
        'epoch_optimal_witness_batch_count': witness['batch_count'],
        'batch_count_optimality_claimed': False,
        'epoch_optimal_schedule_sha256': witness['schedule_sha256'],
        'independent_lower_bound_epochs': 19,
    }


def _run_m4() -> dict[str, object]:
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
    incumbent_report = verify_schedule(incumbent, profile=profile)
    _require_equal(
        'frozen M4 workload SHA-256',
        workload_sha256(incumbent.workload),
        FROZEN_M4_WORKLOAD_SHA256,
    )
    _require_equal(
        'frozen M4 profile SHA-256',
        abstract_profile_sha256(profile),
        FROZEN_M4_PROFILE_SHA256,
    )
    _require_equal(
        'frozen M4 A1 tree-set SHA-256',
        fixed_tree_set_sha256(incumbent.workload, incumbent.trees),
        FROZEN_M4_TREE_SET_SHA256,
    )

    result = compile_fixed_trees(incumbent.workload, incumbent.trees, profile)
    if (
        result.status != 'feasible'
        or result.schedule is None
        or result.verification is None
        or result.precedence_certificate is None
        or result.precedence_report is None
    ):
        raise ExperimentDrift('frozen M4 produced no verified A1 incumbent')
    schedule_digest = schedule_sha256(result.schedule)
    precedence_digest = fixed_batch_precedence_certificate_sha256(
        result.precedence_certificate
    )
    audit_digest = search_audit_sha256(result.audit)
    for context, observed, expected in (
        ('M4 A1 epoch count', result.verification.epoch_count, 19),
        ('M4 A1 batch count', result.verification.batch_count, 2084),
        ('M4 A1 used steps', result.verification.used_step_count, 36),
        ('M4 A1 maximum batch words', result.verification.maximum_batch_words, 30),
        (
            'M4 A1 maximum resident words',
            result.verification.maximum_resident_words_on_one_pe,
            196,
        ),
        (
            'M4 A1 precedence epochs',
            result.precedence_report.minimum_causal_epochs,
            19,
        ),
        ('M4 A1 matched lower bound', result.matched_lower_bound, True),
        ('M4 A1 schedule SHA-256', schedule_digest, EXPECTED_M4_SCHEDULE_SHA256),
        (
            'M4 A1 precedence SHA-256',
            precedence_digest,
            EXPECTED_M4_PRECEDENCE_SHA256,
        ),
        ('M4 A1 audit SHA-256', audit_digest, EXPECTED_M4_AUDIT_SHA256),
    ):
        _require_equal(context, observed, expected)

    return {
        'dataset_id': prepared.trajectory.dataset_id,
        'dataset_files': dataset_files,
        'legacy_fingerprint_sha256': legacy_fingerprint,
        'workload_sha256': workload_sha256(incumbent.workload),
        'abstract_profile_sha256': abstract_profile_sha256(profile),
        'fixed_tree_set_sha256': fixed_tree_set_sha256(
            incumbent.workload, incumbent.trees
        ),
        'fixed_workload': True,
        'fixed_placement': True,
        'fixed_trees': True,
        'value_edge_operation_count': result.verification.tree_edge_count,
        'legacy_incumbent': {
            'epoch_count': incumbent_report.epoch_count,
            'batch_count': incumbent_report.batch_count,
        },
        'epoch_optimal_fixed_tree_reference': exact_reference,
        'a1': {
            'status': result.status,
            'epoch_count': result.verification.epoch_count,
            'batch_count': result.verification.batch_count,
            'used_step_count': result.verification.used_step_count,
            'maximum_batch_words': result.verification.maximum_batch_words,
            'maximum_resident_words': (
                result.verification.maximum_resident_words_on_one_pe
            ),
            'lower_bound_epochs': result.audit.lower_bound_epochs,
            'precedence_epochs': result.precedence_report.minimum_causal_epochs,
            'matched_lower_bound': result.matched_lower_bound,
            'schedule_sha256': schedule_digest,
            'precedence_certificate_sha256': precedence_digest,
            'search_audit_sha256': audit_digest,
        },
        'batch_count_limitation': {
            'a1_minus_epoch_optimal_witness_batches': (
                result.verification.batch_count - 1406
            ),
            'a1_minus_legacy_batches': (
                result.verification.batch_count - incumbent_report.batch_count
            ),
            'interpretation': (
                'A1 matches the 19-epoch optimum but does not optimize batch '
                'or activation count: 2,084 batches exceed both the 1,406 '
                'batches in the epoch-optimal witness and the legacy 2,017 '
                'batches. The 1,406 count is not a proven batch optimum.'
            ),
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
) -> tuple[
    WorkloadIR,
    tuple[MulticastTree, ...],
    AbstractProfile,
]:
    demands = tuple(
        ValueDemand(
            value_id,
            sender,
            tuple(sorted((sender, receiver))),
            words,
        )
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


def _failure_trace_record(
    attempt: object,
    expected: dict[str, object],
    context: str,
) -> dict[str, object]:
    failure = getattr(attempt, 'failure', None)
    record = {
        'status': getattr(attempt, 'status', None),
        'scheduled_operation_count': getattr(
            attempt, 'scheduled_operation_count', None
        ),
        'kind': getattr(failure, 'kind', None),
        'horizon': getattr(failure, 'horizon', None),
        'epoch': getattr(failure, 'epoch', None),
        'remaining_operation_count': getattr(
            failure, 'remaining_operation_count', None
        ),
        'ready_operation_count': getattr(
            failure, 'ready_operation_count', None
        ),
        'missed_operation_keys': getattr(
            failure, 'missed_operation_keys', None
        ),
        'missed_operation_links': getattr(
            failure, 'missed_operation_links', None
        ),
        'missed_sender_pes': getattr(
            failure, 'missed_sender_pes', None
        ),
        'missed_receiver_pes': getattr(
            failure, 'missed_receiver_pes', None
        ),
        'memory_overflow_pes': getattr(
            failure, 'memory_overflow_pes', None
        ),
    }
    _require_equal(context, record, expected)
    return record


def _edge_gap_adversary() -> dict[str, object]:
    endpoints = (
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
    workload, trees, profile = _single_edge_fixture(
        'edge-gap',
        width=3,
        height=2,
        endpoints=endpoints,
        payload_words=(1,) * len(endpoints),
        maximum_batch_words=1,
    )
    for context, observed, expected in (
        ('edge-gap workload SHA-256', workload_sha256(workload), EDGE_GAP_WORKLOAD_SHA256),
        (
            'edge-gap profile SHA-256',
            abstract_profile_sha256(profile),
            EDGE_GAP_PROFILE_SHA256,
        ),
        (
            'edge-gap tree-set SHA-256',
            fixed_tree_set_sha256(workload, trees),
            EDGE_GAP_TREE_SET_SHA256,
        ),
    ):
        _require_equal(context, observed, expected)

    result = compile_fixed_trees(workload, trees, profile)
    if result.schedule is None or result.verification is None:
        raise ExperimentDrift('edge-gap A1 produced no verified incumbent')
    for context, observed, expected in (
        ('edge-gap A1 status', result.status, 'feasible'),
        ('edge-gap A1 epochs', result.verification.epoch_count, 4),
        ('edge-gap A1 batches', result.verification.batch_count, 10),
        ('edge-gap A1 matched lower bound', result.matched_lower_bound, False),
        (
            'edge-gap A1 schedule SHA-256',
            schedule_sha256(result.schedule),
            EDGE_GAP_A1_SCHEDULE_SHA256,
        ),
        (
            'edge-gap A1 audit SHA-256',
            search_audit_sha256(result.audit),
            EDGE_GAP_A1_AUDIT_SHA256,
        ),
    ):
        _require_equal(context, observed, expected)

    failed_three = attempt_fixed_tree_horizon(
        workload, trees, profile, horizon=3
    )
    failure_record = _failure_trace_record(
        failed_three,
        {
            'status': 'failed',
            'scheduled_operation_count': 9,
            'kind': 'deadline-missed',
            'horizon': 3,
            'epoch': 2,
            'remaining_operation_count': 1,
            'ready_operation_count': 3,
            'missed_operation_keys': ((9, 2, 5),),
            'missed_operation_links': ((2, 5),),
            'missed_sender_pes': (2,),
            'missed_receiver_pes': (5,),
            'memory_overflow_pes': (),
        },
        'edge-gap horizon-three failure trace',
    )

    witness_plan = (
        (0, 0, 3, (8,)),
        (0, 2, 1, (2,)),
        (0, 3, 0, (0,)),
        (0, 4, 5, (7,)),
        (1, 0, 3, (4,)),
        (1, 2, 1, (6,)),
        (1, 3, 4, (1,)),
        (1, 4, 5, (3,)),
        (2, 2, 5, (9,)),
        (2, 4, 3, (5,)),
    )
    witness = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=tuple(
            TransferBatch(epoch, 0, sender, receiver, value_ids)
            for epoch, sender, receiver, value_ids in witness_plan
        ),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm='hand-constructed-three-epoch-witness-v1',
        provenance=(('proof_scope', 'fixed-tree-adversary'),),
    )
    witness_report = verify_schedule(witness, profile=profile)
    _require_equal('edge-gap witness epochs', witness_report.epoch_count, 3)
    _require_equal(
        'edge-gap witness SHA-256',
        schedule_sha256(witness),
        EDGE_GAP_WITNESS_SHA256,
    )
    source_counts = Counter(sender for sender, _ in endpoints)
    receiver_counts = Counter(receiver for _, receiver in endpoints)
    _require_equal('edge-gap source congestion', max(source_counts.values()), 3)
    _require_equal(
        'edge-gap receiver congestion', max(receiver_counts.values()), 3
    )

    return {
        'case_id': 'edge-gap',
        'mechanism': 'frontier ordering misses a feasible edge coloring',
        'input': {
            'mesh': {'width': 3, 'height': 2},
            'endpoints_in_value_id_order': endpoints,
            'payload_words': [1] * len(endpoints),
            'slots_per_epoch': 1,
            'max_batch_words': 1,
            'max_outgoing_batches_per_pe_slot': 1,
            'max_incoming_batches_per_pe_slot': 1,
            'max_resident_words_per_pe': 1000,
            'sender_resource_capacity': 1,
            'receiver_resource_capacity': 1,
            'workload_sha256': workload_sha256(workload),
            'abstract_profile_sha256': abstract_profile_sha256(profile),
            'fixed_tree_set_sha256': fixed_tree_set_sha256(workload, trees),
        },
        'a1_observation': {
            'epoch_count': result.verification.epoch_count,
            'batch_count': result.verification.batch_count,
            'schedule_sha256': schedule_sha256(result.schedule),
            'search_audit_sha256': search_audit_sha256(result.audit),
            'horizon_three_failure': failure_record,
        },
        'exact_fixed_tree_optimum': {
            'epoch_count': 3,
            'proof': (
                'source and receiver congestion each lower-bound the schedule '
                'at three epochs; the included verifier-replayed witness uses '
                'three epochs'
            ),
            'maximum_source_operation_count': max(source_counts.values()),
            'maximum_receiver_operation_count': max(receiver_counts.values()),
            'witness_batches': witness_plan,
            'witness_schedule_sha256': schedule_sha256(witness),
            'witness_verifier_replayed': True,
            'independent_milp_review': {
                'informational_reference_not_replayed_by_this_runner': True,
                'solver_status': 0,
                'schedule_sha256': (
                    '36d2a0a98dea7c680d75b1d6a1132b3cc89e6d4f725ae0c16b9c0309834f97a5'
                ),
                'certificate_sha256': (
                    '6c0eb9e2687bce5cf6baa2cc094cc44b1ceafd59b9e5fec54d639add4653fffe'
                ),
            },
        },
        'epoch_gap': 1,
        'failure_trace_limitation': {
            'reported_missed_operation_link': [2, 5],
            'reported_missed_sender_pe': 2,
            'reported_missed_receiver_pe': 5,
            'reviewed_actual_contention': 'receiver PE 5 only',
            'trace_sets_name_the_missed_operation_not_root_cause': True,
        },
        'not_a_regression_target_for_future_schedulers': True,
    }


def _packing_gap_adversary() -> dict[str, object]:
    payload_words = (6, 5, 3, 2, 2, 2)
    endpoints = ((0, 1),) * len(payload_words)
    workload, trees, profile = _single_edge_fixture(
        'packing-gap',
        width=2,
        height=1,
        endpoints=endpoints,
        payload_words=payload_words,
        maximum_batch_words=10,
    )
    for context, observed, expected in (
        (
            'packing-gap workload SHA-256',
            workload_sha256(workload),
            PACKING_GAP_WORKLOAD_SHA256,
        ),
        (
            'packing-gap profile SHA-256',
            abstract_profile_sha256(profile),
            PACKING_GAP_PROFILE_SHA256,
        ),
        (
            'packing-gap tree-set SHA-256',
            fixed_tree_set_sha256(workload, trees),
            PACKING_GAP_TREE_SET_SHA256,
        ),
    ):
        _require_equal(context, observed, expected)

    result = compile_fixed_trees(workload, trees, profile)
    if result.schedule is None or result.verification is None:
        raise ExperimentDrift('packing-gap A1 produced no verified incumbent')
    for context, observed, expected in (
        ('packing-gap A1 status', result.status, 'feasible'),
        ('packing-gap A1 epochs', result.verification.epoch_count, 3),
        ('packing-gap A1 batches', result.verification.batch_count, 3),
        ('packing-gap A1 matched lower bound', result.matched_lower_bound, False),
        (
            'packing-gap A1 schedule SHA-256',
            schedule_sha256(result.schedule),
            PACKING_GAP_A1_SCHEDULE_SHA256,
        ),
        (
            'packing-gap A1 audit SHA-256',
            search_audit_sha256(result.audit),
            PACKING_GAP_A1_AUDIT_SHA256,
        ),
    ):
        _require_equal(context, observed, expected)

    failed_two = attempt_fixed_tree_horizon(
        workload, trees, profile, horizon=2
    )
    failure_record = _failure_trace_record(
        failed_two,
        {
            'status': 'failed',
            'scheduled_operation_count': 5,
            'kind': 'deadline-missed',
            'horizon': 2,
            'epoch': 1,
            'remaining_operation_count': 1,
            'ready_operation_count': 4,
            'missed_operation_keys': ((5, 0, 1),),
            'missed_operation_links': ((0, 1),),
            'missed_sender_pes': (0,),
            'missed_receiver_pes': (1,),
            'memory_overflow_pes': (),
        },
        'packing-gap horizon-two failure trace',
    )

    witness_plan = (
        (0, 0, 1, (0, 3, 4)),
        (1, 0, 1, (1, 2, 5)),
    )
    witness = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=tuple(
            TransferBatch(epoch, 0, sender, receiver, value_ids)
            for epoch, sender, receiver, value_ids in witness_plan
        ),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm='hand-constructed-optimal-witness-v1',
        provenance=(
            ('proof_scope', 'fixed-tree-adversary'),
            ('review_case', 'packing-gap'),
        ),
    )
    witness_report = verify_schedule(witness, profile=profile)
    _require_equal('packing-gap witness epochs', witness_report.epoch_count, 2)
    _require_equal(
        'packing-gap witness SHA-256',
        schedule_sha256(witness),
        PACKING_GAP_WITNESS_SHA256,
    )
    total_payload_words = sum(payload_words)
    volume_lower_bound = (
        total_payload_words + profile.max_batch_words - 1
    ) // profile.max_batch_words
    _require_equal('packing-gap volume lower bound', volume_lower_bound, 2)

    return {
        'case_id': 'packing-gap',
        'mechanism': 'bounded greedy pack candidates miss a feasible bin packing',
        'input': {
            'mesh': {'width': 2, 'height': 1},
            'endpoints_in_value_id_order': endpoints,
            'payload_words': payload_words,
            'slots_per_epoch': 1,
            'max_batch_words': 10,
            'max_outgoing_batches_per_pe_slot': 1,
            'max_incoming_batches_per_pe_slot': 1,
            'max_resident_words_per_pe': 1000,
            'sender_resource_capacity': 1,
            'receiver_resource_capacity': 1,
            'workload_sha256': workload_sha256(workload),
            'abstract_profile_sha256': abstract_profile_sha256(profile),
            'fixed_tree_set_sha256': fixed_tree_set_sha256(workload, trees),
        },
        'a1_observation': {
            'epoch_count': result.verification.epoch_count,
            'batch_count': result.verification.batch_count,
            'batches_by_value_id': ((0, 2), (1, 3, 4), (5,)),
            'schedule_sha256': schedule_sha256(result.schedule),
            'search_audit_sha256': search_audit_sha256(result.audit),
            'horizon_two_failure': failure_record,
        },
        'exact_fixed_tree_optimum': {
            'epoch_count': 2,
            'proof': (
                'twenty payload words lower-bound the schedule at two '
                'ten-word link batches; the included verifier-replayed '
                'witness uses two epochs'
            ),
            'total_payload_words': total_payload_words,
            'volume_lower_bound_epochs': volume_lower_bound,
            'witness_batches': witness_plan,
            'witness_schedule_sha256': schedule_sha256(witness),
            'witness_verifier_replayed': True,
            'independent_milp_review': {
                'informational_reference_not_replayed_by_this_runner': True,
                'schedule_sha256': (
                    '4e8de998537144bcc85099a9dac716e6414cce06ca06418b3cfe053e7017e6d4'
                ),
                'certificate_sha256': (
                    '58936a9e03c9749c2047ec113080c234fd8ee15b6cdbce0f9677038bd3ac6139'
                ),
            },
        },
        'epoch_gap': 1,
        'not_a_regression_target_for_future_schedulers': True,
    }


def _run_known_adversaries() -> dict[str, object]:
    return {
        'purpose': (
            'Bound the frozen 50-case observation with known current-A1 '
            'counterexamples; these are improvement targets, not behavior '
            'that a future scheduler should preserve.'
        ),
        'general_a1_optimality_claim': False,
        'future_schedulers_may_and_should_improve_these_cases': True,
        'cases': [_edge_gap_adversary(), _packing_gap_adversary()],
    }


def build_evidence() -> dict[str, object]:
    '''Recompute deterministic evidence without recording wall-clock timing.'''

    return {
        'schema': SCHEMA,
        'version': VERSION,
        'kind': 'frontier-scheduler-a1-evidence',
        'status': 'verified',
        'supersedes': {
            'version': 2,
            'evidence_sha256': SUPERSEDED_V2_EVIDENCE_SHA256,
            'numerical_results_or_schedule_counts_changed': False,
            'claim_boundary_changed': False,
            'revision_scope': [
                'bind regenerated Experiment 010 v2 corpus identities',
                'exclude machine-specific runtime metadata from canonical bytes',
                'refresh source provenance after bound-identity hardening',
            ],
            'revision_is_binding_and_portability_only': True,
        },
        'semantic_correction': {
            'supersedes_version': 1,
            'superseded_evidence_sha256': (
                'e02d22284c6aee0998bd2b77dbbe813d866b50a7430f30814fe3f0d0ef9eecdf'
            ),
            'underlying_schedules_and_counts_changed': False,
            'correction': (
                'The 1,406-batch M4 schedule is an epoch-optimal witness. '
                'The exact model minimizes occupied epochs only, so its '
                'batch count is not a proven minimum.'
            ),
        },
        'claim_boundary': {
            'abstract_profile_only': True,
            'fixed_placement_and_trees': True,
            'heuristic_failure_proves_infeasibility': False,
            'global_variable_tree_optimum': False,
            'general_a1_optimum': False,
            'm4_batch_count_optimality_claimed': False,
            'frozen_corpus_exactness_generalizes': False,
            'known_fixed_tree_counterexamples_recorded': True,
            'csl_image_legality': False,
            'fabric_simulator_execution': False,
            'physical_wse_performance': False,
            'host_timing_is_performance_datum': False,
        },
        'timing_policy': {
            'elapsed_seconds_in_canonical_evidence': False,
            'runner_stdout_timing_is_diagnostic_only': True,
        },
        'source_files': _source_records(),
        'frozen_exact_corpus': _run_corpus(),
        'frozen_m4': _run_m4(),
        'known_adversaries': _run_known_adversaries(),
    }


def encode_evidence_bytes(record: dict[str, object]) -> bytes:
    return canonical_bytes(record) + b'\n'


def verify_evidence_bytes(observed: bytes, expected: bytes) -> None:
    if observed != expected:
        raise ExperimentDrift(
            'canonical A1 evidence bytes drifted: '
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
        description='Write or verify deterministic A1 frontier evidence.'
    )
    parser.add_argument(
        '--write',
        action='store_true',
        help='write the canonical evidence after all frozen checks pass',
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
                raise ExperimentDrift('canonical A1 evidence file is absent')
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
                'm4_batches': 2084,
                'diagnostic_host_elapsed_seconds': round(elapsed, 6),
                'host_timing_is_performance_datum': False,
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
