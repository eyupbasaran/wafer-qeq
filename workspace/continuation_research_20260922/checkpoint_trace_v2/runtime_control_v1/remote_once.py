"""One resident L2 SDK session. No compiler, oracle or numerical acceptance."""
import hashlib
import gzip
import io
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import signal
import sys
import time

ROOT = Path(__file__).resolve().parent
NAMESPACE = '/home/ubuntu/qeq-checkpoint-trace2-20260922-runtime-v1'
JOB = 'qeq-checkpoint-trace2-runtime-v1-20260922'
PRIOR_JOB = 'qeq-checkpoint-trace2-full-attempt2-compile-v1-20260922'
PARAMS = dict(nrows=3000,ncols=3000,pcols=50,prows=30,max_local_nnz=953,
              max_local_nnz_cols=60,max_local_nnz_rows=100,local_vec_sz=2,
              local_out_vec_sz=2,y_pad_start_row_idx=100)
BOUNDS = dict(runtime_seconds=3600,runner_seconds=3780,outer_seconds=3840,
              transport_seconds=4200,hostlog_limit_bytes=8*1024*1024,trace_limit_bytes=16*1024*1024,simlog_limit_bytes=1024*1024)
CANDIDATE_SHA = '6fa932e2aa9ed4fce0a408e1eb2b0442663220ab98204576448ef5a9e0b584ff'
COMPILE_RECEIPT_SHA = 'e6806acb1760a1c6781fe16c533566bbe91650e0127fbd4617a8f5c2997e73ed'
STATIC_AUDIT_SHA = '790c9cfd5934e5aa3fde59edff3b4bdd17ab2d06df3de72cbd897ad38c2763dc'
DRIVER_SHA = '79a878a13a2c5022628b095c0a77e2ba0dfd2f6b8719f2f51790dc675a14d594'
SUPPORT_SHA = '87726f4869a2ca72f9826a89fece61346280f28313f3f4a53a0ab3b228869c95'
ELF_GATE_SHA = '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'
SDK = Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE = SDK/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'


def need(ok, message):
    if not ok: raise ValueError(message)


