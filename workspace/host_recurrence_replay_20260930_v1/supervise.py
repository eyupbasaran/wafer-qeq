"""One reviewed non-spawning local audit, no network, no retry."""
import argparse
import ctypes
from ctypes import wintypes
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

def cpu(p):
    values=[wintypes.FILETIME() for _ in range(4)]
    f=ctypes.WinDLL('kernel32',use_last_error=True).GetProcessTimes
    f.argtypes=[wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4;f.restype=wintypes.BOOL
    if not f(int(p._handle),*(ctypes.byref(v) for v in values)):raise ctypes.WinError(ctypes.get_last_error())
    return sum((v.dwHighDateTime<<32)+v.dwLowDateTime for v in values[2:])/1e7

def write(path,obj):
    with path.open('x',encoding='utf-8') as f:json.dump(obj,f,indent=2)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--capture',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    here=Path(__file__).resolve().parent;pin=json.loads((here/'FREEZE.json').read_bytes())
    for name,value in pin['sources'].items():
        if hashlib.sha256((here/name).read_bytes()).hexdigest()!=value:raise ValueError('source changed '+name)
    a.capture.mkdir(exist_ok=False)
    command=[sys.executable,'-B',str(here/'replay.py'),'--output',str(a.output)]
    record=dict(command=command,limit_seconds=900,source_freeze=pin,started_utc=dt.datetime.now(dt.timezone.utc).isoformat(),known_terminated=False,failure=None)
    write(a.capture/'intent.json',record);child=None;start=time.perf_counter()
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',BLIS_NUM_THREADS='1')
    with (a.capture/'stdout.txt').open('xb') as out,(a.capture/'stderr.txt').open('xb') as err:
        try:
            child=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=out,stderr=err,env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            record['pid']=child.pid
            while child.poll() is None:
                if time.perf_counter()-start>885 or cpu(child)>885:raise TimeoutError('audit cap, no retry')
                if sum(p.stat().st_size for p in a.capture.glob('*.txt'))>4*1024**2:raise ValueError('capture cap')
                try:child.wait(timeout=.1)
                except subprocess.TimeoutExpired:pass
        except BaseException as exc:record['failure']=repr(exc)
        finally:
            if child is not None:
                if child.poll() is None:child.kill();child.wait(timeout=10)
                record.update(returncode=child.poll(),known_terminated=child.poll() is not None,cpu_seconds=cpu(child))
    record['wall_seconds']=time.perf_counter()-start
    record['passed']=record['known_terminated'] and record.get('returncode')==0 and not record['failure'] and record['wall_seconds']<=900
    write(a.capture/'result.json',record);print(json.dumps(record,indent=2));return 0 if record['passed'] else 2

if __name__=='__main__':raise SystemExit(main())
