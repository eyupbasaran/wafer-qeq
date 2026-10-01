"""Closed saved-endpoint study; no solver or remote action."""
import hashlib, importlib.util, json, time
from pathlib import Path
from datetime import datetime, timezone
import numpy as np
from scipy import sparse
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent
PARENT=ROOT/'controller_release_qualification_20261001_v1'
INPUT=ROOT/'matched_projected_controls_20261001_v1'
CASES=('water','cho','AuO','FeOH3','ZnOH2')
ARMS=('projected-jacobi','constrained-jacobi','constrained-fsai','minres-kkt','direct-cholesky')
RULES=('prefix','mean64','first','last','maxabs')
DEADLINE=datetime(2026,10,1,9,tzinfo=timezone.utc)
SHARDS=[('water',i) for i in range(4)]+[(c,0) for c in CASES[1:]]
def need(ok,label):
    if not bool(ok):raise ValueError(label)
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def save(p,v):
    with Path(p).open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False)
def packed(p,**arrays):
    with Path(p).open('xb') as f:np.savez_compressed(f,**arrays)
def exact(a,b,label):need(a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes(),label)
def verify():
    f=read(HERE/'FREEZE.json')
    for rel,pin in f['files'].items():need(sha(ROOT/rel)==pin,'Frozen solver-only evidence '+rel)
    need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>600,'Closure reserve')
    return f
def geometry(case):
    z=np.load(INPUT/'inputs-v1'/case/'geometry.npz',allow_pickle=False)
    with z:p=z['permutation'].copy();inv=z['inverse'].copy()
    need(np.array_equal(inv[p],np.arange(len(p))),'Exact permutation');return p,inv
def frames(case,part):
    rows=read(INPUT/'inputs-v1'/case/'INDEX.json')['frames']
    need((case,part) in SHARDS,'Prescribed disjoint shard')
    return rows[part*5:(part+1)*5] if case=='water' else rows
def matrix(frame):
    path=INPUT/frame['path'];need(sha(path)==frame['sha256'],'Frame identity')
    with np.load(path,allow_pickle=False) as z:
        need(set(z.files)=={'data','indices','indptr','shape','chi'},'Closed solver-only schema')
        H=sparse.csr_matrix((z['data'],z['indices'],z['indptr']),shape=tuple(z['shape']));chi=z['chi'].copy()
    need(H.dtype==chi.dtype==np.float32 and H.has_canonical_format and H.has_sorted_indices,'FP32 CSR')
    return H,chi
def parent_record(case,arm,step):
    path=PARENT/'evidence-v1'/f'{case}-r0'/arm/f'frame-{step}/result.json';r=read(path)
    tp=PARENT/'evidence-v1'/r['trace_path'];need(sha(tp)==r['trace_sha256'],'Parent raw trace')
    return path,r,tp
def baseline_index(r):
    labels=[c['label'] for c in r['checkpoints']]
    need(labels[0]=='initial' and len(labels) in (1,2,3),'Parent gate census')
    if len(labels)>1:need(labels[1] in ('library_return','direct_return'),'Uncorrected return')
    return min(1,len(labels)-1)
