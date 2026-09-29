#!/usr/bin/env python3
'''Bounded frozen-M4 fixed-tree repacking experiment.

This runner addresses exactly one question:

    Can the frozen 6,288 fixed tree-edge events be repacked into at most
    19 abstract causal epochs under the frozen hash-bound M4 profile?

It does not alter placement or trees and does not make a CSL, simulator-cycle,
or physical-WSE claim.  The controller launches a worker subprocess, captures
all stdout/stderr as the solver log, and enforces a process-RSS watchdog.  A
limit, crash, fractional incumbent, or ambiguous solver result is recorded as
``incomplete`` rather than being promoted to infeasibility.
'''

from __future__ import annotations

import argparse
import ctypes
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
import traceback
from typing import Any


REPO = Path(__file__).resolve().parents[2]
EXPERIMENT = Path(__file__).resolve().parent
EVIDENCE = EXPERIMENT / 'evidence' / 'm4-fixed-tree-19'
M4_EXPERIMENT = REPO / 'experiments' / '006_cho105_sparse_wse'
COMPILER_EXPERIMENT = REPO / 'experiments' / '008_wse_schedule_compiler'
DATASET = REPO / 'data' / 'generated' / 'lammps-reaxff-cho105-exact-v1'

RUN_SCHEMA = 'waferqeq.m4-fixed-tree-epoch-budget-attempt'
RUN_VERSION = 1
CLAIM_SCOPE = (
    'frozen-m4-fixed-workload-fixed-trees-repacked-abstract-link-slot-v1'
)
DEFAULT_BUDGET_EPOCHS = 19
DEFAULT_TIME_LIMIT_SECONDS = 300.0
DEFAULT_NODE_LIMIT = 50_000
DEFAULT_MEMORY_LIMIT_BYTES = 4 * 1024**3
DEFAULT_CONTROLLER_TIMEOUT_SECONDS = 345.0


def _canonical_bytes(record: Any) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=True,
        allow_nan=False,
    ).encode('ascii')


def _write_json(path: Path, record: dict[str, Any]) -> str:
    payload = _canonical_bytes(record) + b'\n'
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_bytes(payload)
    os.replace(temporary, path)
    return hashlib.sha256(payload).hexdigest()


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        while block := stream.read(1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


def _optional_float(value: object) -> dict[str, object] | None:
    if value is None:
        return None
    try:
        converted = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(converted):
        return {'finite': False, 'repr': repr(converted)}
    return {
        'finite': True,
        'decimal': converted,
        'hex': converted.hex(),
    }


def classify_attempt(
    *,
    solver_status: int,
    verified_witness: bool,
    zero_gap: bool = False,
    objective_matches_certified_lower_bound: bool = False,
) -> str:
    '''Classify without turning a limit or invalid witness into a claim.'''

    if (
        verified_witness
        and solver_status == 0
        and zero_gap
        and objective_matches_certified_lower_bound
    ):
        return 'exact-19'
    if verified_witness:
        return 'feasible-at-most-19'
    if solver_status == 2:
        return 'infeasible-at-most-19'
    if solver_status in (0, 3):
        return 'soundness-error'
    return 'incomplete'


def _dataset_files() -> list[dict[str, object]]:
    return [
        {
            'relative_path': path.relative_to(REPO).as_posix(),
            'bytes': path.stat().st_size,
            'sha256': _file_sha256(path),
        }
        for path in sorted(DATASET.rglob('*'))
        if path.is_file()
    ]


def _limits_record(arguments: argparse.Namespace) -> dict[str, object]:
    return {
        'budget_epochs': arguments.budget_epochs,
        'solve_requested': arguments.solve,
        'solver_time_limit_seconds': arguments.time_limit_seconds,
        'solver_node_limit': arguments.node_limit,
        'controller_memory_limit_bytes': arguments.memory_limit_bytes,
        'controller_timeout_seconds': arguments.controller_timeout_seconds,
        'mip_relative_gap_requested': 0.0,
        'presolve': True,
        'python_hash_seed': '0',
        'observed_contention_pid': arguments.observed_contention_pid,
        'contention_note': arguments.contention_note or None,
        'wall_time_is_clean_performance_datum': False,
    }


def _prepare_import_paths() -> None:
    for path in (
        REPO / 'src',
        M4_EXPERIMENT,
        COMPILER_EXPERIMENT,
    ):
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))


