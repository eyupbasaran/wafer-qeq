"""One bounded ABI5 full-P2 source compile; no solver runtime."""
import hashlib, importlib.util, json, os, shutil, signal, time
from pathlib import Path

ROOT=Path(__file__).resolve().parent
SDK=Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE=SDK/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
FRONTEND='/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc'
NAMESPACE='/home/ubuntu/qeq-row-owned1d-selective-exact-full-20260923-compile-v1'
JOB='qeq-row-owned1d-selective-exact-full-compile-v1-20260923'
CANDIDATE_SHA='72ead088882f2602e2f4789c180e7e223da579d4639140004ad10a080d616a34'
INITIALIZER_SHA='da63064fa76b12dffc4ba43d860da480e9c508ee84fb8b783850fde1d3802aab'
PARAMS=dict(nrows=3000,ncols=3000,pcols=40,prows=25,max_row_group_nnz=1310)
BOUNDS=dict(compile_seconds=1200,runner_seconds=1380,outer_seconds=1440,
    transport_seconds=1800,deadline_seconds=2400,trace_limit_bytes=1024*1024,
    hostlog_limit_bytes=16*1024*1024)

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
    need(candidate['schema']=='row-owned1d-resident-P2-selective-exact-full-source-v1'
         and candidate['status']=='PASS_LOCAL_SOURCE_GENERATION_ONLY','Frozen source-only candidate')
    need(candidate['geometry']==dict(width=40,height=25,n=3000,owners=1000,rows_per_owner=3)
         and candidate['parameters']==dict(pcols=40,prows=25,nrows=3000,ncols=3000,max_row_group_nnz=1310),
         'Fixed complete-row geometry and capacity')
    need(candidate['source_file_count']==len(candidate['sources'])==1004,'Complete authored source inventory')
    need(set(candidate['sources'])=={'layout.csl','kernel.csl','third_party/cerebras_allreduce/pe.csl',
         'third_party/cerebras_allreduce/layout.csl'}|{'matrix/pe_%04d.csl'%i for i in range(1000)},
         'Closed 1000-owner CSR source set')
    need(candidate['initializer_manifest']['sha256']==INITIALIZER_SHA
         and candidate['matrix_array_archive']['sha256']=='5f28a2e26c6dab624caf5b054f5409a27434cd5cfd3727643b74837b1fa92d7a',
         'Exact authored CSR initializer and array artifacts')
    for name,value in [('ordinary_mode',0),('abi_version',5),('external_starts_max',1),('matrix_h2d_operations',0),('maximum_H_calls',400),('maximum_completed_updates',200),('period',16)]:
        need(type(candidate[name]) is int and candidate[name]==value,'Fixed one-call source scope '+name)
    need(candidate['epoch_range']==[1,400] and 'epoch' not in candidate,'Monotone full-solver internal epochs')
    need(all(candidate[name]==2 for name in ('initial_projection_passes','search_projection_passes','residual_projection_passes','checkpoint_projection_passes')), 'Fixed full P2 policy')
    need(candidate['online_relative_residual']==5e-7 and candidate['neutrality']==2**-24
         and candidate['offline_relative_residual']==candidate['offline_charge_max']==1e-6,'Unchanged future solver gates')
    for name in ('fit_proven','native_execution','numerical_product_qualified','performance_claimed','novel_algorithm_claimed','full_solver_qualified','native_fullsolve_accepted'):
        need(candidate[name] is False,'No unearned source claim '+name)
    need(initializer['source_matrix_sha256']==candidate['source_matrix_sha256']
         =='762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'
         and initializer['permutation_sha256']==candidate['permutation_sha256']
         =='0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182','Exact H32 and seed0 permutation')
    need(candidate['source_parent_manifest_sha256']=='e2c84f93a717e5cc4bc9387668dee0431119504046d317900c2f2aa10947bdca'
         and candidate['source_review_manifest_sha256']=='728275a84fdc6585f521642d980a3b2b46147580b04f6a70c193b489618e471a'
         and candidate['changed_source_files']==['kernel.csl'] and candidate['unchanged_source_file_count']==1003,
         'Reviewed full-P2 parent and exact selective kernel change')
    need(candidate['sources']['kernel.csl']==dict(bytes=46248,sha256='110300884b0e1361c1386eff0e32cacf69ee72f9d54f24b94bf743c660adb626')
         and set(candidate['source_parent_sources'])==set(candidate['sources'])
         and all(candidate['sources'][n]==candidate['source_parent_sources'][n] for n in candidate['sources'] if n!='kernel.csl'),
         'Fixed reviewed kernel; all layout, SDK and 1000 matrix modules unchanged')
    for name,value in [('logical_Hp_mode',0),('logical_Hq_mode',1),('physical_transport_mode',0),('declared_selective_mode_snapshot_bytes',4)]:
        need(type(candidate[name]) is int and candidate[name]==value,'Fixed selective arithmetic contract '+name)
    need(candidate['exact_gather_engine_byte_identical_to_review'] is True
         and candidate['source_math_byte_identical_except_one_truthful_comment'] is True,'Preserved gather and resident math')
    for name in ('compiled_transport_qualified','complete_replica_native_proof','sdk_resource_reservations_qualified'):
        need(candidate[name] is False,'No unearned transport/source claim '+name)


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

