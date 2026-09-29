"""One bounded simulator session using immutable compile-v3 images.

No compiler is packaged or invoked. Protocol success still requires the separate
local numerical audit. The parent transport owns the durable job lifecycle.
"""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import signal
import stat
import time

import process_support as support
from elf_gate import inspect_build, recheck

ROOT = Path(__file__).resolve().parent
SDK = Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE = SDK / 'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
COMPILE_RECEIPT = '158a15f4bc031ef75dc002769e6dd0f3be9670110da38613f43eab3abb3960bf'
INPUT_SHA = '3f705d2612c87c0d4aa59f01d7e81a0dcdfdfa6746bda629434d7b3afe28d79b'
PARAMS = dict(nrows=3000, ncols=3000, pcols=40, prows=25, max_local_nnz=2165,
              max_local_nnz_cols=75, max_local_nnz_rows=120, local_vec_sz=3,
              local_out_vec_sz=3, y_pad_start_row_idx=120)
BOUNDS = dict(runtime_seconds=1200, runner_seconds=1380, outer_seconds=1440,
              transport_seconds=1680, trace_limit_bytes=16 * 1024 * 1024)
RESULT_CONTRACT = dict(status='PASS_FULL3000_MIXED_PROTOCOL_ONLY',
                       entrypoint_calls=4, runtime_sessions=1,
                       numerical_audit_required=True, full_solver_executed=False)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(name):
    require(isinstance(name, str) and name and name != '.', 'Nonempty file name')
    p = PurePosixPath(name)
    require(not p.is_absolute() and '..' not in p.parts and '\\' not in name
            and ':' not in name and p.as_posix() == name, 'Canonical relative file: ' + name)
    return p


def exact_files(root):
    files = {}
    for p in root.rglob('*'):
        require(not p.is_symlink(), 'No package symlink')
        if p.is_file():
            require(stat.S_ISREG(p.lstat().st_mode), 'Regular package file')
            files[p.relative_to(root).as_posix()] = p
    return files


def verify_package(root):
    manifest = json.loads((root / 'package-manifest.json').read_text())
    require(root.as_posix() == manifest['remote_namespace'], 'Exact fresh namespace')
    require(manifest['bounds'] == BOUNDS, 'Reviewed fixed watchdog bounds')
    require(manifest['compile_receipt_sha256'] == COMPILE_RECEIPT, 'Pinned compile-v3 receipt')
    require(manifest['compile_invocations'] == 0 and manifest['runtime_sessions'] == 1,
            'One runtime-only operation')
    require(manifest['automatic_retry'] is False and manifest['full_solver'] is False,
            'No retry or solver')
    require(manifest['input_arrays_sha256'] == INPUT_SHA, 'Exact input archive')
    actual = exact_files(root)
    require(set(actual) == set(manifest['files']) | {'package-manifest.json'},
            'Exact initial package inventory')
    for name, item in manifest['files'].items():
        canonical(name)
        p = actual[name]
        require(p.stat().st_size == item['bytes'] and support.sha(p) == item['sha256'],
                'Packaged bytes: ' + name)
    proof = root / 'provenance/compile-retrieval-manifest.json'
    require(support.sha(proof) == COMPILE_RECEIPT, 'Authentic preserved compile manifest')
    compile_manifest = json.loads(proof.read_text())
    require(compile_manifest['returncode'] == 0
            and compile_manifest['job'] == 'compile-v3-full3000-operator', 'Successful original compilation')
    compiled_build = {n: e for n, e in compile_manifest['files'].items() if n.startswith('build/')}
    packaged_build = {n: e for n, e in manifest['files'].items() if n.startswith('build/')}
    require(compiled_build == packaged_build and len(compiled_build) == 1018,
            'Exact complete compile-v3 build inventory')
    for packaged_name, compile_name in (
            ('process_support.py', 'process_support.py'),
            ('elf_gate.py', 'elf_gate.py'),
            ('provenance/compile-memory.json', 'memory.json')):
        require(manifest['files'][packaged_name] == compile_manifest['files'][compile_name],
                'Exact preserved support/evidence: ' + packaged_name)
    return manifest


def verify_result(value):
    for key, expected in RESULT_CONTRACT.items():
        require(type(value.get(key)) is type(expected) and value[key] == expected,
                'Typed four-call driver result: ' + key)
    calls = value.get('calls')
    require(isinstance(calls, list) and len(calls) == 4, 'Four recorded call verdicts')


def interrupt(signum, frame):
    raise RuntimeError('Bounded runtime runner interrupted: ' + str(signum))