def item(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def pins_ready():
    for label,pin in [('compile receipt',COMPILE_RECEIPT_SHA),('full static audit',STATIC_AUDIT_SHA),('L2 driver',DRIVER_SHA)]:
        need(re.fullmatch('[0-9a-f]{64}',pin) is not None,'Reviewed pin required: '+label)


def load_module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module  # elf_gate.recheck resolves its own registered module.
    spec.loader.exec_module(module)
    return module


def validate_provenance(files):
    pins_ready()
    with gzip.GzipFile(fileobj=io.BytesIO(files['provenance/full-static-audit.json.gz'])) as stream:
        audit_raw=stream.read(128*1024*1024+1)
    need(len(audit_raw)<=128*1024*1024 and item(audit_raw)['sha256']==STATIC_AUDIT_SHA,
         'Bounded exact decompressed full static audit')
    for name,pin in [('provenance/compile-receipt.json',COMPILE_RECEIPT_SHA),
                     ('provenance/full-candidate-manifest.json',CANDIDATE_SHA),
                     ('simulator_driver.py',DRIVER_SHA),('process_support.py',SUPPORT_SHA),('elf_gate.py',ELF_GATE_SHA)]:
        need(item(files[name])['sha256']==pin,'Exact reviewed identity: '+name)
    receipt=json.loads(files['provenance/compile-receipt.json'])
    need(receipt['job']==PRIOR_JOB and receipt['candidate_manifest_sha256']==CANDIDATE_SHA,'Successful full compile receipt')
    expected={n:p for n,p in receipt['files'].items() if n.startswith('build/')}
    actual={n:item(raw) for n,raw in files.items() if n.startswith('build/')}
    need(expected and actual==expected,'Complete exact compiled build only')
    need(not any(n.startswith(('build/generated/','build/sim')) for n in actual),'No runtime-materialized input build')
    candidate=json.loads(files['provenance/full-candidate-manifest.json'])
    need(candidate['params']==PARAMS and candidate['selected_owners'] is None
         and candidate['real_owner_count']==1500 and candidate['stub_count']==0,'Full L2 candidate without stubs')
    need(item(files['input/arrays.npz'])==candidate['files']['input/arrays.npz'],'Exact chi/B-only input archive')
    audit=json.loads(audit_raw)
    need(audit['status']=='PASS_FULL_CHECKPOINT_PROBE_STATIC_MEMORY_ONLY'
         and audit['all_required_reserve_pass'] is True and audit['full_grid_static_layout_proven'] is True
         and audit['max_static_end']<=48128 and audit['compile_receipt_sha256']==COMPILE_RECEIPT_SHA
         and audit['compiled_file_custody_rechecked'] is True, 'All-owner static admission gate')
    need(audit['candidate_manifest']['sha256']==CANDIDATE_SHA and audit['native_execution'] is False
         and audit['selected_owners'] is None and audit['stub_count']==0, 'Exact full probe audit')
    need(audit['producer']['sha256']=='9e0f1bdd427642594d6519df64c47e34dda8d4ee5dc2ceac0478c45f4efc88a6', 'Exact reviewed static inspector')
    images=audit['images']
    need(len(images)==1500 and {r['owner'] for r in images}==set(range(1500)), 'Every owner qualified')
    need(len({r['file'] for r in images})==1500 and all(actual['build/bin/'+r['file']]['sha256']==r['sha256']
         and r['reserve_pass'] is True and r['static_end']<=48128 for r in images), 'Exact audited compute ELFs')
    need(candidate['schema']=='qeq-checkpoint-progress-trace-source-v2' and candidate['probe_abi']==2
         and candidate['max_h_epochs']==3 and candidate['complete_reason']==5
         and candidate['not_exercised_reason']==1 and candidate['stub_grid_must_never_run'] is False,
         'Separate three-H diagnostic, no production solve')
    allowed=set(actual)|{'provenance/compile-receipt.json','provenance/full-static-audit.json.gz',
        'provenance/full-candidate-manifest.json','provenance/preruntime-memory.json',
        'input/arrays.npz','simulator_driver.py','process_support.py','elf_gate.py','remote_once.py'}
    need(set(files)==allowed,'Closed build/input/driver/support package; no oracle or source campaign')
    return dict(build_files=len(actual),input_archive=item(files['input/arrays.npz']),
                compile_receipt_sha256=COMPILE_RECEIPT_SHA,static_audit_sha256=STATIC_AUDIT_SHA,
                static_audit_decompressed_bytes=len(audit_raw),driver_sha256=DRIVER_SHA)


def verify_driver_result(value):
    expected=dict(status='PASS_TERMINAL_READBACK_ONLY',runtime_sessions_requested=1,entrypoint_calls=1,
        sdk_stop_returned=True,readback_complete=True,input_terminal_echo_exact=True,matrix_h2d_operations=0,
        compiler_invocations=0,kahan_entrypoint_calls=0,automatic_retry=False,host_roundtrips_between_updates=0,
        independent_protocol_timing_audit_required=True,independent_numerical_audit_required=True,
        numerical_correctness_proven=False,full_solver_qualified=False,device_timing_qualified=False,
        simfab_numthreads=5,exported_entrypoint='start')
    for name,want in expected.items():
        need(type(value.get(name)) is type(want) and value[name]==want, 'Typed driver contract: '+name)
    need(value['counters']==dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=1,
         start_launch_calls=1,d2h_calls=5,stop_calls=1), 'One session/start/input and five terminal readbacks')
    need(value['primary_error'] is None and value['stop_error'] is None,'Driver returned without hidden error')


def interrupt(signum,frame):
    raise RuntimeError('Bounded runtime runner interrupted: '+str(signum))


