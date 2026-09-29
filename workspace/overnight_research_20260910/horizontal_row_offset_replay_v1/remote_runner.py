"""Bounded single build and conditional single simulator session in fresh root."""
import datetime,hashlib,json,os,shutil,signal,struct,subprocess,time
from pathlib import Path
from elf_gate import inspect_build

ROOT=Path(__file__).resolve().parent
SDK=Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE=SDK/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
FRONTEND='/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc'
DEADLINE=datetime.datetime(2026,9,10,5,0,tzinfo=datetime.timezone.utc).timestamp()
PARAMS=dict(width=2,height=1)

def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()

def write(name,value):
 with (ROOT/name).open('x') as f:json.dump(value,f,indent=2,allow_nan=False)

def command(label,args,limit,cwd):
 begin=time.time()
 # Reserve time for process termination and evidence packaging. No process is
 # started if its complete declared bound cannot finish before the deadline.
 if begin+limit+45>=DEADLINE:
  write(f'logs/{label}.status.json',dict(status='NOT_STARTED_DEADLINE',deadline_utc=DEADLINE))
  return False
 with (ROOT/'logs'/f'{label}.stdout').open('xb') as out,(ROOT/'logs'/f'{label}.stderr').open('xb') as err:
  p=subprocess.Popen([str(a) for a in args],cwd=cwd,env=os.environ.copy(),stdout=out,stderr=err,start_new_session=True)
  timed_out=False;trace_limit=False;log_limit=False;monitor_error=None;termination_error=None
  deadline=begin+limit
  try:
   while True:
    if label.startswith('runtime-'):
     traces=cwd/'simfab_traces'
     trace_bytes=sum(q.stat().st_size for q in traces.rglob('*') if q.is_file()) if traces.exists() else 0
     trace_limit=trace_bytes>16*1024*1024
     simlog=cwd/'sim.log'
     log_limit=simlog.exists() and simlog.stat().st_size>1024*1024
    if trace_limit or log_limit or time.time()>=deadline:
     timed_out=not (trace_limit or log_limit)
     break
    try:rc=p.wait(timeout=min(2,max(0.01,deadline-time.time())));break
    except subprocess.TimeoutExpired:pass
  except BaseException as exc:monitor_error=repr(exc)
  finally:
   if timed_out or trace_limit or log_limit or monitor_error is not None:
    # A monitoring exception must not abandon the process we just created.
    try:
     try:os.killpg(p.pid,signal.SIGTERM)
     except ProcessLookupError:pass
     try:rc=p.wait(timeout=10)
     except subprocess.TimeoutExpired:
      try:os.killpg(p.pid,signal.SIGKILL)
      except ProcessLookupError:pass
      rc=p.wait(timeout=10)
    except BaseException as exc:
     termination_error=repr(exc);rc=p.poll()
 trace_error=None
 if label.startswith('runtime-'):
  try:
   traces=cwd/'simfab_traces'
   trace_files=[dict(path=str(q.relative_to(ROOT)),bytes=q.stat().st_size)
                for q in traces.rglob('*') if q.is_file()] if traces.exists() else []
   trace_state=dict(directory_exists=traces.exists(),files=trace_files,
                    total_bytes=sum(q['bytes'] for q in trace_files))
  except BaseException as exc:
   trace_error=repr(exc);trace_state=dict(status='FAIL_TRACE_INVENTORY',error=trace_error)
  write(f'{label}-trace-state.json',trace_state)
 result=dict(args=[str(a) for a in args],returncode=rc,timeout=timed_out,
             trace_limit_exceeded=trace_limit,trace_limit_bytes=16*1024*1024,
             simlog_limit_exceeded=log_limit,simlog_limit_bytes=1024*1024,
             trace_limit_scope='Sampled termination threshold, not a hard disk quota; shutdown may overshoot',
             monitor_error=monitor_error,termination_error=termination_error,trace_inventory_error=trace_error,
             wall_seconds=time.time()-begin,scope='orchestration duration; not device performance')
 write(f'logs/{label}.status.json',result)
 return rc==0 and not timed_out and not trace_limit and not log_limit and monitor_error is None and termination_error is None and trace_error is None

def memory():
 result=inspect_build(ROOT/'build',PARAMS,fabric_width=9,offset_x=4,offset_y=1)
 write('memory.json',result)

