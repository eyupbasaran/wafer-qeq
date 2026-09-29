"""Four raw-SpMV builds and eight matched R1/R3 full-solve captures."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import signal
import sys
import time

from memory_inspection import sections

ROOT = Path(__file__).resolve().parent
SDK = Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
ARMS = (('r1-off', 1, 15, 7, 0), ('r3-off', 3, 7, 5, 0),
        ('r3-on', 3, 7, 5, 1), ('r1-on', 1, 15, 7, 1))
RUNS = ('0-r1-off', '1-r3-off', '2-r3-on', '3-r1-on',
        '4-r1-on', '5-r3-on', '6-r3-off', '7-r1-off')
SETTINGS = {'rtol': 5e-6, 'atol': 1e-7, 'max_iterations': 128,
            'replace_interval': 8, 'total_charge': 0.0}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, sort_keys=True)


def inventory(root):
    assert root.is_dir() and not root.is_symlink()
    paths = sorted(root.rglob('*'))
    assert not any(p.is_symlink() for p in paths)
    return {p.relative_to(root).as_posix(): {'bytes': p.stat().st_size, 'sha256': sha(p)}
            for p in paths if p.is_file()}


def command(label, argv, cwd):
    log = ROOT / 'logs' / (label + '.log')
    record = {'label': label, 'command': argv, 'automatic_retry': False}
    print(json.dumps({'event': 'start', **record}), flush=True)
    start = time.monotonic()
    try:
        with log.open('xb') as stream:
            process = subprocess.Popen(argv, cwd=cwd, stdin=subprocess.DEVNULL,
                stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
            record['pid'] = process.pid
            try:
                result = process.wait(timeout=900)
            except subprocess.TimeoutExpired:
                record['timeout_seconds'] = 900
                # Only the dedicated process group created for this command.
                try: os.killpg(process.pid, signal.SIGTERM)
                except ProcessLookupError: pass
                try: process.wait(timeout=10)
                except subprocess.TimeoutExpired: pass
                # The direct child can exit while its SDK descendants remain.
                try: os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError: pass
                process.wait(timeout=10)
                raise
        record['exit_code'] = result
        if result:
            raise RuntimeError(f'{label} exited {result}')
    except Exception as error:
        record['error'] = repr(error)
        raise
    finally:
        record['wall_seconds'] = time.monotonic() - start
        record['log_sha256'] = sha(log)
        write_json(ROOT / 'logs' / (label + '.json'), record)
        print(json.dumps(record), flush=True)


def main():
    if sys.flags.optimize:
        raise RuntimeError('Qualification requires Python assertions enabled')
    manifest = json.loads((ROOT / 'package_manifest.json').read_text())
    assert manifest['schema'] == 'qeq-multirow-spmv-profile-package-v1'
    assert manifest['runs'] == list(RUNS) and manifest['full_settings'] == SETTINGS
    assert manifest['build_arms'] == [arm[0] for arm in ARMS]
    for entry in manifest['files']:
        path = ROOT / entry['path']
        assert path.is_file() and not path.is_symlink()
        assert path.stat().st_size == entry['bytes'] and sha(path) == entry['sha256'], entry['path']
    assert sha(SDK / 'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif') == manifest['sdk_image_sha256']
    for name in ('logs', 'tmp', 'builds', 'captures'):
        (ROOT / name).mkdir(exist_ok=False)
    os.environ.update({'TMPDIR': str(ROOT / 'tmp'), 'APPTAINER_BINDPATH': f'{ROOT}:{ROOT}',
        'SINGULARITY_BINDPATH': f'{ROOT}:{ROOT}', 'PYTHONDONTWRITEBYTECODE': '1',
        'OPENBLAS_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1', 'PYTHONOPTIMIZE': '0',
        'PATH': str(SDK) + ':' + os.environ['PATH']})
    write_json(ROOT / 'preflight.json', {'status': 'package-sdk-verified',
        'package_manifest_sha256': sha(ROOT / 'package_manifest.json'),
        'physical_endpoint': None, 'full_settings': SETTINGS, 'scheduled_builds': 4, 'scheduled_captures': 8})
    builds = {}
    for arm, rows, width, height, enabled in ARMS:
        build = ROOT / 'builds' / arm
        params = (f'width:{width},height:{height},N:105,ROWS_PER_PE:{rows},MAX_DEGREE:66,'
                  f'REDUCE_COLOR_ID:8,REPLACE_INTERVAL:8,MAX_GATHER_RECORDS:128,ENABLE_PROFILE:{enabled}')
        argv = [str(SDK / 'cslc'), './layout_spmv_profile.csl', '--arch=wse3',
                f'--fabric-dims={width+7},{height+2}', '--fabric-offsets=4,1', '--params=' + params,
                '--memcpy', '--channels=1', '--width-west-buf=0', '--width-east-buf=0',
                '-o', str(build), '--out-routes']
        command('compile-' + arm, argv, ROOT / 'generated')
        files = inventory(build)
        paths = sorted((build / 'bin').glob('*.elf'))
        assert len(paths) == width*height
        memory = []
        for path in paths:
            items = sections(path)
            assert items
            allocated = sorted((x['address'], x['address'] + x['bytes']) for x in items if x['bytes'])
            assert all(left[1] <= right[0] for left, right in zip(allocated, allocated[1:])), path
            memory.append({'file': path.name, 'sections': items,
                           'low_memory_high_water_bytes': max(x['address'] + x['bytes'] for x in items)})
        builds[arm] = {'schema': 'qeq-multirow-spmv-profile-build-v1', 'arm': arm,
            'params': json.loads((build / 'out.json').read_text())['params'],
            'preload_inventory': files, 'physical_pes': width*height, 'per_pe_memory': memory,
            'max_low_memory_high_water_bytes': max(x['low_memory_high_water_bytes'] for x in memory),
            'package_manifest_sha256': sha(ROOT / 'package_manifest.json'),
            'source_sha256': {name: sha(ROOT / 'generated' / name) for name in
                             ('pe_spmv_profile.csl', 'layout_spmv_profile.csl', 'spmv_profile_schema.json')},
            'memory_caveat': 'Allocated low-address ELF sections; not a stack bound or physical qualification.'}
        write_json(ROOT / 'builds' / (arm + '-qualification.json'), builds[arm])
    write_json(ROOT / 'experiment_builds.json', builds)
    results = []
    for name in RUNS:
        _, geometry, mode = name.split('-')
        arm, rows = geometry + '-' + mode, int(geometry[1:])
        if mode == 'on':
            for off in ('0-r1-off', '1-r3-off'):
                prior = ROOT / 'captures' / off
                record = json.loads((prior / 'result.json').read_text())
                assert record['status'] == 'validated'
                assert record['raw_sha256'] == sha(prior / 'raw.npz')
        expected_path = ROOT / 'builds' / (arm + '-postload.json')
        expected = (json.loads(expected_path.read_text())['postload_inventory'] if expected_path.is_file()
                    else builds[arm]['preload_inventory'])
        assert inventory(ROOT / 'builds' / arm) == expected
        folder = ROOT / 'captures' / name
        argv = [str(SDK / 'cs_python'), str(ROOT / 'run_spmv_profile.py'),
                '--compiled', str(ROOT / 'builds' / arm), '--output', str(folder),
                '--rows-per-pe', str(rows), '--profile', mode]
        command('capture-' + name, argv, ROOT)
        result = json.loads((folder / 'result.json').read_text())
        assert result['status'] == 'validated'
        assert result['raw_sha256'] == sha(folder / 'raw.npz')
        assert result['profile_sha256'] == sha(folder / 'profile.npz')
        post = json.loads((folder / 'postload.json').read_text())
        assert inventory(ROOT / 'builds' / arm) == post['postload_inventory']
        assert all(post['postload_inventory'].get(key) == value
                   for key, value in builds[arm]['preload_inventory'].items())
        if expected_path.exists():
            assert json.loads(expected_path.read_text()) == post
        else:
            write_json(expected_path, post)
        results.append({'name': name, 'arm': arm, 'raw_sha256': result['raw_sha256'],
                        'profile_sha256': result['profile_sha256'], 'result_sha256': sha(folder / 'result.json')})
    write_json(ROOT / 'completed.json', {'status': 'four-builds-eight-spmv-profile-captures-complete',
        'runs': results, 'physical_endpoint': None, 'automatic_retry': False})


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        write_json(ROOT / 'failure.json', {'status': 'stopped', 'error': repr(error), 'automatic_retry': False})
        raise
