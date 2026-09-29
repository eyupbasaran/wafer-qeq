"""Bounded single build and conditional single simulator session in fresh root."""
import datetime,hashlib,json,os,shutil,signal,struct,subprocess,time
from pathlib import Path

ROOT=Path(__file__).resolve().parent
SDK=Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE=SDK/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
FRONTEND='/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc'
DEADLINE=datetime.datetime(2026,9,10,5,0,tzinfo=datetime.timezone.utc).timestamp()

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
  timed_out=False;trace_limit=False;monitor_error=None;termination_error=None
  deadline=begin+limit
  try:
   while True:
    if label=='runtime':
     traces=ROOT/'simfab_traces'
     trace_bytes=sum(q.stat().st_size for q in traces.rglob('*') if q.is_file()) if traces.exists() else 0
     trace_limit=trace_bytes>16*1024*1024
    if trace_limit or time.time()>=deadline:
     timed_out=not trace_limit
     break
    try:rc=p.wait(timeout=min(2,max(0.01,deadline-time.time())));break
    except subprocess.TimeoutExpired:pass
  except BaseException as exc:monitor_error=repr(exc)
  finally:
   if timed_out or trace_limit or monitor_error is not None:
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
             trace_limit_scope='Sampled termination threshold, not a hard disk quota; shutdown may overshoot',
             monitor_error=monitor_error,termination_error=termination_error,trace_inventory_error=trace_error,
             wall_seconds=time.time()-begin,scope='orchestration duration; not device performance')
 write(f'logs/{label}.status.json',result)
 return rc==0 and not timed_out and not trace_limit and monitor_error is None and termination_error is None and trace_error is None

def memory():
 paths=sorted((ROOT/'build/bin').glob('*.elf'))
 assert len(paths)==1000,f'Expected1000 kernel ELFs, got {len(paths)}'
 records=[]
 for p in paths:
  b=p.read_bytes();assert b[:6]==b'\x7fELF\x02\x01'
  h=struct.unpack_from('<HHIQQQIHHHHHH',b,16);off,size,count,si=h[5],h[10],h[11],h[12]
  assert size==64 and 0<si<count and off+size*count<=len(b)
  rows=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*size) for i in range(count)]
  st=rows[si];strings=b[st[4]:st[4]+st[5]];sections=[]
  for r in rows:
   if r[2]&2 and r[3]<49152 and r[5]>0:
    assert r[3]+r[5]<=49152
    name=strings[r[0]:].split(b'\0',1)[0].decode()
    sections.append(dict(name=name,address=r[3],bytes=r[5]))
  assert any(s['name']=='.text' for s in sections)
  occupied=sorted(sections,key=lambda s:s['address'])
  for a,z in zip(occupied,occupied[1:]):assert a['address']+a['bytes']<=z['address']
  records.append(dict(file=str(p.relative_to(ROOT)),sha256=sha(p),sections=sections,
                      low_memory_end=max(s['address']+s['bytes'] for s in sections)))
 result=dict(status='PASS_1000_ELF_STATIC_SECTIONS',records=records,
             caveat='Full3000-row single-SpMV static low-address sections only. No stack bound or completePCG fit assertion.')
 write('memory.json',result)

def main():
 result={'status':'FAIL_PREFLIGHT','compile_invocations':0,'runtime_sessions_requested':0}
 try:
  assert ROOT.name=='qeq-halo-water-spmv-20260910-v1'
  assert time.time()+1650<DEADLINE,'Insufficient bounded-operation time before deadline'
  manifest=json.loads((ROOT/'package_manifest.json').read_text())
  for name,entry in manifest['files'].items():
   p=ROOT/name;assert p.is_file() and p.stat().st_size==entry['bytes'] and sha(p)==entry['sha256'],name
  fixture=json.loads((ROOT/'fixture.json').read_text())
  assert fixture['capacities']==dict(K_MAX=1324,H_MAX=1101,SEND_GROUP_MAX=454,SEND_ENTRY_MAX=586,RECV_GROUP_MAX=454)
  assert fixture['geometry']==dict(width=40,height=25,owners=1000,rows_per_pe=3,phases=20,epoch=1)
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
  compile_args=[SDK/'cs_python','-B',FRONTEND,'--arch=wse3','./layout_halo.csl',
                '--params=width:40,height:25,K_MAX:1324,H_MAX:1101,SEND_GROUP_MAX:454,SEND_ENTRY_MAX:586,RECV_GROUP_MAX:454',
                '--fabric-dims=47,27','--fabric-offsets=4,1','-o',ROOT/'build','--memcpy','--channels','1']
  result['compile_invocations']=1;result['status']='FAIL_COMPILE'
  if not command('compile',compile_args,600,ROOT/'device'):return
  result['status']='FAIL_STATIC_MEMORY_GATE';memory()
  result['runtime_sessions_requested']=1;result['status']='FAIL_RUNTIME'
  runtime_args=[SDK/'cs_python','-B',ROOT/'simulator_driver.py','--build',ROOT/'build',
                '--fixture',ROOT/'fixture.json','--arrays',ROOT/'arrays.npz','--output',ROOT/'runtime-output']
  if not command('runtime',runtime_args,900,ROOT):return
  trace_state=json.loads((ROOT/'trace-state.json').read_text())
  assert not trace_state['files'],'Trace suppression did not prevent stream creation'
  output=json.loads((ROOT/'runtime-output/result.json').read_text())
  assert output['status']=='PASS_WATER_PAIRED_SPMV'
  result['status']='PASS_WATER_PAIRED_SPMV'
 except BaseException as exc:result['error']=repr(exc)
 finally:write('operation.json',result)

if __name__=='__main__':main()
