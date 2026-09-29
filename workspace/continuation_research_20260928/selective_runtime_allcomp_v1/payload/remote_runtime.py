"""One prequalified 3000-row, two-H simulator entry; no compilation or oracle."""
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
    if type(runtime_seconds) is not int or runtime_seconds != 3600:
        raise ValueError('Frozen CHO105 3600 second simulator bound')
    return dict(runtime_seconds=runtime_seconds,runner_seconds=runtime_seconds+180,
                outer_seconds=runtime_seconds+240,publication_margin_seconds=180,
                trace_limit_bytes=16777216,hostlog_limit_bytes=16777216,simlog_limit_bytes=1048576,retrieval_seconds=240,acknowledgement_seconds=120,whole_operation_seconds=4800)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def ident(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT/(name+'.py'))
    value = importlib.util.module_from_spec(spec)
    sys.modules[name] = value
    spec.loader.exec_module(value)
    return value


def interrupt(signum, frame):
    raise RuntimeError('Bounded operation supervisor signal '+str(signum))



def main():
    result = dict(status='FAIL_PREFLIGHT', compile_invocations=0,
                  runtime_sessions_requested=0, start_entrypoints_max=1,
                  H_applications_max=400, input_H2D_max=1, geometry=[5,7],
                  automatic_retry=False, cleanup=False, full_solver_requested=True, scientific_acceptance_proven=False,
                  native_correctness_proven=False, performance_claimed=False)
    signal.signal(signal.SIGALRM, interrupt)
    signal.signal(signal.SIGTERM, interrupt)
    signal.alarm(3780)
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CORE, (0,0))
        manifest = json.loads((ROOT/'package-manifest.json').read_bytes())
        need(type(manifest['accumulation_policy']) is int and manifest['accumulation_policy'] in (0,1),'Explicit runtime policy')
        result['accumulation_policy']=manifest['accumulation_policy']
        BOUNDS=bounds(manifest['bounds']['runtime_seconds'])
        signal.alarm(BOUNDS['runner_seconds'])
        need(manifest['schema'] == 'cho105-selective-runtime-v1' and manifest['kind'] == 'runtime', 'Runtime-only package')
        need(manifest['bounds'] == BOUNDS and manifest['params'] == dict(nrows=105,ncols=105,pcols=5,prows=7,max_local_nnz=294,max_local_nnz_cols=21,max_local_nnz_rows=15,local_vec_sz=3,local_out_vec_sz=3,y_pad_start_row_idx=15,accumulation_policy=manifest['accumulation_policy']), 'Prospective fixed runtime bounds')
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
        support = module('process_support')
        elf = module('elf_gate')
        available=next(int(s.split()[1])*1024 for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable:'))
        resources=dict(memory_available_bytes=available,disk_free_bytes=shutil.disk_usage(ROOT).free)
        support.write('resources.json',resources)
        need(available>=4*1024**3 and resources['disk_free_bytes']>=2*1024**3, 'Headroom without cleanup')
        need(support.sha(IMAGE) == '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a' and
             support.sha(SDK/'cs_python') == '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6', 'Pinned SDK')
        memory=elf.inspect_build(ROOT/'build',manifest['params'],fabric_width=12,offset_x=4,offset_y=1)
        need(memory == json.loads((ROOT/'provenance/compile-memory.json').read_bytes()), 'Exact stored-image replay')
        support.write('preruntime-memory.json',memory)
        for name in ('logs','tmp'): (ROOT/name).mkdir(exist_ok=False)
        need(not (ROOT/'output').exists(), 'Fresh output')
        os.environ.update(TMPDIR=str(ROOT/'tmp'),APPTAINER_BINDPATH=f'{ROOT}:{ROOT}',
            SINGULARITY_BINDPATH=f'{ROOT}:{ROOT}',PYTHONDONTWRITEBYTECODE='1',
            OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PATH=str(SDK)+os.pathsep+os.environ['PATH'])
        args=[SDK/'cs_python','-B',ROOT/'driver.py','--build',ROOT/'build','--fixture',ROOT/'fixture',
              '--output',ROOT/'output','--admission',ROOT/'admission.json',
              '--admission-sha256',manifest['files']['admission.json']['sha256'],'--arm',manifest['arm'],'--accumulation-policy',str(manifest['accumulation_policy'])]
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
        support.write('postruntime-memory.json',elf.recheck(ROOT/'build',memory,manifest['params']))
        driver=json.loads((ROOT/'output/result.json').read_bytes())
        verify_session(driver,manifest['accumulation_policy'],binding_sha=manifest['binding_sha256'])
        result.update(status='PASS_CHO105_SELECTIVE_READBACK_ONLY',driver_result_status=driver['status'],
                      numerical_clock_audit_required=True,all_input_files_preserved=True)
        return 0
    except BaseException as exc:
        result['error']=repr(exc)
        return 2
    finally:
        signal.alarm(0)
        with (ROOT/'operation.json').open('x') as handle:
            json.dump(result,handle,indent=2,allow_nan=False)


def verify_session(value,expected_policy,contract_path=None,admission_path=None,binding_path=None,binding_sha=None):
    path=ROOT/'contract.py' if contract_path is None else Path(contract_path)
    proof=module('provenance');expected_policy=proof.policy(expected_policy)
    need(path.is_file() and not path.is_symlink() and ident(path.read_bytes())==proof.HARNESS_PINS['contract.py'],'Exact portable session contract')
    need(value['status']=='PASS_CHO105_SELECTIVE_READBACK_ABI30_ONLY' and value['arm']=='sdk' and
         proof.policy(value['accumulation_policy'])==expected_policy,'ABI30 expected-policy readback status')
    need(value['error'] is None and value['stop_error'] is None and value['sdk_stop_returned'] is True and
         value['readback_complete'] is True,'Clean returned SDK lifecycle')
    counts=dict(constructors=1,loads=1,runs=1,h2d=1,launches=1,d2h=85,stops=1)
    need(value['counters']==counts and all(type(x) is int for x in value['counters'].values()),'Exact85-read session census')
    need(type(value['runtime_sessions_requested']) is int and value['runtime_sessions_requested']==1,'One runtime session')
    need(type(value['H_applications_cap']) is int and value['H_applications_cap']==400,'Exact compiled H cap')
    for key in ('compiler_invocations','expected_output_h2d','matrix_h2d'):need(type(value[key]) is int and value[key]==0,'Forbidden operation '+key)
    for key in ('automatic_retry','native_execution_proven','performance_claimed','full_solver_qualified','numerical_acceptance','unread_static_tail_bytes_observed'):
        need(value[key] is False,'Evidence limitation '+key)
    for key in ('input_h2d_only','external_native_custody_required','independent_terminal_numerical_clock_audit_required',
                'full_runtime_matrix_persistence_verified','all_dynamic_initial_terminal_words_preserved'):
        need(value[key] is True,'Required custody property '+key)
    need(value['readback_protocol']=='cho105_abi30_policy_all_dynamic_full_static_initial_final_v1','Exact full-static policy readback protocol')
    bp=ROOT/'prelaunch-binding.json' if binding_path is None else Path(binding_path)
    need(bp.is_file() and not bp.is_symlink(),'Exact packaged binding file')
    binding=proof.check_binding(bp.read_bytes(),binding_sha)
    proof.check_admission(value['provenance'],expected_policy,binding)
    ap=ROOT/'admission.json' if admission_path is None else Path(admission_path)
    need(ap.is_file() and not ap.is_symlink(),'Regular admission')
    raw=ap.read_bytes()
    need(ident(raw)['sha256']==binding['policies'][str(expected_policy)]['admission_sha256'] and
         value['provenance']==json.loads(raw),'Exact bound actual admission returned')
    return counts

if __name__=='__main__':raise SystemExit(main())
