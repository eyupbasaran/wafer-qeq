"""Exact compile-v3 images, one 180-second control-symbol diagnostic only."""
import json
import os
from pathlib import Path
import shutil
import signal
import time
import process_support as support
from elf_gate import inspect_build, recheck

ROOT = Path(__file__).resolve().parent
SDK = Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE = SDK / 'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
COMPILE_RECEIPT = '158a15f4bc031ef75dc002769e6dd0f3be9670110da38613f43eab3abb3960bf'
PARAMS = dict(nrows=3000, ncols=3000, pcols=40, prows=25, max_local_nnz=2165,
              max_local_nnz_cols=75, max_local_nnz_rows=120, local_vec_sz=3,
              local_out_vec_sz=3, y_pad_start_row_idx=120)
BOUNDS = dict(runtime_seconds=180, runner_seconds=240, outer_seconds=300,
              transport_seconds=480, trace_limit_bytes=16 * 1024 * 1024)
CONTRACT = dict(status='PASS_CONTROL_SYMBOL_IO_ONLY', runtime_sessions=1,
                entrypoint_calls=0, full_matrix_uploads=0, matrix_prefix_uploads=1, roundtrips=3,
                pe_checks=2001, words_checked=18002,
                numerical_operator_qualified=False, full_solver_executed=False)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def interrupt(signum, frame):
    raise RuntimeError('Bounded diagnostic interrupted: ' + str(signum))


def main():
    result = dict(status='FAIL_DIAGNOSTIC_PREFLIGHT', compile_invocations=0,
                  runtime_sessions_requested=0, full_matrix_uploads=0, entrypoint_calls=0,
                  numerical_operator_qualified=False, full_solver_executed=False,
                  cleanup=False, automatic_retry=False)
    signal.signal(signal.SIGALRM, interrupt)
    signal.alarm(BOUNDS['runner_seconds'])
    try:
        need(os.getuid() == 1000, 'Ordinary ubuntu UID')
        need(Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()
             == 'i-05427334d0e0bf830', 'Exact instance')
        manifest = json.loads((ROOT / 'package-manifest.json').read_text())
        need(manifest['remote_namespace'] == str(ROOT) and manifest['bounds'] == BOUNDS,
             'Exact diagnostic namespace and bounds')
        need(time.time() + BOUNDS['runner_seconds'] < manifest['deadline_epoch'], 'Current deadline')
        actual = set()
        for p in ROOT.rglob('*'):
            need(not p.is_symlink(), 'No package symlink')
            if p.is_file():
                actual.add(p.relative_to(ROOT).as_posix())
        need(actual == set(manifest['files']) | {'package-manifest.json'}, 'Exact initial inventory')
        for name, spec in manifest['files'].items():
            p = ROOT / name
            need(p.stat().st_size == spec['bytes'] and support.sha(p) == spec['sha256'],
                 'Packaged bytes: ' + name)
        proof = ROOT / 'provenance/compile-retrieval-manifest.json'
        need(support.sha(proof) == COMPILE_RECEIPT, 'Pinned complete compile receipt')
        prior = json.loads(proof.read_text())
        compiled = {n: e for n, e in prior['files'].items() if n.startswith('build/')}
        need(compiled == {n: e for n, e in manifest['files'].items() if n.startswith('build/')}
             and len(compiled) == 1018, 'Exact preserved build')
        for dest, src in (('process_support.py', 'process_support.py'), ('elf_gate.py', 'elf_gate.py'),
                          ('provenance/compile-memory.json', 'memory.json')):
            need(manifest['files'][dest] == prior['files'][src], 'Preserved support: ' + dest)
        memory = inspect_build(ROOT / 'build', PARAMS, fabric_width=47, offset_x=4, offset_y=1)
        need(memory == json.loads((ROOT / 'provenance/compile-memory.json').read_text()), 'Same compiled images')
        support.write('prelaunch-memory.json', memory)
        available = next(int(line.split()[1]) * 1024 for line in Path('/proc/meminfo').read_text().splitlines()
                         if line.startswith('MemAvailable:'))
        disk = shutil.disk_usage(ROOT).free
        support.write('resources.json', dict(available_memory_bytes=available, disk_free_bytes=disk))
        need(available >= 4 * 1024**3 and disk >= 1024**3, 'Diagnostic resource floor')
        sdk = dict(image_sha256=support.sha(IMAGE), helper_sha256=support.sha(SDK / 'cs_python'))
        support.write('sdk.json', sdk)
        need(sdk == dict(image_sha256='4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a',
                         helper_sha256='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'),
             'Pinned SDK')
        (ROOT / 'logs').mkdir(); (ROOT / 'tmp').mkdir()
        os.environ.update(TMPDIR=str(ROOT / 'tmp'), APPTAINER_BINDPATH=f'{ROOT}:{ROOT}',
                          SINGULARITY_BINDPATH=f'{ROOT}:{ROOT}', PYTHONDONTWRITEBYTECODE='1',
                          OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
                          PATH=str(SDK) + os.pathsep + os.environ['PATH'])
        result.update(status='FAIL_CONTROL_SYMBOL_IO_ONLY', runtime_sessions_requested=1)
        args = [SDK / 'cs_python', '-B', ROOT / 'io_diagnostic_driver.py',
                '--build', ROOT / 'build', '--output', ROOT / 'output']
        if not support.command('runtime', args, BOUNDS['runtime_seconds'], ROOT,
               dict(deadline_epoch=manifest['deadline_epoch'], trace_limit_bytes=BOUNDS['trace_limit_bytes'])):
            return 2
        traces = support.trace_inventory(ROOT)
        support.write('trace-state.json', traces)
        need(not traces['files'], 'No trace streams')
        support.write('postruntime-memory.json', recheck(ROOT / 'build', memory, PARAMS))
        for name, spec in manifest['files'].items():
            p = ROOT / name
            need(not p.is_symlink() and p.stat().st_size == spec['bytes'] and support.sha(p) == spec['sha256'],
                 'Packaged file changed: ' + name)
        driver = json.loads((ROOT / 'output/result.json').read_text())
        for key, value in CONTRACT.items():
            need(type(driver.get(key)) is type(value) and driver[key] == value, 'Diagnostic result: ' + key)
        result.update(status='PASS_CONTROL_SYMBOL_IO_ONLY', driver_result_contract=CONTRACT)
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
