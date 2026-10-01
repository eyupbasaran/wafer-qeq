"""Fresh prospective matched projected-CG study, separate from all frozen runs."""
import importlib.util,json,hashlib
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
INPUT_ROOT=ROOT/'matched_projected_controls_20261001_v1'
DEADLINE=datetime(2026,10,1,9,tzinfo=timezone.utc)
def need(ok,label):
    if not bool(ok):raise ValueError(label)
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def save(p,v):
    with Path(p).open('x') as f:json.dump(v,f,indent=2,allow_nan=False)
base=load('matched_host_base',ROOT/'fsai_dense_gather_20260930_v1/common.py')
ARMS=('projected-jacobi','constrained-jacobi','constrained-fsai','minres-kkt','direct-cholesky')
CASES=('water','cho','AuO','FeOH3','ZnOH2')
REPEATS=1
COMPONENTS=tuple(base.COMPONENTS)+('inverse_conversion','constraint_setup','controller_release')
