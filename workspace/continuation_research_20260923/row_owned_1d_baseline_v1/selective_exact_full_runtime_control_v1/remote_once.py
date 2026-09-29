"""One cold ABI5 selective/exact full P2 solve; no compiler."""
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
PINS = {'cold_start': True, 'pilot_abi': 5, 'geometry': [40, 25], 'compile_records': {'provenance/operation.json': 'operation.json', 'provenance/compile-status.json': 'logs/compile.status.json', 'provenance/memory.json': 'memory.json', 'provenance/initialized-memory.json': 'initialized-memory.json', 'elf_gate.py': 'elf_gate.py', 'elf_initializers.py': 'elf_initializers.py', 'initializer-manifest.json': 'initializer-manifest.json', 'candidate-manifest.json': 'candidate-manifest.json'}, 'nonbuild_files': {'provenance/compile-receipt.json': {'bytes': 298580, 'sha256': 'cb0fff9fce80b401f74d92648bb45ad4ed36f2422b9fbad91708b48efbbd40f1'}, 'provenance/operation.json': {'bytes': 834, 'sha256': '577c8eb1ade011e1b2518c0b3407c6acf044cd506ac8b903783bf6ba5609e78b'}, 'provenance/compile-status.json': {'bytes': 1012, 'sha256': '86ca01a4c522e803fcdc853f8bb697e7e28dc9633ed16645f72ea7cced853cc2'}, 'provenance/memory.json': {'bytes': 3204262, 'sha256': '369fba8c65e9ae6607b0a03eae575d22d5ba64ad65c99544d62f7883d20ac925'}, 'provenance/initialized-memory.json': {'bytes': 1899752, 'sha256': 'ec7f3ede9dcb8209b7736f0d9f0c559f6bec48bf81e854c8ce7af703271bff13'}, 'elf_gate.py': {'bytes': 15129, 'sha256': '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'}, 'elf_initializers.py': {'bytes': 10263, 'sha256': 'aee81af3d53619d992ac3a626acbb3e697900afb3100e5055e6ef4f4652a3ebd'}, 'initializer-manifest.json': {'bytes': 979237, 'sha256': 'da63064fa76b12dffc4ba43d860da480e9c508ee84fb8b783850fde1d3802aab'}, 'candidate-manifest.json': {'bytes': 291916, 'sha256': '72ead088882f2602e2f4789c180e7e223da579d4639140004ad10a080d616a34'}, 'simulator_driver.py': {'bytes': 10460, 'sha256': 'ff3b3dd3c65ec4f9efbe79060120faa39ea73c4df5fc4c1139ac624cc5635afd'}, 'contract.py': {'bytes': 5290, 'sha256': '78c267e838fce2e59b1078f4caadd6c8c70100576eb9a374428484c0a6f3704a'}, 'fixture/manifest.json': {'bytes': 1460, 'sha256': '4ffb3933bb750278f3c876c9ffd04738103c0260a32b09508d2ecbd412939cd0'}, 'fixture/driver-inputs.npz': {'bytes': 76383, 'sha256': 'e3a4e23d05b19dd591e6cfe65476889bc39e15d6502ea90148ead213d5d0cb25'}, 'process_support.py': {'bytes': 8593, 'sha256': '8ea873ce63b6b56a6f17118965b30a4b9269777da80490cc43d0e1abf8867083'}}, 'driver_cli': ['--build', '{ROOT}/build', '--fixture', '{ROOT}/fixture', '--output', '{ROOT}/output', '--fixture-manifest-sha256', '4ffb3933bb750278f3c876c9ffd04738103c0260a32b09508d2ecbd412939cd0', '--candidate-manifest', '{ROOT}/candidate-manifest.json', '--compile-receipt', '{ROOT}/provenance/compile-receipt.json', '--compile-receipt-sha256', 'cb0fff9fce80b401f74d92648bb45ad4ed36f2422b9fbad91708b48efbbd40f1'], 'driver_contract': {'status': 'PASS_ABI5_TERMINAL_READBACK_ONLY', 'runtime_sessions_requested': 1, 'entrypoint_calls': 1, 'matrix_h2d_operations': 0, 'compiler_invocations': 0, 'automatic_retry': False, 'cold_start': True, 'pilot_abi': 5, 'sdk_stop_returned': True, 'readback_complete': True, 'numerical_correctness_proven': False, 'performance_claimed': False, 'full_solver_qualified': False, 'complete_gather_verified': False, 'complete_runtime_matrix_persistence_verified': False}}
NAMESPACE = '/home/ubuntu/qeq-row-owned1d-selective-exact-full-20260923-runtime-v1'
JOB = 'qeq-row-owned1d-selective-exact-full-runtime-v1-20260923'
PRIOR_JOB = 'qeq-row-owned1d-selective-exact-full-compile-v1-20260923'
COMPILE_JOB = 'qeq-row-owned1d-selective-exact-full-compile-v1-20260923'
COMPILE_RECEIPT_SHA = 'cb0fff9fce80b401f74d92648bb45ad4ed36f2422b9fbad91708b48efbbd40f1'
PARAMS = {'nrows': 3000, 'ncols': 3000, 'pcols': 40, 'prows': 25, 'max_row_group_nnz': 1310}
BOUNDS = {'runtime_seconds': 5400, 'runner_seconds': 5580, 'outer_seconds': 5640, 'transport_seconds': 5880, 'hostlog_limit_bytes': 8388608, 'trace_limit_bytes': 16777216, 'simlog_limit_bytes': 1048576}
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
    need(PINS.get('cold_start') is True and PINS.get('pilot_abi') == 5 and PINS.get('geometry') == [40, 25],
         'One fixed cold full-solver input on retained geometry')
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
    operation = json.loads(files['provenance/operation.json'])
    status = json.loads(files['provenance/compile-status.json'])
    memory = json.loads(files['provenance/memory.json'])
    initialized = json.loads(files['provenance/initialized-memory.json'])
    need(operation['status'] == 'PASS_COMPILED_ROW_OWNED1D_SELECTIVE_EXACT_FULL_P2_SOLVER'
         and operation['compile_invocations'] == 1 and operation['runtime_sessions_requested'] == 0
         and operation['scientific_entrypoints'] == 0 and operation['stored_compute_images'] == 1000
         and operation['input_arrays_sha256'] == '5f28a2e26c6dab624caf5b054f5409a27434cd5cfd3727643b74837b1fa92d7a',
         'Qualified original represented matrix')
    need(status['known_terminated'] is True and status['returncode'] == 0, 'Compiler custody')
    need(memory['stored_compute_images'] == 1000 and memory['max_low_memory_end'] == 45360 <= 48128,
         'Original all-owner static memory qualification')
    need(initialized['status'] == 'PASS_FULL3000_COMPILED_ROW_OWNED_CSR_INITIALIZERS'
         and initialized['compute_images'] == 1000 and initialized['logical_elements_checked'] == 2624000
         and initialized['matrix_bytes_checked'] == 7876000, 'All original matrix initializer words')
    candidate=json.loads(files['candidate-manifest.json'])
    need(item(files['candidate-manifest.json'])==receipt['files']['candidate-manifest.json']
         and item(files['candidate-manifest.json'])['sha256']=='72ead088882f2602e2f4789c180e7e223da579d4639140004ad10a080d616a34','Frozen complete-row candidate')
    need({n[7:]:v for n,v in receipt['files'].items() if n.startswith('source/')}==candidate['sources']
         and len(candidate['sources'])==1004,'All complete-row source hashes')
    need(candidate['parameters']==PARAMS and candidate['abi_version']==5 and candidate['epoch_range']==[1,400] and candidate['ordinary_mode']==0
         and candidate['external_starts_max']==1,'Fixed one-call 1D ABI')
    return dict(compile_receipt_sha256=COMPILE_RECEIPT_SHA, build_files=len(actual),
                cold_start=True, pilot_abi=5, geometry=[40,25], full_solver_requested=True,
                driver=extras['simulator_driver.py'], input_manifest=extras['fixture/manifest.json'])


