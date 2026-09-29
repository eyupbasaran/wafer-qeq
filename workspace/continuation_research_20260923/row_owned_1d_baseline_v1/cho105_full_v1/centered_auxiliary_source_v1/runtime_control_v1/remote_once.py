"""One cold centered paired auxiliary ABI8 solve; no compiler."""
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
PINS = {'cold_start': True, 'pilot_abi': 8, 'geometry': [7, 5], 'compile_records': {'provenance/operation.json': 'operation.json', 'provenance/compile-status.json': 'logs/compile.status.json', 'provenance/memory.json': 'memory.json', 'provenance/initialized-memory.json': 'initialized-memory.json', 'elf_gate.py': 'elf_gate.py', 'elf_initializers.py': 'elf_initializers.py', 'initializer-manifest.json': 'initializer-manifest.json', 'candidate-manifest.json': 'candidate-manifest.json'}, 'nonbuild_files': {'provenance/compile-receipt.json': {'bytes': 16589, 'sha256': '5146d47744ec9e0f227c4256618aa609cbf97839b67066fcdd43064952db7da8'}, 'provenance/operation.json': {'bytes': 813, 'sha256': '34ce51a0157bca6cbcc623df0c4e41f54b2dd195a8eeace5bfa84d62973da027'}, 'provenance/compile-status.json': {'bytes': 999, 'sha256': '18fb11b280ec5380821251382e33102d0c795446d62696779805b62ad7b1e275'}, 'provenance/memory.json': {'bytes': 156373, 'sha256': '59435d0925c6b64010bf505e0c661065a6e13793e972970fa37795100d4f0e3e'}, 'provenance/initialized-memory.json': {'bytes': 66862, 'sha256': '10c14b12325d5d896e3a0349ab50f2b1d3501dcfd1d70d7ad5c049d9874bf8c5'}, 'elf_gate.py': {'bytes': 15129, 'sha256': '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'}, 'elf_initializers.py': {'bytes': 10238, 'sha256': 'af710d6d791d173edd4d07eae94702b45d02d6f55ec1715e18fccd5df9135239'}, 'initializer-manifest.json': {'bytes': 35241, 'sha256': 'ae043d75190b022aea6f6cf77da8693cd2947ddbf6241404807924329248e887'}, 'candidate-manifest.json': {'bytes': 18188, 'sha256': '8ee7cd919e482d866741b08232c8183327f8fdb58131fe352e417e62be136feb'}, 'simulator_driver.py': {'bytes': 10774, 'sha256': '08a08a68f720fbf5f4de2898ce58fb2ba85a62ae0f4b129be9e9a4e2bd7bf774'}, 'contract.py': {'bytes': 6041, 'sha256': '2a0c51d36a0ab7e03b9d234571c3adede258874092036a8a6c1a96e8679938a7'}, 'fixture/manifest.json': {'bytes': 1333, 'sha256': 'ce468a01690dec0114e6b5ff4af7928d44e3210086e6807dc793c235462f3b51'}, 'fixture/driver-inputs.npz': {'bytes': 14963, 'sha256': '3fbbfd38e277c2fe55a70cc48766c63b608ff0a5d429f5e87b7722fe54ce86fa'}, 'process_support.py': {'bytes': 8593, 'sha256': '8ea873ce63b6b56a6f17118965b30a4b9269777da80490cc43d0e1abf8867083'}}, 'driver_cli': ['--build', '{ROOT}/build', '--fixture', '{ROOT}/fixture', '--output', '{ROOT}/output', '--fixture-manifest-sha256', 'ce468a01690dec0114e6b5ff4af7928d44e3210086e6807dc793c235462f3b51', '--candidate-manifest', '{ROOT}/candidate-manifest.json', '--compile-receipt', '{ROOT}/provenance/compile-receipt.json', '--compile-receipt-sha256', '5146d47744ec9e0f227c4256618aa609cbf97839b67066fcdd43064952db7da8'], 'driver_contract': {'status': 'PASS_ABI8_TERMINAL_READBACK_ONLY', 'runtime_sessions_requested': 1, 'entrypoint_calls': 1, 'matrix_h2d_operations': 0, 'compiler_invocations': 0, 'automatic_retry': False, 'cold_start': True, 'pilot_abi': 8, 'sdk_stop_returned': True, 'readback_complete': True, 'numerical_correctness_proven': False, 'performance_claimed': False, 'full_solver_qualified': False, 'complete_gather_verified': False, 'complete_runtime_matrix_persistence_verified': False}}
NAMESPACE = '/home/ubuntu/qeq-cho105-centered-auxiliary-20260923-runtime-v1'
JOB = 'qeq-cho105-centered-auxiliary-runtime-v1-20260923'
PRIOR_JOB = 'qeq-cho105-centered-auxiliary-compile-v1-20260923'
COMPILE_JOB = 'qeq-cho105-centered-auxiliary-compile-v1-20260923'
COMPILE_RECEIPT_SHA = '5146d47744ec9e0f227c4256618aa609cbf97839b67066fcdd43064952db7da8'
PARAMS = {'pcols': 7, 'prows': 5}
BOUNDS = {'runtime_seconds': 1200, 'runner_seconds': 1380, 'outer_seconds': 1440, 'transport_seconds': 1680, 'hostlog_limit_bytes': 8388608, 'trace_limit_bytes': 16777216, 'simlog_limit_bytes': 1048576}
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
    need(PINS.get('cold_start') is True and PINS.get('pilot_abi') == 8 and PINS.get('geometry') == [7, 5],
         'One fixed cold full-solver input on retained geometry')
    receipt_raw = files['provenance/compile-receipt.json']
    need(item(receipt_raw)['sha256'] == COMPILE_RECEIPT_SHA, 'Frozen compile receipt')
    receipt = json.loads(receipt_raw)
    need(receipt['job'] == COMPILE_JOB and receipt['returncode'] == 0, 'Successful exact compile')
    expected = {n: e for n, e in receipt['files'].items() if n.startswith('build/')}
    actual = {n: item(raw) for n, raw in files.items() if n.startswith('build/')}
    need(actual == expected and len(actual) >= 35, 'Complete original compiled build')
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
    need(operation['status'] == 'PASS_COMPILED_CHO105_CENTERED_AUXILIARY'
         and operation['compile_invocations'] == 1 and operation['runtime_sessions_requested'] == 0
         and operation['scientific_entrypoints'] == 0 and operation['stored_compute_images'] == 35
         and operation['input_arrays_sha256'] == '1b2b987fe9490cf89bcfc578a32d57b98937cae4eb5ee4f2a5e2e2d811e856fd',
         'Qualified original represented matrix')
    need(status['known_terminated'] is True and status['returncode'] == 0, 'Compiler custody')
    need(memory['stored_compute_images'] == 35 and memory['max_low_memory_end'] == 44384 <= 48128,
         'Original all-owner static memory qualification')
    need(initialized['status'] == 'PASS_CHO105_COMPILED_ROW_OWNED_CSR_INITIALIZERS'
         and initialized['compute_images'] == 35 and initialized['logical_elements_checked'] == 13860
         and initialized['matrix_bytes_checked'] == 41720, 'All original matrix initializer words')
    candidate=json.loads(files['candidate-manifest.json'])
    need(item(files['candidate-manifest.json'])==receipt['files']['candidate-manifest.json']
         and item(files['candidate-manifest.json'])['sha256']=='8ee7cd919e482d866741b08232c8183327f8fdb58131fe352e417e62be136feb','Frozen complete-row candidate')
    need({n[7:]:v for n,v in receipt['files'].items() if n.startswith('source/')}==candidate['sources']
         and len(candidate['sources'])==39,'All complete-row source hashes')
    need(candidate['params']==PARAMS and candidate['geometry']==[7,5] and candidate['abi_version']==8 and candidate['schema']=='cho105-centered-paired-auxiliary-source-v1' and candidate['max_H_traversals']==825 and candidate['max_updates_per_RHS']==400 and candidate['max_correction_rounds']==8 and candidate['final_online_eta']==5e-7 and candidate['final_neutrality']==2**-24
         and candidate['entrypoints']==['start'] and candidate['n']==105 and candidate['owners']==35 and candidate['capacity']==196,'Fixed one-call 1D ABI')
    return dict(compile_receipt_sha256=COMPILE_RECEIPT_SHA, build_files=len(actual),
                cold_start=True, pilot_abi=8, geometry=[7,5], full_solver_requested=True,
                driver=extras['simulator_driver.py'], input_manifest=extras['fixture/manifest.json'])


