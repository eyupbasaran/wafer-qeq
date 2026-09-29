"""Validate all six saved captures and compare matched full-solver PE layouts.

Run the packaged copy so imported source/dependency identities remain bound.
No SDK runtime, compilation, network access or original-evidence edit occurs.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import tarfile

import numpy as np

import run_solve as driver
import reference_solve as ref

ROOT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_npz(path):
    with np.load(path, allow_pickle=False) as stream:
        return {key: stream[key].copy() for key in stream.files}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    evidence, output = args.evidence.resolve(), args.output.resolve()
    assert not output.exists(), 'No overwrite'
    retrieval = json.loads((evidence / 'retrieval_manifest.json').read_text())
    members = {entry['path']: entry for entry in retrieval['files']}
    assert len(members) == len(retrieval['files'])
    disk = {p.relative_to(evidence).as_posix() for p in evidence.rglob('*') if p.is_file()}
    assert disk == set(members) | {'retrieval_manifest.json'}
    for name, entry in members.items():
        p = evidence / name
        assert p.stat().st_size == entry['bytes'] and sha(p) == entry['sha256']
    archive = evidence.with_suffix('.tar.gz')
    with tarfile.open(archive, 'r:gz') as tar:
        paths = [member.name for member in tar.getmembers()]
        assert len(paths) == len(set(paths)) and set(paths) == disk
    completion = json.loads((evidence / 'completed.json').read_text())
    assert completion['status'] == 'two-one-update-and-four-full-captures-complete'
    assert not (evidence / 'failure.json').exists()
    package_record = driver.verify_new_package()
    assert sha(evidence / 'package_manifest.json') == package_record['package_manifest_sha256']
    for name in ('run_solve.py', 'reference_solve.py', 'run_campaign.py', 'reference.py', 'packing.py', 'run_probe.py'):
        assert sha(ROOT / name) == sha(evidence / name), name
    qualification = ROOT / 'probe_qualification'
    frozen = ref.load_frozen_inputs(qualification)
    builds = {}
    for layout in (ref.ONE_ROW, ref.THREE_ROWS):
        arm = f'r{layout.rows_per_pe}'
        post = json.loads((qualification / 'builds' / (arm + '-postload.json')).read_text())['postload_inventory']
        assert driver.inventory(evidence / 'builds' / arm) == post == driver.inventory(ROOT / 'builds' / arm)
        builds[arm] = driver.inventory_sha(post)
    one_step = driver.qualify_one_steps(evidence / 'captures/one_update', qualification, frozen, package_record)
    runs, full = {}, {}
    for stage, name, rows in (('one_update', 'r1', 1), ('one_update', 'r3', 3),
                             ('solve', '0-r1', 1), ('solve', '1-r3', 3),
                             ('solve', '2-r3', 3), ('solve', '3-r1', 1)):
        layout = {1: ref.ONE_ROW, 3: ref.THREE_ROWS}[rows]
        folder = evidence / 'captures' / ('one_update' if stage == 'one_update' else 'full') / name
        result = json.loads((folder / 'result.json').read_text())
        assert result['schema'] == 'qeq-multirow-solve-capture-v1' and result['status'] == 'validated'
        assert result['stage'] == stage and result['layout'] == asdict(layout)
        assert result['solver_settings'] == driver.solver_settings(stage)
        assert result['package_manifest_sha256'] == package_record['package_manifest_sha256']
        assert result['driver_sha256'] == package_record['driver_sha256']
        assert result['reference_solve_sha256'] == package_record['reference_solve_sha256']
        assert result['compiled_inventory_sha256'] == builds[f'r{rows}']
        assert result['input_hashes'] == frozen.input_hashes
        assert result['raw_sha256'] == sha(folder / 'raw.npz')
        assert result['input_echo_sha256'] == sha(folder / 'input_echo.npz')
        assert result['physical_endpoint'] is None and result['convergence_claim'] == (stage == 'solve')
        capture, echo = read_npz(folder / 'raw.npz'), read_npz(folder / 'input_echo.npz')
        for key in ('diag', 'row_length', 'columns', 'values', 'rhs'):
            driver.assert_bits(capture[key], frozen.inputs[key], key)
        oracle = ref.one_update_reference(frozen, layout) if stage == 'one_update' else ref.solve_reference(frozen, layout)
        science = (ref.validate_one_update if stage == 'one_update' else ref.validate_full)(
            capture, frozen, layout, input_echo=echo, oracle=oracle)
        timing = driver.validate_times(capture, layout)
        assert timing == result['timing_validation']
        runs[stage + '/' + name] = {'layout': asdict(layout), 'science': science, 'timing': timing,
            'raw_sha256': result['raw_sha256'], 'result_sha256': sha(folder / 'result.json')}
        if stage == 'solve':
            assert capture['stats'][0].tolist() == [46, 45, 46, 0, 0, 0, 6, 7]
            full[name] = capture
    repeats = {}
    timing_fields = {'time_words', 'time_ref', 'gather_time_words', 'gather_trace_words'}
    for arm, pair in (('r1', ('0-r1', '3-r1')), ('r3', ('1-r3', '2-r3'))):
        a, b = (full[name] for name in pair)
        assert set(a) == set(b)
        fields = {key: a[key].shape == b[key].shape and a[key].dtype == b[key].dtype
                   and a[key].tobytes() == b[key].tobytes() for key in a if key not in timing_fields}
        assert all(fields.values()), (arm, fields)
        ta, tb = (runs['solve/' + name]['timing'] for name in pair)
        assert ta == tb, 'Relative timing is not repeatable'
        repeats[arm] = {'all_non_timing_fields_bitwise_equal': True, 'fields_checked': sorted(fields),
                       'relative_timing_equal': True, 'cycles': [ta['whole_cycles'], tb['whole_cycles']]}
    r1, r3 = repeats['r1']['cycles'][0], repeats['r3']['cycles'][0]
    comparison = {'r1_cycles': r1, 'r3_cycles': r3, 'r3_minus_r1_cycles': r3-r1,
        'r3_cycle_reduction_percent_vs_r1': 100.0 * (r1-r3) / r1, 'r1_over_r3_speed_ratio': r1/r3,
        'same_full_settings': driver.solver_settings('solve'), 'same_update_and_refresh_counts': True,
        'bitwise_cross_geometry_charges_equal': full['0-r1']['q'].tobytes() == full['1-r3']['q'].tobytes(),
        'max_abs_cross_geometry_charge_difference': float(np.max(np.abs(full['0-r1']['q'].astype(np.float64)-full['1-r3']['q'].astype(np.float64)))),
        'scope': 'Time to the same requested solver tolerance and unchanged chemistry gates; different granularity and mesh topology.'}
    report = {'status': 'six-captures-validated', 'assessment': 'share-with-caveats',
        'package_manifest_sha256': package_record['package_manifest_sha256'],
        'evidence_archive_sha256': sha(archive), 'retrieved_files_verified': len(members),
        'one_step_qualification': one_step, 'runs': runs, 'repeatability': repeats,
        'comparison': comparison,
        'caveats': ['CHO105 frame zero, identity ordering, full-vector gather, simulator only.',
                    'Two repetitions per geometry do not establish a performance distribution.',
                    'R1/R3 changes PE count, work per PE, scalar arithmetic grouping and collective topology together.',
                    'Old 781717-cycle control uses a different source and tolerance; it is not the matched denominator.',
                    'No sparse halo, larger chemistry, physical hardware, energy or publication novelty claim.']}
    output.mkdir(exist_ok=False)
    with (output / 'analysis.json').open('x') as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
    print(json.dumps({'status': report['status'], 'comparison': comparison, 'repeatability': repeats,
        'archive_sha256': report['evidence_archive_sha256'], 'analysis_sha256': sha(output / 'analysis.json')}, indent=2))


if __name__ == '__main__':
    main()
