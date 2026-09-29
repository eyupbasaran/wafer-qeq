"""One bounded uninstrumented ABI6 source compile; no solver runtime."""
import hashlib, importlib.util, json, os, shutil, signal, time
from pathlib import Path

ROOT=Path(__file__).resolve().parent
SDK=Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE=SDK/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
FRONTEND='/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc'
NAMESPACE='/home/ubuntu/qeq-cho105-abi6-rx-ut4-20260923-compile-v1'
JOB='qeq-cho105-abi6-rx-ut4-compile-v1-20260923'
CANDIDATE_SHA='980f31d7c4a20cee740cd465c346303b972e4757de79a08359976f21c8aed901'
INITIALIZER_SHA='ae043d75190b022aea6f6cf77da8693cd2947ddbf6241404807924329248e887'
PARAMS={'nrows': 105, 'ncols': 105, 'pcols': 7, 'prows': 5, 'max_row_group_nnz': 196}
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

def verify_sources_contract(candidate,initializer):
    need(candidate['schema']=='cho105-full-frame0-ABI6-rx-ut4-source-v1' and candidate['status']=='PASS_LOCAL_SOURCE_GENERATION_ONLY','Frozen complete CHO source')
    need(candidate['geometry']==dict(width=7,height=5,n=105,owners=35,rows_per_owner=3)
        and candidate['parameters']==dict(nrows=105,ncols=105,pcols=7,prows=5,max_row_group_nnz=196),'Exact complete CHO mapping')
    need(candidate['source_file_count']==len(candidate['sources'])==39 and set(candidate['sources'])==
        {'kernel.csl','layout.csl','third_party/cerebras_allreduce/pe.csl','third_party/cerebras_allreduce/layout.csl'}|
        {'matrix/pe_%04d.csl'%i for i in range(35)},'Closed35-owner source inventory')
    need(candidate['initializer_manifest']['sha256']==INITIALIZER_SHA and candidate['matrix_array_archive']==
        dict(bytes=14680,sha256='1b2b987fe9490cf89bcfc578a32d57b98937cae4eb5ee4f2a5e2e2d811e856fd'),'Exact CSR archive and initializer')
    need(candidate['source_matrix_sha256']==initializer['source_matrix_sha256']=='fdefd849a2f73adbbdfc28be034c2e28eda330e95c5b6bffc54acf70f10742c0' and
        candidate['permutation_sha256']==initializer['permutation_sha256']=='ee05dea138625e0b8dca2a6e0fe61e964e3b175e7bf029da0d0266f1cb694a98','Exact represented system and identity ordering')
    need(candidate['complete_system'] is True and candidate['frame']==0 and candidate['coordinate_order']=='identity'
        and candidate['input_provenance']['principal_submatrix'] is False,'Complete frame0, no principal-submatrix substitution')
    for name,value in [('abi_version',6),('ordinary_mode',0),('external_starts_max',1),('matrix_h2d_operations',0),
        ('maximum_H_calls',400),('maximum_completed_updates',200),('period',16),('initial_projection_passes',2),
        ('checkpoint_projection_passes',2),('search_projection_passes',0),('residual_projection_passes',0)]:
        need(type(candidate[name]) is int and candidate[name]==value,'Fixed solver policy '+name)
    need(candidate['epoch_range']==[1,400] and candidate['online_relative_residual']==5e-7 and candidate['neutrality']==2**-24
        and candidate['offline_relative_residual']==candidate['offline_charge_max']==1e-6,'Frozen bounds and accuracy gates')
    for name in ('fit_proven','native_execution','numerical_product_qualified','performance_claimed','novel_algorithm_claimed',
        'full_solver_qualified','native_fullsolve_accepted','compiled_transport_qualified','complete_replica_native_proof'):
        need(candidate[name] is False,'Source-only scope '+name)
    for name,sha in candidate['sdk_source_pins'].items():need(candidate['sources'][name]['sha256']==sha,'Frozen SDK collective')
    need(candidate['QFP_progress_enabled'] is False and candidate['removed_QFP_calls']==12 and candidate['removed_simprint_imports']==1,'Exact progress-removal policy')
    need(candidate['sources']['kernel.csl']==dict(bytes=46635,sha256='f763744c51c773081c3e7a76bb50762a2ae332f944a56065c4c5a3d1281bddde') and candidate['immediate_parent_candidate']['manifest_sha256']=='ba325c014398fae2f67e1a1b45cb9c0a8274136730d66dbfdff1059b7b3037b8','Reviewed kernel and ancestry')
    need(candidate['microthread_correction']=={'RX_microthread': 4, 'TX_microthread': 2, 'arithmetic_changed': False, 'callbacks_changed': False, 'clock_boundaries_changed': False, 'receive_loads_changed': 4, 'receive_moves_changed': 4, 'runtime_storage_added_bytes': 0},'Identical RX-UT4 correction only')




