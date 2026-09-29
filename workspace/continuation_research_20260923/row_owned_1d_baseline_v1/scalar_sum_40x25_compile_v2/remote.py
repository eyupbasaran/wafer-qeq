"""One bounded ABI5 full-P2 source compile; no solver runtime."""
import hashlib, importlib.util, json, os, shutil, signal, time
from pathlib import Path

ROOT=Path(__file__).resolve().parent
SDK=Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE=SDK/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
FRONTEND='/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc'
NAMESPACE='/home/ubuntu/qeq-scalar-sum40x25-20260923-compile-v2'
JOB='qeq-scalar-sum40x25-compile-v2-20260923'
CANDIDATE_SHA='5b26e9ede402833e7be498579cb81a3d38cca5afe7f293da0f47d6dbfdabed59'
INITIALIZER_SHA='da63064fa76b12dffc4ba43d860da480e9c508ee84fb8b783850fde1d3802aab'
PARAMS={'pcols': 40, 'prows': 25}
BOUNDS={'compile_seconds': 600, 'runner_seconds': 780, 'outer_seconds': 840, 'transport_seconds': 1200, 'deadline_seconds': 1500, 'trace_limit_bytes': 1048576, 'hostlog_limit_bytes': 16777216}

def need(ok,label):
    if not ok:raise ValueError(label)

def identity(path):
    raw=path.read_bytes()
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def interrupt(signum,frame):raise RuntimeError('Compile operation interrupted: '+str(signum))