def verify_driver_result(value):
    for n,w in PINS['driver_contract'].items():
        need(type(value.get(n)) is type(w) and value[n]==w,'Exact 1D driver outcome '+n)
    need(value['primary_error'] is None and value['stop_error'] is None,'No SDK errors')
    need(value['counters']==dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,
        h2d_calls=1,start_launch_calls=1,d2h_calls=27,stop_calls=1),'One bounded 1D session')

def interrupt(signum, frame):
    raise RuntimeError('Bounded single-product runtime interrupted: ' + str(signum))


def main():
    result = dict(status='FAIL_PREFLIGHT', compile_invocations=0, runtime_sessions_requested=0,
                  start_entrypoints_max=1, H_applications_max=400, cold_start=True, pilot_abi=5,
                  automatic_retry=False, cleanup=False, full_solver_requested=True, full_solver_terminal_readback_complete=False,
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
             and manifest['schema'] == 'row-owned1d-selective-exact-full-P2-runtime-v1'
             and manifest['bounds'] == BOUNDS and manifest['params'] == PARAMS
             and manifest['compile_invocations'] == 0 and manifest['runtime_sessions'] == 1
             and manifest['start_entrypoints_max'] == 1 and manifest['H_applications_max'] == 400
             and manifest['automatic_retry'] is False, 'One cold full P2 solve scope')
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
        need(memory == json.loads(files['provenance/memory.json']), 'All-owner static image replay')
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
        result.update(status='PASS_ROW_OWNED1D_SELECTIVE_EXACT_FULL_P2_TERMINAL_READBACK_ONLY', driver_result_status=driver['status'], full_solver_terminal_readback_complete=True)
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
