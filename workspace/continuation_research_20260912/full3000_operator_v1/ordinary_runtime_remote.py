"""One simulator session for the independently prequalified initialized build."""
import json
import os
from pathlib import Path
import shutil
import signal
import time
import process_support as support
from elf_gate import inspect_build, recheck
from elf_initializers_v2 import inspect_build as inspect_initializers

ROOT = Path(__file__).resolve().parent
SDK = Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE = SDK / 'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
PARAMS = dict(nrows=3000, ncols=3000, pcols=40, prows=25, max_local_nnz=2165,
              max_local_nnz_cols=75, max_local_nnz_rows=120, local_vec_sz=3,
              local_out_vec_sz=3, y_pad_start_row_idx=120)
BOUNDS = dict(runtime_seconds=1800, runner_seconds=1980, outer_seconds=2040,
              transport_seconds=2280, trace_limit_bytes=16 * 1024**2)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def interrupt(signum, frame):
    raise RuntimeError('Preloaded runtime bounded interrupt ' + str(signum))


def main():
    result = dict(status='FAIL_PREFLIGHT', compile_invocations=0, runtime_sessions_requested=0,
                  numerical_audit_required=True, full_solver_executed=False, cleanup=False,
                  automatic_retry=False, matrix_source='compiled-initializers')
    signal.signal(signal.SIGALRM, interrupt)
    signal.alarm(BOUNDS['runner_seconds'])
    try:
        need(os.getuid() == 1000, 'Ubuntu UID')
        need(Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()
             == 'i-05427334d0e0bf830', 'Exact VM')
        m = json.loads((ROOT / 'package-manifest.json').read_text())
        need(m['remote_namespace'] == str(ROOT) and m['bounds'] == BOUNDS
             and m['compile_invocations'] == 0 and m['runtime_sessions'] == 1
             and m['matrix_source'] == 'compiled-initializers', 'Runtime-only frozen scope')
        need(time.time() + BOUNDS['runner_seconds'] < m['deadline_epoch'], 'Deadline margin')
        actual = set()
        for p in ROOT.rglob('*'):
            need(not p.is_symlink(), 'No package links')
            if p.is_file():
                actual.add(p.relative_to(ROOT).as_posix())
        need(actual == set(m['files']) | {'package-manifest.json'}, 'Closed package')
        for name, entry in m['files'].items():
            p = ROOT / name
            need(p.stat().st_size == entry['bytes'] and support.sha(p) == entry['sha256'], 'Package ' + name)
        proof_path = ROOT / 'provenance/compile-retrieval-manifest.json'
        need(support.sha(proof_path) == m['compile_receipt_sha256'], 'New compile receipt')
        proof = json.loads(proof_path.read_text())
        need(proof['returncode'] == 2 and proof['job'] == 'preloaded-compile-v1-full3000-operator'
             and m['compile_receipt_sha256'] == '9358106a88f4946cd136af7168a7fd61e4388f7aa11cccea48cb3b8b3b459173',
             'Preserved failed v1 inspector operation; separately qualified stored images')
        original = {n: e for n, e in proof['files'].items() if n.startswith('build/')}
        packaged = {n: e for n, e in m['files'].items() if n.startswith('build/')}
        need(original == packaged and len(original) >= 1000, 'Exact complete new build')
        for destination, source in [('process_support.py', 'process_support.py'), ('elf_gate.py', 'elf_gate.py'),
                                    ('provenance/original-initializer-inspector.py', 'elf_initializers.py'), ('initializer-manifest.json', 'initializer-manifest.json'),
                                    ('provenance/compile-memory.json', 'memory.json')]:
            need(m['files'][destination] == proof['files'][source], 'Exact compiler evidence ' + source)
        prelaunch_path = ROOT / 'provenance/prelaunch-audit.json'
        prelaunch = json.loads(prelaunch_path.read_text())
        need(support.sha(prelaunch_path) == m['prelaunch_audit_sha256']
             and prelaunch['status'] == 'PASS_ORDINARY_OPERATOR_PRELAUNCH_AUDIT'
             and prelaunch['compile_receipt_sha256'] == m['compile_receipt_sha256'], 'Independent prelaunch evidence')
        need(m['files']['elf_initializers_v2.py'] == prelaunch['initializer_inspector']
             and support.sha(ROOT / 'provenance/initialized-memory-v2.json') == prelaunch['initialized_memory_sha256']
             and m['initializer_revision'] == 'stored-symbol-prefix-v2', 'Reviewed local-only storage requalification')
        need(m['input_arrays_sha256'] == '3f705d2612c87c0d4aa59f01d7e81a0dcdfdfa6746bda629434d7b3afe28d79b', 'Frozen input')
        available = int(next(line.split()[1] for line in Path('/proc/meminfo').read_text().splitlines()
                              if line.startswith('MemAvailable:'))) * 1024
        disk = shutil.disk_usage(ROOT).free
        support.write('resources.json', dict(memory_available_bytes=available, disk_free_bytes=disk))
        need(available >= 4 * 1024**3 and disk >= 1024**3, 'Runtime resource headroom; no cleanup')
        need(support.sha(IMAGE) == '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a', 'SDK image')
        need(support.sha(SDK / 'cs_python') == '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6', 'SDK helper')
        memory = inspect_build(ROOT / 'build', PARAMS, fabric_width=47, offset_x=4, offset_y=1)
        need(memory == json.loads((ROOT / 'provenance/compile-memory.json').read_text()), 'Original static image replay')
        initializer_manifest = json.loads((ROOT / 'initializer-manifest.json').read_text())
        initialized = inspect_initializers(ROOT / 'build', initializer_manifest)
        need(initialized == json.loads((ROOT / 'provenance/initialized-memory-v2.json').read_text()), 'Full initialized matrix replay')
        support.write('prelaunch-memory.json', memory)
        support.write('prelaunch-initialized-memory.json', initialized)
        (ROOT / 'logs').mkdir()
        (ROOT / 'tmp').mkdir()
        os.environ.update(TMPDIR=str(ROOT / 'tmp'), APPTAINER_BINDPATH=f'{ROOT}:{ROOT}',
                          SINGULARITY_BINDPATH=f'{ROOT}:{ROOT}', PYTHONDONTWRITEBYTECODE='1',
                          OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
                          PATH=str(SDK) + os.pathsep + os.environ['PATH'])
        args = [SDK / 'cs_python', '-B', ROOT / 'simulator_driver.py', '--build', ROOT / 'build',
                '--fixture', ROOT / 'fixture', '--output', ROOT / 'output']
        result.update(status='FAIL_RUNTIME', runtime_sessions_requested=1)
        if not support.command('runtime', args, BOUNDS['runtime_seconds'], ROOT,
                               dict(deadline_epoch=m['deadline_epoch'], trace_limit_bytes=BOUNDS['trace_limit_bytes'])):
            return 2
        result['status'] = 'FAIL_POSTRUNTIME_CUSTODY'
        traces = support.trace_inventory(ROOT)
        support.write('trace-state.json', traces)
        need(not traces['files'], 'No simulator traces')
        support.write('postruntime-memory.json', recheck(ROOT / 'build', memory, PARAMS))
        need(inspect_initializers(ROOT / 'build', initializer_manifest) == initialized, 'Original initializer files unchanged')
        for name, entry in m['files'].items():
            p = ROOT / name
            need(not p.is_symlink() and p.stat().st_size == entry['bytes']
                 and support.sha(p) == entry['sha256'], 'Packaged persistence ' + name)
        driver = json.loads((ROOT / 'output/result.json').read_text())
        contract = dict(status='PASS_PRELOADED_ORDINARY_CHI_PROTOCOL_ONLY',
                        entrypoint_calls=1, runtime_sessions=1, numerical_audit_required=True,
                        kahan_entrypoint_calls=0,
                        full_solver_executed=False, matrix_source='compiled-initializers',
                        matrix_h2d_operations=0, complete_device_matrix_persistence_verified=False)
        need(all(type(driver.get(k)) is type(v) and driver[k] == v for k, v in contract.items()),
             'Typed fixed one-call driver contract')
        result.update(status='PASS_PRELOADED_ORDINARY_RUNTIME_PROTOCOL_ONLY', driver_result_contract=contract,
                      original_compiled_images_unchanged=True)
        return 0
    except BaseException as e:
        result['error'] = repr(e)
        return 2
    finally:
        signal.alarm(0)
        if result['runtime_sessions_requested'] and not (ROOT / 'trace-state.json').exists():
            try:
                support.write('trace-state.json', support.trace_inventory(ROOT))
            except BaseException as e:
                result['trace_inventory_error'] = repr(e)
        support.write('operation.json', result)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, interrupt)
    raise SystemExit(main())
