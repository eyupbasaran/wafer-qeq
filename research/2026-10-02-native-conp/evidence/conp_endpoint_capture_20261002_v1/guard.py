"""Bounded Windows child runner: kill-on-close job, job memory cap and RSS sampling."""
import ctypes as C
from ctypes import wintypes as W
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
END=dt.datetime.fromisoformat('2026-10-02T04:00:00+00:00')
SIZE=C.c_size_t
class Basic(C.Structure):
    _fields_=[('process_time',C.c_longlong),('job_time',C.c_longlong),('flags',W.DWORD),('min_ws',SIZE),('max_ws',SIZE),('active_limit',W.DWORD),('affinity',SIZE),('priority',W.DWORD),('schedule',W.DWORD)]
class IO(C.Structure):
    _fields_=[(n,C.c_ulonglong) for n in ['read_ops','write_ops','other_ops','read_bytes','write_bytes','other_bytes']]
class Extended(C.Structure):
    _fields_=[('basic',Basic),('io',IO),('process_memory',SIZE),('job_memory',SIZE),('peak_process_memory',SIZE),('peak_job_memory',SIZE)]
class Pids(C.Structure):
    _fields_=[('assigned',W.DWORD),('count',W.DWORD),('ids',SIZE*128)]
class Counters(C.Structure):
    _fields_=[('cb',W.DWORD),('faults',W.DWORD)]+[(n,SIZE) for n in ['peak_ws','ws','peak_paged','paged','peak_nonpaged','nonpaged','pagefile','peak_pagefile','private']]
class Memory(C.Structure):
    _fields_=[('length',W.DWORD),('load',W.DWORD)]+[(n,C.c_ulonglong) for n in ['total_phys','avail_phys','total_page','avail_page','total_virtual','avail_virtual','avail_extended']]

K=C.WinDLL('kernel32',use_last_error=True);P=C.WinDLL('psapi',use_last_error=True)
K.CreateJobObjectW.argtypes=[C.c_void_p,W.LPCWSTR];K.CreateJobObjectW.restype=W.HANDLE
K.SetInformationJobObject.argtypes=[W.HANDLE,C.c_int,C.c_void_p,W.DWORD];K.SetInformationJobObject.restype=W.BOOL
K.AssignProcessToJobObject.argtypes=[W.HANDLE,W.HANDLE];K.AssignProcessToJobObject.restype=W.BOOL
K.QueryInformationJobObject.argtypes=[W.HANDLE,C.c_int,C.c_void_p,W.DWORD,C.c_void_p];K.QueryInformationJobObject.restype=W.BOOL
K.CloseHandle.argtypes=[W.HANDLE];K.CloseHandle.restype=W.BOOL
K.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];K.OpenProcess.restype=W.HANDLE
K.GlobalMemoryStatusEx.argtypes=[C.POINTER(Memory)];K.GlobalMemoryStatusEx.restype=W.BOOL
P.GetProcessMemoryInfo.argtypes=[W.HANDLE,C.c_void_p,W.DWORD];P.GetProcessMemoryInfo.restype=W.BOOL

def now():return dt.datetime.now(dt.timezone.utc)
def guard_free():
    assert shutil.disk_usage(ROOT).free>8*1024**3,'disk floor'
    m=Memory();m.length=C.sizeof(m);assert K.GlobalMemoryStatusEx(C.byref(m))
    assert m.avail_phys>1024**3,'available-memory floor'
    return m.avail_phys
def rss(job):
    p=Pids();assert K.QueryInformationJobObject(job,3,C.byref(p),C.sizeof(p),None)
    assert p.count<=128
    total=0
    for pid in p.ids[:p.count]:
        h=K.OpenProcess(0x410,False,pid)
        if not h:continue
        try:
            c=Counters();c.cb=C.sizeof(c)
            if P.GetProcessMemoryInfo(h,C.byref(c),C.sizeof(c)):total+=c.ws
        finally:K.CloseHandle(h)
    return total

def run(name,args,seconds,cwd=ROOT,extra_env=None):
    assert all(c.isalnum() or c in '-_' for c in name)
    assert (END-now()).total_seconds()>seconds+300,'complete operation plus closure no longer fits'
    guard_free()
    env=os.environ.copy();env.update(ZIG_GLOBAL_CACHE_DIR=str(TC/'global-cache'),ZIG_LOCAL_CACHE_DIR=str(TC/'local-cache'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    if extra_env:
        assert set(extra_env)<= {'CONP_AUDIT_SCALE_LOG2','CONP_AUDIT_RAW_RMS'}
        env.update(extra_env)
    job=K.CreateJobObjectW(None,None);assert job,C.get_last_error()
    limits=Extended();limits.basic.flags=0x2000|0x200|0x8;limits.basic.active_limit=64;limits.job_memory=4*1024**3
    assert K.SetInformationJobObject(job,9,C.byref(limits),C.sizeof(limits)),C.get_last_error()
    record=dict(name=name,command=list(map(str,args)),started_utc=now().isoformat(),timeout_seconds=seconds,job_committed_memory_hard_cap=4*1024**3,sampled_rss_cap=4*1024**3)
    started=time.monotonic();peak=0;reason=None;child=None
    try:
        with (ROOT/(name+'.stdout')).open('xb') as out,(ROOT/(name+'.stderr')).open('xb') as err:
            child=subprocess.Popen(list(map(str,args)),cwd=cwd,stdout=out,stderr=err,env=env)
            if not K.AssignProcessToJobObject(job,W.HANDLE(int(child._handle))):
                code=C.get_last_error();subprocess.run(['taskkill','/PID',str(child.pid),'/T','/F'],capture_output=True,timeout=15)
                raise RuntimeError(f'Job assignment failed {code}')
            print(json.dumps({'start':name,'pid':child.pid,'bound_seconds':seconds}),flush=True)
            while child.poll() is None:
                elapsed=time.monotonic()-started
                if elapsed>seconds:raise TimeoutError('operation deadline')
                if now()>=END-dt.timedelta(seconds=300):raise TimeoutError('stage closure reserve')
                guard_free();peak=max(peak,rss(job));assert peak<4*1024**3,'RSS cap'
                assert out.tell()+err.tell()<256*1024**2,'log cap'
                time.sleep(min(2,max(.1,seconds-elapsed)))
            record['returncode']=child.returncode
            usage=Extended()
            if K.QueryInformationJobObject(job,9,C.byref(usage),C.sizeof(usage),None):record['job_peak_commit_bytes']=usage.peak_job_memory
    except BaseException as e:
        reason=repr(e);record['guard_failure']=reason
    finally:
        K.CloseHandle(job)
        if child is not None:
            try:child.wait(15)
            except subprocess.TimeoutExpired:record['cleanup_incomplete']=True
        record.update(elapsed_seconds=time.monotonic()-started,peak_sampled_rss_bytes=peak,finished_utc=now().isoformat())
        for suffix in ['stdout','stderr']:
            p=ROOT/(name+'.'+suffix)
            if p.exists():
                data=p.read_bytes();record[suffix]={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
        with (ROOT/(name+'.json')).open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
        print(json.dumps(record),flush=True)
    if reason or record.get('returncode')!=0:raise RuntimeError('Guarded step failed: '+name)
    return record
