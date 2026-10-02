"""Bounded native compilation and execution. Every log uses a new name."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

ROOT=Path(__file__).resolve().parent
TC=ROOT.parent/'conp_native_reproduction_20261002_v1/toolchain'
ZIG=TC/'zig-x86_64-windows-0.16.0/zig.exe'
END=dt.datetime.fromisoformat('2026-10-02T01:24:00+00:00')

def now(): return dt.datetime.now(dt.timezone.utc)
def run(name,args,seconds):
    assert (END-now()).total_seconds()>seconds+60, 'stage bound no longer fits'
    assert shutil.disk_usage(ROOT).free>8*1024**3
    env=os.environ.copy();env['ZIG_GLOBAL_CACHE_DIR']=str(TC/'global-cache');env['ZIG_LOCAL_CACHE_DIR']=str(TC/'local-cache')
    start=now();timer=time.monotonic()
    with (ROOT/(name+'.stdout')).open('xb') as out,(ROOT/(name+'.stderr')).open('xb') as err:
        child=subprocess.Popen(args,cwd=ROOT,stdout=out,stderr=err,env=env)
        try: code=child.wait(seconds)
        except subprocess.TimeoutExpired:
            subprocess.run(['taskkill','/PID',str(child.pid),'/T','/F'],timeout=15,capture_output=True)
            child.wait(10);raise
    rec=dict(name=name,command=list(map(str,args)),started_utc=start.isoformat(),elapsed_seconds=time.monotonic()-timer,returncode=code)
    for suffix in ['stdout','stderr']:
        data=(ROOT/(name+'.'+suffix)).read_bytes();rec[suffix]={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
        assert len(data)<32*1024**2
    print(json.dumps(rec),flush=True)
    return rec

def main():
    assert not (ROOT/'execution.json').exists()
    runs=[]
    builds=[('original-o0',['-O0']),('original-o2',['-O2']),('original-zero',['-O2','-ftrivial-auto-var-init=zero']),
            ('original-pattern',['-O2','-ftrivial-auto-var-init=pattern']),('repaired-o0',['-O0','-DREPAIRED']),('repaired-o2',['-O2','-DREPAIRED'])]
    for name,flags in builds:
        exe=ROOT/(name+'.exe')
        assert not exe.exists()
        cmd=[str(ZIG),'c++','-std=c++17','-fno-fast-math','-ffp-contract=off','-Wall','-Wextra','-Wno-nullability-completeness',*flags,'harness.cpp','-o',str(exe)]
        rec=run('compile-'+name,cmd,180);runs.append(rec)
        if rec['returncode']!=0: break
        rec=run('run-'+name,[str(exe),str(ROOT/'fixtures.txt')],30);runs.append(rec)
        if rec['returncode']!=0: break
    with (ROOT/'execution.json').open('x',encoding='utf-8') as f: json.dump({'runs':runs,'completed_utc':now().isoformat()},f,indent=2)

if __name__=='__main__':main()