def _worker(arguments: argparse.Namespace) -> int:
    _prepare_import_paths()

    import numpy as np
    import scipy

    import m4_import as m4_import
    import m4_sparse_schedule as m4
    import preprocess
    from waferqeq_compiler import (
        compute_lower_bounds,
        encode_schedule_bytes,
        schedule_sha256,
        verify_schedule,
        workload_sha256,
    )
    from waferqeq_compiler.exact_fixed_tree import (
        FixedTreeMilpOptions,
        _build_model,
        _decode_schedule,
        _replay_integer_rows,
        _rounded_witness,
        _run_milp,
        _solver_versions,
        _witness_sha256,
        fixed_tree_sha256,
    )
    from waferqeq_compiler.precedence import (
        build_fixed_batch_precedence_certificate,
        fixed_batch_precedence_certificate_sha256,
        verify_fixed_batch_precedence_certificate,
    )

    EVIDENCE.mkdir(parents=True, exist_ok=True)
    limits = _limits_record(arguments)
    preflight_path = EVIDENCE / 'preflight.json'
    audit_path = EVIDENCE / 'model-audit.json'
    attempt_path = EVIDENCE / 'attempt.json'
    schedule_path = EVIDENCE / 'feasible-schedule.json'
    started = datetime.now(timezone.utc).isoformat()
    phase = 'load-inputs'
    common: dict[str, Any] = {
        'schema': RUN_SCHEMA,
        'version': RUN_VERSION,
        'claim_scope': CLAIM_SCOPE,
        'formal_proof': False,
        'started_utc': started,
        'limits': limits,
    }

    try:
        prepared = preprocess.prepare_frame(DATASET, timestep=0)
        legacy = m4.build_sparse_schedule(prepared)
        legacy_fingerprint = m4.schedule_fingerprint(legacy)
        incumbent = m4_import.import_m4_sparse_schedule(
            legacy,
            legacy_fingerprint=legacy_fingerprint,
            dataset_id=prepared.trajectory.dataset_id,
        )
        profile = m4_import.M4_ABSTRACT_PROFILE
        incumbent_report = verify_schedule(incumbent, profile=profile)
        bounds = compute_lower_bounds(
            incumbent.workload,
            schedule=incumbent,
            profile=profile,
        )
        precedence = build_fixed_batch_precedence_certificate(incumbent)
        precedence_report = verify_fixed_batch_precedence_certificate(
            incumbent, precedence
        )
        scipy_version, highs_version = _solver_versions()

        source_paths = (
            Path(__file__).resolve(),
            REPO / 'src/waferqeq_compiler/exact_fixed_tree.py',
            COMPILER_EXPERIMENT / 'm4_import.py',
            M4_EXPERIMENT / 'm4_sparse_schedule.py',
        )
        input_hashes = {
            'workload_sha256': workload_sha256(incumbent.workload),
            'fixed_trees_sha256': fixed_tree_sha256(
                incumbent.workload, incumbent.trees
            ),
            'abstract_profile_sha256': incumbent.abstract_profile_sha256,
            'incumbent_schedule_sha256': schedule_sha256(incumbent),
            'legacy_m4_fingerprint_sha256': legacy_fingerprint,
            'fixed_batch_precedence_certificate_sha256': (
                fixed_batch_precedence_certificate_sha256(precedence)
            ),
        }
        preflight = {
            **common,
            'kind': 'preflight',
            'status': 'incumbent-verified',
            'dataset_id': prepared.trajectory.dataset_id,
            'dataset_files': _dataset_files(),
            'source_files': [
                {
                    'relative_path': path.relative_to(REPO).as_posix(),
                    'bytes': path.stat().st_size,
                    'sha256': _file_sha256(path),
                }
                for path in source_paths
            ],
            'input_hashes': input_hashes,
            'environment': {
                'python': platform.python_version(),
                'platform': platform.platform(),
                'numpy': np.__version__,
                'scipy': scipy.__version__,
                'highs': highs_version,
            },
            'incumbent_verification': {
                'scope': incumbent_report.scope,
                'abstract_resources_verified': (
                    incumbent_report.abstract_resources_verified
                ),
                'value_count': incumbent_report.value_count,
                'tree_edge_count': incumbent_report.tree_edge_count,
                'batch_count': incumbent_report.batch_count,
                'epoch_count': incumbent_report.epoch_count,
                'maximum_batch_words': incumbent_report.maximum_batch_words,
                'maximum_resident_words_on_one_pe': (
                    incumbent_report.maximum_resident_words_on_one_pe
                ),
                'unverified_wse_features': list(
                    incumbent_report.unverified_wse_features
                ),
            },
            'lower_bounds': {
                'fixed_tree_dilation_hops': (
                    bounds.fixed_tree_dilation_hops
                ),
                'minimum_abstract_profile_epochs': (
                    bounds.minimum_abstract_profile_epochs
                ),
                'maximum_fixed_directed_link_words': (
                    bounds.maximum_fixed_directed_link_words
                ),
                'maximum_fixed_outgoing_words_per_pe': (
                    bounds.maximum_fixed_outgoing_words_per_pe
                ),
                'maximum_fixed_incoming_words_per_pe': (
                    bounds.maximum_fixed_incoming_words_per_pe
                ),
            },
            'fixed_batch_precedence': {
                'scope': precedence_report.scope,
                'dependency_edge_count': (
                    precedence_report.dependency_edge_count
                ),
                'minimum_causal_epochs_for_exact_batches': (
                    precedence_report.minimum_causal_epochs
                ),
                'path_batch_ids': list(precedence_report.path_batch_ids),
            },
            'question': (
                'whether any repacking of the same fixed tree-edge events '
                'fits in at most 19 abstract causal epochs'
            ),
        }
        preflight_sha256 = _write_json(preflight_path, preflight)
        print(
            json.dumps(
                {
                    'phase': 'preflight-complete',
                    'sha256': preflight_sha256,
                    'incumbent_epochs': incumbent_report.epoch_count,
                },
                sort_keys=True,
            ),
            flush=True,
        )

        if arguments.budget_epochs >= incumbent_report.epoch_count:
            raise ValueError(
                'budget must be strictly smaller than incumbent epoch count'
            )
        phase = 'build-model'
        build_started = time.perf_counter()
        artifacts = _build_model(
            incumbent.workload,
            incumbent.trees,
            profile,
            horizon=arguments.budget_epochs,
        )
        build_elapsed = time.perf_counter() - build_started
        model = artifacts.integer_model
        category_counts = {
            'x_event_time': len(artifacts.x_columns),
            'z_link_step': len(artifacts.z_columns),
            'sender_resource_assignment': len(artifacts.send_columns),
            'receiver_resource_assignment': len(
                artifacts.receive_columns
            ),
            'epoch_occupied': len(artifacts.y_columns),
        }
        audit = {
            **common,
            'kind': 'model-audit',
            'status': 'model-built-not-yet-solved',
            'input_hashes': input_hashes,
            'preflight_sha256': preflight_sha256,
            'model': {
                'schema': (
                    'waferqeq.fixed-tree-time-expanded-binary-model'
                ),
                'sha256': artifacts.model_sha256,
                'horizon_epochs': arguments.budget_epochs,
                'event_count': len(artifacts.events),
                'directed_link_count': len(artifacts.links),
                'slots_per_epoch': profile.slots_per_epoch,
                'variable_count': len(model.variable_names),
                'variable_categories': category_counts,
                'constraint_count': len(model.rows),
                'nonzero_count': model.nonzero_count,
                'all_variables_binary': True,
                'all_intended_coefficients_and_bounds_integer': True,
                'objective': 'minimum-contiguous-occupied-epoch-count',
                'estimated_coo_triplet_bytes': model.nonzero_count * 24,
            },
            'build_elapsed_seconds': build_elapsed,
            'solver_not_started_at_audit_write': True,
        }
        model_audit_sha256 = _write_json(audit_path, audit)
        print(
            json.dumps(
                {
                    'phase': 'model-audit-complete',
                    'sha256': model_audit_sha256,
                    'variables': len(model.variable_names),
                    'constraints': len(model.rows),
                    'nonzeros': model.nonzero_count,
                    'model_sha256': artifacts.model_sha256,
                },
                sort_keys=True,
            ),
            flush=True,
        )

        if not arguments.solve:
            attempt = {
                **common,
                'kind': 'attempt-result',
                'status': 'audit-only',
                'conclusion': (
                    'the incumbent and H=19 model were verified and built; '
                    'HiGHS was not launched'
                ),
                'input_hashes': input_hashes,
                'preflight_sha256': preflight_sha256,
                'model_audit_sha256': model_audit_sha256,
                'model_sha256': artifacts.model_sha256,
            }
            _write_json(attempt_path, attempt)
            return 0

        phase = 'solve'
        solver_options = FixedTreeMilpOptions(
            presolve=True,
            time_limit_seconds=arguments.time_limit_seconds,
            node_limit=arguments.node_limit,
            integrality_tolerance=1e-7,
        )
        solve_started = time.perf_counter()
        raw = _run_milp(
            model,
            solver_options,
            display_solver_log=True,
        )
        solve_elapsed = time.perf_counter() - solve_started
        raw_status = int(raw.status)
        verified_witness = False
        decoded_schedule = None
        decoded_report = None
        decoded_precedence = None
        decoded_precedence_report = None
        witness_hash = None
        exact_objective = None
        witness_error = None
        if getattr(raw, 'x', None) is not None:
            try:
                witness = _rounded_witness(
                    model,
                    raw.x,
                    tolerance=solver_options.integrality_tolerance,
                )
                exact_objective = _replay_integer_rows(model, witness)
                witness_hash = _witness_sha256(
                    artifacts.model_sha256, witness
                )
                decoded_schedule = _decode_schedule(
                    workload=incumbent.workload,
                    trees=incumbent.trees,
                    profile=profile,
                    artifacts=artifacts,
                    witness=witness,
                    witness_sha256=witness_hash,
                    objective=exact_objective,
                )
                decoded_report = verify_schedule(
                    decoded_schedule, profile=profile
                )
                decoded_precedence = (
                    build_fixed_batch_precedence_certificate(
                        decoded_schedule
                    )
                )
                decoded_precedence_report = (
                    verify_fixed_batch_precedence_certificate(
                        decoded_schedule, decoded_precedence
                    )
                )
                if (
                    decoded_report.epoch_count != exact_objective
                    or exact_objective > arguments.budget_epochs
                ):
                    raise ValueError(
                        'decoded witness objective exceeds or differs from '
                        'the verified epoch count'
                    )
                verified_witness = True
                schedule_path.write_bytes(
                    encode_schedule_bytes(decoded_schedule)
                )
            except Exception as error:
                witness_error = (
                    f'{type(error).__name__}: {error}'
                )

        raw_gap = _optional_float(getattr(raw, 'mip_gap', None))
        zero_gap = bool(
            raw_gap is not None
            and raw_gap.get('finite') is True
            and raw_gap.get('decimal') == 0.0
        )
        matches_lower_bound = bool(
            exact_objective is not None
            and exact_objective
            == bounds.minimum_abstract_profile_epochs
        )
        status = classify_attempt(
            solver_status=raw_status,
            verified_witness=verified_witness,
            zero_gap=zero_gap,
            objective_matches_certified_lower_bound=matches_lower_bound,
        )
        if status == 'soundness-error':
            conclusion = (
                'HiGHS returned an impossible/optimal status without a '
                'verifier-replayable integer witness; no feasibility or '
                'infeasibility claim is made'
            )
        elif status == 'exact-19':
            conclusion = (
                'the verifier-replayed integer witness, zero-gap HiGHS '
                'primal/dual objective 19, and independent certified lower '
                'bound 19 establish a numerical-MILP fixed-tree optimum of '
                'exactly 19 abstract causal epochs'
            )
        elif status == 'feasible-at-most-19':
            conclusion = (
                'a verifier-accepted repacking uses at most 19 epochs; '
                'the frozen 20-epoch packing is not fixed-tree optimal'
            )
        elif status == 'infeasible-at-most-19':
            conclusion = (
                'HiGHS completed with numerical infeasibility for the '
                'H=19 fixed-tree model; combined with the verified '
                '20-epoch incumbent, the numerical MILP optimum is 20'
            )
        else:
            conclusion = (
                'the bounded run did not return a replayable H=19 witness '
                'or a completed infeasibility result; 19-vs-20 remains open'
            )

        solver_record = {
            'engine': 'scipy.optimize.milp/HiGHS',
            'scipy_version': scipy_version,
            'highs_version': highs_version,
            'status': raw_status,
            'success': bool(raw.success),
            'message': str(raw.message),
            'node_count': (
                None
                if getattr(raw, 'mip_node_count', None) is None
                else int(raw.mip_node_count)
            ),
            'primal_objective': _optional_float(
                getattr(raw, 'fun', None)
            ),
            'dual_bound': _optional_float(
                getattr(raw, 'mip_dual_bound', None)
            ),
            'relative_gap': raw_gap,
            'solve_elapsed_seconds': solve_elapsed,
        }
        attempt = {
            **common,
            'kind': 'attempt-result',
            'status': status,
            'conclusion': conclusion,
            'input_hashes': input_hashes,
            'preflight_sha256': preflight_sha256,
            'model_audit_sha256': model_audit_sha256,
            'model_sha256': artifacts.model_sha256,
            'solver': solver_record,
            'witness': {
                'present': getattr(raw, 'x', None) is not None,
                'integer_rows_replayed': verified_witness,
                'verifier_replayed': verified_witness,
                'witness_sha256': witness_hash,
                'exact_epoch_objective': exact_objective,
                'schedule_sha256': (
                    None
                    if decoded_schedule is None
                    else schedule_sha256(decoded_schedule)
                ),
                'verification_scope': (
                    None
                    if decoded_report is None
                    else decoded_report.scope
                ),
                'batch_count': (
                    None
                    if decoded_report is None
                    else decoded_report.batch_count
                ),
                'used_step_count': (
                    None
                    if decoded_report is None
                    else decoded_report.used_step_count
                ),
                'maximum_batch_words': (
                    None
                    if decoded_report is None
                    else decoded_report.maximum_batch_words
                ),
                'maximum_resident_words_on_one_pe': (
                    None
                    if decoded_report is None
                    else decoded_report.maximum_resident_words_on_one_pe
                ),
                'fixed_batch_precedence_epochs': (
                    None
                    if decoded_precedence_report is None
                    else decoded_precedence_report.minimum_causal_epochs
                ),
                'fixed_batch_precedence_certificate_sha256': (
                    None
                    if decoded_precedence is None
                    else fixed_batch_precedence_certificate_sha256(
                        decoded_precedence
                    )
                ),
                'error': witness_error,
            },
            'optimality_cross_check': {
                'solver_zero_gap': zero_gap,
                'solver_primal_equals_dual': (
                    solver_record['primal_objective']
                    == solver_record['dual_bound']
                ),
                'independent_lower_bound_epochs': (
                    bounds.minimum_abstract_profile_epochs
                ),
                'witness_matches_independent_lower_bound': (
                    matches_lower_bound
                ),
            },
            'claim_boundary': {
                'fixed_workload': True,
                'fixed_placement': True,
                'fixed_trees': True,
                'repacking_allowed': True,
                'abstract_profile_only': True,
                'physical_wse_legality': False,
                'physical_cycles_or_speedup': False,
                'formal_machine_checked_proof': False,
                'wall_time_is_clean_performance_datum': False,
            },
        }
        attempt_sha256 = _write_json(attempt_path, attempt)
        print(
            json.dumps(
                {
                    'phase': 'attempt-complete',
                    'status': status,
                    'attempt_sha256': attempt_sha256,
                    'solver_status': raw_status,
                    'dual_bound': solver_record['dual_bound'],
                    'primal_objective': solver_record[
                        'primal_objective'
                    ],
                },
                sort_keys=True,
            ),
            flush=True,
        )
        return 0 if status != 'soundness-error' else 3
    except BaseException as error:
        failure = {
            **common,
            'kind': 'attempt-result',
            'status': 'incomplete',
            'conclusion': (
                'the worker failed before a safe feasibility or '
                'infeasibility conclusion; 19-vs-20 remains open'
            ),
            'failed_phase': phase,
            'error_type': type(error).__name__,
            'error': str(error),
            'traceback': traceback.format_exc(),
        }
        try:
            _write_json(attempt_path, failure)
        except Exception:
            pass
        traceback.print_exc()
        return 2