def main():
 result={'status':'FAIL_PREFLIGHT','compile_invocations':0,'runtime_sessions_requested':0}
 try:
  assert ROOT.name=='qeq-horizontal-row-offset-replay-20260910-v1'
  assert time.time()+420<DEADLINE,'Insufficient bounded-operation time before deadline'
  manifest=json.loads((ROOT/'package_manifest.json').read_text())
  for name,entry in manifest['files'].items():
   p=ROOT/name;assert p.is_file() and p.stat().st_size==entry['bytes'] and sha(p)==entry['sha256'],name
  assert sha(IMAGE)=='4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
  assert sha(SDK/'cs_python')=='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
  assert not (ROOT/'build').exists() and not any((ROOT/f'mode-{m}').exists() for m in (0,1))
  memory_info={line.split(':',1)[0]:int(line.split()[1])*1024
               for line in Path('/proc/meminfo').read_text().splitlines()
               if line.startswith(('MemTotal:','MemAvailable:'))}
  resource_info=dict(memory_bytes=memory_info,disk_free_bytes=shutil.disk_usage(ROOT).free,
                     minimum_available_memory_bytes=2*1024**3,minimum_disk_free_bytes=1024**3,
                     scope='Launch headroom check, not a guarantee of peak usage')
  write('resource-preflight.json',resource_info)
  assert memory_info['MemAvailable']>=2*1024**3,'Insufficient available VM memory'
  assert resource_info['disk_free_bytes']>=1024**3,'Insufficient VM disk headroom; no cleanup authorized'
  (ROOT/'logs').mkdir();(ROOT/'tmp').mkdir()
  os.environ.update(TMPDIR=str(ROOT/'tmp'),APPTAINER_BINDPATH=f'{ROOT}:{ROOT}',
                    SINGULARITY_BINDPATH=f'{ROOT}:{ROOT}',PYTHONDONTWRITEBYTECODE='1',
                    OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',
                    PATH=str(SDK)+os.pathsep+os.environ['PATH'])
  compile_args=[SDK/'cs_python','-B',FRONTEND,'--arch=wse3','./layout_halo.csl',
                '--params='+','.join(f'{key}:{value}' for key,value in PARAMS.items()),
                '--fabric-dims=9,3','--fabric-offsets=4,1','-o',ROOT/'build','--memcpy','--channels','1',
                '--width-west-buf=0','--width-east-buf=0']
  result['compile_invocations']=1;result['status']='FAIL_COMPILE'
  if not command('compile',compile_args,120,ROOT/'device'):return
  result['status']='FAIL_STATIC_MEMORY_GATE';memory()
  result['controls']=[];result['status']='FRAMING_CONTROLS_IN_PROGRESS'
  # These are two different, predeclared controls. A failed mode is never retried.
  # A monitor/termination/resource-limit problem prevents any later launch.
  for mode in (0,1):
   cwd=ROOT/f'mode-{mode}';cwd.mkdir()
   runtime_args=[SDK/'cs_python','-B',ROOT/'simulator_driver.py','--build',ROOT/'build',
                 '--mode',str(mode),'--output',cwd/'runtime-output']
   label=f'runtime-mode-{mode}';result['runtime_sessions_requested']+=1
   passed=command(label,runtime_args,90,cwd)
   proc=json.loads((ROOT/f'logs/{label}.status.json').read_text())
   item=dict(mode=mode,process_passed=passed,driver_status=None)
   output=cwd/'runtime-output/result.json'
   if output.exists():item['driver_status']=json.loads(output.read_text())['status']
   capture=cwd/'runtime-output/capture.json'
   captured=json.loads(capture.read_text()) if capture.exists() else None
   item['sdk_stop_error']=captured.get('stop_error') if captured is not None else None
   result['controls'].append(item)
   if item['sdk_stop_error'] is not None:
    result['status']='STOPPED_SDK_STOP_FAILURE';return
   if proc.get('status')=='NOT_STARTED_DEADLINE':
    result['status']='INCOMPLETE_DEADLINE';return
   if any(proc.get(k) for k in ('monitor_error','termination_error','trace_inventory_error',
                                 'trace_limit_exceeded','simlog_limit_exceeded')):
    result['status']='STOPPED_ORCHESTRATION_GUARD';return
   trace_state=json.loads((ROOT/f'{label}-trace-state.json').read_text())
   if trace_state['files']:
    result['status']='STOPPED_TRACE_SUPPRESSION_FAILURE';return
   fully_captured=(captured is not None and captured.get('error') is None and
                   len(captured.get('records',[]))==8 and
                   all(record.get('complete') is True for record in captured['records']))
   accepted_outcome=(fully_captured and ((passed and item['driver_status']=='PASS_FRAMING_REPLAY') or
                     (proc['returncode']==2 and item['driver_status']=='FAIL_FRAMING_CONTENT')))
   clean_timeout=proc['timeout'] is True and proc['returncode'] is not None
   if not (accepted_outcome or clean_timeout):
    result['status']='STOPPED_UNCLASSIFIED_DRIVER_OR_INFRASTRUCTURE_FAILURE';return
  result['status']='FRAMING_CONTROLS_COMPLETED'
  result['all_controls_passed']=all(c['process_passed'] and c['driver_status']=='PASS_FRAMING_REPLAY' for c in result['controls'])
 except BaseException as exc:result['error']=repr(exc)
 finally:write('operation.json',result)

if __name__=='__main__':main()
