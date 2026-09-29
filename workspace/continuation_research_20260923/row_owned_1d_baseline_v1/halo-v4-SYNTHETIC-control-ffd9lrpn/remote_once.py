"""One fixed12-call scalar SUM benchmark; no QEq or compiler."""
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
PINS={'geometry': [4, 3], 'sequence': [[1, 1], [2, 2], [3, 1]], 'static_memory_end': 35952, 'candidate_sha256': 'd71429ed453bc56e17c8433504459ffae966402f4e747ba4eb4de86b7213f852', 'fatal_supervisor_sha256': 'b40e8af2863fe3e35356f55e98d291e786228312bb3e25ae37739d11c78ac3a7', 'compile_records': {'provenance/operation.json': 'operation.json', 'provenance/logs/compile.status.json': 'logs/compile.status.json', 'provenance/initialized-memory.json': 'initialized-memory.json', 'provenance/memory.json': 'memory.json', 'provenance/initializer-manifest.json': 'initializer-manifest.json', 'elf_gate.py': 'elf_gate.py', 'candidate-manifest.json': 'candidate-manifest.json'}, 'nonbuild_files': {'provenance/retrieval-manifest.json': {'bytes': 7799, 'sha256': 'f9731414fa74f15890b0fbc3110c8e47a75a479f492e5a571a176f54f1b31a89'}, 'provenance/compile-ack.json': {'bytes': 673, 'sha256': '70579eabaa9393e0dc0898c502e0fa58dc16b33302d9e89ef735064a1026e82a'}, 'provenance/operation.json': {'bytes': 257, 'sha256': '4f31279455e3db4445ef01af825e14a00cdfbe94592cc8b0f454b5d1111b328b'}, 'provenance/logs/compile.status.json': {'bytes': 950, 'sha256': '4cd3b1add5a7f7b08787af7f135a563e1c85f35a49dfe8f9360d26e2ae091471'}, 'provenance/initialized-memory.json': {'bytes': 37034, 'sha256': '94275529d3d5dc376abcfce808ccd5a873c925ceb67b4c55ac5a8b4f2fac3905'}, 'provenance/memory.json': {'bytes': 83413, 'sha256': '7c90f811879a1df182fc98f8bee8c6329d3bffbe5a091f3a26bd80b4fd384258'}, 'provenance/initializer-manifest.json': {'bytes': 21345, 'sha256': 'fdd1f48cb5359bbca9bee3436723f50e2d7a5f41ef4b33b1a1bbbd96defe87f3'}, 'elf_gate.py': {'bytes': 15129, 'sha256': '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'}, 'candidate-manifest.json': {'bytes': 18940, 'sha256': 'd71429ed453bc56e17c8433504459ffae966402f4e747ba4eb4de86b7213f852'}, 'simulator_driver.py': {'bytes': 10446, 'sha256': 'fb801cd5d9fdf59fefa553773f34a17d59a2a3c3013d5b63a93373145116f77a'}, 'contract.py': {'bytes': 6272, 'sha256': 'c40af86e965c4d0245bd15278479ae7b36ce6e35f44c03e94144aba76ff2a999'}, 'compile_admission.py': {'bytes': 2951, 'sha256': 'ba8689f8b7516bc15f472b8525be44967741a56417bda15e34dc94835add22e7'}, 'elf_metadata.py': {'bytes': 8837, 'sha256': '6469be27235e969c7ee21443a29dcc7d7c7d7d2ceaec4bea5a7c10f675dcc26d'}, 'initializer-replay.json': {'bytes': 39762, 'sha256': 'cc6c243e19ec24b2ec3a26a7edfc0c736770588f32195daf43991f6d2e4d8a88'}, 'inputs/manifest.json': {'bytes': 2332, 'sha256': 'ca60ebebcdcd27ed6d3ccf0e5afc4699ec9ba3ed6090f643640ceeaa67c0d265'}, 'inputs/inputs.npz': {'bytes': 2166, 'sha256': 'fa8d80d0c4dc1cf7db468ff716ea19d058a36ef656c449e4b136f0f4526adaea'}, 'process_support.py': {'bytes': 9055, 'sha256': 'b40e8af2863fe3e35356f55e98d291e786228312bb3e25ae37739d11c78ac3a7'}}, 'original_operation_sha256': '4f31279455e3db4445ef01af825e14a00cdfbe94592cc8b0f454b5d1111b328b', 'initializer_replay_sha256': 'cc6c243e19ec24b2ec3a26a7edfc0c736770588f32195daf43991f6d2e4d8a88', 'inputs_manifest_sha256': 'ca60ebebcdcd27ed6d3ccf0e5afc4699ec9ba3ed6090f643640ceeaa67c0d265', 'compile_ack_sha256': '70579eabaa9393e0dc0898c502e0fa58dc16b33302d9e89ef735064a1026e82a', 'driver_cli': ['--build', '{ROOT}/build', '--inputs', '{ROOT}/inputs', '--output', '{ROOT}/output', '--candidate-manifest', '{ROOT}/candidate-manifest.json', '--compile-receipt', '{ROOT}/provenance/retrieval-manifest.json', '--compile-ack', '{ROOT}/provenance/compile-ack.json', '--inputs-manifest-sha256', 'ca60ebebcdcd27ed6d3ccf0e5afc4699ec9ba3ed6090f643640ceeaa67c0d265', '--compile-receipt-sha256', 'f9731414fa74f15890b0fbc3110c8e47a75a479f492e5a571a176f54f1b31a89', '--compile-ack-sha256', '70579eabaa9393e0dc0898c502e0fa58dc16b33302d9e89ef735064a1026e82a'], 'driver_contract': {'status': 'PASS_SMALL_HALO_THREE_CALL_READBACK_ONLY', 'runtime_sessions_requested': 1, 'entrypoint_calls': 3, 'compiler_invocations': 0, 'matrix_h2d_operations': 0, 'expected_output_h2d_operations': 0, 'automatic_retry': False, 'sdk_stop_returned': True, 'readback_complete': True, 'native_execution_proven': False, 'transport_qualified': False, 'solver_qualified': False, 'performance_claimed': False}, 'driver_proof': {'candidate_manifest_sha256': 'd71429ed453bc56e17c8433504459ffae966402f4e747ba4eb4de86b7213f852', 'compile_receipt_sha256': 'f9731414fa74f15890b0fbc3110c8e47a75a479f492e5a571a176f54f1b31a89', 'compile_ack_sha256': '70579eabaa9393e0dc0898c502e0fa58dc16b33302d9e89ef735064a1026e82a', 'compile_job': 'qeq-concurrent-halo12-compile-v3-20260923', 'compile_namespace': '/home/ubuntu/qeq-concurrent-halo12-20260923-compile-v3', 'exact_compiled_inventory': True, 'initializer_objects': 72, 'compile_ACK_verified': True, 'independent_outer_ELF_replay_required': True, 'initializer_correction': {'original_status': 'PASS_COMPILED_SMALL_CONCURRENT_HALO_TRANSPORT', 'original_returncode': 0, 'original_receipt_sha256': 'f9731414fa74f15890b0fbc3110c8e47a75a479f492e5a571a176f54f1b31a89', 'format_failure_exception_used': False, 'actual_initializer_objects_verified': 72, 'original_failure_relabelled': False}, 'native_execution_proven': False, 'inputs_manifest_sha256': 'ca60ebebcdcd27ed6d3ccf0e5afc4699ec9ba3ed6090f643640ceeaa67c0d265', 'inputs_archive': {'bytes': 2166, 'sha256': 'fa8d80d0c4dc1cf7db468ff716ea19d058a36ef656c449e4b136f0f4526adaea'}}}
NAMESPACE='/home/ubuntu/qeq-concurrent-halo12-20260923-runtime-v4'
JOB='qeq-concurrent-halo12-runtime-v4-20260923'
PRIOR_JOB='qeq-concurrent-halo12-compile-v3-20260923'
COMPILE_JOB='qeq-concurrent-halo12-compile-v3-20260923'
COMPILE_RECEIPT_SHA='f9731414fa74f15890b0fbc3110c8e47a75a479f492e5a571a176f54f1b31a89'
PARAMS={'pcols': 4, 'prows': 3}
BOUNDS={'runtime_seconds': 600, 'runner_seconds': 780, 'outer_seconds': 840, 'transport_seconds': 1080, 'hostlog_limit_bytes': 8388608, 'trace_limit_bytes': 16777216, 'simlog_limit_bytes': 1048576}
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
    need(PINS['geometry']==[4,3] and PINS['sequence']==[[1,1],[2,2],[3,1]],'Fixed three-entry transport')
    raw=files['provenance/retrieval-manifest.json'];need(item(raw)['sha256']==COMPILE_RECEIPT_SHA,'Exact actual compiler receipt')
    receipt=json.loads(raw);need(receipt['job']==COMPILE_JOB and type(receipt['returncode']) is int and receipt['returncode']==0,'Successful compile required')
    built={n:v for n,v in receipt['files'].items() if n.startswith('build/')};actual={n:item(v) for n,v in files.items() if n.startswith('build/')}
    need(actual==built and 13<=len(actual)<128,'Closed actual build')
    extras=PINS['nonbuild_files'];need(set(files)==set(built)|set(extras)|{'remote_once.py'},'Closed oracle-free package')
    for name,pin in extras.items():need(item(files[name])==pin,'Exact package '+name)
    for name,source in PINS['compile_records'].items():need(item(files[name])==receipt['files'][source],'Authenticated compiler record '+source)
    op=json.loads(files['provenance/operation.json']);candidate=json.loads(files['candidate-manifest.json'])
    need(item(files['provenance/operation.json'])['sha256']==PINS['original_operation_sha256'] and op['status']=='PASS_COMPILED_SMALL_CONCURRENT_HALO_TRANSPORT'
        and op['compile_invocations']==1 and op['runtime_sessions_requested']==0,'One genuinely successful compiler')
    need(item(files['candidate-manifest.json'])['sha256']==PINS['candidate_sha256']==op['candidate_manifest_sha256'] and candidate['parameters']==PARAMS
        and len(candidate['sources'])==16 and {n[7:]:v for n,v in receipt['files'].items() if n.startswith('source/')}==candidate['sources'],'Exact corrected source')
    memory=json.loads(files['provenance/memory.json']);need(memory['stored_compute_images']==12 and memory['max_low_memory_end']==PINS['static_memory_end']<=48128,'All12 static reserve')
    raw=files['initializer-replay.json'];need(item(raw)['sha256']==PINS['initializer_replay_sha256'],'Exact initializer snapshot')
    initialized=json.loads(raw);need(initialized==dict(status='PASS_ACTUAL_SUCCESSFUL_COMPILE_INITIALIZERS',compile_receipt_sha256=COMPILE_RECEIPT_SHA,
        compile_ack_sha256=PINS['compile_ack_sha256'],initializer_proof=json.loads(files['provenance/initialized-memory.json'])),'Successful compiler initializer join')
    need(item(files['process_support.py'])['sha256']==PINS['fatal_supervisor_sha256'],'Explicit new scoped fatal supervisor')
    return dict(candidate_manifest_sha256=PINS['candidate_sha256'],compile_receipt_sha256=COMPILE_RECEIPT_SHA,
        original_compile_status=op['status'],original_compile_returncode=0,initializer_replay_sha256=PINS['initializer_replay_sha256'],
        inputs_manifest_sha256=PINS['inputs_manifest_sha256'],geometry=[4,3],sequence=[[1,1],[2,2],[3,1]],matrix_present=False,solver_qualified=False)