def _windows_process_rss(process_id: int) -> int | None:
    if os.name != 'nt':
        return None
    from ctypes import wintypes

    process_query_information = 0x0400
    process_vm_read = 0x0010

    class ProcessMemoryCounters(ctypes.Structure):
        _fields_ = [
            ('cb', wintypes.DWORD),
            ('PageFaultCount', wintypes.DWORD),
            ('PeakWorkingSetSize', ctypes.c_size_t),
            ('WorkingSetSize', ctypes.c_size_t),
            ('QuotaPeakPagedPoolUsage', ctypes.c_size_t),
            ('QuotaPagedPoolUsage', ctypes.c_size_t),
            ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t),
            ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
            ('PagefileUsage', ctypes.c_size_t),
            ('PeakPagefileUsage', ctypes.c_size_t),
        ]

    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    psapi = ctypes.WinDLL('psapi', use_last_error=True)
    kernel.OpenProcess.argtypes = [
        wintypes.DWORD,
        wintypes.BOOL,
        wintypes.DWORD,
    ]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    psapi.GetProcessMemoryInfo.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(ProcessMemoryCounters),
        wintypes.DWORD,
    ]
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    handle = kernel.OpenProcess(
        process_query_information | process_vm_read,
        False,
        process_id,
    )
    if not handle:
        return None
    try:
        counters = ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(counters)
        if not psapi.GetProcessMemoryInfo(
            handle,
            ctypes.byref(counters),
            counters.cb,
        ):
            return None
        return int(counters.WorkingSetSize)
    finally:
        kernel.CloseHandle(handle)