def verify_driver_result(value):
    for n,w in PINS['driver_contract'].items():
        need(type(value.get(n)) is type(w) and value[n]==w,'Exact 1D driver outcome '+n)
    need(value['primary_error'] is None and value['stop_error'] is None,'No SDK errors')
    need(value['counters']==dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,
        h2d_calls=1,start_launch_calls=1,d2h_calls=32,stop_calls=1),'One bounded 1D session')

def interrupt(signum, frame):
    raise RuntimeError('Bounded single-product runtime interrupted: ' + str(signum))


DETACHED_CONTRACT={'schema': 'disconnect-safe-namespace-transport-v1', 'kind': 'runtime', 'deadline_iso': '2026-09-23T22:00:00+03:00', 'deadline_utc': '2026-09-23T19:00:00+00:00', 'deadline_epoch': 1790190000, 'outer_seconds': 1440, 'publication_margin_seconds': 180, 'publication_absolute_alarm': True, 'original_bootstrap_sha256': '1e345f897d28a53ccd8394bde50a0caee33de99f928075949fcaaedabfe74b2c', 'initial_transport_files': ['.transport/launch-intent.json', '.transport/bootstrap-owner.json', '.transport/bootstrap.stdout', '.transport/bootstrap.stderr'], 'transport_log_limit_bytes': 8388608, 'automatic_retry': False, 'acknowledge_guard': False, 'arm_shutdown': False}