def verify_driver_result(value):
    for n,w in PINS['driver_contract'].items():need(type(value.get(n)) is type(w) and value[n]==w,'Exact transport outcome '+n)
    need(value['primary_error'] is None and value['stop_error'] is None,'No SDK errors')
    need(value['counters']==dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=6,start_launch_calls=3,d2h_calls=72,stop_calls=1),'One fixed three-entry session')
    need(value['provenance']==PINS['driver_proof'],'Actual source/input/compile binding')

def host_preflight(root,files):
    # Ubuntu /usr/bin/python3 has no NumPy. Never import simulator_driver here.
    # Full NPZ semantics and driver.preflight run in cs_python before SdkRuntime.
    manifest_raw=files['inputs/manifest.json'];manifest=json.loads(manifest_raw)
    need(item(manifest_raw)['sha256']==PINS['inputs_manifest_sha256'],'Exact input manifest bytes')
    need(manifest['schema']=='small-halo-input-only-v1' and manifest['candidate_manifest_sha256']==PINS['candidate_sha256']
        and manifest['numerical_outputs_in_archive'] is False,'Input-only source contract')
    need(item(files['inputs/inputs.npz'])==manifest['archive']==PINS['driver_proof']['inputs_archive'],'Exact input archive bytes')
    initialized=module(root/'elf_metadata.py','host_halo_initializer').inspect_build(root/'build',json.loads(files['provenance/initializer-manifest.json']))
    need(initialized==json.loads(files['initializer-replay.json'])['initializer_proof'],'Actual all72 ELF metadata bytes before container')
    return dict(status='PASS_STDLIB_HOST_ELF_AND_INPUT_IDENTITIES_ONLY',candidate_manifest_sha256=PINS['candidate_sha256'],
        compile_receipt_sha256=COMPILE_RECEIPT_SHA,initializer_replay_sha256=PINS['initializer_replay_sha256'],
        inputs_manifest_sha256=PINS['inputs_manifest_sha256'],inputs_archive=manifest['archive'],initializer_objects=72,
        host_numpy_imported=False,input_array_semantics_checked_here=False,full_driver_preflight_required_before_SDK=True,
        native_execution_proven=False)

