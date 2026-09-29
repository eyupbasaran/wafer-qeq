"""Revalidate the two-image, four-capture R3 unroll comparison locally.

Run the packaged copy. No SDK import, compiler, or device execution occurs here.
Scientific and timing checks are separate from the original-baseline drift gate.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path, PurePosixPath
import tarfile

ROOT = Path(__file__).resolve().parent
RUNS = ('0-r3-control', '1-r3-unroll2', '2-r3-unroll2', '3-r3-control')
ARMS = ('r3-control', 'r3-unroll2')
PARENT_CYCLES = (988488, 988488)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text())


def _positive_cycles(value):
    assert type(value) is int and 0 < value < 2**31, 'Invalid whole cycle count'
    return value


def compare_arms(captures, parent_cycles):
    """Compare already validated normalized timing reports, without I/O.

    The caller separately authenticates all 26 core fields and checks bitwise
    scientific parity. Dictionary equality here includes every normalized timing
    field, not merely the whole-solve cycle count. No minimum gain is selected.
    """
    assert isinstance(captures, dict) and set(captures) == set(RUNS)
    assert isinstance(parent_cycles, (list, tuple)) and len(parent_cycles) == 2
    assert tuple(_positive_cycles(x) for x in parent_cycles) == PARENT_CYCLES
    for name in RUNS:
        timing = captures[name]
        assert isinstance(timing, dict) and timing['status'] == 'validated'
        assert type(timing['physical_pes']) is int and timing['physical_pes'] == 35
        _positive_cycles(timing['whole_cycles'])
    repeats = {}
    for arm in ARMS:
        names = [name for name in RUNS if name.endswith('-' + arm)]
        assert len(names) == 2
        a, b = (captures[name] for name in names)
        assert a == b, 'Normalized timing did not repeat: ' + arm
        repeats[arm] = {'captures': names, 'cycles': [a['whole_cycles'], b['whole_cycles']],
                        'normalized_timing_equal': True}
    control = captures['0-r3-control']['whole_cycles']
    candidate = captures['1-r3-unroll2']['whole_cycles']
    original = parent_cycles[0]
    drift_ok = abs(control - original) * 100 <= original
    delta = candidate - control
    return {
        'schema': 'qeq-multirow-unroll2-comparison-v1', 'status': 'validated',
        'assessment': 'share-with-caveats', 'run_order': list(RUNS),
        'parent_cycles': list(parent_cycles), 'repetitions': repeats,
        'control_original_gate': {
            'absolute_percent_limit': 1, 'passed': drift_ok,
            'arithmetic': 'abs(control-original)*100 <= original',
            'original_cycles': original, 'control_cycles': control,
            'control_minus_original_cycles': control - original,
            'control_minus_original_percent': 100.0 * (control - original) / original,
            'interpretation': ('fresh-control-consistent-with-original' if drift_ok
                               else 'original-baseline-interpretation-limited'),
        },
        'paired_comparison': {
            'control_cycles': control, 'unroll2_cycles': candidate,
            'unroll2_minus_control_cycles': delta,
            'unroll2_minus_control_percent': 100.0 * delta / control,
            'latency_reduction_percent': 100.0 * (control - candidate) / control,
            'speedup_control_over_unroll2': control / candidate,
            'direction': 'faster' if delta < 0 else 'slower' if delta > 0 else 'equal',
            'scope': 'Direct fresh-control versus unroll2 whole-solve simulator comparison.',
        },
        'caveats': [
            'CHO105 frame zero, R3 identity ownership, 35 PEs and full-vector gather only.',
            'Both variants must pass the same 22-field bitwise science and full chemistry gates.',
            'Two exact repeats check determinism and do not estimate a performance distribution.',
            'The original-baseline drift gate is pragmatic, not a proof of absence of timing bias.',
            'Drift beyond 1% limits claims against the original; the fresh paired comparison remains descriptive.',
            'No new phase profiling, R1 attribution, larger-system, physical-hardware, or novelty claim.',
        ],
    }


def verify_retrieval(evidence):
    record = read_json(evidence / 'retrieval_manifest.json')
    entries = {}
    for entry in record['files']:
        name, path = entry['path'], PurePosixPath(entry['path'])
        assert name and not path.is_absolute() and '..' not in path.parts
        assert '\\' not in name and ':' not in name and path.as_posix() == name
        assert name != 'retrieval_manifest.json' and name not in entries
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


def verify_build(evidence, arm, package, memory, driver):
    assert arm in ARMS
    variant = arm.split('-')[1]
    layout = driver.THREE_ROWS
    build = evidence / 'builds' / arm
    path = evidence / 'builds' / (arm + '-qualification.json')
    record = read_json(path)
    assert record['schema'] == 'qeq-multirow-unroll2-build-v1' and record['arm'] == arm
    assert record['package_manifest_sha256'] == package['package_manifest_sha256']
    assert record['source_sha256'] == {name: sha(ROOT / 'generated' / name) for name in driver.SOURCE_NAMES}
    params = read_json(build / 'out.json')['params']
    expected = {'width': 7, 'height': 5, 'N': 105, 'ROWS_PER_PE': 3,
                'MAX_DEGREE': 66, 'REDUCE_COLOR_ID': 8, 'REPLACE_INTERVAL': 8,
                'MAX_GATHER_RECORDS': 128, 'UNROLL2': int(variant == 'unroll2')}
    assert params == record['params'] and set(params) == set(expected)
    assert all(int(params[key]) == value for key, value in expected.items())
    preload = record['preload_inventory']
    assert not (driver.GENERATED_FILES & preload.keys())
    support = {}
    for name in driver.GENERATED_FILES:
        file = ROOT / 'parent_evidence/builds/r3' / name
        support[name] = {'bytes': file.stat().st_size, 'sha256': sha(file)}
    post = driver.materialization_record(preload, driver.inventory(build), support)
    assert post == read_json(evidence / 'builds' / (arm + '-postload.json'))
    paths = sorted((build / 'bin').glob('*.elf'))
    assert len(paths) == layout.npe == record['physical_pes'] == 35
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


def expected_command(label, remote_root):
    sdk = '/home/ubuntu/software/cerebras/sdk/cs_sdk/'
    if label.startswith('capture-'):
        name = label.removeprefix('capture-')
        assert name in RUNS
        _, geometry, variant = name.split('-')
        return [sdk + 'cs_python', remote_root + '/run_unroll2.py',
                '--compiled', remote_root + '/builds/' + geometry + '-' + variant,
                '--output', remote_root + '/captures/' + name,
                '--rows-per-pe', '3', '--variant', variant]
    assert label.startswith('compile-')
    arm = label.removeprefix('compile-')
    assert arm in ARMS
    params = ('width:7,height:5,N:105,ROWS_PER_PE:3,MAX_DEGREE:66,REDUCE_COLOR_ID:8,'
              'REPLACE_INTERVAL:8,MAX_GATHER_RECORDS:128,'
              'UNROLL2:' + str(int(arm == 'r3-unroll2')))
    return [sdk + 'cslc', './layout_unroll2.csl', '--arch=wse3', '--fabric-dims=14,7',
            '--fabric-offsets=4,1', '--params=' + params, '--memcpy', '--channels=1',
            '--width-west-buf=0', '--width-east-buf=0', '-o',
            remote_root + '/builds/' + arm, '--out-routes']


def verify_commands(evidence, remote_root):
    labels = ['compile-' + arm for arm in ARMS] + ['capture-' + name for name in RUNS]
    assert {p.stem for p in (evidence / 'logs').glob('*.json')} == set(labels)
    for label in labels:
        record = read_json(evidence / 'logs' / (label + '.json'))
        assert record['label'] == label and record['exit_code'] == 0
        assert record['automatic_retry'] is False and 'error' not in record
        assert record['log_sha256'] == sha(evidence / 'logs' / (label + '.log'))
        assert record['command'] == expected_command(label, remote_root), label


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    evidence, output = args.evidence.resolve(strict=True), args.output.resolve()
    assert not output.exists(), 'No overwrite'
    assert evidence not in output.parents and ROOT not in output.parents
    retrieval = verify_retrieval(evidence)
    # This driver imports host-only dependencies; its SDK import is confined to
    # its explicit device-capture function, which this analyzer never calls.
    import run_unroll2 as driver
    package, memory = driver.verify_package()
    manifest = read_json(ROOT / 'package_manifest.json')
    assert manifest['schema'] == 'qeq-multirow-unroll2-package-v1'
    assert sha(evidence / 'package_manifest.json') == package['package_manifest_sha256']
    for entry in manifest['files']:
        name = entry['path']
        if name.startswith(('parent_qualification/', 'parent_evidence/', 'parent_analysis/')):
            continue
        assert sha(evidence / name) == entry['sha256'], name
    assert manifest['runs'] == list(RUNS) and manifest['build_arms'] == list(ARMS)
    completed = read_json(evidence / 'completed.json')
    assert completed['status'] == 'two-builds-four-unroll2-captures-complete'
    assert completed['physical_endpoint'] is None and completed['automatic_retry'] is False
    assert [item['name'] for item in completed['runs']] == list(RUNS)
    assert not (evidence / 'failure.json').exists()
    verify_commands(evidence, manifest['remote_root'])
    frozen = driver.numerics.load_frozen_inputs(driver.PARENT / 'probe_qualification')
    layout = driver.THREE_ROWS
    oracle, _ = driver.base.host_preflight(frozen, layout, 'solve', output=None)
    anchor, _ = driver.qualify_anchor(frozen, layout, oracle)
    parents = []
    for name in ('1-r3', '2-r3'):
        folder = ROOT / 'parent_evidence/captures/full' / name
        raw, echo = driver.read_npz(folder / 'raw.npz'), driver.read_npz(folder / 'input_echo.npz')
        driver.compare_science(raw, anchor)
        driver.numerics.validate_full(raw, frozen, layout, input_echo=echo, oracle=oracle)
        timing = driver.base.validate_times(raw, layout)
        assert timing == read_json(folder / 'result.json')['timing_validation']
        parents.append(timing['whole_cycles'])
    assert tuple(parents) == PARENT_CYCLES
    builds = {arm: verify_build(evidence, arm, package, memory, driver) for arm in ARMS}
    runs, timings, raw_arrays = {}, {}, {}
    for ledger in completed['runs']:
        name = ledger['name']
        _, geometry, variant = name.split('-')
        arm = geometry + '-' + variant
        build = builds[arm]
        folder = evidence / 'captures' / name
        assert not (folder / 'profile.npz').exists()
        result = read_json(folder / 'result.json')
        assert result['schema'] == 'qeq-multirow-unroll2-capture-v1' and result['status'] == 'validated'
        assert result['stage'] == 'solve' and result['solve_path'] == 'control'
        assert result['arm'] == ledger['arm'] == arm and result['variant'] == variant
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
        for field, filename in (('raw_sha256', 'raw.npz'), ('input_echo_sha256', 'input_echo.npz'),
                                ('postload_sha256', 'postload.json')):
            assert result[field] == sha(folder / filename)
            if field in ledger:
                assert ledger[field] == result[field]
        assert ledger['result_sha256'] == sha(folder / 'result.json')
        raw, echo = driver.read_npz(folder / 'raw.npz'), driver.read_npz(folder / 'input_echo.npz')
        parity = driver.compare_science(raw, anchor)
        assert parity == result['parent_science_parity']
        science = driver.numerics.validate_full(raw, frozen, layout, input_echo=echo, oracle=oracle)
        assert science == result['science_validation']
        timing = driver.base.validate_times(raw, layout)
        assert timing == result['timing_validation']
        assert science['dynamic_stats'] == [46, 45, 46, 0, 0, 0, 6, 7]
        runs[name] = {'science': science, 'timing': timing, 'parent_science_parity': parity,
                      'raw_sha256': result['raw_sha256'], 'result_sha256': sha(folder / 'result.json')}
        raw_arrays[name], timings[name] = raw, timing
    repeats = {}
    for arm in ARMS:
        names = [name for name in RUNS if name.endswith('-' + arm)]
        a, b = names
        driver.compare_science(raw_arrays[a], raw_arrays[b])
        assert runs[a]['timing'] == runs[b]['timing']
        repeats[arm] = {'captures': names, 'all_22_science_fields_bitwise_equal': True,
                        'normalized_timings_equal': True,
                        'raw_npz_sha256_equal': runs[a]['raw_sha256'] == runs[b]['raw_sha256']}
    comparison = compare_arms(timings, parents)
    report = {'schema': 'qeq-multirow-unroll2-local-revalidation-v1', 'status': 'four-captures-validated',
        'assessment': comparison['assessment'], 'package': package, 'retrieval': retrieval,
        'builds': {arm: {k: v for k, v in build.items() if k != 'postload'} for arm, build in builds.items()},
        'parent_cycles': {'r3': parents}, 'runs': runs, 'repeatability': repeats,
        'comparison': comparison, 'caveats': comparison['caveats']}
    output.mkdir(exist_ok=False)
    with (output / 'analysis.json').open('x') as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
    print(json.dumps({'status': report['status'], 'assessment': report['assessment'],
                     'comparison': comparison, 'analysis_sha256': sha(output / 'analysis.json')}, indent=2))


if __name__ == '__main__':
    main()
