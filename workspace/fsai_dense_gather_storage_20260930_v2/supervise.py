"""One owned non-spawning child, 600s total envelope, no retry."""
import argparse
import ctypes
from ctypes import wintypes
from datetime import datetime,timezone
import os
from pathlib import Path
import subprocess
import sys
import time
from common import HERE,need,sha,save

def cpu(p):
    values=[wintypes.FILETIME() for _ in range(4)]
    f=ctypes.WinDLL('kernel32',use_last_error=True).GetProcessTimes
    f.argtypes=[wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4;f.restype=wintypes.BOOL
    if not f(int(p._handle),*(ctypes.byref(v) for v in values)):raise ctypes.WinError(ctypes.get_last_error())
    return sum((v.dwHighDateTime<<32)+v.dwLowDateTime for v in values[2:])/1e7

def main(a):
    script=Path(__file__).resolve().parent/(a.mode+'.py');need(a.mode=='audit','Reviewed storage-adapted audit only')
    a.capture.mkdir();command=[sys.executable,'-B',str(script),'--output',str(a.output)]
    r=dict(command=command,script_sha256=sha(script),limit_seconds=600,
        started_utc=datetime.now(timezone.utc).isoformat(),known_terminated=False,failure=None)
    save(a.capture/'intent.json',r);child=None;start=time.perf_counter()
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',BLIS_NUM_THREADS='1')
    with (a.capture/'stdout.txt').open('xb') as out,(a.capture/'stderr.txt').open('xb') as err:
        try:
            child=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=out,stderr=err,env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));r['pid']=child.pid
            while child.poll() is None:
                if time.perf_counter()-start>=580 or cpu(child)>=580:raise TimeoutError('600s envelope, no retry')
                if datetime.now(timezone.utc)>=datetime(2026,9,30,4,30,tzinfo=timezone.utc):raise TimeoutError('Absolute science cutoff')
                if sum(p.stat().st_size for p in a.capture.glob('*.txt'))>4*1024**2:raise ValueError('Capture limit')
                try:child.wait(timeout=.1)
                except subprocess.TimeoutExpired:pass
        except BaseException as exc:r['failure']=repr(exc)
        finally:
            if child is not None:
                if child.poll() is None:child.kill();child.wait(timeout=15)
                r.update(returncode=child.poll(),known_terminated=child.poll() is not None,cpu_seconds=cpu(child))
    r.update(wall_seconds=time.perf_counter()-start,finished_utc=datetime.now(timezone.utc).isoformat())
    r['passed']=r['known_terminated'] and r.get('returncode')==0 and not r['failure'] and r['wall_seconds']<=600
    save(a.capture/'result.json',r);print(r,flush=True);return 0 if r['passed'] else 2

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['campaign','audit']);p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);raise SystemExit(main(p.parse_args()))
