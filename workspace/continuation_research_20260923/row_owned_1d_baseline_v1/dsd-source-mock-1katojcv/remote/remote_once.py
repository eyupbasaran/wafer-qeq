"""One session/350 fixed packing entries; no NoC, product or compiler."""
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
PINS={'geometry': [1, 1], 'cases': 14, 'entries': 350, 'static_memory_end': 35952, 'candidate_sha256': '4487047315c012434d74cd558ebb62d7866399005cfc1c29c2f4621a6f8975df', 'compile_records': {'provenance/operation.json': 'operation.json', 'provenance/compile-status.json': 'logs/compile.status.json', 'provenance/memory.json': 'memory.json', 'elf_gate.py': 'elf_gate.py', 'candidate-manifest.json': 'candidate-manifest.json'}, 'fatal_supervisor_sha256': 'b40e8af2863fe3e35356f55e98d291e786228312bb3e25ae37739d11c78ac3a7', 'nonbuild_files': {'provenance/compile-receipt.json': {'bytes': 2112, 'sha256': '8854a648a500908eafe4075edcd00375f9a686721adf289428b58596bc9469c5'}, 'provenance/operation.json': {'bytes': 628, 'sha256': 'e59143043886208b02cc5f505ffa730bf1cb7645a202316b321574522513d999'}, 'provenance/compile-status.json': {'bytes': 953, 'sha256': 'f6a6293fe2f7f66c44c26decaf93584fecd4077d9591add739f6885e3e34fa1f'}, 'provenance/memory.json': {'bytes': 12161, 'sha256': '0e0738f9334b6968c6a256bafe44952831ad287d4bd817a1f3d5690e9b93ce94'}, 'elf_gate.py': {'bytes': 15129, 'sha256': '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'}, 'candidate-manifest.json': {'bytes': 6851, 'sha256': '4487047315c012434d74cd558ebb62d7866399005cfc1c29c2f4621a6f8975df'}, 'simulator_driver.py': {'bytes': 5406, 'sha256': '96c4a084d30f2c635ee433071c72e55d00505363b3377335e334de9546e29a07'}, 'contract.py': {'bytes': 5782, 'sha256': '95512091baa54d9aae03279d7e76c5c9c310b93ad725a40a220890d897f866e0'}, 'scalar_contract.py': {'bytes': 5719, 'sha256': '34d2b22005fa0e17e971d5256cad749504b92c26dbf3c41d2a1e80e953d22004'}, 'fixture/manifest.json': {'bytes': 5761, 'sha256': '3241d346724e4ec5093660d53e3ff3289f193c0211a4ad2d115ab6f4287a4ef7'}, 'fixture/descriptors.npz': {'bytes': 30682, 'sha256': '296ce0a0e68b726540de8db63fa7eb0885a7c8ad143f58fe2c922568f2db515d'}, 'fixture/scalar/manifest.json': {'bytes': 7254, 'sha256': '254e0af3a7f6b9b2594fa76acf08972d5fef9d82cf734a786e06b0fede6b9040'}, 'fixture/scalar/inputs.npz': {'bytes': 103823, 'sha256': 'e6133b4bf9fa2bd1951ca14287c56caced272f910846403a814ba57cbd0d5179'}, 'process_support.py': {'bytes': 9055, 'sha256': 'b40e8af2863fe3e35356f55e98d291e786228312bb3e25ae37739d11c78ac3a7'}}, 'driver_cli': ['--build', '{ROOT}/build', '--fixture', '{ROOT}/fixture', '--output', '{ROOT}/output', '--fixture-manifest-sha256', '3241d346724e4ec5093660d53e3ff3289f193c0211a4ad2d115ab6f4287a4ef7'], 'driver_contract': {'status': 'PASS_DESCRIPTOR_PACKING_TAX_SESSION_PROTOCOL_ONLY', 'completed_calls': 350, 'completed_cases': 14, 'sdk_stop_returned': True, 'fixture_sha256': '3241d346724e4ec5093660d53e3ff3289f193c0211a4ad2d115ab6f4287a4ef7', 'abi': 2, 'descriptor_archive_sha256': '296ce0a0e68b726540de8db63fa7eb0885a7c8ad143f58fe2c922568f2db515d', 'input_sha256': 'e6133b4bf9fa2bd1951ca14287c56caced272f910846403a814ba57cbd0d5179', 'complete_expected_word_audit': False, 'NoC_measured': False, 'performance_qualified': False}}
NAMESPACE='/home/ubuntu/qeq-descriptor-packing1pe-20260923-runtime-v1'
JOB='qeq-descriptor-packing1pe-runtime-v1-20260923'
PRIOR_JOB='qeq-descriptor-packing1pe-compile-v1-20260923'
COMPILE_JOB='qeq-descriptor-packing1pe-compile-v1-20260923'
COMPILE_RECEIPT_SHA='8854a648a500908eafe4075edcd00375f9a686721adf289428b58596bc9469c5'
PARAMS={'cases': 14, 'capacity': 1276, 'descriptor_capacity': 834}
BOUNDS={'runtime_seconds': 1800, 'runner_seconds': 1980, 'outer_seconds': 2040, 'transport_seconds': 2280, 'hostlog_limit_bytes': 8388608, 'trace_limit_bytes': 16777216, 'simlog_limit_bytes': 1048576}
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
    need(PINS['geometry']==[1,1] and PINS['cases']==14 and PINS['entries']==350,'Fixed isolated packing experiment')
    raw=files['provenance/compile-receipt.json'];need(item(raw)['sha256']==COMPILE_RECEIPT_SHA,'Exact actual compiler receipt')
    receipt=json.loads(raw);need(receipt['job']==COMPILE_JOB and type(receipt['returncode']) is int and receipt['returncode']==0,'Successful exact compiler')
    built={n:v for n,v in receipt['files'].items() if n.startswith('build/')};actual={n:item(v) for n,v in files.items() if n.startswith('build/')}
    need(actual==built and 2<=len(actual)<5000 and not any(n.startswith(('build/generated/','build/sim')) for n in actual),'Closed original compiled build')
    extras=PINS['nonbuild_files'];need(set(files)==set(built)|set(extras)|{'remote_once.py'},'Closed packing runtime package')
    for n,w in extras.items():need(item(files[n])==w,'Exact nonbuild input '+n)
    need(not any('oracle' in n or 'audit' in n or 'DENSE' in n for n in files),'No expected output or local oracle remote')
    for n,source in PINS['compile_records'].items():need(item(files[n])==receipt['files'][source],'Authenticated compile evidence '+source)
    op=json.loads(files['provenance/operation.json']);status=json.loads(files['provenance/compile-status.json']);memory=json.loads(files['provenance/memory.json'])
    need(op['status']=='PASS_COMPILED_DESCRIPTOR_PACKING_ONE_PE' and op['compile_invocations']==1 and op['runtime_sessions_requested']==0
        and op['scientific_entrypoints']==op['matrix_operations']==0 and op['stored_compute_images']==1,'Sole one-PE source compiler')
    need(status['known_terminated'] is True and status['status']=='PASS_COMMAND' and type(status['returncode']) is int and status['returncode']==0
        and status['termination'] is None and not any(status[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit')),'Clean compiler custody')
    need(memory['stored_compute_images']==1 and 0<memory['max_low_memory_end']<=48128 and memory['max_low_memory_end']==PINS['static_memory_end'],'One PE/all-image memory gate')
    candidate=json.loads(files['candidate-manifest.json'])
    need(item(files['candidate-manifest.json'])['sha256']==PINS['candidate_sha256']==op['candidate_manifest_sha256']
        and candidate['schema']=='descriptor-dsd-packing-microkernel-source-v1' and candidate['params']==PARAMS,'Frozen one-PE source')
    need({n:v for n,v in receipt['files'].items() if n.startswith('source/')}==candidate['source_files']
        and set(candidate['source_files'])=={'source/kernel.csl','source/layout.csl'},'Exact two CSL sources')
    for a,b in [('driver.py','simulator_driver.py'),('contract.py','contract.py'),('scalar_contract.py','scalar_contract.py')]:need(item(files[b])==candidate['host_files'][a],'Frozen host driver '+a)
    fixture=json.loads(files['fixture/manifest.json'])
    need(item(files['fixture/manifest.json'])['sha256']==candidate['fixture']['manifest_sha256']
        and item(files['fixture/descriptors.npz'])['sha256']==candidate['fixture']['descriptor_archive_sha256']
        and item(files['fixture/descriptors.npz'])==fixture['descriptor_archive']
        and item(files['fixture/scalar/manifest.json'])['sha256']==candidate['fixture']['scalar_manifest_sha256']
        and item(files['fixture/scalar/inputs.npz'])['sha256']==candidate['fixture']['scalar_input_sha256'], 'Exact input-only descriptor and scalar archives')
    need(candidate['abi_version']==2 and candidate['SDK_calls']==350 and candidate['H2D_calls']==798
        and candidate['D2H_calls']==2352 and candidate['params']==PARAMS,'Exact ABI2 call and parameter census')
    need(item(files['process_support.py'])['sha256']==PINS['fatal_supervisor_sha256'],'Pinned fatal supervisor')
    return dict(compile_receipt_sha256=COMPILE_RECEIPT_SHA,candidate_manifest_sha256=PINS['candidate_sha256'],
        build_files=len(built),geometry=[1,1],cases=14,entries=350,scientific_products=0,NoC_measured=False)


def verify_driver_result(value):
    for n,w in PINS['driver_contract'].items():need(type(value.get(n)) is type(w) and value[n]==w,'Exact packing driver outcome '+n)
    need(value['primary_error'] is None and value['stop_error'] is None,'No SDK errors')

def interrupt(signum, frame):
    raise RuntimeError('Bounded single-product runtime interrupted: ' + str(signum))


DETACHED_CONTRACT={'schema': 'disconnect-safe-namespace-transport-v1', 'kind': 'runtime', 'deadline_iso': '2026-09-23T22:00:00+03:00', 'deadline_utc': '2026-09-23T19:00:00+00:00', 'deadline_epoch': 1790190000, 'outer_seconds': 2040, 'publication_margin_seconds': 180, 'publication_absolute_alarm': True, 'original_bootstrap_sha256': '9440463218a2852f7b982dd9809a099b4ac1cdb97b633fa835ba9b71ff85cf2c', 'initial_transport_files': ['.transport/launch-intent.json', '.transport/bootstrap-owner.json', '.transport/bootstrap.stdout', '.transport/bootstrap.stderr'], 'transport_log_limit_bytes': 8388608, 'automatic_retry': False, 'acknowledge_guard': False, 'arm_shutdown': False}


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
                  start_entrypoints_max=350, H_applications_max=0, cases=14,
                  automatic_retry=False, cleanup=False, full_solver_executed=False,
                  numerical_correctness_proven=False, numerical_audit_required=True,
                  performance_claimed=False, geometry=[1,1])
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
             and manifest['schema'] == 'descriptor-packing1pe-runtime-v1'
             and manifest['bounds'] == BOUNDS and manifest['params'] == PARAMS
             and manifest['compile_invocations'] == 0 and manifest['runtime_sessions'] == 1
             and manifest['start_entrypoints_max']==350 and manifest['H_applications_max']==0 and manifest['cases']==14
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
        memory = elf.inspect_build(ROOT/'build', PARAMS, fabric_width=8, offset_x=4, offset_y=1)
        need(memory == json.loads(files['provenance/memory.json']), 'All-owner static image replay')
        support.write('preruntime-memory.json', memory)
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
        driver = json.loads((ROOT/'output/result.json').read_text())
        verify_driver_result(driver)
        result.update(status='PASS_DESCRIPTOR_PACKING_ONE_PE_READBACK_ONLY', driver_result_status=driver['status'])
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