def detached_initial_transport(root,manifest):
    """Admit exactly four new transport artifacts, never an arbitrary directory."""
    import stat
    c=manifest.get('transport_contract')
    need(c==DETACHED_CONTRACT and manifest['deadline_epoch']==c['deadline_epoch'],
         'Exact source-bound detached transport contract')
    d=root/'.transport'
    need(d.is_dir() and not d.is_symlink() and d.stat().st_uid==os.getuid()
         and stat.S_IMODE(d.stat().st_mode)==0o700,'Private exact transport directory')
    paths={p.relative_to(root).as_posix():p for p in d.rglob('*') if p.is_file()}
    need(set(paths)==set(c['initial_transport_files']),'Closed four-file transport inventory')
    for name,p in paths.items():
        need(not p.is_symlink() and stat.S_ISREG(p.stat().st_mode) and p.stat().st_uid==os.getuid(),
             'Regular owned transport artifact '+name)
        mode=0o600 if name.endswith(('.stdout','.stderr')) else 0o400
        need(stat.S_IMODE(p.stat().st_mode)==mode,'Exact initial transport mode '+name)
        limit=c['transport_log_limit_bytes'] if name.endswith(('.stdout','.stderr')) else 8192
        need(p.stat().st_size<=limit,'Bounded transport artifact '+name)
    intent=json.loads(paths['.transport/launch-intent.json'].read_text())
    owner=json.loads(paths['.transport/bootstrap-owner.json'].read_text())
    need(intent['schema']=='detached-launch-intent-v1' and intent['job']==JOB
         and intent['namespace']==str(root) and intent['contract']==c
         and intent['package_manifest_sha256']==hashlib.sha256((root/'package-manifest.json').read_bytes()).hexdigest()
         and intent['automatic_retry'] is False and intent['acknowledge_guard'] is False
         and intent['arm_shutdown'] is False,'Detached launch intent binding')
    need(owner['role']=='detached-bootstrap' and type(owner['pid']) is int
         and owner['pid']==owner['pgid']==owner['sid'] and owner['pid']>1
         and type(owner['start_ticks']) is int and owner['start_ticks']>0,'Detached process identity')
    need(os.getppid()==owner['pid'] and os.getsid(owner['pid'])==owner['sid'],
         'Operation is the direct child of the detached bootstrap')
    raw=(root.__class__('/proc')/str(owner['pid'])/'stat').read_text()
    need(int(raw[raw.rfind(')')+2:].split()[19])==owner['start_ticks'],'Exact live bootstrap start ticks')
    return set(paths)


def main():
    result = dict(status='FAIL_PREFLIGHT', compile_invocations=0, runtime_sessions_requested=0,
                  start_entrypoints_max=1, H_applications_max=825, cold_start=True, pilot_abi=8,
                  automatic_retry=False, cleanup=False, full_solver_requested=True, full_solver_terminal_readback_complete=False,
                  numerical_correctness_proven=False, numerical_audit_required=True,
                  performance_claimed=False, geometry=[7,5])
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
             and manifest['schema'] == 'cho105-centered-auxiliary-runtime-v1'
             and manifest['bounds'] == BOUNDS and manifest['params'] == PARAMS
             and manifest['compile_invocations'] == 0 and manifest['runtime_sessions'] == 1
             and manifest['start_entrypoints_max'] == 1 and manifest['H_applications_max'] == 825
             and manifest['automatic_retry'] is False, 'One cold paired auxiliary full solve scope')
        need(time.time()+BOUNDS['runner_seconds'] < manifest['deadline_epoch'], 'Fresh deadline')
        paths = {}
        for path in ROOT.rglob('*'):
            need(not path.is_symlink(), 'No package symlinks')
            if path.is_file():
                paths[path.relative_to(ROOT).as_posix()] = path
        transport_files=detached_initial_transport(ROOT,manifest)
        need(set(paths) == set(manifest['files']) | {'package-manifest.json'} | transport_files, 'Closed initial inventory with exact detached transport')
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
        memory = elf.inspect_build(ROOT/'build', {'nrows': '105', 'ncols': '105', 'pcols': '7', 'prows': '5', 'max_row_group_nnz': '196'}, fabric_width=14, offset_x=4, offset_y=1)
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
        support.write('postruntime-memory.json', elf.recheck(ROOT/'build', memory, {'nrows': '105', 'ncols': '105', 'pcols': '7', 'prows': '5', 'max_row_group_nnz': '196'}))
        need(initializer.inspect_build(ROOT/'build', json.loads(files['initializer-manifest.json'])) == initialized,
             'Original matrix initializer files preserved')
        driver = json.loads((ROOT/'output/result.json').read_text())
        verify_driver_result(driver)
        result.update(status='PASS_CHO105_CENTERED_AUXILIARY_TERMINAL_READBACK_ONLY', driver_result_status=driver['status'], full_solver_terminal_readback_complete=True)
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