def main():
    result=dict(status='FAIL_PREFLIGHT',compile_invocations=0,runtime_sessions_requested=0,
        automatic_retry=False,cleanup=False,shutdown_requested=False,full_solver_executed=False,
        scientific_entrypoints=0,input_arrays_sha256='5f28a2e26c6dab624caf5b054f5409a27434cd5cfd3727643b74837b1fa92d7a',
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
             and manifest['params']==PARAMS and manifest['schema']=='row-owned1d-selective-exact-full-compile-v1'
             and type(manifest['compile_invocations']) is int and manifest['compile_invocations']==1
             and type(manifest['runtime_sessions']) is int and manifest['runtime_sessions']==0
             and manifest['automatic_retry'] is False,'Frozen compile-only operation')
        actual={}
        for p in ROOT.rglob('*'):
            need(not p.is_symlink(),'No package links')
            if p.is_file():actual[p.relative_to(ROOT).as_posix()]=p
        need(set(actual)==set(manifest['files'])|{'package-manifest.json'},'Closed package inventory')
        for name,pin in manifest['files'].items():
            need(identity(actual[name])==pin and not actual[name].stat().st_mode&0o222,'Frozen package: '+name)
        initializer=verify_sources(ROOT,manifest)
        support=load(ROOT/'process_support.py','compile_process_support')
        elf=load(ROOT/'elf_gate.py','compile_elf_gate')
        data=load(ROOT/'elf_initializers.py','compile_initializer_gate')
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
              '--params='+','.join(f'{k}:{v}' for k,v in PARAMS.items()),'--fabric-dims=47,27',
              '--fabric-offsets=4,1','-o',ROOT/'build','--memcpy','--channels','1',
              '--width-west-buf=0','--width-east-buf=0','--max-parallelism=2']
        result.update(status='FAIL_COMPILE',compile_invocations=1)
        if not support.command('compile',args,BOUNDS['compile_seconds'],ROOT/'source',gate):return 2
        result['status']='FAIL_MEMORY'
        memory=elf.inspect_build(ROOT/'build',PARAMS,fabric_width=47,offset_x=4,offset_y=1)
        support.write('memory.json',memory)
        need(memory['stored_compute_images']==1000 and memory['max_low_memory_end']<=48128,
             'One thousand compute images and 1024-byte static-memory reserve')
        result['status']='FAIL_INITIALIZERS'
        initializers=data.inspect_build(ROOT/'build',initializer)
        support.write('initialized-memory.json',initializers)
        result['status']='FAIL_POSTCOMPILE'
        need(not any(p.is_symlink() for p in (ROOT/'build').rglob('*')),'No compiled links')
        built={p.relative_to(ROOT).as_posix():identity(p) for p in (ROOT/'build').rglob('*') if p.is_file()}
        support.write('compiled-inventory.json',built)
        need(not support.trace_inventory(ROOT)['files'],'No runtime or simulator traces requested')
        for name,pin in manifest['files'].items():need(identity(ROOT/name)==pin,'Preserved packaged source: '+name)
        result.update(status='PASS_COMPILED_ROW_OWNED1D_SELECTIVE_EXACT_FULL_P2_SOLVER',
            stored_compute_images=memory['stored_compute_images'],static_memory_end=memory['max_low_memory_end'],
            matrix_initializer_status=initializers['status'],runtime_placement_verified=False,
            resident_static_fit_proven=True,full_solver_accepted=False,static_reserve_bytes=1024)
        return 0
    except BaseException as exc:
        result['error']=repr(exc);return 2
    finally:
        signal.alarm(0)
        with (ROOT/'operation.json').open('x') as out:json.dump(result,out,indent=2,allow_nan=False)

if __name__=='__main__':raise SystemExit(main())
