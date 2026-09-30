"""Bounded full-operator compilation. No SDK runtime or scientific entrypoint."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import struct
import time

ROOT=Path(__file__).resolve().parent
SDK=Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE=SDK/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
FRONTEND='/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc'

def need(ok,message):
    if not ok:raise ValueError(message)

def ident(path):
    raw=path.read_bytes()
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def load(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/(name+'.py'))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

def interrupted(signum,frame):raise RuntimeError('Supervisor signal '+str(signum))

def main():
    result=dict(status='FAIL_PREFLIGHT',compile_invocations=0,runtime_sessions_requested=0,
        performance_claimed=False,solver_accepted=False,initializer_replay_pending=True,
        automatic_retry=False,cleanup=False)
    signal.signal(signal.SIGALRM,interrupted);signal.signal(signal.SIGTERM,interrupted)
    signal.alarm(1380)
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
        m=json.loads((ROOT/'package-manifest.json').read_bytes())
        need(m['schema']=='sdk-physical0-specialized-compile-v1' and m['kind']=='compile','Compile-only package')
        need(str(ROOT)==m['namespace'] and os.getuid()==1000,'Namespace and ordinary user')
        need(Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()==m['instance_id'], 'Pinned instance')
        need(Path('/proc/sys/kernel/random/boot_id').read_text().strip()==m['boot_id'],'Pinned current boot')
        need(m['params']=={'nrows': 3000, 'ncols': 3000, 'pcols': 40, 'prows': 25, 'max_local_nnz': 1380, 'max_local_nnz_cols': 75, 'max_local_nnz_rows': 120, 'local_vec_sz': 3, 'local_out_vec_sz': 3, 'y_pad_start_row_idx': 120} and m['compile_seconds']==1200,'Bounded full geometry')
        owner=json.loads((ROOT/'.transport/bootstrap-owner.json').read_bytes())
        need(os.getppid()==owner['pid'] and owner['pid']==owner['pgid']==owner['sid'],'Owned detached supervisor')
        until=time.monotonic()+5
        ownfile=ROOT/'.transport/supervisor-owner.json'
        while not ownfile.exists() and time.monotonic()<until:time.sleep(.01)
        supervisor=json.loads(ownfile.read_bytes())
        need(supervisor['pid']==os.getpid()==supervisor['pgid']==supervisor['sid'],'Exact operation supervisor')
        selfstat=Path('/proc/self/stat').read_text()
        need(supervisor['start_ticks']==int(selfstat[selfstat.rfind(')')+2:].split()[19]),'Supervisor start ticks')
        actual=set()
        for p in ROOT.rglob('*'):
            need(not p.is_symlink(),'No package symlink')
            if p.is_file():actual.add(p.relative_to(ROOT).as_posix())
        transport={'.transport/'+n for n in ('bootstrap-owner.json','supervisor-owner.json','launch-intent.json','bootstrap.stdout','bootstrap.stderr')}
        need(actual==set(m['files'])|transport|{'package-manifest.json'},'Closed initial package')
        for name,pin in m['files'].items():
            need(ident(ROOT/name)==pin and not (ROOT/name).stat().st_mode&0o222,'Frozen package '+name)
        candidate=json.loads((ROOT/'candidate-manifest.json').read_bytes())
        need(candidate['schema']=='sdk-physical0-specialized-source-v1' and candidate['abi']==28,'Specialized source identity')
        need(ident(ROOT/'candidate-manifest.json')['sha256']==m['candidate_manifest_sha256'],'Exact candidate pin')
        need(candidate['compiler_params']==m['params'] and candidate['arm']==m['arm']=='sdk','Exact candidate arm')
        need({n[7:] for n in m['files'] if n.startswith('source/')}==set(candidate['sources']),'Closed source inventory')
        for name,pin in candidate['sources'].items():need(m['files']['source/'+name]==pin,'Source manifest join')
        support=load('process_support');elf=load('elf_gate')
        need(support.sha(IMAGE)=='4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a','Pinned SDK image')
        need(support.sha(SDK/'cs_python')=='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6','Pinned SDK helper')
        available=next(int(s.split()[1])*1024 for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable:'))
        need(available>=4*1024**3 and shutil.disk_usage(ROOT).free>=3*1024**3,'Resource headroom without cleanup')
        for name in ('logs','tmp'):(ROOT/name).mkdir()
        os.environ.update(TMPDIR=str(ROOT/'tmp'),APPTAINER_BINDPATH=f'{ROOT}:{ROOT}',
            SINGULARITY_BINDPATH=f'{ROOT}:{ROOT}',PYTHONDONTWRITEBYTECODE='1',
            OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PATH=str(SDK)+os.pathsep+os.environ['PATH'])
        gate=dict(deadline_epoch=m['deadline_epoch'],trace_limit_bytes=1048576,hostlog_limit_bytes=16777216)
        args=[SDK/'cs_python','-B',FRONTEND,'--arch=wse3','./layout.csl',
            '--params='+','.join(str(k)+':'+str(v) for k,v in m['params'].items()),'--fabric-dims=47,27','--fabric-offsets=4,1',
            '-o',ROOT/'build','--memcpy','--channels','1','--width-west-buf=0','--width-east-buf=0','--max-parallelism=2']
        result.update(status='FAIL_COMPILE',compile_invocations=1)
        if not support.command('compile',args,1200,ROOT/'source',gate):return 2
        result['status']='FAIL_MEMORY'
        memory=elf.inspect_build(ROOT/'build',m['params'],fabric_width=47,offset_x=4,offset_y=1)
        support.write('memory.json',memory)
        need(1<=memory['stored_compute_images']<=1000 and memory['max_low_memory_end']<=48128,'All linked images fit with 1024-byte reserve')
        loads=[]
        for path in sorted((ROOT/'build').rglob('*.elf')):
            raw=path.read_bytes();h=struct.unpack_from('<HHIQQQIHHHHHH',raw,16)
            poff,psize,pcount=h[4],h[8],h[9]
            ends=[]
            for index in range(pcount):
                typ,flags,offset,vaddr,paddr,filesz,memsz,align=struct.unpack_from('<IIQQQQQQ',raw,poff+psize*index)
                if typ==1 and vaddr<49152:ends.append(vaddr+memsz)
            need(ends and max(ends)<=48128,'PT_LOAD low-address extent preserves1024-byte reserve')
            loads.append(dict(file=path.relative_to(ROOT/'build').as_posix(),max_low_load_end=max(ends)))
        support.write('load-headroom.json',dict(images=loads,max_low_load_end=max(v['max_low_load_end'] for v in loads),reserve_bytes=1024))
        need(not support.trace_inventory(ROOT)['files'],'No simulator requested')
        for name,pin in m['files'].items():need(ident(ROOT/name)==pin,'Source remained unchanged')
        built={p.relative_to(ROOT).as_posix():ident(p) for p in (ROOT/'build').rglob('*') if p.is_file()}
        support.write('compiled-inventory.json',built)
        result.update(status='PASS_COMPILED_OPERATOR_STATIC_MEMORY_ONLY',stored_compute_images=memory['stored_compute_images'],
            static_memory_end=memory['max_low_memory_end'],max_low_load_end=max(v['max_low_load_end'] for v in loads),runtime_placement_verified=False,
            complete_solver_memory_proven=False,static_reserve_bytes=1024)
        return 0
    except BaseException as exc:
        result['error']=repr(exc);return 2
    finally:
        signal.alarm(0)
        with (ROOT/'operation.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)

if __name__=='__main__':raise SystemExit(main())
