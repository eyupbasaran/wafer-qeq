"""One bounded 2-PE CSL static-initializer compile and simulator smoke test."""
import json
import os
from pathlib import Path
import signal
import time
import shutil
import process_support as support
from elf_initializers import inspect_build

ROOT=Path(__file__).resolve().parent
SDK=Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE=SDK/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
FRONTEND='/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc'


def need(ok,message):
    if not ok:raise ValueError(message)


def interrupt(signum,frame):raise RuntimeError('Static smoke bounded interrupt '+str(signum))


def main():
    result=dict(status='FAIL_STATIC_INIT_PREFLIGHT',compile_invocations=0,runtime_sessions_requested=0,
                scientific_entrypoints=0,full_solver_executed=False,automatic_retry=False,cleanup=False)
    signal.signal(signal.SIGALRM,interrupt);signal.alarm(360)
    try:
        need(os.getuid()==1000,'Ubuntu UID')
        need(Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830','Exact VM')
        m=json.loads((ROOT/'package-manifest.json').read_text())
        need(m['remote_namespace']==str(ROOT) and m['compile_seconds']==120 and m['runtime_seconds']==120,'Namespace/bounds')
        need(time.time()+360<m['deadline_epoch'],'Deadline margin')
        actual=set()
        for p in ROOT.rglob('*'):
            need(not p.is_symlink(),'No package symlinks')
            if p.is_file():actual.add(p.relative_to(ROOT).as_posix())
        need(actual==set(m['files'])|{'package-manifest.json'},'Closed package')
        for name,e in m['files'].items():
            p=ROOT/name;need(p.stat().st_size==e['bytes'] and support.sha(p)==e['sha256'],'Package '+name)
        need(support.sha(IMAGE)=='4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a','SDK image')
        need(support.sha(SDK/'cs_python')=='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6','SDK helper')
        need(shutil.disk_usage(ROOT).free>512*1024**2,'Disk headroom')
        (ROOT/'logs').mkdir();(ROOT/'tmp').mkdir()
        os.environ.update(TMPDIR=str(ROOT/'tmp'),APPTAINER_BINDPATH=f'{ROOT}:{ROOT}',SINGULARITY_BINDPATH=f'{ROOT}:{ROOT}',
                          PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PATH=str(SDK)+os.pathsep+os.environ['PATH'])
        args=[SDK/'cs_python','-B',FRONTEND,'--arch=wse3','./layout.csl','--fabric-dims=9,3','--fabric-offsets=4,1',
              '-o',ROOT/'build','--memcpy','--channels','1','--width-west-buf=0','--width-east-buf=0']
        result.update(status='FAIL_STATIC_INIT_COMPILE',compile_invocations=1)
        if not support.command('compile',args,120,ROOT/'source',dict(deadline_epoch=m['deadline_epoch'])):return 2
        fixture=json.loads((ROOT/'fixture.json').read_text())
        result['status']='FAIL_STATIC_INITIALIZER_ELF_BYTES'
        before=inspect_build(ROOT/'build',fixture);support.write('initialized-memory.json',before)
        original={p.relative_to(ROOT/'build').as_posix():support.sha(p) for p in (ROOT/'build').rglob('*') if p.is_file()}
        support.write('original-build-hashes.json',original)
        result.update(status='FAIL_STATIC_INIT_RUNTIME',runtime_sessions_requested=1)
        args=[SDK/'cs_python','-B',ROOT/'smoke_driver.py','--build',ROOT/'build','--fixture',ROOT/'fixture.json','--output',ROOT/'output']
        if not support.command('runtime',args,120,ROOT,dict(deadline_epoch=m['deadline_epoch'],trace_limit_bytes=16*1024**2)):return 2
        need(all(support.sha(ROOT/'build'/n)==h for n,h in original.items()),'Original build unchanged')
        need(inspect_build(ROOT/'build',fixture)==before,'Initializers still equal')
        driver=json.loads((ROOT/'output/result.json').read_text())
        need(driver['status']=='PASS_PUBLIC_CSL_STATIC_INITIALIZATION_AND_MUTABILITY'
             and driver['initial_h2d_commands']==0 and driver['entrypoint_calls']==0
             and driver['initial_words_checked']==20 and driver['rewritten_words_checked']==20,
             'Driver initial/mutable checks')
        result.update(status='PASS_STATIC_INITIALIZATION_SMOKE',driver=driver,
                      full_matrix_transfer_eliminated_in_scientific_run=False,
                      conclusion='Language/compiler/runtime feasibility on two PEs only; full matrix integration still required.')
        return 0
    except BaseException as e:
        result['error']=repr(e);return 2
    finally:
        signal.alarm(0);support.write('operation.json',result)


if __name__=='__main__':
    signal.signal(signal.SIGTERM,interrupt)
    raise SystemExit(main())
