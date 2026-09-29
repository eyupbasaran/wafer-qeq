"""One ordinary product of a frozen CPU checkpoint; no solver or compiler."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import sys
import time

ROOT = Path(__file__).resolve().parent
PINS = {'checkpoint_update': 55, 'geometry': [40, 25], 'compile_records': {'provenance/compile-operation.json': 'operation.json', 'provenance/compile-status.json': 'logs/compile.status.json', 'provenance/compile-memory.json': 'memory.json', 'provenance/initialized-memory.json': 'initialized-memory.json', 'elf_gate.py': 'elf_gate.py', 'elf_initializers.py': 'elf_initializers.py', 'initializer-manifest.json': 'initializer-manifest.json', 'permutation.npz': 'permutation.npz'}, 'nonbuild_files': {'provenance/compile-receipt.json': {'bytes': 299742, 'sha256': '84aa93845eac7d98908930696a345efb0272a20def1f6460ae43d3e4b1291328'}, 'provenance/compile-operation.json': {'bytes': 776, 'sha256': '5c351c71e4f1d03c7f6905c607b57e3e8b202e6ed9681c70d980762bcd950691'}, 'provenance/compile-status.json': {'bytes': 1100, 'sha256': 'dd52bc626cff382aa147a1199eb4a02ffe4802687d796f45524c4ce2b190e60a'}, 'provenance/compile-memory.json': {'bytes': 3203407, 'sha256': 'ff874430974d7e166ceaa5ebce4e6675cc59aa427c9b9aab2fe12fa403f2edaa'}, 'provenance/initialized-memory.json': {'bytes': 4634687, 'sha256': '1ec78394ee3d0bc7f6c56a21e39dd3ae38903ac0ef49fa70790080db8a67ac5c'}, 'elf_gate.py': {'bytes': 15129, 'sha256': '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'}, 'elf_initializers.py': {'bytes': 10002, 'sha256': '6449883002fa1cc65fe4020e84e04b8c7ed9fee22a6371fd48c8ebd72c859dd4'}, 'initializer-manifest.json': {'bytes': 2487672, 'sha256': 'fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d'}, 'permutation.npz': {'bytes': 14538, 'sha256': '0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182'}, 'simulator_driver.py': {'bytes': 11542, 'sha256': 'a0c3b1ce95015b02973fc211122c062922466ee24161d252271fda90a39c7a4f'}, 'operator_driver.py': {'bytes': 10454, 'sha256': 'a34c9f2f6852dea1fe1b8cf0331dd58faea14fe4c50ee473e1f439fdd4536582'}, 'protocol_validation.py': {'bytes': 5843, 'sha256': '55a91e479097619a43a055cf55d9401b5a962e9089ef995353a3a583f7d8f18f'}, 'checkpoint/native-manifest.json': {'bytes': 1402, 'sha256': '1ba5b8dda5d74f53513fdbfd36cb39bb5923b9bf1acdf9359d7b57cdb85f9bf4'}, 'checkpoint/native-inputs.npz': {'bytes': 31499, 'sha256': '96eb21d4a629737b18de104b339ade6f3b5be8739832bfbde7a7f84c4f63f5df'}, 'fixture/arrays.npz': {'bytes': 5508605, 'sha256': '9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1'}, 'fixture/manifest.json': {'bytes': 4817, 'sha256': '475be8aa81bbc6df7f87d79b77a9db906c512492a210745d49a1e8ad50be8424'}, 'process_support.py': {'bytes': 7295, 'sha256': '944baa8444c9720a812b8f2f4e4d5f02342df889650df2c22db27e3e2071712d'}}, 'driver_cli': ['--build', '{ROOT}/build', '--matrix-fixture', '{ROOT}/fixture', '--checkpoint-fixture', '{ROOT}/checkpoint', '--fixture-manifest-sha256', '1ba5b8dda5d74f53513fdbfd36cb39bb5923b9bf1acdf9359d7b57cdb85f9bf4', '--compile-receipt', '{ROOT}/provenance/compile-receipt.json', '--checkpoint-update', '55', '--output', '{ROOT}/output'], 'driver_contract': {'status': 'PASS_CHECKPOINT_SCREEN_PROTOCOL_ONLY', 'checkpoint_update': 55, 'runtime_sessions_requested': 1, 'full_solver_executed': False, 'performance_claim': False, 'current_50x30_qualified': False}}
NAMESPACE = '/home/ubuntu/qeq-matched-ordinary-checkpoint55-20260923-runtime-v1'
JOB = 'qeq-matched-ordinary-checkpoint55-runtime-v1-20260923'
PRIOR_JOB = 'qeq-matched-ordinary-spmv-compile-v1-20260923'
COMPILE_JOB = 'qeq-matched-ordinary-spmv-compile-v1-20260923'
COMPILE_RECEIPT_SHA = '84aa93845eac7d98908930696a345efb0272a20def1f6460ae43d3e4b1291328'
PARAMS = dict(nrows=3000, ncols=3000, pcols=40, prows=25, max_local_nnz=1380,
              max_local_nnz_cols=75, max_local_nnz_rows=120, local_vec_sz=3,
              local_out_vec_sz=3, y_pad_start_row_idx=120)
BOUNDS = dict(runtime_seconds=5400, runner_seconds=5580, outer_seconds=5640,
              transport_seconds=5880, hostlog_limit_bytes=8*1024*1024,
              trace_limit_bytes=16*1024*1024, simlog_limit_bytes=1024*1024)
SDK = Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE = SDK/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def item(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    sys.modules[name] = value
    spec.loader.exec_module(value)
    return value


def validate_provenance(files):
    need(PINS.get('checkpoint_update') == 55 and PINS.get('geometry') == [40, 25],
         'Exactly one frozen q55 screen on retained geometry')
    receipt_raw = files['provenance/compile-receipt.json']
    need(item(receipt_raw)['sha256'] == COMPILE_RECEIPT_SHA, 'Frozen compile receipt')
    receipt = json.loads(receipt_raw)
    need(receipt['job'] == COMPILE_JOB and receipt['returncode'] == 0, 'Successful exact compile')
    expected = {n: e for n, e in receipt['files'].items() if n.startswith('build/')}
    actual = {n: item(raw) for n, raw in files.items() if n.startswith('build/')}
    need(actual == expected and len(actual) >= 1000, 'Complete original compiled build')
    need(not any(n.startswith(('build/generated/', 'build/sim')) for n in actual),
         'Compiled inputs only, no runtime materialization')
    extras = PINS['nonbuild_files']
    need(set(files) == set(actual) | set(extras) | {'remote_once.py'}, 'Closed screen package')
    for name, identity in extras.items():
        need(item(files[name]) == identity, 'Frozen screen input/helper: ' + name)
    for destination, source in PINS['compile_records'].items():
        need(item(files[destination]) == receipt['files'][source], 'Original compiler evidence: ' + source)
    operation = json.loads(files['provenance/compile-operation.json'])
    status = json.loads(files['provenance/compile-status.json'])
    memory = json.loads(files['provenance/compile-memory.json'])
    initialized = json.loads(files['provenance/initialized-memory.json'])
    need(operation['status'] == 'PASS_COMPILED_MATCHED_ORDINARY_OPERATOR'
         and operation['compile_invocations'] == 1 and operation['runtime_sessions_requested'] == 0
         and operation['scientific_entrypoints'] == 0 and operation['stored_compute_images'] == 1000
         and operation['input_arrays_sha256'] == '9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1',
         'Qualified original represented matrix')
    need(status['known_terminated'] is True and status['returncode'] == 0, 'Compiler custody')
    need(memory['stored_compute_images'] == 1000 and memory['max_low_memory_end'] == 38688 <= 48128,
         'Original all-owner static memory qualification')
    need(initialized['status'] == 'PASS_FULL3000_COMPILED_PERMUTED_MATRIX_INITIALIZERS'
         and initialized['compute_images'] == 1000 and initialized['logical_elements_checked'] == 3108000
         and initialized['matrix_bytes_checked'] == 8976000, 'All original matrix initializer words')
    return dict(compile_receipt_sha256=COMPILE_RECEIPT_SHA, build_files=len(actual),
                checkpoint_update=55, geometry=[40,25], full_solver=False,
                driver=extras['simulator_driver.py'], checkpoint_manifest=extras['checkpoint/native-manifest.json'])


def verify_driver_result(value):
    for name, want in PINS['driver_contract'].items():
        need(type(value.get(name)) is type(want) and value[name] == want, 'Exact driver outcome: ' + name)
    protocol = value['protocol']
    for name, want in dict(runtime_sessions=1, entrypoint_calls=1, matrix_h2d_operations=0,
                           kahan_entrypoint_calls=0, full_solver_executed=False).items():
        need(type(protocol.get(name)) is type(want) and protocol[name] == want, 'Single ordinary protocol: ' + name)


def interrupt(signum, frame):
    raise RuntimeError('Bounded single-product runtime interrupted: ' + str(signum))


def main():
    result = dict(status='FAIL_PREFLIGHT', compile_invocations=0, runtime_sessions_requested=0,
                  start_entrypoints_max=1, H_applications_max=1, checkpoint_update=55,
                  automatic_retry=False, cleanup=False, full_solver_executed=False,
                  numerical_correctness_proven=False, numerical_audit_required=True,
                  performance_claimed=False, geometry=[40,25])
    support = None
    signal.signal(signal.SIGALRM, interrupt)
    signal.alarm(BOUNDS['runner_seconds'])
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        need(os.getuid() == 1000 and Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()
             == 'i-05427334d0e0bf830', 'Exact authorized instance and UID')
        manifest = json.loads((ROOT/'package-manifest.json').read_text())
        need(str(ROOT) == NAMESPACE == manifest['remote_namespace']
             and manifest['schema'] == 'parallel-checkpoint55-screen-v1'
             and manifest['bounds'] == BOUNDS and manifest['params'] == PARAMS
             and manifest['compile_invocations'] == 0 and manifest['runtime_sessions'] == 1
             and manifest['start_entrypoints_max'] == manifest['H_applications_max'] == 1
             and manifest['automatic_retry'] is False, 'Single ordinary product scope')
        need(time.time()+BOUNDS['runner_seconds'] < manifest['deadline_epoch'], 'Fresh deadline')
        paths = {}
        for path in ROOT.rglob('*'):
            need(not path.is_symlink(), 'No package symlinks')
            if path.is_file():
                paths[path.relative_to(ROOT).as_posix()] = path
        need(set(paths) == set(manifest['files']) | {'package-manifest.json'}, 'Closed initial inventory')
        files = {name: paths[name].read_bytes() for name in manifest['files']}
        need(all(item(raw) == manifest['files'][name] and not paths[name].stat().st_mode & 0o222
                 for name, raw in files.items()), 'Read-only authenticated package')
        need(validate_provenance(files) == manifest['provenance'], 'Same local and remote provenance')
        support = module(ROOT/'process_support.py', 'screen_process_support')
        elf = module(ROOT/'elf_gate.py', 'screen_elf_gate')
        initializer = module(ROOT/'elf_initializers.py', 'screen_elf_initializers')
        available = next(int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines()
                         if line.startswith('MemAvailable:'))
        resources = dict(memory_available_bytes=available, disk_free_bytes=shutil.disk_usage(ROOT).free)
        support.write('resources.json', resources)
        need(available >= 4*1024**3 and resources['disk_free_bytes'] >= 1024**3, 'Resource headroom; no cleanup')
        need(support.sha(IMAGE) == '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
             and support.sha(SDK/'cs_python') == '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6',
             'Frozen SDK image and helper')
        memory = elf.inspect_build(ROOT/'build', PARAMS, fabric_width=47, offset_x=4, offset_y=1)
        need(memory == json.loads(files['provenance/compile-memory.json']), 'All-owner static image replay')
        initialized = initializer.inspect_build(ROOT/'build', json.loads(files['initializer-manifest.json']))
        need(initialized == json.loads(files['provenance/initialized-memory.json']), 'All matrix initializer replay')
        support.write('preruntime-memory.json', memory)
        support.write('preruntime-initialized-memory.json', initialized)
        for name in ('logs', 'tmp'):
            (ROOT/name).mkdir(exist_ok=False)
        need(not (ROOT/'output').exists(), 'Fresh output')
        os.environ.update(TMPDIR=str(ROOT/'tmp'), APPTAINER_BINDPATH=f'{ROOT}:{ROOT}',
            SINGULARITY_BINDPATH=f'{ROOT}:{ROOT}', PYTHONDONTWRITEBYTECODE='1',
            OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PATH=str(SDK)+os.pathsep+os.environ['PATH'])
        args = [SDK/'cs_python', '-B', ROOT/'simulator_driver.py'] + [
            value.replace('{ROOT}', str(ROOT)) for value in PINS['driver_cli']]
        result.update(status='FAIL_RUNTIME', runtime_sessions_requested=1)
        passed = support.command('runtime', args, BOUNDS['runtime_seconds'], ROOT,
            dict(deadline_epoch=manifest['deadline_epoch'], trace_limit_bytes=BOUNDS['trace_limit_bytes'],
                 hostlog_limit_bytes=BOUNDS['hostlog_limit_bytes']))
        runtime = json.loads((ROOT/'logs/runtime.status.json').read_text())
        result.update(known_terminated=runtime['known_terminated'], runtime_returncode=runtime['returncode'])
        need(runtime['known_terminated'] is True, 'Owned runtime group terminated')
        traces = support.trace_inventory(ROOT)
        support.write('trace-state.json', traces)
        need(not traces['files'], 'No simulator traces enabled')
        need(all(item((ROOT/name).read_bytes()) == pin for name, pin in manifest['files'].items()),
             'All packaged files preserved')
        if not passed:
            return 2
        result['status'] = 'FAIL_POSTRUNTIME_CUSTODY'
        support.write('postruntime-memory.json', elf.recheck(ROOT/'build', memory, PARAMS))
        need(initializer.inspect_build(ROOT/'build', json.loads(files['initializer-manifest.json'])) == initialized,
             'Original matrix initializer files preserved')
        driver = json.loads((ROOT/'output/result.json').read_text())
        verify_driver_result(driver)
        result.update(status='PASS_PARALLEL_CHECKPOINT_READBACK_ONLY', driver_result_status=driver['status'])
        return 0
    except BaseException as exc:
        result['error'] = repr(exc)
        return 2
    finally:
        signal.alarm(0)
        with (ROOT/'operation.json').open('x') as stream:
            json.dump(result, stream, indent=2, allow_nan=False)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, interrupt)
    raise SystemExit(main())