def main():
    result = dict(status='FAIL_PREFLIGHT', compile_invocations=0,
                  runtime_sessions_requested=0, numerical_audit_required=True,
                  full_solver_executed=False, cleanup=False, automatic_retry=False)
    signal.signal(signal.SIGALRM, interrupt)
    signal.alarm(BOUNDS['runner_seconds'])
    try:
        require(os.getuid() == 1000, 'Ordinary ubuntu UID')
        require(Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()
                == 'i-05427334d0e0bf830', 'Exact VM identity')
        manifest = verify_package(ROOT)
        require(time.time() + BOUNDS['runner_seconds'] < manifest['deadline_epoch'],
                'Frozen operation deadline margin')
        mem = {line.split(':')[0]: int(line.split()[1]) * 1024
               for line in Path('/proc/meminfo').read_text().splitlines()
               if line.startswith(('MemAvailable:', 'MemTotal:'))}
        disk = shutil.disk_usage(ROOT).free
        support.write('resources.json', dict(memory=mem, disk_free_bytes=disk,
                      minimum_memory_bytes=4 * 1024**3, minimum_disk_bytes=1024**3,
                      scope='Prelaunch headroom only, not a peak memory measurement'))
        require(mem['MemAvailable'] >= 4 * 1024**3 and disk >= 1024**3,
                'Insufficient runtime headroom; no cleanup')
        sdk = dict(image_sha256=support.sha(IMAGE), helper_sha256=support.sha(SDK / 'cs_python'))
        support.write('sdk.json', sdk)
        require(sdk == dict(
            image_sha256='4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a',
            helper_sha256='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'),
            'Pinned SDK image and helper')
        memory = inspect_build(ROOT / 'build', PARAMS, fabric_width=47, offset_x=4, offset_y=1)
        support.write('prelaunch-memory.json', memory)
        require(memory == json.loads((ROOT / 'provenance/compile-memory.json').read_text()),
                'Replay exact preserved static image evidence')
        require(memory['stored_compute_images'] == 1000
                and memory['max_low_memory_end'] == 48320, 'Reviewed compiled operator')
        for name in ('logs', 'tmp'):
            (ROOT / name).mkdir()
        require(not (ROOT / 'output').exists(), 'Fresh runtime output')
        os.environ.update(TMPDIR=str(ROOT / 'tmp'), APPTAINER_BINDPATH=f'{ROOT}:{ROOT}',
                          SINGULARITY_BINDPATH=f'{ROOT}:{ROOT}', PYTHONDONTWRITEBYTECODE='1',
                          OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
                          PATH=str(SDK) + os.pathsep + os.environ['PATH'])
        args = [SDK / 'cs_python', '-B', ROOT / 'simulator_driver.py',
                '--build', ROOT / 'build', '--fixture', ROOT / 'fixture', '--output', ROOT / 'output']
        result.update(status='FAIL_RUNTIME', runtime_sessions_requested=1)
        if not support.command('runtime', args, BOUNDS['runtime_seconds'], ROOT,
                               dict(deadline_epoch=manifest['deadline_epoch'],
                                    trace_limit_bytes=BOUNDS['trace_limit_bytes'])):
            return 2
        result['status'] = 'FAIL_POSTRUNTIME_CUSTODY'
        traces = support.trace_inventory(ROOT)
        support.write('trace-state.json', traces)
        require(not traces['files'], 'No simulator trace streams permitted')
        support.write('postruntime-memory.json', recheck(ROOT / 'build', memory, PARAMS))
        for name, item in manifest['files'].items():
            p = ROOT / name
            require(not p.is_symlink() and p.stat().st_size == item['bytes']
                    and support.sha(p) == item['sha256'], 'Packaged file changed: ' + name)
        driver = json.loads((ROOT / 'output/result.json').read_text())
        verify_result(driver)
        result.update(status='PASS_RUNTIME_PROTOCOL_ONLY',
                      driver_result_contract={k: driver[k] for k in RESULT_CONTRACT},
                      compiled_images_reused=True)
        return 0
    except BaseException as exc:
        result['error'] = repr(exc)
        return 2
    finally:
        signal.alarm(0)
        if result['runtime_sessions_requested'] and not (ROOT / 'trace-state.json').exists():
            try:
                support.write('trace-state.json', support.trace_inventory(ROOT))
            except BaseException as exc:
                result['trace_inventory_error'] = repr(exc)
        support.write('operation.json', result)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, interrupt)
    raise SystemExit(main())
