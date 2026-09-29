"""One owned non-spawning local design script, no automatic retry."""
from datetime import datetime,timezone
import hashlib,json,subprocess,sys,time
from pathlib import Path

HERE=Path(__file__).resolve().parent
name=sys.argv[1]
assert name in ('schedule.py','test_design.py')
target=HERE/name;capture=HERE/(target.stem+'-capture-v1');capture.mkdir()
def save(n,v):
    with (capture/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
cmd=[sys.executable,'-B',str(target)]
save('intent.json',dict(command=cmd,script_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
    started_utc=datetime.now(timezone.utc).isoformat(),active_limit_seconds=30,no_retry=True))
start=time.monotonic();timed_out=False
with (capture/'stdout.txt').open('xb') as out,(capture/'stderr.txt').open('xb') as err:
    p=subprocess.Popen(cmd,cwd=HERE,stdout=out,stderr=err,stdin=subprocess.DEVNULL,
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    try:p.wait(timeout=30)
    except subprocess.TimeoutExpired:timed_out=True;p.kill();p.wait(timeout=10)
r=dict(pid=p.pid,returncode=p.returncode,timed_out=timed_out,known_terminated=p.poll() is not None,
    finished_utc=datetime.now(timezone.utc).isoformat(),wall_seconds=time.monotonic()-start)
save('result.json',r);print(json.dumps(r))
raise SystemExit(0 if not timed_out and p.returncode==0 else 2)
