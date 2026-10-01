"""Closed own-accepted-history, two-gate propagation qualification."""
import importlib.util,json,hashlib
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
INPUT_ROOT=ROOT/'matched_projected_controls_20261001_v1'
PARENT=ROOT/'controller_release_qualification_20261001_v1'
DEADLINE=datetime(2026,10,1,9,tzinfo=timezone.utc)
def need(ok,label):
    if not bool(ok):raise ValueError(label)
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def save(p,v):
    with Path(p).open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False)
base=load('certified_integration_base',ROOT/'fsai_dense_gather_20260930_v1/common.py')
ARMS=('projected-jacobi','constrained-jacobi','constrained-fsai','minres-kkt','direct-cholesky')
CASES=('water','cho','AuO','FeOH3','ZnOH2');POLICIES=('legacy','certified');REPEATS=1
COMPONENTS=tuple(base.COMPONENTS)+('inverse_conversion','constraint_setup','controller_release')
def method_order(case):
    i=CASES.index(case) if case in CASES else 1;return ARMS[i:]+ARMS[:i]
def schedule():
    return [dict(case=c,repeat=0,policy=p,order=list(method_order(c))) for i,c in enumerate(CASES) for p in (POLICIES if i%2==0 else POLICIES[::-1])]

# Stable dependency names required by the frozen lattice predicate/checker.
import numpy as np
OLD=ROOT/'certified_neutrality_filter_20261001_v1'