def verify_sources(root,manifest):
    need(identity(root/'candidate-manifest.json')['sha256']==CANDIDATE_SHA==manifest['candidate_manifest_sha256'],
         'Exact complete-row source manifest')
    need(identity(root/'initializer-manifest.json')['sha256']==INITIALIZER_SHA==manifest['initializer_manifest_sha256'],
         'Exact CSR initializer manifest')
    candidate=json.loads((root/'candidate-manifest.json').read_text())
    initializer=json.loads((root/'initializer-manifest.json').read_text())
    verify_sources_contract(candidate,initializer)
    for name,pin in candidate['sources'].items():
        need(identity(root/'source'/name)==pin and manifest['files']['source/'+name]==pin,'Authenticated source '+name)
    return initializer

DETACHED_CONTRACT={'schema': 'disconnect-safe-namespace-transport-v1', 'kind': 'compile', 'deadline_iso': '2026-09-23T22:00:00+03:00', 'deadline_utc': '2026-09-23T19:00:00+00:00', 'deadline_epoch': 1790190000, 'outer_seconds': 840, 'publication_margin_seconds': 180, 'publication_absolute_alarm': True, 'original_bootstrap_sha256': '7f932f0c88b603619afdc9e348e2cdf4a953d4a66e2984c0e546c0e8c27c331b', 'initial_transport_files': ['.transport/launch-intent.json', '.transport/bootstrap-owner.json', '.transport/bootstrap.stdout', '.transport/bootstrap.stderr'], 'transport_log_limit_bytes': 8388608, 'automatic_retry': False, 'acknowledge_guard': False, 'arm_shutdown': False}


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
        scientific_entrypoints=0,input_arrays_sha256='1b2b987fe9490cf89bcfc578a32d57b98937cae4eb5ee4f2a5e2e2d811e856fd',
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
             and manifest['params']==PARAMS and manifest['schema']=='cho105-abi6-rx-ut4-compile-v1'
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
        data=load(ROOT/'elf_initializers.py','cho_initializer_gate')
        data.verify_manifest(initializer)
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
              '--params='+','.join(f'{k}:{v}' for k,v in PARAMS.items()),'--fabric-dims=14,7',
              '--fabric-offsets=4,1','-o',ROOT/'build','--memcpy','--channels','1',
              '--width-west-buf=0','--width-east-buf=0','--max-parallelism=2']
        result.update(status='FAIL_COMPILE',compile_invocations=1)
        if not support.command('compile',args,BOUNDS['compile_seconds'],ROOT/'source',gate):return 2
        result['status']='FAIL_MEMORY'
        memory=elf.inspect_build(ROOT/'build',PARAMS,fabric_width=14,offset_x=4,offset_y=1)
        support.write('memory.json',memory)
        need(memory['stored_compute_images']==35 and memory['max_low_memory_end']<=48128,
             'Thirty-five compute images and 1024-byte static-memory reserve')
        result['status']='FAIL_INITIALIZERS'
        initializers=data.inspect_build(ROOT/'build',initializer)
        support.write('initialized-memory.json',initializers)
        result['status']='FAIL_POSTCOMPILE'
        need(not any(p.is_symlink() for p in (ROOT/'build').rglob('*')),'No compiled links')
        built={p.relative_to(ROOT).as_posix():identity(p) for p in (ROOT/'build').rglob('*') if p.is_file()}
        support.write('compiled-inventory.json',built)
        need(not support.trace_inventory(ROOT)['files'],'No runtime or simulator traces requested')
        for name,pin in manifest['files'].items():need(identity(ROOT/name)==pin,'Preserved packaged source: '+name)
        result.update(status='PASS_COMPILED_CHO105_ABI6_RX_UT4',
            stored_compute_images=memory['stored_compute_images'],static_memory_end=memory['max_low_memory_end'],
            matrix_initializer_status=initializers['status'],runtime_placement_verified=False,resident_static_fit_proven=True,
            full_solver_accepted=False,static_reserve_bytes=1024)
        return 0
    except BaseException as exc:
        result['error']=repr(exc);return 2
    finally:
        signal.alarm(0)
        with (ROOT/'operation.json').open('x') as out:json.dump(result,out,indent=2,allow_nan=False)

if __name__=='__main__':raise SystemExit(main())
