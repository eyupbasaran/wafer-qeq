AUTHENTICATED_HELPERS={'window': '289b6e9ad0c7066479a7e42c0bb5fe8225fe2434db3a5c8aef289da08eb3cb99', 'reader': 'd15fc55f563180a4e4fbd7fa09ee814c9159351d8ed49f86f339d4488b3916b6', 'abi27_contract': 'fc1300ae26e16fc2dafb785efa271e0c507562411d63da25a2c004b5cff83f46', 'process_support': '6fc94275189a1a6b2623d43df3e45a186ea3f0e7c0228bd18f4ff793f4d2b1ef', 'elf_gate': '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21', 'provenance': 'de730283fb98e338f63c7d07a3ee6c3375f704bdaa07da93d407844dd9a9d2a9'}
"""One future explicitly authorized ABI27 cold solve; readback success is not numerical acceptance."""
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
SDK = Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE = SDK/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
def bounds(runtime_seconds):
    return module('window').bounds(runtime_seconds)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def ident(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def module(name):
    need(name in AUTHENTICATED_HELPERS, 'Closed helper module name')
    path=ROOT/(name+'.py')
    need(path.is_file() and not path.is_symlink(), 'Regular helper source')
    before=path.stat(); raw=path.read_bytes(); after=path.stat()
    need(before.st_nlink==1 and (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)==
         (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns) and
         ident(raw)['sha256']==AUTHENTICATED_HELPERS[name], 'Authenticated helper before execution')
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec);sys.modules[name]=value
    exec(compile(raw,str(path),'exec'),value.__dict__)
    return value


def interrupt(signum, frame):
    raise RuntimeError('Bounded operation supervisor signal '+str(signum))


def verify_session(value, manifest):
    proof=module('provenance')
    return proof.verify_session(ROOT,manifest)


