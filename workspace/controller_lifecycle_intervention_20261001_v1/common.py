"""Closed two-policy lifecycle intervention, same five numerical controls."""
import importlib.util,json,hashlib
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
INPUT_ROOT=ROOT/'matched_projected_controls_20261001_v1'
DEADLINE=datetime(2026,10,1,9,tzinfo=timezone.utc)
PARENT=ROOT/'controller_release_qualification_20261001_v1'
def need(ok,label):
    if not bool(ok):raise ValueError(label)
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def save(p,v):
    with Path(p).open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False)
base=load('lifecycle_host_base',ROOT/'fsai_dense_gather_20260930_v1/common.py')
ARMS=('projected-jacobi','constrained-jacobi','constrained-fsai','minres-kkt','direct-cholesky')
CASES=('water','AuO');POLICIES=('legacy','release');REPEATS=10
COMPONENTS=tuple(base.COMPONENTS)+('inverse_conversion','constraint_setup','controller_release')
def method_order(rep):
    need(rep in range(REPEATS),'Closed repetition')
    order=ARMS[rep%5:]+ARMS[:rep%5]
    return order if rep<5 else tuple(reversed(order))
def schedule():
    rows=[]
    for rep in range(REPEATS):
        for index,case in enumerate(CASES):
            policies=POLICIES if (rep+index)%2==0 else tuple(reversed(POLICIES))
            for policy in policies:rows.append(dict(case=case,repeat=rep,policy=policy,order=list(method_order(rep))))
    return rows
