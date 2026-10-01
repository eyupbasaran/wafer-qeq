"""Closed input census and exclusive evidence helpers."""
import hashlib, json, time
from pathlib import Path
from datetime import datetime, timezone
import numpy as np
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent
PARENT=ROOT/'controller_release_qualification_20261001_v1'
CASES=('water','cho','AuO','FeOH3','ZnOH2')
ARMS=('projected-jacobi','constrained-jacobi','constrained-fsai','minres-kkt','direct-cholesky')
POLICIES=('numpy32','serial32','kahan32','pairwise32','fsum64','rational')
SHARDS=[('water',i) for i in range(4)]+[(c,0) for c in CASES[1:]]
DEADLINE=datetime(2026,10,1,9,tzinfo=timezone.utc)
def need(x,label):
    if not x:raise ValueError(label)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def save(p,v):
    with Path(p).open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False)
def steps(case,part):
    need((case,part) in SHARDS,'Registered shard')
    return range(997+part*5,1002+part*5) if case=='water' else range(16)
def record(case,arm,step):
    p=PARENT/'evidence-v1'/f'{case}-r0'/arm/f'frame-{step}/result.json';r=read(p)
    t=PARENT/'evidence-v1'/r['trace_path'];need(sha(t)==r['trace_sha256'],'Parent trace identity')
    labels=[x['label'] for x in r['checkpoints']]
    need(labels[0]=='initial' and len(labels) in (1,2,3),'Preserved checkpoint shape')
    if len(labels)>1:need(labels[1] in ('library_return','direct_return'),'Uncorrected checkpoint')
    idx=min(1,len(labels)-1)
    with np.load(t,allow_pickle=False) as z:q=z['checkpoint_q'][idx].copy()
    need(q.dtype==np.float32 and q.ndim==1 and q.flags.c_contiguous and len(q)>0,'Closed FP32 vector')
    return p,r,t,idx,q
def verify():
    f=read(HERE/'FREEZE.json')
    for rel,h in f['files'].items():need(sha(ROOT/rel)==h,'Frozen identity '+rel)
    need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>600,'Closure reserve')
    return f