def main():
    result = dict(status='FAIL_PREFLIGHT', compile_invocations=0,
                  runtime_sessions_requested=0, start_entrypoints_max=1,
                  H_applications_max=400, input_H2D_max=1, geometry=[40,25],
                  automatic_retry=False, cleanup=False, full_solver_requested=True, scientific_acceptance_proven=False,
                  native_correctness_proven=False, performance_claimed=False)
    signal.signal(signal.SIGALRM, interrupt)
    signal.signal(signal.SIGTERM, interrupt)
    signal.alarm(180)
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CORE, (0,0))
        manifest = json.loads((ROOT/'package-manifest.json').read_bytes())
        BOUNDS=bounds(manifest['bounds']['runtime_seconds'])
        signal.alarm(BOUNDS['runner_seconds'])
        need(manifest['schema'] == 'dense-abi27-future-runtime-v1' and manifest['kind'] == 'runtime', 'Runtime-only package')
        need(manifest['bounds'] == BOUNDS and manifest['params'] == dict(pcols=40,prows=25), 'Prospective fixed runtime bounds')
        need(manifest['compile_invocations'] == 0 and manifest['runtime_sessions'] == 1 and
             manifest['start_entrypoints_max'] == 1 and manifest['H_applications_max'] == 400 and
             manifest['input_H2D_max'] == 1 and manifest['automatic_retry'] is False, 'Exact operator scope')
        need(str(ROOT) == manifest['namespace'] and os.getuid() == 1000, 'Fresh ordinary-user namespace')
        need(Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip() == manifest['instance_id'], 'Pinned instance')
        need(Path('/proc/sys/kernel/random/boot_id').read_text().strip() == manifest['boot_id'], 'Pinned current boot')
        need(time.time()+BOUNDS['runner_seconds'] < manifest['deadline_epoch'], 'Runtime fits research window')
        bootstrap = json.loads((ROOT/'.transport/bootstrap-owner.json').read_bytes())
        need(os.getppid() == bootstrap['pid'] and bootstrap['pid'] == bootstrap['pgid'] == bootstrap['sid'], 'Owned bootstrap')
        owner_path=ROOT/'.transport/supervisor-owner.json'
        until=time.monotonic()+5
        while not owner_path.exists() and time.monotonic()<until:
            time.sleep(.01)
        owner=json.loads(owner_path.read_bytes())
        raw=Path('/proc/self/stat').read_text()
        need(owner['pid'] == os.getpid() == owner['pgid'] == owner['sid'] and
             owner['start_ticks'] == int(raw[raw.rfind(')')+2:].split()[19]), 'Exact runtime supervisor identity')
        transport={'.transport/'+n for n in ('bootstrap-owner.json','supervisor-owner.json',
                    'launch-intent.json','bootstrap.stdout','bootstrap.stderr')}
        actual=set()
        for path in ROOT.rglob('*'):
            need(not path.is_symlink(), 'No packaged symlinks')
            if path.is_file(): actual.add(path.relative_to(ROOT).as_posix())
        need(actual == set(manifest['files']) | transport | {'package-manifest.json'}, 'Closed initial runtime package')
        for name,pin in manifest['files'].items():
            path=ROOT/name
            need(ident(path.read_bytes()) == pin and not path.stat().st_mode & 0o222, 'Frozen runtime file '+name)
        proof = module('provenance')
        proof.validate(ROOT,manifest)
        operation_policy=module('window')
        authorized,_=operation_policy.validate((ROOT/'authorization.json').read_bytes(),manifest['window_sha256'],time.time(),False)
        need(authorized['not_before_epoch']<=time.time(),'Authorized future operation has started')
        need(manifest['deadline_epoch']-time.time()>BOUNDS['runner_seconds'], 'Runner fits current authenticated future deadline')
        support = module('process_support')
        elf = module('elf_gate')
        available=next(int(s.split()[1])*1024 for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable:'))
        resources=dict(memory_available_bytes=available,disk_free_bytes=shutil.disk_usage(ROOT).free)
        support.write('resources.json',resources)
        need(available>=4*1024**3 and resources['disk_free_bytes']>=2*1024**3, 'Headroom without cleanup')
        need(support.sha(IMAGE) == '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a' and
             support.sha(SDK/'cs_python') == '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6', 'Pinned SDK')
        memory=elf.inspect_build(ROOT/'scientific/build',manifest['params'],fabric_width=47,offset_x=4,offset_y=1)
        need(memory == json.loads((ROOT/'scientific/admission/static-memory-replay.json').read_bytes()), 'Exact stored-image replay')
        support.write('preruntime-memory.json',memory)
        for name in ('logs','tmp'): (ROOT/name).mkdir(exist_ok=False)
        need(not (ROOT/'output').exists(), 'Fresh output')
        os.environ.update(TMPDIR=str(ROOT/'tmp'),APPTAINER_BINDPATH=f'{ROOT}:{ROOT}',
            SINGULARITY_BINDPATH=f'{ROOT}:{ROOT}',PYTHONDONTWRITEBYTECODE='1',
            OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PATH=str(SDK)+os.pathsep+os.environ['PATH'])
        args=[SDK/'cs_python','-B',ROOT/'scientific/portable/driver.py','--build',ROOT/'scientific/build','--fixture',ROOT/'scientific/fixture',
              '--output',ROOT/'output','--admission',ROOT/'scientific/admission/admission.json',
              '--admission-sha256',manifest['files']['scientific/admission/admission.json']['sha256'],'--arm',manifest['arm']]
        result.update(status='FAIL_RUNTIME',runtime_sessions_requested=1)
        passed=support.command('runtime',args,BOUNDS['runtime_seconds'],ROOT,
                    dict(deadline_epoch=manifest['deadline_epoch'],trace_limit_bytes=BOUNDS['trace_limit_bytes'],
                         hostlog_limit_bytes=BOUNDS['hostlog_limit_bytes']))
        status=json.loads((ROOT/'logs/runtime.status.json').read_bytes())
        result.update(known_terminated=status['known_terminated'],runtime_returncode=status['returncode'],simulator_fatal=status['simulator_fatal'])
        need(status['known_terminated'] is True, 'Owned runtime group terminal')
        support.write('trace-state.json',support.trace_inventory(ROOT))
        need(not support.trace_inventory(ROOT)['files'], 'Traces disabled')
        for name,pin in manifest['files'].items():
            need(ident((ROOT/name).read_bytes())==pin, 'Packaged input preserved '+name)
        if not passed: return 2
        result['status']='FAIL_POSTRUNTIME_CUSTODY'
        support.write('postruntime-memory.json',elf.recheck(ROOT/'scientific/build',memory,manifest['params']))
        driver=json.loads((ROOT/'output/result.json').read_bytes())
        verify_session(driver,manifest)
        result.update(status='PASS_ABI27_RESIDENT_READBACK_ONLY',driver_result_status=driver['status'],
                      numerical_clock_audit_required=True,all_input_files_preserved=True)
        return 0
    except BaseException as exc:
        result['error']=repr(exc)
        return 2
    finally:
        signal.alarm(0)
        with (ROOT/'operation.json').open('x') as handle:
            json.dump(result,handle,indent=2,allow_nan=False)


if __name__ == '__main__':
    raise SystemExit(main())
