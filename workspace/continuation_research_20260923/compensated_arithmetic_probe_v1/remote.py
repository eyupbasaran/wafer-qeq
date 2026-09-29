"""One bounded one-PE compile followed conditionally by one simulator session."""
import hashlib, importlib.util, json, os, shutil, signal, time
from pathlib import Path

ROOT=Path(__file__).resolve().parent
SDK=Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE=SDK/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
FRONTEND='/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc'
NAMESPACE='/home/ubuntu/qeq-compensated-arithmetic-probe-20260923-v1'
JOB='qeq-compensated-arithmetic-probe-v1-20260923'
PARAMS=dict(ncases=8,maxterms=32)
BOUNDS=dict(compile_seconds=120,runtime_seconds=120,runner_seconds=420,
            outer_seconds=450,transport_seconds=600,deadline_seconds=780,
            trace_limit_bytes=1024*1024,hostlog_limit_bytes=4*1024*1024)

def need(ok,label):
    if not ok:raise ValueError(label)

def identity(path):
    raw=path.read_bytes()
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def interrupt(signum,frame):raise RuntimeError('Microprobe interrupted: '+str(signum))

def main():
    result=dict(status='FAIL_PREFLIGHT',compile_invocations=0,runtime_sessions_requested=0,
                automatic_retry=False,cleanup=False,full_solver_executed=False,
                numerical_correctness_proven=False,performance_claimed=False)
    signal.signal(signal.SIGALRM,interrupt);signal.signal(signal.SIGTERM,interrupt)
    signal.alarm(BOUNDS['runner_seconds'])
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
        need(os.getuid()==1000 and Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()
             =='i-05427334d0e0bf830','Exact instance and UID')
        manifest=json.loads((ROOT/'package-manifest.json').read_text())
        need(str(ROOT)==NAMESPACE==manifest['remote_namespace'] and manifest['bounds']==BOUNDS
             and manifest['params']==PARAMS and manifest['schema']=='compensated-arithmetic-probe-v1'
             and manifest['compile_invocations']==manifest['runtime_sessions']==1
             and manifest['automatic_retry'] is False,'Frozen tiny operation')
        actual={}
        for p in ROOT.rglob('*'):
            need(not p.is_symlink(),'No package links')
            if p.is_file():actual[p.relative_to(ROOT).as_posix()]=p
        need(set(actual)==set(manifest['files'])|{'package-manifest.json'},'Closed package inventory')
        for name,pin in manifest['files'].items():
            need(identity(actual[name])==pin and not actual[name].stat().st_mode&0o222,'Frozen package: '+name)
        support=load(ROOT/'process_support.py','micro_process_support')
        elf=load(ROOT/'elf_gate.py','micro_elf_gate')
        need(support.sha(IMAGE)=='4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
             and support.sha(SDK/'cs_python')=='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6',
             'Pinned SDK and helper')
        available=next(int(s.split()[1])*1024 for s in Path('/proc/meminfo').read_text().splitlines()
                       if s.startswith('MemAvailable:'))
        need(available>=2*1024**3 and shutil.disk_usage(ROOT).free>=512*1024**2,'Resource headroom; no cleanup')
        for name in ('logs','tmp'):(ROOT/name).mkdir(exist_ok=False)
        os.environ.update(TMPDIR=str(ROOT/'tmp'),APPTAINER_BINDPATH=f'{ROOT}:{ROOT}',
            SINGULARITY_BINDPATH=f'{ROOT}:{ROOT}',PYTHONDONTWRITEBYTECODE='1',
            OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PATH=str(SDK)+os.pathsep+os.environ['PATH'])
        gate=dict(deadline_epoch=manifest['deadline_epoch'],trace_limit_bytes=BOUNDS['trace_limit_bytes'],
                  hostlog_limit_bytes=BOUNDS['hostlog_limit_bytes'])
        args=[SDK/'cs_python','-B',FRONTEND,'--arch=wse3','./layout.csl',
              '--params='+','.join(f'{k}:{v}' for k,v in PARAMS.items()),'--fabric-dims=8,3',
              '--fabric-offsets=4,1','-o',ROOT/'build','--memcpy','--channels','1',
              '--width-west-buf=0','--width-east-buf=0','--max-parallelism=2']
        result.update(status='FAIL_COMPILE',compile_invocations=1)
        if not support.command('compile',args,BOUNDS['compile_seconds'],ROOT/'candidate/source',gate):return 2
        result['status']='FAIL_MEMORY'
        memory=elf.inspect_build(ROOT/'build',PARAMS,fabric_width=8,offset_x=4,offset_y=1)
        need(memory['stored_compute_images']==1 and memory['max_low_memory_end']<=48128,'One-PE static memory reserve')
        support.write('memory.json',memory)
        built={p.relative_to(ROOT).as_posix():identity(p) for p in (ROOT/'build').rglob('*') if p.is_file()}
        need(not any(p.is_symlink() for p in (ROOT/'build').rglob('*')),'No compiled links')
        support.write('compiled-inventory.json',built)
        driver=[SDK/'cs_python','-B',ROOT/'candidate/driver.py']+[
            s.replace('{ROOT}',str(ROOT)) for s in manifest['driver_cli']]
        result.update(status='FAIL_RUNTIME',runtime_sessions_requested=1)
        if not support.command('runtime',driver,BOUNDS['runtime_seconds'],ROOT,gate):return 2
        result['status']='FAIL_POSTRUN'
        need(not support.trace_inventory(ROOT)['files'],'No simulator traces requested')
        for name,pin in {**manifest['files'],**built}.items():need(identity(ROOT/name)==pin,'Preserved source/build: '+name)
        value=json.loads((ROOT/'output/result.json').read_text())
        for name,want in manifest['driver_contract'].items():
            need(type(value.get(name)) is type(want) and value[name]==want,'Driver contract: '+name)
        result.update(status='PASS_MICROTEST_READBACK_ONLY',driver_status=value['status'],
                      static_memory_end=memory['max_low_memory_end'])
        return 0
    except BaseException as exc:
        result['error']=repr(exc);return 2
    finally:
        signal.alarm(0)
        with (ROOT/'operation.json').open('x') as out:json.dump(result,out,indent=2,allow_nan=False)

if __name__=='__main__':raise SystemExit(main())
