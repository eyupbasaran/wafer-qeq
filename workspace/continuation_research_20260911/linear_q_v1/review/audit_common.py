"""Small saved-evidence custody helpers. No production imports or solves."""
import ctypes
import hashlib
import json
import math
from pathlib import Path
import stat
import time
import zipfile
import numpy as np

def need(value,label):
    if not bool(value):raise ValueError(label)

def valid_sha(value):
    return type(value) is str and len(value)==64 and all(c in '0123456789abcdef' for c in value)

def identity(path):
    path=Path(path);st=path.lstat()
    need(stat.S_ISREG(st.st_mode) and not path.is_symlink() and 0<=st.st_size<=2*1024**3,'Regular bounded input '+str(path))
    with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    need(path.stat().st_size==st.st_size,'Stable input size')
    return dict(bytes=st.st_size,sha256=digest)

def load_json(path):
    def pairs(items):
        result={}
        for key,value in items:
            need(key not in result,'Duplicate JSON key');result[key]=value
        return result
    def invalid(value):raise ValueError('Nonfinite JSON '+value)
    return json.loads(Path(path).read_bytes(),object_pairs_hook=pairs,parse_constant=invalid)

def save(path,value):
    with Path(path).open('x',encoding='utf8',newline='\n') as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')

def archive(path,keys,exact=True):
    with zipfile.ZipFile(path) as z:
        members=z.infolist();names={x.filename for x in members}
        need(len(names)==len(members) and all(not x.is_dir() for x in members),'Unique NPZ members')
        wanted={k+'.npy' for k in keys}
        need((names==wanted if exact else wanted<=names) and sum(x.file_size for x in members)<=2*1024**3,'NPZ inventory/bound')
    with np.load(path,allow_pickle=False) as z:return {k:z[k].copy() for k in keys}

class Custody:
    def __init__(self):self.files={}
    def bind(self,path,pin=None,spec=None):
        path=Path(path);actual=identity(path)
        if pin is not None:need(valid_sha(pin) and actual['sha256']==pin,'Pinned identity '+str(path))
        if spec is not None:need(actual==spec,'Output identity '+str(path))
        key=path.resolve().as_posix()
        if key in self.files:need(actual==self.files[key],'Stable repeated input '+key)
        self.files[key]=actual;return actual
    def read(self,path,pin=None):self.bind(path,pin);return load_json(path)
    def postcheck(self,guard):
        for path,wanted in self.files.items():guard();need(identity(path)==wanted,'Post-audit immutable input '+path)

def outer_receipt(outer,limit,script,options):
    need(outer.get('passed') is True and outer.get('known_terminated') is True and
         type(outer.get('processes')) is int and outer['processes']==1 and
         type(outer.get('returncode')) is int and outer['returncode']==0 and
         outer.get('failure') is None and not outer.get('cpu_accounting_error'),'Clean one-child outer receipt')
    bound=outer['limit_seconds']
    need(type(bound) in (int,float) and math.isfinite(bound) and 0<bound<=limit,'Outer declared limit')
    for key in ('wall_seconds','cpu_seconds'):
        value=outer[key];need(type(value) in (int,float) and math.isfinite(value) and 0<=value<=bound,'Outer measured '+key)
    command=outer['command'];need(len(command)>=3 and command[1]=='-B' and Path(command[2]).resolve()==Path(script).resolve(),'Outer executed script')
    tail=command[3:];need(len(tail)%2==0 and len(set(tail[::2]))==len(tail[::2]),'Unique CLI pairs')
    actual=dict(zip(tail[::2],tail[1::2]));need(set(actual)==set(options),'Closed executed CLI')
    for key,wanted in options.items():
        value=actual[key]
        if isinstance(wanted,Path):need(Path(value).resolve()==wanted.resolve(),'Executed path '+key)
        elif isinstance(wanted,(float,int)):need(float(value)==wanted,'Executed number '+key)
        else:need(value==wanted,'Executed identity '+key)
    return outer

def rss_bytes():
    from ctypes import wintypes
    class PMC(ctypes.Structure):
        _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(name,ctypes.c_size_t) for name in
            ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage',
             'QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
    kernel=ctypes.WinDLL('kernel32',use_last_error=True);kernel.GetCurrentProcess.restype=wintypes.HANDLE
    api=ctypes.WinDLL('psapi',use_last_error=True).GetProcessMemoryInfo
    api.argtypes=[wintypes.HANDLE,ctypes.POINTER(PMC),wintypes.DWORD];api.restype=wintypes.BOOL
    value=PMC();value.cb=ctypes.sizeof(value)
    if not api(kernel.GetCurrentProcess(),ctypes.byref(value),value.cb):raise ctypes.WinError(ctypes.get_last_error())
    return int(value.WorkingSetSize)

class Guard:
    def __init__(self,output,origin,allowance):
        need(math.isfinite(allowance) and 0<allowance<=170,'Audit allowance <=170 s inside 180 s outer')
        self.output=output;self.origin=origin;self.limit=allowance;self.last=-math.inf;self.peak_rss=self.peak_output=0
    def __call__(self):
        now=time.perf_counter()
        if now-self.origin>=self.limit or time.process_time()>=self.limit:raise TimeoutError('Audit CPU/active-wall allowance')
        if now-self.last>=1:
            self.peak_rss=max(self.peak_rss,rss_bytes())
            self.peak_output=max(self.peak_output,sum(p.stat().st_size for p in self.output.rglob('*') if p.is_file()))
            self.last=now
            if self.peak_rss>2*1024**3 or self.peak_output>64*1024**2:raise TimeoutError('Audit sampled RSS/output bound')
    def report(self):
        return dict(active_wall_seconds=time.perf_counter()-self.origin,process_cpu_seconds=time.process_time(),
                    allowance_seconds=self.limit,peak_sampled_rss_bytes=self.peak_rss,
                    peak_sampled_output_bytes=self.peak_output,outer_watchdog_required=True)
