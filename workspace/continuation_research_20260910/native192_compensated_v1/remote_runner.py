"""Bounded single build and conditional single simulator session in fresh root."""
import datetime,hashlib,json,os,shutil,signal,struct,subprocess,time
from pathlib import Path
from elf_gate import inspect_build

ROOT=Path(__file__).resolve().parent
SDK=Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE=SDK/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
FRONTEND='/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc'
DEADLINE=datetime.datetime(2026,9,10,15,0,tzinfo=datetime.timezone.utc).timestamp()
PARAMS=dict(nrows=192,ncols=192,pcols=8,prows=8,max_local_nnz=200,
            max_local_nnz_cols=24,max_local_nnz_rows=24,local_vec_sz=3,
            local_out_vec_sz=3,y_pad_start_row_idx=24)

def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()

def write(name,value):
 with (ROOT/name).open('x') as f:json.dump(value,f,indent=2,allow_nan=False)

def group_rss(pgid):
 total=0;pids=[]
 for entry in Path('/proc').iterdir():
  if not entry.name.isdecimal():continue
  try:
   s=(entry/'stat').read_text();tail=s[s.rfind(')')+2:].split()
   if int(tail[2])!=pgid:continue
   total+=max(int(tail[21]),0)*os.sysconf('SC_PAGE_SIZE')
   if tail[0]!='Z':pids.append(int(entry.name))
  except (FileNotFoundError,ProcessLookupError):pass
 return total,pids

def terminate_owned_group(p):
 # A process group may outlive its leader. Never signal any other group.
 errors=[]
 for sig in (signal.SIGTERM,signal.SIGKILL):
  try:os.killpg(p.pid,sig)
  except ProcessLookupError:pass
  except BaseException as exc:errors.append('signal: '+repr(exc))
  until=time.monotonic()+10
  while True:
   try:leader=p.poll();_,live=group_rss(p.pid)
   except BaseException as exc:
    errors.append('census: '+repr(exc));break
   if leader is not None and not live:
    if errors:raise RuntimeError('Owned group ended; cleanup errors: '+repr(errors))
    return
   if time.monotonic()>=until:break
   time.sleep(min(0.1,max(0,until-time.monotonic())))
 raise RuntimeError('Owned group not verified ended after bounded TERM/KILL: '+repr(errors))

def command(label,args,limit,cwd):
 begin=time.time()
 # Reserve time for process termination and evidence packaging. No process is
 # started if its complete declared bound cannot finish before the deadline.
 if begin+limit+45>=DEADLINE:
  write(f'logs/{label}.status.json',dict(status='NOT_STARTED_DEADLINE',deadline_utc=DEADLINE))
  return False
 with (ROOT/'logs'/f'{label}.stdout').open('xb') as out,(ROOT/'logs'/f'{label}.stderr').open('xb') as err:
  p=subprocess.Popen([str(a) for a in args],cwd=cwd,env=os.environ.copy(),stdout=out,stderr=err,start_new_session=True)
  timed_out=False;trace_limit=False;log_limit=False;monitor_error=None;termination_error=None;owned_descendants_after_exit=[]
  deadline=begin+limit
  try:
   while True:
    if label=='runtime':
     traces=ROOT/'simfab_traces'
     trace_bytes=sum(q.stat().st_size for q in traces.rglob('*') if q.is_file()) if traces.exists() else 0
     trace_limit=trace_bytes>16*1024*1024
     simlog=ROOT/'sim.log'
     log_limit=simlog.exists() and simlog.stat().st_size>1024*1024
    if trace_limit or log_limit or time.time()>=deadline:
     timed_out=not (trace_limit or log_limit)
     break
    try:rc=p.wait(timeout=min(2,max(0.01,deadline-time.time())));break
    except subprocess.TimeoutExpired:pass
  except BaseException as exc:monitor_error=repr(exc)
  finally:
   try:
    leader=p.poll();_,remaining=group_rss(p.pid)
    if leader is not None and remaining:owned_descendants_after_exit=remaining
   except BaseException as exc:
    monitor_error=repr(exc);remaining=[];leader=p.poll()
   if timed_out or trace_limit or log_limit or monitor_error is not None or leader is None or remaining:
    try:terminate_owned_group(p)
    except BaseException as exc:termination_error=repr(exc)
   rc=p.poll()
 trace_error=None
 if label=='runtime':
  try:
   traces=ROOT/'simfab_traces'
   trace_files=[dict(path=str(q.relative_to(ROOT)),bytes=q.stat().st_size)
                for q in traces.rglob('*') if q.is_file()] if traces.exists() else []
   trace_state=dict(directory_exists=traces.exists(),files=trace_files,
                    total_bytes=sum(q['bytes'] for q in trace_files))
  except BaseException as exc:
   trace_error=repr(exc);trace_state=dict(status='FAIL_TRACE_INVENTORY',error=trace_error)
  write('trace-state.json',trace_state)
 result=dict(args=[str(a) for a in args],returncode=rc,timeout=timed_out,
             trace_limit_exceeded=trace_limit,trace_limit_bytes=16*1024*1024,
             simlog_limit_exceeded=log_limit,simlog_limit_bytes=1024*1024,
             trace_limit_scope='Sampled termination threshold, not a hard disk quota; shutdown may overshoot',
             monitor_error=monitor_error,termination_error=termination_error,trace_inventory_error=trace_error,
             owned_descendants_after_exit=owned_descendants_after_exit,
             wall_seconds=time.time()-begin,scope='orchestration duration; not device performance')
 write(f'logs/{label}.status.json',result)
 return rc==0 and not timed_out and not trace_limit and not log_limit and monitor_error is None and termination_error is None and trace_error is None and not owned_descendants_after_exit

