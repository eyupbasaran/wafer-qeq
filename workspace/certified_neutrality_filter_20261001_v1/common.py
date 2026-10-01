"""Exclusive local evidence and complete source-bound input helpers."""
import hashlib,importlib.util,json,time
from pathlib import Path
from datetime import datetime,timezone
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
OLD=ROOT/'neutrality_reduction_decisions_20261001_v1'
DEADLINE=datetime(2026,10,1,9,tzinfo=timezone.utc)
REAL=[('water',i) for i in range(4)]+[(c,0) for c in ('cho','AuO','FeOH3','ZnOH2')]
SHARDS=REAL+[('synthetic',i) for i in range(8)]
def need(ok,label):
    if not ok:raise ValueError(label)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def save(p,v):
    with Path(p).open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False)
def packed(p,**arrays):
    with Path(p).open('xb') as f:np.savez_compressed(f,**arrays)
def verify():
    r=read(HERE/'FREEZE.json')
    for rel,h in r['files'].items():need(sha(ROOT/rel)==h,'Frozen source/input '+rel)
    need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>600,'Closure reserve');return r
def inputs(case,part):
    need((case,part) in SHARDS,'Fixed shard')
    return [r for r in read(HERE/'INPUTS.json')['entries'] if r['case']==case and r['part']==part]
def vector(r):
    path=ROOT/r['path'];need(sha(path)==r['sha256'],'Exact raw input')
    with np.load(path,allow_pickle=False) as z:q=z[r['array']][r['index']].copy() if r['index'] is not None else z[r['array']].copy()
    need(q.dtype==np.float32 and hashlib.sha256(q.tobytes()).hexdigest()==r['q_sha256'],'Exact frozen charge bytes');return q
