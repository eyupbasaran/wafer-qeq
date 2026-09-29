"""Revalidate retrieved profile evidence locally without importing the SDK.

Run the packaged copy. Every scientific comparison is reconstructed from raw
arrays; the instrumented timings are subject to the predeclared overhead gates.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path, PurePosixPath
import tarfile
import sys

import numpy as np
import run_spmv_profile as driver

ROOT = Path(__file__).resolve().parent
RUNS = ('0-r1-off', '1-r3-off', '2-r3-on', '3-r1-on',
        '4-r1-on', '5-r3-on', '6-r3-off', '7-r1-off')
ARMS = ('r1-off', 'r3-off', 'r3-on', 'r1-on')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text())


def verify_retrieval(evidence):
    record = read_json(evidence / 'retrieval_manifest.json')
    entries = {}
    for entry in record['files']:
        name, path = entry['path'], PurePosixPath(entry['path'])
        assert name and not path.is_absolute() and '..' not in path.parts
        assert '\\' not in name and ':' not in name and path.as_posix() == name
        assert name not in entries
        file = evidence.joinpath(*path.parts)
        assert not any(evidence.joinpath(*path.parts[:i]).is_symlink()
                       for i in range(1, len(path.parts) + 1))
        assert file.is_file() and file.stat().st_size == entry['bytes']
        assert sha(file) == entry['sha256'], name
        entries[name] = entry
    disk = {p.relative_to(evidence).as_posix() for p in evidence.rglob('*') if p.is_file()}
    assert disk == set(entries) | {'retrieval_manifest.json'}
    archive = evidence.with_suffix('.tar.gz')
    with tarfile.open(archive, 'r:gz') as tar:
        seen = set()
        for member in tar.getmembers():
            assert member.isfile() and member.name not in seen and member.name in disk
            seen.add(member.name)
            data = tar.extractfile(member).read()
            assert len(data) == (evidence / member.name).stat().st_size
            assert hashlib.sha256(data).hexdigest() == sha(evidence / member.name)
        assert seen == disk
    return {'files_verified': len(entries), 'archive_sha256': sha(archive),
            'retrieval_manifest_sha256': sha(evidence / 'retrieval_manifest.json')}


def verify_build(evidence, arm, package, memory):
    rows, mode = int(arm[1]), arm.split('-')[1]
    layout = driver.ONE_ROW if rows == 1 else driver.THREE_ROWS
    build = evidence / 'builds' / arm
    path = evidence / 'builds' / (arm + '-qualification.json')
    record = read_json(path)
    assert record['schema'] == 'qeq-multirow-spmv-profile-build-v1' and record['arm'] == arm
    assert record['package_manifest_sha256'] == package['package_manifest_sha256']
    assert record['source_sha256'] == {name: sha(ROOT / 'generated' / name) for name in driver.SOURCE_NAMES}
    params = read_json(build / 'out.json')['params']
    expected = {'width': layout.width, 'height': layout.height, 'N': 105,
                'ROWS_PER_PE': rows, 'MAX_DEGREE': 66, 'REDUCE_COLOR_ID': 8,
                'REPLACE_INTERVAL': 8, 'MAX_GATHER_RECORDS': 128,
                'ENABLE_PROFILE': int(mode == 'on')}
    assert params == record['params'] and set(params) == set(expected)
    assert all(int(params[key]) == value for key, value in expected.items())
    preload = record['preload_inventory']
    assert not (driver.GENERATED_FILES & preload.keys())
    support = {}
    for name in driver.GENERATED_FILES:
        file = ROOT / 'parent_evidence/builds' / f'r{rows}' / name
        support[name] = {'bytes': file.stat().st_size, 'sha256': sha(file)}
    post = driver.materialization_record(preload, driver.inventory(build), support)
    assert post == read_json(evidence / 'builds' / (arm + '-postload.json'))
    paths = sorted((build / 'bin').glob('*.elf'))
    assert len(paths) == layout.npe == record['physical_pes']
    parsed = []
    for file in paths:
        items = memory.sections(file)
        assert items
        allocated = sorted((x['address'], x['address'] + x['bytes']) for x in items if x['bytes'])
        assert all(0 <= start < end <= 48 * 1024 for start, end in allocated)
        assert all(a[1] <= b[0] for a, b in zip(allocated, allocated[1:]))
        parsed.append({'file': file.name, 'sections': items,
                       'low_memory_high_water_bytes': max(x['address'] + x['bytes'] for x in items)})
    assert parsed == record['per_pe_memory']
    assert max(x['low_memory_high_water_bytes'] for x in parsed) == record['max_low_memory_high_water_bytes']
    return {'qualification_sha256': sha(path), 'params': params, 'postload': post,
            'preload_inventory_sha256': driver.inventory_sha(preload),
            'postload_inventory_sha256': driver.inventory_sha(post['postload_inventory']),
            'max_low_memory_high_water_bytes': record['max_low_memory_high_water_bytes']}


def verify_commands(evidence, remote_root):
    labels = ['compile-' + arm for arm in ARMS] + ['capture-' + name for name in RUNS]
    assert {p.stem for p in (evidence / 'logs').glob('*.json')} == set(labels)
    sdk = '/home/ubuntu/software/cerebras/sdk/cs_sdk/'
    for label in labels:
        record = read_json(evidence / 'logs' / (label + '.json'))
        assert record['label'] == label and record['exit_code'] == 0
        assert record['automatic_retry'] is False and 'error' not in record
        assert record['log_sha256'] == sha(evidence / 'logs' / (label + '.log'))
        if label.startswith('capture-'):
            name = label.removeprefix('capture-')
            _, geometry, mode = name.split('-')
            arm, rows = geometry + '-' + mode, int(geometry[1:])
            expected = [sdk + 'cs_python', remote_root + '/run_spmv_profile.py',
                        '--compiled', remote_root + '/builds/' + arm,
                        '--output', remote_root + '/captures/' + name,
                        '--rows-per-pe', str(rows), '--profile', mode]
        else:
            arm = label.removeprefix('compile-')
            rows, mode = int(arm[1]), arm.split('-')[1]
            layout = driver.ONE_ROW if rows == 1 else driver.THREE_ROWS
            params = (f'width:{layout.width},height:{layout.height},N:105,ROWS_PER_PE:{rows},'
                      'MAX_DEGREE:66,REDUCE_COLOR_ID:8,REPLACE_INTERVAL:8,MAX_GATHER_RECORDS:128,'
                      f'ENABLE_PROFILE:{int(mode == "on")}')
            expected = [sdk + 'cslc', './layout_spmv_profile.csl', '--arch=wse3',
                        f'--fabric-dims={layout.width+7},{layout.height+2}', '--fabric-offsets=4,1',
                        '--params=' + params, '--memcpy', '--channels=1', '--width-west-buf=0',
                        '--width-east-buf=0', '-o', remote_root + '/builds/' + arm, '--out-routes']
        assert record['command'] == expected, label


def main():
    if sys.flags.optimize:
        raise RuntimeError('Qualification requires Python assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    evidence, output = args.evidence.resolve(strict=True), args.output.resolve()
    assert not output.exists(), 'No overwrite'
    assert evidence not in output.parents and ROOT not in output.parents
    retrieval = verify_retrieval(evidence)
    package, analysis, memory = driver.verify_package()
    manifest = read_json(ROOT / 'package_manifest.json')
    assert sha(evidence / 'package_manifest.json') == package['package_manifest_sha256']
    # Only copied source/generated files appear in both trees; parent evidence
    # stays authenticated in the local package and is not retrieved twice.
    for entry in manifest['files']:
        name = entry['path']
        if name.startswith(('parent_qualification/', 'parent_evidence/', 'parent_analysis/')):
            continue
        assert sha(evidence / name) == entry['sha256'], name
    assert manifest['runs'] == list(RUNS) and manifest['build_arms'] == list(ARMS)
    completed = read_json(evidence / 'completed.json')
    assert completed['status'] == 'four-builds-eight-spmv-profile-captures-complete'
    assert completed['physical_endpoint'] is None and completed['automatic_retry'] is False
    assert [item['name'] for item in completed['runs']] == list(RUNS)
    assert not (evidence / 'failure.json').exists()
    verify_commands(evidence, manifest['remote_root'])
    frozen = driver.numerics.load_frozen_inputs(driver.PARENT / 'probe_qualification')
    anchors, oracles, parents = {}, {}, {}
    for layout in (driver.ONE_ROW, driver.THREE_ROWS):
        rows = layout.rows_per_pe
        oracles[rows], _ = driver.base.host_preflight(frozen, layout, 'solve', output=None)
        anchors[rows], _ = driver.qualify_anchor(frozen, layout, oracles[rows])
        names = ('0-r1', '3-r1') if rows == 1 else ('1-r3', '2-r3')
        parents[f'r{rows}'] = []
        for name in names:
            folder = ROOT / 'parent_evidence/captures/full' / name
            raw, echo = driver.read_npz(folder / 'raw.npz'), driver.read_npz(folder / 'input_echo.npz')
            driver.compare_science(raw, anchors[rows])
            driver.numerics.validate_full(raw, frozen, layout, input_echo=echo, oracle=oracles[rows])
            timing = driver.base.validate_times(raw, layout)
            assert timing == read_json(folder / 'result.json')['timing_validation']
            parents[f'r{rows}'].append(timing['whole_cycles'])
    builds = {arm: verify_build(evidence, arm, package, memory) for arm in ARMS}
    runs, profiles, raw_arrays, profile_arrays = {}, {}, {}, {}
    for ledger in completed['runs']:
        name = ledger['name']
        _, geometry, mode = name.split('-')
        rows, arm = int(geometry[1:]), geometry + '-' + mode
        layout, build = (driver.ONE_ROW if rows == 1 else driver.THREE_ROWS), builds[arm]
        folder = evidence / 'captures' / name
        result = read_json(folder / 'result.json')
        assert result['schema'] == 'qeq-multirow-spmv-profile-capture-v1' and result['status'] == 'validated'
        assert result['stage'] == 'solve' and result['solve_path'] == 'control'
        assert result['arm'] == ledger['arm'] == arm and result['profile'] == mode
        assert result['layout'] == asdict(layout) and result['solver_settings'] == driver.base.solver_settings('solve')
        assert result['physical_endpoint'] is None and result['automatic_retry'] is False
        assert result['convergence_claim'] is True and result['input_hashes'] == frozen.input_hashes
        for key, value in package.items():
            if key != 'status':
                assert result[key] == value, key
        assert result['compiled_params'] == build['params']
        assert result['compiled_inventory_sha256'] == build['postload_inventory_sha256']
        assert result['preload_inventory_sha256'] == build['preload_inventory_sha256']
        assert result['qualification']['qualification_sha256'] == build['qualification_sha256']
        assert read_json(folder / 'postload.json') == build['postload']
        for field, filename in (('raw_sha256', 'raw.npz'), ('profile_sha256', 'profile.npz'),
                                ('input_echo_sha256', 'input_echo.npz'), ('postload_sha256', 'postload.json')):
            assert result[field] == sha(folder / filename)
            if field in ledger:
                assert ledger[field] == result[field]
        assert ledger['result_sha256'] == sha(folder / 'result.json')
        raw = driver.read_npz(folder / 'raw.npz')
        echo, prof = driver.read_npz(folder / 'input_echo.npz'), driver.read_npz(folder / 'profile.npz')
        parity = driver.compare_science(raw, anchors[rows])
        assert parity == result['parent_science_parity']
        science = driver.numerics.validate_full(raw, frozen, layout, input_echo=echo, oracle=oracles[rows])
        timing = driver.base.validate_times(raw, layout)
        assert timing == result['timing_validation']
        profiles[name] = analysis.validate_profile(prof, raw, layout, mode == 'on')
        assert profiles[name] == result['profile_validation']
        runs[name] = {'science': science, 'timing': timing, 'parent_science_parity': parity,
                      'profile': profiles[name], 'raw_sha256': result['raw_sha256'],
                      'profile_sha256': result['profile_sha256'], 'result_sha256': sha(folder / 'result.json')}
        raw_arrays[name], profile_arrays[name] = raw, prof
    repeats = {}
    for arm in ARMS:
        names = [name for name in RUNS if name.endswith('-' + arm)]
        assert len(names) == 2
        a, b = names
        driver.compare_science(raw_arrays[a], raw_arrays[b])
        assert runs[a]['timing'] == runs[b]['timing']
        # Absolute raw trace origins may differ; validated normalized traces
        # must repeat. The fixed profiling metadata itself must match bitwise.
        for key in driver.PROFILE_FIELDS.keys() - {'spmv_trace_words'}:
            driver.assert_bits(profile_arrays[a][key], profile_arrays[b][key], 'repeat ' + arm + '/' + key)
        repeats[arm] = {'captures': names, 'all_22_science_fields_bitwise_equal': True,
                        'profile_metadata_bitwise_equal': True,
                        'normalized_timings_and_profiles_equal': profiles[a] == profiles[b]}
    comparison = analysis.compare_arms(profiles, parents)
    report = {'schema': 'qeq-multirow-raw-spmv-local-revalidation-v2', 'status': 'eight-captures-validated',
        'assessment': comparison['assessment'], 'package': package, 'retrieval': retrieval,
        'builds': {arm: {k: v for k, v in build.items() if k != 'postload'} for arm, build in builds.items()},
        'parent_cycles': parents, 'runs': runs, 'repeatability': repeats, 'comparison': comparison,
        'caveats': [
            'CHO105 frame zero, identity ownership, full-vector gather, simulator only.',
            'Both R1 and R3 are measured; they differ in local row count, PE count, mesh and FP32 grouping.',
            'Two repetitions per arm do not establish a performance distribution.',
            'The synchronous local SpMV region includes timestamp boundary overhead; the remainder is not communication alone.',
            'Category maxima must not be added. Latest-finishing PE accounting is not a causal critical path.',
            'Attribution is limited when any predeclared overhead gate fails.',
            'No larger-system, sparse-halo, physical-hardware or publication-novelty claim.']}
    output.mkdir(exist_ok=False)
    with (output / 'analysis.json').open('x') as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
    print(json.dumps({'status': report['status'], 'assessment': report['assessment'],
                     'comparison': comparison, 'analysis_sha256': sha(output / 'analysis.json')}, indent=2))


if __name__ == '__main__':
    main()