def main():
    result=dict(status='FAIL_PREFLIGHT',capture_scope='checkpoint-restart-diagnostic-five-full-arrays',full_capture_qualification_possible=True,compile_invocations=0,runtime_sessions_requested=0,
        start_entrypoints_max=1,H_applications_max=3,automatic_retry=False,cleanup=False,
        numerical_audit_required=True,numerical_correctness_proven=False,full_solver_qualified=False,
        auxiliary_loader_semantics_proven=False)
    signal.signal(signal.SIGALRM,interrupt);signal.alarm(BOUNDS['runner_seconds'])
    support=None
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        need(os.getuid()==1000 and Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()
             =='i-05427334d0e0bf830','Pinned instance and ubuntu UID')
        m=json.loads((ROOT/'package-manifest.json').read_text())
        need(str(ROOT)==NAMESPACE==m['remote_namespace'] and m['schema']=='qeq-checkpoint-trace2-runtime-v1'
             and m['bounds']==BOUNDS and m['params']==PARAMS and m['compile_invocations']==0
             and m['runtime_sessions']==m['start_entrypoints_max']==1 and m['H_applications_max']==3
             and m['automatic_retry'] is False,'One bounded resident L2 runtime only')
        need(time.time()+BOUNDS['runner_seconds']<m['deadline_epoch'],'Fresh runner deadline')
        paths={}
        for path in ROOT.rglob('*'):
            need(not path.is_symlink(),'No package symlinks')
            if path.is_file(): paths[path.relative_to(ROOT).as_posix()]=path
        need(set(paths)==set(m['files'])|{'package-manifest.json'},'Exact initial package inventory')
        files={name:paths[name].read_bytes() for name in m['files']}
        need(all(item(raw)==m['files'][name] and not paths[name].stat().st_mode&0o222 for name,raw in files.items()),
             'All packaged bytes authenticated read-only')
        provenance=validate_provenance(files)
        need(m['provenance']==provenance,'Exact package provenance')
        support=load_module(ROOT/'process_support.py','runtime_process_support')
        elf=load_module(ROOT/'elf_gate.py','runtime_elf_gate')
        available=next(int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines()
                       if line.startswith('MemAvailable:'))
        resources=dict(available_memory_bytes=available,disk_free_bytes=shutil.disk_usage(ROOT).free)
        support.write('resources.json',resources)
        need(available>=4*1024**3 and resources['disk_free_bytes']>=1024**3,'Runtime resource headroom; no cleanup')
        need(support.sha(IMAGE)=='4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
             and support.sha(SDK/'cs_python')=='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6',
             'Exact SDK image and helper')
        memory=elf.inspect_build(ROOT/'build',PARAMS,fabric_width=57,offset_x=4,offset_y=1)
        need(memory==json.loads(files['provenance/preruntime-memory.json']) and memory['stored_compute_images']==1500,
             'Replay exact preruntime ELF inventory with new geometry')
        support.write('preruntime-memory.json',memory)
        for name in ('logs','tmp'): (ROOT/name).mkdir(exist_ok=False)
        need(not (ROOT/'output').exists(),'Fresh driver output namespace')
        os.environ.update(TMPDIR=str(ROOT/'tmp'),APPTAINER_BINDPATH=f'{ROOT}:{ROOT}',SINGULARITY_BINDPATH=f'{ROOT}:{ROOT}',
            PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PATH=str(SDK)+os.pathsep+os.environ['PATH'])
        args=[SDK/'cs_python','-B',ROOT/'simulator_driver.py','--build',ROOT/'build',
              '--input',ROOT/'input/arrays.npz','--output',ROOT/'output',
              '--candidate-manifest',ROOT/'provenance/full-candidate-manifest.json',
              '--expected-candidate-sha256',CANDIDATE_SHA,
              '--compile-receipt',ROOT/'provenance/compile-receipt.json',
              '--expected-receipt-sha256',COMPILE_RECEIPT_SHA]
        result.update(status='FAIL_RUNTIME',runtime_sessions_requested=1)
        passed=support.command('runtime',args,BOUNDS['runtime_seconds'],ROOT,
                              dict(deadline_epoch=m['deadline_epoch'],trace_limit_bytes=BOUNDS['trace_limit_bytes'],hostlog_limit_bytes=BOUNDS['hostlog_limit_bytes']))
        status=json.loads((ROOT/'logs/runtime.status.json').read_text())
        result.update(known_terminated=status['known_terminated'],runtime_returncode=status['returncode'])
        need(status['known_terminated'] is True,'Runtime process custody known')
        traces=support.trace_inventory(ROOT);support.write('trace-state.json',traces)
        need(not traces['files'],'No enabled simulator trace streams')
        need(all(item((ROOT/name).read_bytes())==pin for name,pin in m['files'].items()),'All packaged bytes preserved')
        if not passed: return 2
        result['status']='FAIL_POSTRUNTIME_CUSTODY'
        support.write('postruntime-memory.json',elf.recheck(ROOT/'build',memory,PARAMS))
        driver=json.loads((ROOT/'output/result.json').read_text())
        verify_driver_result(driver)
        result.update(status='PASS_CHECKPOINT_TRACE_READBACK_ONLY',driver_result_status=driver['status'],
                      compiled_images_reused=True,start_entrypoints_observed=1)
        return 0
    except BaseException as exc:
        result['error']=repr(exc)
        return 2
    finally:
        signal.alarm(0)
        if support is not None and result['runtime_sessions_requested'] and not (ROOT/'trace-state.json').exists():
            try: support.write('trace-state.json',support.trace_inventory(ROOT))
            except BaseException as exc: result['trace_inventory_error']=repr(exc)
        with (ROOT/'operation.json').open('x') as stream: json.dump(result,stream,indent=2,allow_nan=False)


if __name__=='__main__':
    signal.signal(signal.SIGTERM,interrupt)
    raise SystemExit(main())


