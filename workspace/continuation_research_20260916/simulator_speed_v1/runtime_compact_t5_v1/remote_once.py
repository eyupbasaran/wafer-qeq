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
NAMESPACE = '/home/ubuntu/qeq-resident-pcg-clockfix50x30-compact5-20260916-runtime-v1'
JOB = 'resident-clockfix50x30-compact5-runtime-v1-20260916'
PRIOR_JOB = 'resident-clockfix50x30-compile-v1-20260916'
PARAMS = dict(nrows=3000,ncols=3000,pcols=50,prows=30,max_local_nnz=953,
              max_local_nnz_cols=60,max_local_nnz_rows=100,local_vec_sz=2,
              local_out_vec_sz=2,y_pad_start_row_idx=100)
BOUNDS = dict(runtime_seconds=3600,runner_seconds=3780,outer_seconds=3840,
              transport_seconds=4080,trace_limit_bytes=16*1024*1024,simlog_limit_bytes=1024*1024)
CANDIDATE_SHA = '18d432338266dfc4c3f3370770f1230b0858eea548442a53abf6b7c19dcb1ab9'
COMPILE_RECEIPT_SHA = 'b38c08eeff75415801540c42a49d4a0a8fd68303c6412ca373fe0232fdf6a874'
STATIC_AUDIT_SHA = '53fa2ae5e513759d53d84019a2fe852e06029192a4203783f6364bd47eb8a721'
DRIVER_SHA = '08aca6fe64c48f29dc5f9ba350a52e827305cbbd52b44f89dac95b835851664a'
SUPPORT_SHA = 'f94f8faf1f12eed38b87b6f596a7e760d8e20007ae61084feabb8efed5d03fc2'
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
    need(receipt['job']==PRIOR_JOB and receipt['returncode']==0,'Successful full compile receipt')
    expected={n:p for n,p in receipt['files'].items() if n.startswith('build/')}
    actual={n:item(raw) for n,raw in files.items() if n.startswith('build/')}
    need(expected and actual==expected,'Complete exact compiled build only')
    need(not any(n.startswith(('build/generated/','build/sim')) for n in actual),'No runtime-materialized input build')
    candidate=json.loads(files['provenance/full-candidate-manifest.json'])
    need(candidate['params']==PARAMS and candidate['selected_owners'] is None
         and candidate['real_owner_count']==1500 and candidate['stub_count']==0,'Full L2 candidate without stubs')
    need(item(files['input/arrays.npz'])==candidate['files']['input/arrays.npz'],'Exact chi/B-only input archive')
    audit=json.loads(audit_raw)
    need(audit['status']=='PASS_CLOCKFIX_FULLGRID1500_LINKED_STATIC_ONLY' and audit['all_owners_reserve_pass'] is True
         and audit['full_grid_static_layout_proven'] is True and audit['max_static_end']<=48128
         and audit['custody']['receipt_sha256']==COMPILE_RECEIPT_SHA,'All-owner static admission gate')
    need(audit['custody']['candidate_manifest']['sha256']==CANDIDATE_SHA
         and audit['source_lineage']['relation']['candidate_manifest']['sha256']==CANDIDATE_SHA
         and audit['timing_qualified'] is False, 'Clock-fixed source and still-unqualified timing')
    need(audit['producer']['sha256']=='6c937e47351d142fdb24bb98907d72e2fd372d6d8f6f2712a5902d4a3219d0d7','Exact unchanged all-owner static auditor')
    images=audit['images']
    need(len(images)==1500 and {r['owner'] for r in images}==set(range(1500)),'Every real owner qualified')
    need(len({r['file'] for r in images})==1500 and all(actual['build/'+r['file']]['sha256']==r['sha256']
         and r['reserve_pass'] is True and r['static_end']<=48128 for r in images),'Exact audited compute ELFs')
    allowed=set(actual)|{'provenance/compile-receipt.json','provenance/full-static-audit.json.gz',
        'provenance/full-candidate-manifest.json','provenance/preruntime-memory.json',
        'input/arrays.npz','simulator_driver.py','process_support.py','elf_gate.py','remote_once.py'}
    need(set(files)==allowed,'Closed build/input/driver/support package; no oracle or source campaign')
    return dict(build_files=len(actual),input_archive=item(files['input/arrays.npz']),
                compile_receipt_sha256=COMPILE_RECEIPT_SHA,static_audit_sha256=STATIC_AUDIT_SHA,
                static_audit_decompressed_bytes=len(audit_raw),driver_sha256=DRIVER_SHA)


def verify_driver_result(value):
    expected=dict(status='PASS_COMPACT_DEVELOPMENT_READBACK_ONLY',capture_schema='development-compact-v1',full_capture_qualification_possible=False,runtime_sessions_requested=1,entrypoint_calls=1,
        sdk_stop_returned=True,readback_complete=True,input_terminal_echo_exact=True,matrix_h2d_operations=0,
        compiler_invocations=0,kahan_entrypoint_calls=0,automatic_retry=False,host_roundtrips_between_updates=0,
        independent_protocol_timing_audit_required=True,independent_numerical_audit_required=True,
        numerical_correctness_proven=False,full_solver_qualified=False)
    for name,want in expected.items():
        need(type(value.get(name)) is type(want) and value[name]==want,'Typed driver contract: '+name)
    need(value['counters']==dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=1,
         start_launch_calls=1,d2h_calls=6,stop_calls=1),'One session/start/input and seven terminal readbacks')
    need(value['primary_error'] is None and value['stop_error'] is None,'Driver returned without hidden error')


def interrupt(signum,frame):
    raise RuntimeError('Bounded runtime runner interrupted: '+str(signum))


def main():
    result=dict(status='FAIL_PREFLIGHT',capture_scope='compact-development-only',full_capture_qualification_possible=False,compile_invocations=0,runtime_sessions_requested=0,
        start_entrypoints_max=1,H_applications_max=2,automatic_retry=False,cleanup=False,
        numerical_audit_required=True,numerical_correctness_proven=False,full_solver_qualified=False,
        auxiliary_loader_semantics_proven=False)
    signal.signal(signal.SIGALRM,interrupt);signal.alarm(BOUNDS['runner_seconds'])
    support=None
    try:
        need(os.getuid()==1000 and Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()
             =='i-05427334d0e0bf830','Pinned instance and ubuntu UID')
        m=json.loads((ROOT/'package-manifest.json').read_text())
        need(str(ROOT)==NAMESPACE==m['remote_namespace'] and m['schema']=='resident-clockfix50x30-compact5-runtime-v1'
             and m['bounds']==BOUNDS and m['params']==PARAMS and m['compile_invocations']==0
             and m['runtime_sessions']==m['start_entrypoints_max']==1 and m['H_applications_max']==2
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
              '--input',ROOT/'input/arrays.npz','--output',ROOT/'output']
        result.update(status='FAIL_RUNTIME',runtime_sessions_requested=1)
        passed=support.command('runtime',args,BOUNDS['runtime_seconds'],ROOT,
                              dict(deadline_epoch=m['deadline_epoch'],trace_limit_bytes=BOUNDS['trace_limit_bytes']))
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
        result.update(status='PASS_COMPACT_RUNTIME_READBACK_ONLY',driver_result_status=driver['status'],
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