def interrupt(signum, frame):
    raise RuntimeError('Bounded single-product runtime interrupted: ' + str(signum))


DETACHED_CONTRACT={'schema': 'disconnect-safe-namespace-transport-v1', 'kind': 'runtime', 'deadline_iso': '2026-09-23T22:00:00+03:00', 'deadline_utc': '2026-09-23T19:00:00+00:00', 'deadline_epoch': 1790190000, 'outer_seconds': 840, 'publication_margin_seconds': 180, 'publication_absolute_alarm': True, 'original_bootstrap_sha256': '9440463218a2852f7b982dd9809a099b4ac1cdb97b633fa835ba9b71ff85cf2c', 'initial_transport_files': ['.transport/launch-intent.json', '.transport/bootstrap-owner.json', '.transport/bootstrap.stdout', '.transport/bootstrap.stderr'], 'transport_log_limit_bytes': 8388608, 'automatic_retry': False, 'acknowledge_guard': False, 'arm_shutdown': False}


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
                  start_entrypoints_max=3, H_applications_max=0, transport_entries=3, guard_collectives=9,
                  automatic_retry=False, cleanup=False, full_solver_executed=False,
                  numerical_correctness_proven=False, numerical_audit_required=True,
                  performance_claimed=False, geometry=[4,3])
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
             and manifest['schema'] == 'concurrent-halo12-three-entry-runtime-v4'
             and manifest['bounds'] == BOUNDS and manifest['params'] == PARAMS
             and manifest['compile_invocations'] == 0 and manifest['runtime_sessions'] == 1
             and manifest['start_entrypoints_max']==3 and manifest['H_applications_max']==0 and manifest['transport_entries']==3 and manifest['guard_collectives']==9
             and manifest['automatic_retry'] is False, 'Single ordinary product scope')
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
        available = next(int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines()
                         if line.startswith('MemAvailable:'))
        resources = dict(memory_available_bytes=available, disk_free_bytes=shutil.disk_usage(ROOT).free)
        support.write('resources.json', resources)
        need(available >= 4*1024**3 and resources['disk_free_bytes'] >= 1024**3, 'Resource headroom; no cleanup')
        need(support.sha(IMAGE) == '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
             and support.sha(SDK/'cs_python') == '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6',
             'Frozen SDK image and helper')
        memory = elf.inspect_build(ROOT/'build', PARAMS, fabric_width=11, offset_x=4, offset_y=1)
        need(memory == json.loads(files['provenance/memory.json']), 'All-owner static image replay')
        support.write('preruntime-memory.json', memory)
        support.write('preruntime-admission.json', host_preflight(ROOT, files))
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
        initialized = module(ROOT/'elf_metadata.py', 'post_halo_initializer').inspect_build(ROOT/'build', json.loads(files['provenance/initializer-manifest.json']))
        need(initialized == json.loads(files['initializer-replay.json'])['initializer_proof'], 'All original compiled metadata payload bytes preserved')
        driver = json.loads((ROOT/'output/result.json').read_text())
        verify_driver_result(driver)
        result.update(status='PASS_SMALL_HALO_THREE_ENTRY_READBACK_ONLY', driver_result_status=driver['status'])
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
