"""Six gated simulator captures on the unchanged probe-qualified R1/R3 images."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parent
SDK = Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
RUNS = (('one_update', 'r1', 1), ('one_update', 'r3', 3),
        ('solve', '0-r1', 1), ('solve', '1-r3', 3),
        ('solve', '2-r3', 3), ('solve', '3-r1', 1))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, sort_keys=True)


def inventory(root):
    assert root.is_dir() and not root.is_symlink()
    paths = sorted(root.rglob('*'))
    assert not any(path.is_symlink() for path in paths)
    return {path.relative_to(root).as_posix(): {'bytes': path.stat().st_size, 'sha256': sha(path)}
            for path in paths if path.is_file()}


def command(label, argv):
    log = ROOT / 'logs' / (label + '.log')
    record = {'label': label, 'command': argv, 'automatic_retry': False}
    print(json.dumps({'event': 'start', **record}), flush=True)
    started = time.monotonic()
    try:
        with log.open('xb') as stream:
            process = subprocess.run(argv, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT, timeout=900)
        record['exit_code'] = process.returncode
        if process.returncode:
            raise RuntimeError(f'{label} exited {process.returncode}')
    except Exception as error:
        record['error'] = repr(error)
        raise
    finally:
        record['wall_seconds'] = time.monotonic() - started
        record['log_sha256'] = sha(log)
        write_json(ROOT / 'logs' / (label + '.json'), record)
        print(json.dumps(record), flush=True)


def main():
    manifest = json.loads((ROOT / 'package_manifest.json').read_text())
    assert manifest['schema'] == 'qeq-multirow-solve-package-v1'
    assert manifest['runs'] == [list(row) for row in RUNS]
    assert manifest['full_settings'] == {'rtol': 5e-6, 'atol': 1e-7, 'max_iterations': 128,
                                         'replace_interval': 8, 'total_charge': 0.0}
    for entry in manifest['files']:
        path = ROOT / entry['path']
        assert path.is_file() and not path.is_symlink()
        assert path.stat().st_size == entry['bytes'] and sha(path) == entry['sha256'], entry['path']
    assert sha(SDK / 'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif') == manifest['sdk_image_sha256']
    expected = {}
    for arm in ('r1', 'r3'):
        record = json.loads((ROOT / 'probe_qualification/builds' / (arm + '-postload.json')).read_text())
        expected[arm] = record['postload_inventory']
        assert inventory(ROOT / 'builds' / arm) == expected[arm]
    for name in ('logs', 'tmp', 'captures'):
        (ROOT / name).mkdir(exist_ok=False)
    (ROOT / 'captures/one_update').mkdir()
    (ROOT / 'captures/full').mkdir()
    os.environ.update({'TMPDIR': str(ROOT / 'tmp'), 'APPTAINER_BINDPATH': f'{ROOT}:{ROOT}',
        'SINGULARITY_BINDPATH': f'{ROOT}:{ROOT}', 'PYTHONDONTWRITEBYTECODE': '1',
        'OPENBLAS_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1', 'PATH': str(SDK) + ':' + os.environ['PATH']})
    write_json(ROOT / 'preflight.json', {'status': 'package-images-sdk-verified',
        'package_manifest_sha256': sha(ROOT / 'package_manifest.json'),
        'compilation_invoked': False, 'physical_endpoint': None, 'full_settings': manifest['full_settings']})
    results = []
    for stage, name, rows in RUNS:
        arm = f'r{rows}'
        if stage == 'solve':
            for prior in ('r1', 'r3'):
                path = ROOT / 'captures/one_update' / prior
                result = json.loads((path / 'result.json').read_text())
                assert result['status'] == 'validated' and result['stage'] == 'one_update'
                assert result['raw_sha256'] == sha(path / 'raw.npz')
        assert inventory(ROOT / 'builds' / arm) == expected[arm]
        folder = ROOT / 'captures' / ('one_update' if stage == 'one_update' else 'full') / name
        argv = [str(SDK / 'cs_python'), str(ROOT / 'run_solve.py'), '--stage', stage,
                '--compiled', str(ROOT / 'builds' / arm), '--output', str(folder),
                '--qualification', str(ROOT / 'probe_qualification'), '--rows-per-pe', str(rows)]
        if stage == 'solve':
            argv += ['--one-step-root', str(ROOT / 'captures/one_update')]
        command(stage + '-' + name, argv)
        result = json.loads((folder / 'result.json').read_text())
        assert result['status'] == 'validated' and result['stage'] == stage
        assert result['layout']['rows_per_pe'] == rows
        assert result['raw_sha256'] == sha(folder / 'raw.npz')
        assert result['input_echo_sha256'] == sha(folder / 'input_echo.npz')
        assert inventory(ROOT / 'builds' / arm) == expected[arm]
        results.append({'stage': stage, 'name': name, 'rows_per_pe': rows,
                        'result_sha256': sha(folder / 'result.json'), 'raw_sha256': result['raw_sha256']})
    write_json(ROOT / 'completed.json', {'status': 'two-one-update-and-four-full-captures-complete',
        'runs': results, 'compilation_invoked': False, 'physical_endpoint': None})


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        write_json(ROOT / 'failure.json', {'status': 'stopped', 'error': repr(error), 'automatic_retry': False})
        raise
