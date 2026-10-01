import hashlib,importlib.util,json,time
from pathlib import Path
from datetime import datetime,timezone
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;OLD=ROOT/'certified_neutrality_filter_20261001_v1'
DEADLINE=datetime(2026,10,1,9,tzinfo=timezone.utc);SHARDS=range(4)
def need(ok,label):
    if not ok:raise ValueError(label)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def save(p,v):
    with Path(p).open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False)
def packed(p,**arrays):
    with Path(p).open('xb') as f:np.savez_compressed(f,**arrays)
def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def verify():
    f=read(HERE/'FREEZE.json')
    for rel,h in f['files'].items():need(sha(ROOT/rel)==h,'Frozen source/input '+rel)
    need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>600,'Closure reserve');return f
def vector(r):
    p=ROOT/r['path'];need(sha(p)==r['sha256'],'Input custody')
    with np.load(p,allow_pickle=False) as z:q=z[r['array']][r['index']].copy() if r['index'] is not None else z[r['array']].copy()
    need(q.dtype==np.float32 and hashlib.sha256(q.tobytes()).hexdigest()==r['q_sha256'],'Frozen q bytes');return q
