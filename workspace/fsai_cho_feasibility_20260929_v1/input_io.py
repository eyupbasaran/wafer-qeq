"""Closed CHO105 solver-only input loader. No reference, predictor or solved charges."""
import ctypes
import json
import re
import stat
import numpy as np
from scipy import sparse
from common import N,STEPS,need,sha

DATA={'h32_csr.npz','solver-inputs.npz'}
MANIFEST_KEYS={'schema','case_id','files','n','nnz','vector_names','vector_dtype'}

def regular(path):
    need(not path.is_symlink() and stat.S_ISREG(path.lstat().st_mode),'Regular input file')
    return path

def load_sequence(path,pin):
    need(re.fullmatch('[0-9a-f]{64}',pin) is not None and sha(regular(path))==pin,'Caller-pinned solver sequence')
    record=json.loads(path.read_bytes())
    need(set(record)=={'schema','frames'} and record['schema']=='temporal-previous-charge-inputs-v1','Closed solver sequence schema')
    need(len(record['frames'])==len(STEPS),'Exactly16 input frames')
    for step,frame in zip(STEPS,record['frames']):
        need(set(frame)=={'step','manifest_sha256'} and type(frame['step']) is int and frame['step']==step and re.fullmatch('[0-9a-f]{64}',frame['manifest_sha256']) is not None,'Fixed ordered frame identity')
    return record

def verify_bundle(path,pin,step):
    need(path.is_dir() and not path.is_symlink() and {p.name for p in path.iterdir()}=={'manifest.json',*DATA},'Closed solver-only directory')
    need(sha(regular(path/'manifest.json'))==pin,'Frame manifest identity')
    meta=json.loads((path/'manifest.json').read_bytes())
    need(set(meta)==MANIFEST_KEYS and meta['schema']=='temporal-fp32-solver-only-v1' and meta['case_id']==f'CHO105_{step}','Exact CHO frame manifest')
    need(type(meta['n']) is int and meta['n']==N and type(meta['nnz']) is int and N<=meta['nnz']<=N*N,'Fixed frame geometry')
    need(meta['vector_names']==['chi','B','w'] and meta['vector_dtype']=='float32' and set(meta['files'])==DATA,'Solver-only vectors')
    for name,pin in meta['files'].items():
        need(isinstance(pin,str) and re.fullmatch('[0-9a-f]{64}',pin) is not None and sha(regular(path/name))==pin,'Frame input identity')
    return meta

def load_bundle(path,pin,step):
    meta=verify_bundle(path,pin,step)
    H=sparse.load_npz(path/'h32_csr.npz')
    with np.load(path/'solver-inputs.npz',allow_pickle=False) as handle:
        need(set(handle.files)=={'chi','B','w'},'Only solver vectors')
        z={key:handle[key].copy() for key in handle.files}
    need(H.format=='csr' and H.shape==(N,N) and H.dtype==np.float32 and H.has_canonical_format and H.has_sorted_indices and H.nnz==meta['nnz'] and np.isfinite(H.data).all(),'Canonical finite source H32')
    need((H-H.T).nnz==0 and np.all(H.diagonal()>0),'Symmetric positive-diagonal represented H')
    for value in z.values():need(value.dtype==np.float32 and value.shape==(N,) and np.isfinite(value).all(),'Finite FP32 vectors')
    B=np.divide(np.float32(1),H.diagonal(),dtype=np.float32)
    need(np.all(z['B']>0) and np.array_equal(z['B'].view('u4'),z['w'].view('u4')) and np.array_equal(B.view('u4'),z['B'].view('u4')),'Exact positive Jacobi reciprocal w=B')
    return H,z,meta

def rss():
    from ctypes import wintypes
    class PMC(ctypes.Structure):
        _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(name,ctypes.c_size_t) for name in ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
    kernel=ctypes.WinDLL('kernel32',use_last_error=True);kernel.GetCurrentProcess.restype=wintypes.HANDLE
    api=ctypes.WinDLL('psapi',use_last_error=True).GetProcessMemoryInfo
    api.argtypes=[wintypes.HANDLE,ctypes.POINTER(PMC),wintypes.DWORD];api.restype=wintypes.BOOL
    value=PMC();value.cb=ctypes.sizeof(value)
    if not api(kernel.GetCurrentProcess(),ctypes.byref(value),value.cb):raise ctypes.WinError(ctypes.get_last_error())
    return int(value.WorkingSetSize)