def memory():
 result=inspect_build(ROOT/'build',PARAMS,fabric_width=15,offset_x=4,offset_y=1)
 write('memory.json',result)

def main():
 result={'status':'FAIL_PREFLIGHT','compile_invocations':0,'runtime_sessions_requested':0}
 try:
  assert ROOT.name=='qeq-native192-compensated-20260910-v1'
  assert time.time()+750<DEADLINE,'Insufficient bounded-operation time before deadline'
  manifest=json.loads((ROOT/'package_manifest.json').read_text())
  for name,entry in manifest['files'].items():
   p=ROOT/name;assert p.is_file() and p.stat().st_size==entry['bytes'] and sha(p)==entry['sha256'],name
  fixture=json.loads((ROOT/'fixture.json').read_text())
  assert fixture['capacities']==dict(max_local_nnz=200,max_local_nnz_cols=24,max_local_nnz_rows=24)
  assert fixture['geometry']==dict(nrows=192,ncols=192,width=8,height=8,local_vec_sz=3,local_out_vec_sz=3,y_pad_start_row_idx=24)
  assert sha(ROOT/'fixture.json')==manifest['files']['fixture.json']['sha256']
  assert sha(ROOT/'arrays.npz')==fixture['arrays_sha256']
  assert sha(IMAGE)=='4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
  assert sha(SDK/'cs_python')=='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
  assert not (ROOT/'build').exists() and not (ROOT/'runtime-output').exists()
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
  compile_args=[SDK/'cs_python','-B',FRONTEND,'--arch=wse3','./layout.csl',
                '--params='+','.join(f'{key}:{value}' for key,value in PARAMS.items()),
                '--fabric-dims=15,10','--fabric-offsets=4,1','-o',ROOT/'build','--memcpy','--channels','1',
                '--width-west-buf=0','--width-east-buf=0']
  result['compile_invocations']=1;result['status']='FAIL_COMPILE'
  if not command('compile',compile_args,180,ROOT/'source/benchmarks/spmv-hypersparse/src'):return
  result['status']='FAIL_STATIC_MEMORY_GATE';memory()
  result['runtime_sessions_requested']=1;result['status']='FAIL_RUNTIME'
  runtime_args=[SDK/'cs_python','-B',ROOT/'simulator_driver.py','--build',ROOT/'build',
                '--fixture',ROOT/'fixture.json','--arrays',ROOT/'arrays.npz',
                '--fixture-sha256',sha(ROOT/'fixture.json'),'--output',ROOT/'runtime-output']
  if not command('runtime',runtime_args,480,ROOT):return
  trace_state=json.loads((ROOT/'trace-state.json').read_text())
  assert not trace_state['files'],'Trace suppression did not prevent stream creation'
  output=json.loads((ROOT/'runtime-output/result.json').read_text())
  assert output['status']=='PASS_NATIVE_COMPENSATED_PROTOCOL_TEN_EPOCHS'
  assert output['entrypoint_calls']==10 and output['scalar_calls']==8 and output['output_scalars']==1536
  result['status']='PASS_NATIVE_COMPENSATED_PROTOCOL_TEN_EPOCHS'
  result['independent_stage_replay_required']=True
 except BaseException as exc:result['error']=repr(exc)
 finally:write('operation.json',result)

def request_termination(signum,frame):
 raise RuntimeError('Outer watchdog requested bounded operation termination')

if __name__=='__main__':
 signal.signal(signal.SIGTERM,request_termination)
 main()
