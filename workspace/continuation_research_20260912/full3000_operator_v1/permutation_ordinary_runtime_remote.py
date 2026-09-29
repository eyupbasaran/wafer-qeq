"""One simulator session for the independently prequalified initialized build."""
import json
import os
from pathlib import Path
import shutil
import signal
import time
import process_support as support
from elf_gate import inspect_build, recheck
from elf_initializers import inspect_build as inspect_initializers

ROOT = Path(__file__).resolve().parent
SDK = Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE = SDK / 'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
PARAMS = dict(nrows=3000, ncols=3000, pcols=40, prows=25, max_local_nnz=1380,
              max_local_nnz_cols=75, max_local_nnz_rows=120, local_vec_sz=3,
              local_out_vec_sz=3, y_pad_start_row_idx=120)
BOUNDS = dict(runtime_seconds=1800, runner_seconds=1980, outer_seconds=2040,
              transport_seconds=2280, trace_limit_bytes=16 * 1024**2)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def interrupt(signum, frame):
    raise RuntimeError('Permuted ordinary runtime bounded interrupt ' + str(signum))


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
             and m['matrix_source'] == 'compiled-initializers'
             and m['qualification_scope'] == 'permuted-ordinary-chi-known-answer-v1'
             and m['representation'] == 'symmetric-seed0-permutation' and m['permutation_seed'] == 0,
             'Runtime-only exact candidate scope')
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
        need(proof['returncode'] == 0 and proof['job'] == 'permutation-compile-v1-full3000-operator',
             'Successful exact candidate compile operation')
        compile_operation = json.loads((ROOT / 'provenance/compile-operation.json').read_text())
        compile_process = json.loads((ROOT / 'provenance/compile-status.json').read_text())
        need(compile_operation['status'] == 'PASS_COMPILED_PERMUTED_OPERATOR'
             and compile_operation['compile_invocations'] == 1
             and compile_operation['runtime_sessions_requested'] == compile_operation['scientific_entrypoints'] == 0
             and compile_operation['input_arrays_sha256'] == m['input_arrays_sha256']
             and compile_operation['permutation_seed'] == 0
             and compile_process['known_terminated'] is True and compile_process['returncode'] == 0,
             'Prior compiler terminated with all stored-input qualification complete')
        original = {n: e for n, e in proof['files'].items() if n.startswith('build/')}
        packaged = {n: e for n, e in m['files'].items() if n.startswith('build/')}
        need(original == packaged and len(original) >= 1000, 'Exact complete new build')
        for destination, source in [('process_support.py', 'process_support.py'), ('elf_gate.py', 'elf_gate.py'),
                                    ('elf_initializers.py', 'elf_initializers.py'), ('initializer-manifest.json', 'initializer-manifest.json'),
                                    ('provenance/compile-memory.json', 'memory.json'),
                                    ('provenance/initialized-memory.json', 'initialized-memory.json'),
                                    ('permutation.npz', 'permutation.npz'),
                                    ('provenance/compile-operation.json', 'operation.json'),
                                    ('provenance/compile-status.json', 'logs/compile.status.json')]:
            need(m['files'][destination] == proof['files'][source], 'Exact compiler evidence ' + source)
        prelaunch_path = ROOT / 'provenance/prelaunch-audit.json'
        prelaunch = json.loads(prelaunch_path.read_text())
        need(support.sha(prelaunch_path) == m['prelaunch_audit_sha256']
             and prelaunch['status'] == 'PASS_PERMUTED_ORDINARY_PRELAUNCH_AUDIT'
             and prelaunch['compile_receipt_sha256'] == m['compile_receipt_sha256'], 'Independent prelaunch evidence')
        need(m['files']['elf_initializers.py'] == prelaunch['initializer_inspector']
             and support.sha(ROOT / 'provenance/initialized-memory.json') == prelaunch['initialized_memory_sha256']
             and m['initializer_revision'] == 'permutation-storage-v1', 'Exact candidate storage qualification')
        need(m['input_arrays_sha256'] == '9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1', 'Frozen input')
        need(prelaunch['input_arrays_sha256'] == m['input_arrays_sha256']
             and prelaunch['permutation_sha256'] == m['permutation_sha256']
             == support.sha(ROOT / 'permutation.npz')
             == '0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182'
             and prelaunch['initializer_manifest_sha256'] == support.sha(ROOT / 'initializer-manifest.json')
             == 'fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d'
             and prelaunch['build_files'] == original
             and prelaunch['driver'] == m['files']['simulator_driver.py']
             and prelaunch['protocol_checker'] == m['files']['protocol_validation.py']
             and prelaunch['qualification_gate'] == m['files']['qualification-gate.md']
             and prelaunch['numerical_preflight_sha256'] == m['local_preflight_sha256'],
             'Independent prelaunch binds exact executable, input and qualification sources')
        need(support.sha(ROOT / 'fixture/arrays.npz') == m['input_arrays_sha256']
             and (ROOT / 'fixture/arrays.npz').stat().st_size == 5508605
             and support.sha(ROOT / 'fixture/manifest.json') == '475be8aa81bbc6df7f87d79b77a9db906c512492a210745d49a1e8ad50be8424',
             'Exact candidate runtime inputs')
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
        need(initialized == json.loads((ROOT / 'provenance/initialized-memory.json').read_text()), 'Full initialized matrix replay')
        need(memory['stored_compute_images'] == 1000 and memory['max_low_memory_end'] <= 49152
             and initialized['status'] == 'PASS_FULL3000_COMPILED_PERMUTED_MATRIX_INITIALIZERS'
             and initialized['compute_images'] == 1000
             and initialized['logical_elements_checked'] == 3108000
             and initialized['matrix_bytes_checked'] == 8976000, 'Complete candidate image coverage')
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
        contract = dict(status='PASS_PERMUTED_ORDINARY_CHI_PROTOCOL_ONLY',
                        entrypoint_calls=1, runtime_sessions=1, numerical_audit_required=True,
                        kahan_entrypoint_calls=0,
                        full_solver_executed=False, matrix_source='compiled-initializers',
                        matrix_h2d_operations=0, complete_device_matrix_persistence_verified=False)
        need(all(type(driver.get(k)) is type(v) and driver[k] == v for k, v in contract.items()),
             'Typed fixed one-call driver contract')
        result.update(status='PASS_PERMUTED_ORDINARY_RUNTIME_PROTOCOL_ONLY', driver_result_contract=contract,
                      original_compiled_images_unchanged=True, input_arrays_sha256=m['input_arrays_sha256'],
                      representation='symmetric-seed0-permutation', permutation_seed=0)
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
