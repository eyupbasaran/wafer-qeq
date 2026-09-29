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
PINS={'geometry': [4, 3], 'sequence': [[1, 1], [2, 2], [3, 1]], 'static_memory_end': 35952, 'candidate_sha256': '76f50f2891c211ad6e4d8403966518ffb7b535310d048cfb0a9ef2da457fffd0', 'compile_records': {'provenance/operation.json': 'operation.json', 'provenance/logs/compile.status.json': 'logs/compile.status.json', 'provenance/memory.json': 'memory.json', 'provenance/initializer-manifest.json': 'initializer-manifest.json', 'elf_gate.py': 'elf_gate.py', 'candidate-manifest.json': 'candidate-manifest.json'}, 'nonbuild_files': {'provenance/retrieval-manifest.json': {'bytes': 9563, 'sha256': '2290b3db41813e110f462a6283590eaf52742da17e6479e92ae0d277bd6d1110'}, 'provenance/compile-ack.json': {'bytes': 969, 'sha256': 'a83395459582f2dec145b4404a24a79d5421cb998f5031d065931095eab71fb9'}, 'provenance/operation.json': {'bytes': 510, 'sha256': 'd57af8326cb523798a5bf4d795812a6c32b40d771c1392fbcfd7ba0e9539aeba'}, 'provenance/logs/compile.status.json': {'bytes': 950, 'sha256': '4cd3b1add5a7f7b08787af7f135a563e1c85f35a49dfe8f9360d26e2ae091471'}, 'provenance/memory.json': {'bytes': 83413, 'sha256': '7c90f811879a1df182fc98f8bee8c6329d3bffbe5a091f3a26bd80b4fd384258'}, 'provenance/initializer-manifest.json': {'bytes': 21345, 'sha256': 'fdd1f48cb5359bbca9bee3436723f50e2d7a5f41ef4b33b1a1bbbd96defe87f3'}, 'elf_gate.py': {'bytes': 15129, 'sha256': '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'}, 'candidate-manifest.json': {'bytes': 18155, 'sha256': '76f50f2891c211ad6e4d8403966518ffb7b535310d048cfb0a9ef2da457fffd0'}, 'simulator_driver.py': {'bytes': 10452, 'sha256': '18e49593b346d6ede02a75d7b86e0d41dea17126bce17ba2573408b065e81a9b'}, 'contract.py': {'bytes': 6272, 'sha256': 'cf1fa327065f3a18e3ebd44d713cf47d02be1c537b23dadd16c4dcea0a65eb32'}, 'compile_admission.py': {'bytes': 3394, 'sha256': '474f612f1cd006ccd7369945cc7ba458aa949835ed1a224e90caab38bf8a9c08'}, 'elf_metadata.py': {'bytes': 8837, 'sha256': '6469be27235e969c7ee21443a29dcc7d7c7d7d2ceaec4bea5a7c10f675dcc26d'}, 'initializer-replay.json': {'bytes': 43017, 'sha256': '95746541b8bf9a1c1b8f5932564529e759f70615d4aa2cd49de07da390990132'}, 'inputs/manifest.json': {'bytes': 2426, 'sha256': '986fad6be73e54808b15606654c1ce19f1d811452dc2bc128e290a509091e81d'}, 'inputs/inputs.npz': {'bytes': 2166, 'sha256': 'fa8d80d0c4dc1cf7db468ff716ea19d058a36ef656c449e4b136f0f4526adaea'}, 'process_support.py': {'bytes': 7295, 'sha256': '944baa8444c9720a812b8f2f4e4d5f02342df889650df2c22db27e3e2071712d'}}, 'original_operation_sha256': 'd57af8326cb523798a5bf4d795812a6c32b40d771c1392fbcfd7ba0e9539aeba', 'initializer_replay_sha256': '95746541b8bf9a1c1b8f5932564529e759f70615d4aa2cd49de07da390990132', 'inputs_manifest_sha256': '986fad6be73e54808b15606654c1ce19f1d811452dc2bc128e290a509091e81d', 'compile_ack_sha256': 'a83395459582f2dec145b4404a24a79d5421cb998f5031d065931095eab71fb9', 'driver_cli': ['--build', '{ROOT}/build', '--inputs', '{ROOT}/inputs', '--output', '{ROOT}/output', '--candidate-manifest', '{ROOT}/candidate-manifest.json', '--compile-receipt', '{ROOT}/provenance/retrieval-manifest.json', '--compile-ack', '{ROOT}/provenance/compile-ack.json', '--inputs-manifest-sha256', '986fad6be73e54808b15606654c1ce19f1d811452dc2bc128e290a509091e81d', '--compile-receipt-sha256', '2290b3db41813e110f462a6283590eaf52742da17e6479e92ae0d277bd6d1110', '--compile-ack-sha256', 'a83395459582f2dec145b4404a24a79d5421cb998f5031d065931095eab71fb9'], 'driver_contract': {'status': 'PASS_SMALL_HALO_THREE_CALL_READBACK_ONLY', 'runtime_sessions_requested': 1, 'entrypoint_calls': 3, 'compiler_invocations': 0, 'matrix_h2d_operations': 0, 'expected_output_h2d_operations': 0, 'automatic_retry': False, 'sdk_stop_returned': True, 'readback_complete': True, 'native_execution_proven': False, 'transport_qualified': False, 'solver_qualified': False, 'performance_claimed': False}, 'driver_proof': {'candidate_manifest_sha256': '76f50f2891c211ad6e4d8403966518ffb7b535310d048cfb0a9ef2da457fffd0', 'compile_receipt_sha256': '2290b3db41813e110f462a6283590eaf52742da17e6479e92ae0d277bd6d1110', 'compile_ack_sha256': 'a83395459582f2dec145b4404a24a79d5421cb998f5031d065931095eab71fb9', 'compile_job': 'qeq-concurrent-halo12-compile-v2-20260923', 'compile_namespace': '/home/ubuntu/qeq-concurrent-halo12-20260923-compile-v2', 'exact_compiled_inventory': True, 'initializer_objects': 72, 'compile_ACK_verified': True, 'independent_outer_ELF_replay_required': True, 'initializer_correction': {'original_status': 'FAIL_INITIALIZERS', 'original_returncode': 2, 'original_receipt_sha256': '2290b3db41813e110f462a6283590eaf52742da17e6479e92ae0d277bd6d1110', 'separate_initializer_replay_sha256': '95746541b8bf9a1c1b8f5932564529e759f70615d4aa2cd49de07da390990132', 'actual_file_backed_NOBITS_bytes_verified': 144, 'original_failure_relabelled': False}, 'native_execution_proven': False, 'inputs_manifest_sha256': '986fad6be73e54808b15606654c1ce19f1d811452dc2bc128e290a509091e81d', 'inputs_archive': {'bytes': 2166, 'sha256': 'fa8d80d0c4dc1cf7db468ff716ea19d058a36ef656c449e4b136f0f4526adaea'}}}
NAMESPACE='/home/ubuntu/qeq-concurrent-halo12-20260923-runtime-v3'
JOB='qeq-concurrent-halo12-runtime-v3-20260923'
PRIOR_JOB='qeq-concurrent-halo12-runtime-v2-20260923'
COMPILE_JOB='qeq-concurrent-halo12-compile-v2-20260923'
COMPILE_RECEIPT_SHA='2290b3db41813e110f462a6283590eaf52742da17e6479e92ae0d277bd6d1110'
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
    need(PINS['geometry']==[4,3] and PINS['sequence']==[[1,1],[2,2],[3,1]],'Fixed three-entry small transport')
    raw=files['provenance/retrieval-manifest.json'];need(item(raw)['sha256']==COMPILE_RECEIPT_SHA,'Actual preserved compile receipt')
    receipt=json.loads(raw);need(receipt['job']==COMPILE_JOB and type(receipt['returncode']) is int and receipt['returncode']==2,'Preserved FAIL_INITIALIZERS returncode')
    built={n:v for n,v in receipt['files'].items() if n.startswith('build/')};actual={n:item(v) for n,v in files.items() if n.startswith('build/')}
    need(actual==built and 13<=len(actual)<128,'Closed original build inventory')
    extras=PINS['nonbuild_files'];need(set(files)==set(built)|set(extras)|{'remote_once.py'},'Closed oracle-free package')
    for n,w in extras.items():need(item(files[n])==w,'Exact packaged source/input '+n)
    for n,original in PINS['compile_records'].items():need(item(files[n])==receipt['files'][original],'Compiled evidence '+original)
    op=json.loads(files['provenance/operation.json']);candidate=json.loads(files['candidate-manifest.json'])
    need(item(files['provenance/operation.json'])['sha256']==PINS['original_operation_sha256'] and op['status']=='FAIL_INITIALIZERS'
        and op['error']=="ValueError('NOBITS fully inside PT_LOAD zero-fill tail')" and op['compile_invocations']==1 and op['runtime_sessions_requested']==0,'Only exact saved format-check failure')
    need(item(files['candidate-manifest.json'])['sha256']==PINS['candidate_sha256']==op['candidate_manifest_sha256'] and candidate['parameters']==PARAMS
        and len(candidate['sources'])==16 and {n[7:]:v for n,v in receipt['files'].items() if n.startswith('source/')}==candidate['sources'],'All frozen transport sources')
    memory=json.loads(files['provenance/memory.json']);need(memory['stored_compute_images']==12 and memory['max_low_memory_end']==PINS['static_memory_end']<=48128,'All12 static reserve')
    need(item(files['initializer-replay.json'])['sha256']==PINS['initializer_replay_sha256'],'Separate reviewed actual-byte proof')
    return dict(candidate_manifest_sha256=PINS['candidate_sha256'],compile_receipt_sha256=COMPILE_RECEIPT_SHA,
        original_compile_status='FAIL_INITIALIZERS',original_compile_returncode=2,initializer_replay_sha256=PINS['initializer_replay_sha256'],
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
             and manifest['schema'] == 'concurrent-halo12-three-entry-runtime-v3'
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