def _controller(arguments: argparse.Namespace) -> int:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    for name in (
        'preflight.json',
        'model-audit.json',
        'attempt.json',
        'feasible-schedule.json',
        'solver.log',
        'controller.json',
        'manifest.json',
    ):
        path = EVIDENCE / name
        if path.exists():
            path.unlink()

    configuration = {
        'schema': RUN_SCHEMA,
        'version': RUN_VERSION,
        'kind': 'controller-configuration',
        'claim_scope': CLAIM_SCOPE,
        'formal_proof': False,
        'limits': _limits_record(arguments),
    }
    configuration_sha256 = hashlib.sha256(
        _canonical_bytes(configuration)
    ).hexdigest()
    command = [
        sys.executable,
        str(Path(__file__).resolve()),
        '--worker',
        '--budget-epochs',
        str(arguments.budget_epochs),
        '--time-limit-seconds',
        str(arguments.time_limit_seconds),
        '--node-limit',
        str(arguments.node_limit),
        '--memory-limit-bytes',
        str(arguments.memory_limit_bytes),
        '--controller-timeout-seconds',
        str(arguments.controller_timeout_seconds),
    ]
    if arguments.solve:
        command.append('--solve')
    if arguments.observed_contention_pid is not None:
        command.extend(
            (
                '--observed-contention-pid',
                str(arguments.observed_contention_pid),
            )
        )
    if arguments.contention_note:
        command.extend(('--contention-note', arguments.contention_note))
    environment = dict(os.environ)
    environment['PYTHONHASHSEED'] = '0'
    log_path = EVIDENCE / 'solver.log'
    started = time.perf_counter()
    peak_rss = 0
    kill_reason = None
    contention_rss_before = (
        None
        if arguments.observed_contention_pid is None
        else _windows_process_rss(arguments.observed_contention_pid)
    )
    with log_path.open('wb') as log:
        process = subprocess.Popen(
            command,
            cwd=REPO,
            env=environment,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        while process.poll() is None:
            elapsed = time.perf_counter() - started
            rss = _windows_process_rss(process.pid)
            if rss is not None:
                peak_rss = max(peak_rss, rss)
                if rss > arguments.memory_limit_bytes:
                    kill_reason = 'controller-memory-limit'
                    process.kill()
                    break
            if elapsed > arguments.controller_timeout_seconds:
                kill_reason = 'controller-timeout'
                process.kill()
                break
            time.sleep(0.25)
        return_code = process.wait()
    elapsed = time.perf_counter() - started
    contention_rss_after = (
        None
        if arguments.observed_contention_pid is None
        else _windows_process_rss(arguments.observed_contention_pid)
    )

    controller_record = {
        **configuration,
        'configuration_sha256': configuration_sha256,
        'worker_command': command,
        'worker_return_code': return_code,
        'controller_elapsed_seconds': elapsed,
        'peak_worker_rss_bytes': peak_rss or None,
        'kill_reason': kill_reason,
        'host_contention': {
            'observed_pid': arguments.observed_contention_pid,
            'rss_bytes_before': contention_rss_before,
            'rss_bytes_after': contention_rss_after,
            'note': arguments.contention_note or None,
            'wall_time_is_clean_performance_datum': False,
        },
    }
    controller_sha256 = _write_json(
        EVIDENCE / 'controller.json', controller_record
    )
    attempt_path = EVIDENCE / 'attempt.json'
    if not attempt_path.exists():
        _write_json(
            attempt_path,
            {
                'schema': RUN_SCHEMA,
                'version': RUN_VERSION,
                'kind': 'attempt-result',
                'claim_scope': CLAIM_SCOPE,
                'formal_proof': False,
                'status': 'incomplete',
                'conclusion': (
                    'the controller stopped or lost the worker before a safe '
                    'result; 19-vs-20 remains open'
                ),
                'kill_reason': kill_reason,
                'worker_return_code': return_code,
                'controller_sha256': controller_sha256,
                'limits': _limits_record(arguments),
            },
        )

    manifest_entries = []
    for path in sorted(EVIDENCE.iterdir()):
        if path.is_file() and path.name != 'manifest.json':
            manifest_entries.append(
                {
                    'file': path.name,
                    'bytes': path.stat().st_size,
                    'sha256': _file_sha256(path),
                }
            )
    manifest = {
        'schema': 'waferqeq.evidence-manifest',
        'version': 1,
        'claim_scope': CLAIM_SCOPE,
        'entries': manifest_entries,
    }
    _write_json(EVIDENCE / 'manifest.json', manifest)
    attempt = json.loads(attempt_path.read_text(encoding='ascii'))
    print(
        json.dumps(
            {
                'status': attempt['status'],
                'evidence_directory': str(EVIDENCE),
                'worker_return_code': return_code,
                'kill_reason': kill_reason,
                'peak_worker_rss_bytes': peak_rss or None,
            },
            sort_keys=True,
        )
    )
    return 0 if attempt['status'] != 'soundness-error' else 3


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description='Bounded frozen-M4 fixed-tree H=19 MILP experiment'
    )
    parser.add_argument('--solve', action='store_true')
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument(
        '--budget-epochs',
        type=int,
        default=DEFAULT_BUDGET_EPOCHS,
    )
    parser.add_argument(
        '--time-limit-seconds',
        type=float,
        default=DEFAULT_TIME_LIMIT_SECONDS,
    )
    parser.add_argument(
        '--node-limit',
        type=int,
        default=DEFAULT_NODE_LIMIT,
    )
    parser.add_argument(
        '--memory-limit-bytes',
        type=int,
        default=DEFAULT_MEMORY_LIMIT_BYTES,
    )
    parser.add_argument(
        '--controller-timeout-seconds',
        type=float,
        default=DEFAULT_CONTROLLER_TIMEOUT_SECONDS,
    )
    parser.add_argument('--observed-contention-pid', type=int)
    parser.add_argument('--contention-note', default='')
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    if arguments.budget_epochs <= 0:
        raise SystemExit('--budget-epochs must be positive')
    if arguments.time_limit_seconds <= 0:
        raise SystemExit('--time-limit-seconds must be positive')
    if arguments.node_limit <= 0:
        raise SystemExit('--node-limit must be positive')
    if arguments.memory_limit_bytes <= 0:
        raise SystemExit('--memory-limit-bytes must be positive')
    if arguments.controller_timeout_seconds <= 0:
        raise SystemExit('--controller-timeout-seconds must be positive')
    return _worker(arguments) if arguments.worker else _controller(arguments)


if __name__ == '__main__':
    raise SystemExit(main())
