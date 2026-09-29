"""One bounded local Python child, single-thread numerical environment, no retry."""
import argparse
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def cpu_seconds(child):
    creation=wintypes.FILETIME(); end=wintypes.FILETIME()
    kernel=wintypes.FILETIME(); user=wintypes.FILETIME()
    api=ctypes.WinDLL('kernel32',use_last_error=True).GetProcessTimes
    api.argtypes=[wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4
    api.restype=wintypes.BOOL
    if not api(int(child._handle),ctypes.byref(creation),ctypes.byref(end),ctypes.byref(kernel),ctypes.byref(user)):
        raise ctypes.WinError(ctypes.get_last_error())
    ticks=lambda value:(value.dwHighDateTime<<32)+value.dwLowDateTime
    return (ticks(kernel)+ticks(user))/1e7


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--limit',type=float,default=120)
    ap.add_argument('script',type=Path)
    ap.add_argument('arguments',nargs=argparse.REMAINDER)
    a=ap.parse_args()
    if not 5<a.limit<=180 or not a.script.is_file():raise ValueError('Invalid bounded script')
    a.output.mkdir()
    command=[sys.executable,'-B',str(a.script.resolve()),*a.arguments]
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',
        MKL_NUM_THREADS='1',BLIS_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')
    start=time.perf_counter(); child=None
    result=dict(command=command,processes=0,limit_seconds=a.limit,known_terminated=False,failure=None)
    with (a.output/'intent.json').open('x') as f:json.dump(result,f,indent=2)
    with (a.output/'stdout.txt').open('xb') as stdout,(a.output/'stderr.txt').open('xb') as stderr:
        try:
            child=subprocess.Popen(command,stdout=stdout,stderr=stderr,stdin=subprocess.DEVNULL,env=env)
            result['processes']=1
            while child.poll() is None:
                cpu=cpu_seconds(child)
                if time.perf_counter()-start>=a.limit-5 or cpu>=a.limit-5:
                    raise TimeoutError('Local budget reached; no retry')
                if sum(p.stat().st_size for p in a.output.glob('*.txt'))>4*1024**2:
                    raise RuntimeError('Local terminal capture cap')
                try:child.wait(timeout=.05)
                except subprocess.TimeoutExpired:pass
            result['known_terminated']=True
        except BaseException as exc:
            result['failure']=repr(exc)
        finally:
            if child is not None:
                if child.poll() is None:
                    child.kill()
                    try:child.wait(timeout=5)
                    except subprocess.TimeoutExpired:result['failure']='Child termination unconfirmed'
                result['known_terminated']=child.poll() is not None
                result['returncode']=child.poll()
                try:result['cpu_seconds']=cpu_seconds(child)
                except Exception as exc:result['cpu_accounting_error']=repr(exc)
    result['wall_seconds']=time.perf_counter()-start
    result['passed']=(result['known_terminated'] and result.get('returncode')==0 and not result['failure']
        and not result.get('cpu_accounting_error') and result['wall_seconds']<=a.limit and result['cpu_seconds']<=a.limit)
    with (a.output/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
    return 0 if result['passed'] else 2


if __name__=='__main__':raise SystemExit(main())
