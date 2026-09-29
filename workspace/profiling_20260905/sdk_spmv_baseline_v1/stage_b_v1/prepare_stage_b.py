"""Preserve a fresh local source/oracle/protocol preparation; no remote launch."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import bounds_model
import candidate_source
from inputs import CASES, HERE, MASKS, load_inputs, require, sha
from native_harness import CALLS, SENTINEL
from numerics import build_oracle

SOURCE_NAMES = (
    'inputs.py', 'native_harness.py', 'timing.py', 'prepare_stage_b.py',
    'bounds_model.py', 'candidate_source.py', 'numerics.py',
    'test_inputs.py', 'test_native_harness.py', 'test_timing.py',
    'test_bounds_model.py', 'test_candidate_source.py', 'test_numerics.py',
    'test_prepare_stage_b.py', 'README.md', 'SOURCE_BOUNDS_REVIEW.md',
    'NUMERICAL_CONTRACT.md', 'HARNESS_REVIEW.md',
)


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode('utf-8')


def snapshots():
    result = {}
    for name in SOURCE_NAMES:
        path = HERE / name
        require(path.is_file() and not path.is_symlink(), 'Missing/linked source: ' + name)
        result[name] = path.read_bytes()
    return result


def prepare():
    bundle = load_inputs()
    candidate = candidate_source.generate_candidate()
    bounds = bounds_model.audit_actual()
    require(bounds['candidate_bounds_and_column_order_pass'], 'Candidate source model failed')
    require(bounds['candidate_block_branch_checks'] == 210, 'Wrong candidate model coverage')
    oracles = {label: build_oracle(bundle['h'], bundle['cases'][label]['p'], mask)
               for label, mask in zip(CASES, MASKS)}
    # These are historical input-domain/regression checks. No SDK output is
    # substituted into the oracle or used to determine its acceptance bound.
    historical = {label: oracle.validate_output(bundle['historical_arrays'][label + '_parent_ap'])
                  for label, oracle in oracles.items()}
    require(all(r['passed'] and r['device_gate_ready'] is False for r in historical.values()),
            'Historical conditional numerical regression failed')
    plan = {
        'schema': 'qeq-sdk-native-correctness-preparation-v1',
        'status': 'local-preparation-only-no-runtime-adapter-or-qualified-image',
        'source_identity': candidate['manifest']['identity'],
        'stage_a_report_sha256': bundle['stage_a_report_sha256'],
        'scalar_calls': [{'index': index, 'event': label, 'rhs': rhs,
                          'active': bool(bundle['cases'][label]['mask'] & (1 << rhs))}
                         for index, (label, rhs) in enumerate(CALLS)],
        'matrix_uploads_per_session': 1, 'runtime_sessions_proposed': 1,
        'one_time_y_sentinel_fp32': float(SENTINEL),
        'per_call_host_output_clear': False, 'automatic_or_within_sequence_retry': False,
        'numerical_stop_unit': 'Each two-RHS pair; malformed/nonfinite/echo failures stop immediately.',
        'bitwise_repeat_policy': 'Reported separately; both repeats must meet identical a-priori numerical bounds.',
        'timing_exports_read': False, 'timing_rpc_calls': False,
        'f_enable_tsc_once': True,
        'native_correctness_is_pcg_ready_integration': False,
        'compile_parameters_proposed': {'nrows': 105, 'ncols': 105, 'pcols': 15, 'prows': 7,
            'max_local_nnz': 105, 'max_local_nnz_cols': 7, 'max_local_nnz_rows': 15,
            'local_vec_sz': 1, 'local_out_vec_sz': 1, 'y_pad_start_row_idx': 15},
        'geometry_proposed': {'fabric_width': 22, 'fabric_height': 9, 'offset_x': 4, 'offset_y': 1,
                              'west_buffer_columns': 0, 'east_buffer_columns': 0},
        'open_execution_prerequisites': [
            'Implement reviewed simulator-only SDK adapter, single-session lifecycle, bounded timeout and exclusive raw persistence.',
            'Qualify exact compiler/architecture settings, derived source, image and complete resource footprint.',
            'Establish target FP32 arithmetic assumptions and bound-preserving source lowering.',
            'Perform native transfer/empty-block/repeated-call correctness qualification before any timing experiment.',
        ],
        'performance_result': None, 'device_executed': False, 'compiler_executed': False,
    }
    files = {'candidate-source/' + name: data for name, data in candidate['sources'].items()}
    files.update({
        'candidate-manifest.json': json_bytes(candidate['manifest']),
        'bounds-review.json': json_bytes(bounds),
        'numerical-oracles.json': json_bytes({label: oracle.report() for label, oracle in oracles.items()}),
        'historical-host-regression.json': json_bytes({'scope': 'Old ELL outputs only; no SDK execution or new solver.',
                                                       'cases': historical}),
        'harness-plan.json': json_bytes(plan),
    })
    summary = {'schema': 'qeq-sdk-stage-b-local-preparation-v1',
               'status': 'source-candidate-and-conditional-oracles-prepared',
               'source_model_block_branch_checks': 210, 'scalar_runtime_calls_executed': 0,
               'original_sdk_preserved': True, 'candidate_is_unmodified_sdk': False,
               'compiler_executed': False, 'sdk_imported': False, 'vm_contacted': False,
               'performance_result': None, 'runtime_gate_ready': False,
               'next_step': 'Reviewed simulator adapter and bounded compile/transfer/numerical qualification; no timing campaign yet.'}
    return files, summary


def write_preparation(output):
    output = Path(output).absolute()
    if output.exists() or output.is_symlink():
        raise FileExistsError('Stage-B namespace already exists: ' + str(output))
    require(output.parent.is_dir(), 'Output parent must already exist')
    before = snapshots()
    files, summary = prepare()
    require(snapshots() == before, 'Stage-B source changed during preparation')
    files.update({'sources/' + name: data for name, data in before.items()})
    summary['files'] = {name: {'bytes': len(data), 'sha256': sha(data)} for name, data in sorted(files.items())}
    output.mkdir(exist_ok=False)
    for name, data in files.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream: stream.write(data)
        require(path.read_bytes() == data, 'Written bytes differ: ' + name)
    data = json_bytes(summary)
    with (output / 'preparation.json').open('xb') as stream: stream.write(data)
    require((output / 'preparation.json').read_bytes() == data, 'Written preparation report differs')
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = write_preparation(args.output)
    print(json.dumps({key: report[key] for key in ('status', 'source_model_block_branch_checks',
                     'scalar_runtime_calls_executed', 'performance_result', 'runtime_gate_ready')}, indent=2))