def verify_sources_contract(candidate,initializer=None):
    need(candidate['schema']=='scalar-sum-40x25-source-v1' and candidate['status']=='PASS_LOCAL_SOURCE_ONLY','Frozen scalar source')
    need(candidate['parameters']==dict(pcols=40,prows=25) and len(candidate['sources'])==4,'Fixed1000PE source geometry')
    need(set(candidate['sources'])=={'kernel.csl','layout.csl','third_party/cerebras_allreduce/pe.csl','third_party/cerebras_allreduce/layout.csl'},'Closed four-source set')
    need(candidate['sequence']==[dict(case=i,width=i//4+1,warmup=i%4==0,repeat=i%4) for i in range(12)]
        and candidate['body_collectives']==12 and candidate['total_collectives']==37,'Fixed widths/repeats/protocol')
    need(candidate['native_fit_proven'] is False and candidate['QEq_speedup_claimed'] is False,'Source-only claims')
    for name,pin in candidate['library_pins'].items():need(candidate['sources'][name]['sha256']==pin,'Exact library source pin')


def verify_sources(root,manifest):
    need(identity(root/'candidate-manifest.json')['sha256']==CANDIDATE_SHA==manifest['candidate_manifest_sha256'],'Exact scalar source manifest')
    candidate=json.loads((root/'candidate-manifest.json').read_text());verify_sources_contract(candidate)
    for name,pin in candidate['sources'].items():need(identity(root/'source'/name)==pin and manifest['files']['source/'+name]==pin,'Exact source '+name)
    return None

DETACHED_CONTRACT={'schema': 'disconnect-safe-namespace-transport-v1', 'kind': 'compile', 'deadline_iso': '2026-09-23T22:00:00+03:00', 'deadline_utc': '2026-09-23T19:00:00+00:00', 'deadline_epoch': 1790190000, 'outer_seconds': 840, 'publication_margin_seconds': 180, 'publication_absolute_alarm': True, 'original_bootstrap_sha256': '1db4d10d760407176cf1be00e3b8e6676014da89d0fb04c933f88799373453d8', 'initial_transport_files': ['.transport/launch-intent.json', '.transport/bootstrap-owner.json', '.transport/bootstrap.stdout', '.transport/bootstrap.stderr'], 'transport_log_limit_bytes': 8388608, 'automatic_retry': False, 'acknowledge_guard': False, 'arm_shutdown': False}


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
    result=dict(status='FAIL_PREFLIGHT',compile_invocations=0,runtime_sessions_requested=0,
        automatic_retry=False,cleanup=False,shutdown_requested=False,full_solver_executed=False,
        scientific_entrypoints=0,matrix_operations=0,
        numerical_correctness_proven=False,performance_claimed=False,candidate_manifest_sha256=CANDIDATE_SHA)
    signal.signal(signal.SIGALRM,interrupt);signal.signal(signal.SIGTERM,interrupt)
    signal.alarm(BOUNDS['runner_seconds'])
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
        need(os.getuid()==1000 and Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()
             =='i-05427334d0e0bf830','Exact instance and UID')
        manifest=json.loads((ROOT/'package-manifest.json').read_text())
        need(str(ROOT)==NAMESPACE==manifest['remote_namespace'] and manifest['bounds']==BOUNDS
             and manifest['params']==PARAMS and manifest['schema']=='scalar-sum40x25-compile-v2'
             and type(manifest['compile_invocations']) is int and manifest['compile_invocations']==1
             and type(manifest['runtime_sessions']) is int and manifest['runtime_sessions']==0
             and manifest['automatic_retry'] is False,'Frozen compile-only operation')
        actual={}
        for p in ROOT.rglob('*'):
            need(not p.is_symlink(),'No package links')
            if p.is_file():actual[p.relative_to(ROOT).as_posix()]=p
        transport_files=detached_initial_transport(ROOT,manifest)
        need(set(actual)==set(manifest['files'])|{'package-manifest.json'}|transport_files,'Closed package inventory with exact detached transport')
        for name,pin in manifest['files'].items():
            need(identity(actual[name])==pin and not actual[name].stat().st_mode&0o222,'Frozen package: '+name)
        initializer=verify_sources(ROOT,manifest)
        support=load(ROOT/'process_support.py','compile_process_support')
        elf=load(ROOT/'elf_gate.py','compile_elf_gate')
        need(support.sha(IMAGE)=='4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
             and support.sha(SDK/'cs_python')=='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6',
             'Pinned SDK and helper')
        available=next(int(s.split()[1])*1024 for s in Path('/proc/meminfo').read_text().splitlines()
                       if s.startswith('MemAvailable:'))
        need(available>=4*1024**3 and shutil.disk_usage(ROOT).free>=3*1024**3,'Resource headroom; no cleanup')
        for name in ('logs','tmp'):(ROOT/name).mkdir(exist_ok=False)
        os.environ.update(TMPDIR=str(ROOT/'tmp'),APPTAINER_BINDPATH=f'{ROOT}:{ROOT}',
            SINGULARITY_BINDPATH=f'{ROOT}:{ROOT}',PYTHONDONTWRITEBYTECODE='1',
            OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PATH=str(SDK)+os.pathsep+os.environ['PATH'])
        gate=dict(deadline_epoch=manifest['deadline_epoch'],trace_limit_bytes=BOUNDS['trace_limit_bytes'],
                  hostlog_limit_bytes=BOUNDS['hostlog_limit_bytes'])
        args=[SDK/'cs_python','-B',FRONTEND,'--arch=wse3','./layout.csl',
              '--params='+','.join(f'{k}:{v}' for k,v in PARAMS.items()),'--fabric-dims=47,27',
              '--fabric-offsets=4,1','-o',ROOT/'build','--memcpy','--channels','1',
              '--width-west-buf=0','--width-east-buf=0','--max-parallelism=2']
        result.update(status='FAIL_COMPILE',compile_invocations=1)
        if not support.command('compile',args,BOUNDS['compile_seconds'],ROOT/'source',gate):return 2
        result['status']='FAIL_MEMORY'
        memory=elf.inspect_build(ROOT/'build',PARAMS,fabric_width=47,offset_x=4,offset_y=1)
        support.write('memory.json',memory)
        need(1<=memory['stored_compute_images']<=1000 and memory['max_low_memory_end']<=48128,
             'Every stored compute image, exact40x25 params,1024-byte reserve; logical coverage pending runtime')
        result['status']='FAIL_POSTCOMPILE'
        need(not any(p.is_symlink() for p in (ROOT/'build').rglob('*')),'No compiled links')
        built={p.relative_to(ROOT).as_posix():identity(p) for p in (ROOT/'build').rglob('*') if p.is_file()}
        support.write('compiled-inventory.json',built)
        need(not support.trace_inventory(ROOT)['files'],'No runtime or simulator traces requested')
        for name,pin in manifest['files'].items():need(identity(ROOT/name)==pin,'Preserved packaged source: '+name)
        result.update(status='PASS_COMPILED_40X25_SCALAR_SUM_MICROBENCHMARK',
            stored_compute_images=memory['stored_compute_images'],static_memory_end=memory['max_low_memory_end'],
            runtime_placement_verified=False,operator_static_fit_proven=True,
            full_solver_accepted=False,static_reserve_bytes=1024)
        return 0
    except BaseException as exc:
        result['error']=repr(exc);return 2
    finally:
        signal.alarm(0)
        with (ROOT/'operation.json').open('x') as out:json.dump(result,out,indent=2,allow_nan=False)

if __name__=='__main__':raise SystemExit(main())
