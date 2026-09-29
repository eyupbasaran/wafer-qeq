"""Stop only the authenticated orphaned result-stream process; preserve all files."""
import datetime,hashlib,json,shlex,subprocess,time
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 prior=json.loads((HERE/'diagnostic-v1/stdout.json').read_text())
 old=next(p for p in prior['matching_processes'] if p['pid']==17286)
 expected=hashlib.sha256(old['cmdline'].encode()).hexdigest()
 starttime=old['stat'].rsplit(')',1)[1].split()[19]
 code=f'''
import datetime,hashlib,json,os,signal,socket,time
from pathlib import Path
assert os.getuid()==1000 and socket.gethostname()=='ip-172-31-47-234'
pid=17286;d=Path('/proc')/str(pid)
out={{'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':pid,'file_changes':False,'signal_sent':False}}
if not d.exists():out['status']='ALREADY_ABSENT'
else:
 assert d.stat().st_uid==1000
 fd=os.pidfd_open(pid)
 try:
  state=(d/'stat').read_text()
  assert state.rsplit(')',1)[1].split()[19]=={starttime!r},'PID starttime mismatch'
  argv=(d/'cmdline').read_bytes().replace(b'\\0',b' ').decode('utf-8','replace')
  assert hashlib.sha256(argv.encode()).hexdigest()=={expected!r},'Exact original bootstrap command mismatch'
  assert (d/'wchan').read_text().strip()=='anon_pipe_write','Expected blocked evidence-stream process'
  children=(d/'task'/str(pid)/'children').read_text().strip()
  assert not children,'Unexpected remaining child processes'
  out['before_stat']=state;out['before_wchan']='anon_pipe_write'
  signal.pidfd_send_signal(fd,signal.SIGTERM);out['signal_sent']=True
  for unused in range(20):
   if not d.exists():break
   try:
    state=(d/'stat').read_text()
    if state.rsplit(')',1)[1].split()[0]=='Z':break
   except FileNotFoundError:break
   time.sleep(0.1)
  if not d.exists():out['status']='TERMINATED_ABSENT'
  else:
   out['after_stat']=(d/'stat').read_text()
   assert out['after_stat'].rsplit(')',1)[1].split()[0]=='Z','SIGTERM did not finish owned retriever'
   out['status']='TERMINATED_ZOMBIE_PENDING_PARENT_REAP'
 finally:os.close(fd)
print(json.dumps(out),flush=True)
'''
 capture=HERE/'owned-retriever-stop-v1';capture.mkdir()
 args=['ssh','-i','C:/Users/eyupa/Desktop/crbrs.pem','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectionAttempts=1','-o','ConnectTimeout=15','-o','ServerAliveInterval=10','-o','ServerAliveCountMax=2','ubuntu@13.48.56.68','python3 -B -u -c '+shlex.quote(code)]
 with (capture/'intent.json').open('x') as f:json.dump({'command':args,'scope':'Only original owned blocked archive streamer, exact PID/starttime/argv/wchan/nochildren check; no file writes or scientific invocation','retry':False},f,indent=2)
 status={'timeout':False};begin=time.monotonic()
 with (capture/'stdout.json').open('xb') as out,(capture/'stderr.txt').open('xb') as err:
  p=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=out,stderr=err)
  try:p.wait(timeout=45)
  except subprocess.TimeoutExpired:p.kill();p.wait();status['timeout']=True
  status.update(returncode=p.returncode,elapsed_seconds=time.monotonic()-begin)
 with (capture/'status.json').open('x') as f:json.dump(status,f,indent=2)
 print(json.dumps(status));print((capture/'stdout.json').read_text())
 assert not status['timeout'] and status['returncode']==0

if __name__=='__main__':main()
