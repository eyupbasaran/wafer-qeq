"""Compile both declared control geometries, inventory SRAM sections, probe only."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

from memory_inspection import sections

ROOT = Path(__file__).resolve().parent
SDK = Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
EXP = ROOT / 'repo/experiments/006_cho105_sparse_wse'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    with path.open('x') as f:
        json.dump(value, f, indent=2, sort_keys=True)


def inventory(root):
    assert root.is_dir() and not any(p.is_symlink() for p in root.rglob('*'))
    return {p.relative_to(root).as_posix(): {'bytes': p.stat().st_size, 'sha256': sha(p)}
            for p in sorted(root.rglob('*')) if p.is_file()}


def command(label, argv, cwd):
    log = ROOT / 'logs' / (label + '.log')
    print(json.dumps({'event': 'start', 'label': label, 'command': argv}), flush=True)
    start = time.monotonic()
    record = {'label': label, 'command': argv, 'automatic_retry': False}
    try:
        with log.open('xb') as f:
            result = subprocess.run(argv, cwd=cwd, stdout=f, stderr=subprocess.STDOUT, timeout=900)
        record['exit_code'] = result.returncode
        if result.returncode:
            raise RuntimeError(f'{label} exited {result.returncode}')
    except Exception as error:
        record['error'] = repr(error)
        raise
    finally:
        record['wall_seconds'] = time.monotonic() - start
        if log.is_file():
            record['log_sha256'] = sha(log)
        write_json(ROOT / 'logs' / (label + '.json'), record)
        print(json.dumps(record), flush=True)


def main():
    manifest = json.loads((ROOT / 'package_manifest.json').read_text())
    assert manifest['schema'] == 'qeq-multirow-probe-package-v1'
    assert manifest['operations'] == ['compile-r1', 'compile-r3', 'probe-r1', 'probe-r3']
    for entry in manifest['files']:
        p = ROOT / entry['path']
        assert p.is_file() and not p.is_symlink()
        assert p.stat().st_size == entry['bytes'] and sha(p) == entry['sha256'], entry['path']
    assert sha(SDK / 'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif') == manifest['sdk_image_sha256']
    for name in ('logs', 'tmp', 'builds', 'captures'):
        (ROOT / name).mkdir(exist_ok=False)
    os.environ.update({'TMPDIR': str(ROOT / 'tmp'), 'APPTAINER_BINDPATH': f'{ROOT}:{ROOT}',
                       'SINGULARITY_BINDPATH': f'{ROOT}:{ROOT}', 'PYTHONDONTWRITEBYTECODE': '1',
                       'OPENBLAS_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1',
                       'PATH': str(SDK) + ':' + os.environ['PATH']})
    write_json(ROOT / 'preflight.json', {'status': 'package-and-sdk-verified',
               'package_manifest_sha256': sha(ROOT / 'package_manifest.json'),
               'physical_endpoint': None, 'full_solve_callable_from_driver': False})
    builds = {}
    for r, w, h in ((1, 15, 7), (3, 7, 5)):
        arm, build = f'r{r}', ROOT / 'builds' / f'r{r}'
        params = f'width:{w},height:{h},N:105,ROWS_PER_PE:{r},MAX_DEGREE:66,REDUCE_COLOR_ID:8,REPLACE_INTERVAL:8,MAX_GATHER_RECORDS:128'
        argv = [str(SDK / 'cslc'), './layout_multirow_control.csl', '--arch=wse3',
                f'--fabric-dims={w+7},{h+2}', '--fabric-offsets=4,1', '--params=' + params,
                '--memcpy', '--channels=1', '--width-west-buf=0', '--width-east-buf=0',
                '-o', str(build), '--out-routes']
        command('compile-' + arm, argv, EXP)
        files = inventory(build)
        paths = sorted((build / 'bin').glob('*.elf'))
        assert len(paths) == w * h, (arm, len(paths))
        memory = []
        for path in paths:
            items = sections(path)
            assert items
            memory.append({'file': path.name, 'sections': items,
                           'low_memory_high_water_bytes': max(x['address'] + x['bytes'] for x in items)})
        builds[arm] = {'params': json.loads((build / 'out.json').read_text())['params'],
                       'preload_inventory': files, 'physical_pes': w*h,
                       'per_pe_memory': memory,
                       'max_low_memory_high_water_bytes': max(x['low_memory_high_water_bytes'] for x in memory),
                       'memory_caveat': 'Allocated low-address ELF sections only; not a stack bound or hardware validation.'}
        write_json(ROOT / 'builds' / (arm + '-qualification.json'), builds[arm])
    write_json(ROOT / 'experiment_builds.json', builds)
    for r in (1, 3):
        arm, build = f'r{r}', ROOT / 'builds' / f'r{r}'
        assert inventory(build) == builds[arm]['preload_inventory']
        command('probe-' + arm, [str(SDK / 'cs_python'), str(ROOT / 'run_probe.py'),
                  '--compiled', str(build), '--output', str(ROOT / 'captures' / arm),
                  '--rows-per-pe', str(r)], ROOT)
        post = inventory(build)
        pre = builds[arm]['preload_inventory']
        assert all(post.get(name) == item for name, item in pre.items()), 'Compiled file modified or removed'
        added = {name: item for name, item in post.items() if name not in pre}
        assert set(added) <= {'generated/MEMCPY_XY_ROUTES.elf', 'generated/coord.elf', 'generated/default.elf'}, added
        result = json.loads((ROOT / 'captures' / arm / 'result.json').read_text())
        assert result['status'] == 'validated' and result['layout']['rows_per_pe'] == r
        assert result['raw_sha256'] == sha(ROOT / 'captures' / arm / 'raw.npz')
        write_json(ROOT / 'builds' / (arm + '-postload.json'), {
            'status': 'all-preload-files-preserved', 'added_runtime_files': added, 'postload_inventory': post})
    write_json(ROOT / 'completed.json', {'status': 'two-geometries-probe-qualified',
                                         'full_solve_executed': False, 'performance_claim': None})


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        write_json(ROOT / 'failure.json', {'status': 'stopped', 'error': repr(error), 'automatic_retry': False})
        raise
