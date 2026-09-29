"""One bounded full 40x25 resident ABI4 diagnostic compile; no runtime."""
import hashlib, importlib.util, json, os, shutil, signal, time
from pathlib import Path

ROOT=Path(__file__).resolve().parent
SDK=Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE=SDK/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
FRONTEND='/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc'
NAMESPACE='/home/ubuntu/qeq-resident-compensated-probe-20260923-compile-v1'
JOB='qeq-resident-compensated-probe-compile-v1-20260923'
CANDIDATE_SHA='2435ff6bdd22f879898858202e29881c215f31f26566a7b99e63d1af47ef68c0'
COMPENSATED_SHA='8f8033d971a26f51bfbb23bf6ed1dcc7bde3defd17363f017df6882e1d578d7a'
INITIALIZER_SHA='fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d'
PARAMS=dict(nrows=3000,ncols=3000,pcols=40,prows=25,max_local_nnz=1380,
    max_local_nnz_cols=75,max_local_nnz_rows=120,local_vec_sz=3,local_out_vec_sz=3,y_pad_start_row_idx=120)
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

def verify_pair(candidate,reference,initializer):
    need(candidate['original_sources']==reference['original_sources']==initializer['sources'],
         'Resident and repeat parent bind the exact original initializer inventory')
    need(candidate['parent_manifest_sha256']==COMPENSATED_SHA
         and candidate['parent_sources']==reference['sources'], 'Exact repeat source parent')
    names=set(candidate['sources'])
    need(len(names)==1009 and names==set(reference['sources'])==set(initializer['sources']),
         'Complete resident source inventories')
    need({n for n in names if candidate['sources'][n]!=reference['sources'][n]}
         =={'layout.csl','kernel.csl'}, 'Only wrapper and ABI differ from repeat operator')
    need({n for n in names if candidate['sources'][n]!=initializer['sources'][n]}
         =={'hypersparse_spmv/pe.csl','layout.csl','kernel.csl'}, 'Exact resident changes from original')
    need(type(candidate['abi_version']) is int and candidate['abi_version']==4
         and candidate['source_parent_manifest_sha256']=='622467f3bc87e408764e30277936c864b8e1413b263e14c155209fff7e0c205c',
         'Exact frozen ABI4 snapshot derivative')
    for name,expected in [('external_starts_max',1),('max_h_epochs',3),('forced_checkpoint_update',1),
                          ('captured_snapshot_words',9),('declared_pilot_total_excluding_pointers_DSD_code_alignment_stack',364)]:
        need(type(candidate[name]) is int and candidate[name]==expected, 'Fixed resident bound '+name)
    need(candidate['logical_H_sequence']==[0,1,0] and candidate['physical_H_sequence']==[0,0,0],
         'Fixed logical Hp/Hq/Hp and compensated ordinary transport')
    for name in ('all1000_matrix_initializers_byte_identical','native_compensated_operator_byte_identical',
                 'routes_ownership_and_allreduce_byte_identical','checkpoint_residual_must_use_actual_Hq'):
        need(candidate[name] is True, 'Preserved source invariant '+name)
    need(candidate['capture_arithmetic_added'] is False and candidate['full_solver_qualified'] is False,
         'Capture-only snapshots and diagnostic scope')

def verify_sources(root,manifest):
    need(identity(root/'candidate-manifest.json')['sha256']==CANDIDATE_SHA==manifest['candidate_manifest_sha256'],
         'Exact resident ABI4 source manifest')
    need(identity(root/'initializer-manifest.json')['sha256']==INITIALIZER_SHA==manifest['initializer_manifest_sha256'],
         'Unmodified original matrix initializer manifest')
    candidate=json.loads((root/'candidate-manifest.json').read_text())
    initializer=json.loads((root/'initializer-manifest.json').read_text())
    need(identity(root/'compensated-reference-manifest.json')['sha256']==COMPENSATED_SHA
         ==manifest['compensated_manifest_sha256'],'Exact compensated reference manifest')
    reference=json.loads((root/'compensated-reference-manifest.json').read_text())
    verify_pair(candidate,reference,initializer)
    need(identity(root/'changes.diff')==candidate['diff'],'Exact reviewed repeat source diff')
    need(candidate['original_sources']==initializer['sources'],'Candidate binds original sources')
    need(len(candidate['sources'])==1009 and set(candidate['sources'])==set(initializer['sources']),'Complete source inventory')
    changed={n for n in candidate['sources'] if candidate['sources'][n]!=initializer['sources'][n]}
    need(changed=={'hypersparse_spmv/pe.csl','kernel.csl','layout.csl'},'Exactly the reviewed operator/wrapper/ABI files differ from original')
    for name,pin in candidate['sources'].items():
        need(identity(root/'source'/name)==pin and manifest['files']['source/'+name]==pin,'Authenticated candidate source: '+name)
    return initializer

def main():
    result=dict(status='FAIL_PREFLIGHT',compile_invocations=0,runtime_sessions_requested=0,
        automatic_retry=False,cleanup=False,shutdown_requested=False,full_solver_executed=False,
        scientific_entrypoints=0,input_arrays_sha256='9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1',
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
             and manifest['params']==PARAMS and manifest['schema']=='resident-compensated-probe-compile-v1'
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
        result.update(status='PASS_COMPILED_RESIDENT_COMPENSATED_PROBE',
            stored_compute_images=memory['stored_compute_images'],static_memory_end=memory['max_low_memory_end'],
            matrix_initializer_status=initializers['status'],runtime_placement_verified=False,
            full_solver_fit=False,static_reserve_bytes=1024)
        return 0
    except BaseException as exc:
        result['error']=repr(exc);return 2
    finally:
        signal.alarm(0)
        with (ROOT/'operation.json').open('x') as out:json.dump(result,out,indent=2,allow_nan=False)

if __name__=='__main__':raise SystemExit(main())
