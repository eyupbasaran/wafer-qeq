"""Derive a single bounded reference-free runner; no scientific execution."""
import hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'fullrow_solver_screen_v1/run_case.py'
PARENT_SHA='41058281d04574883a5de0cb5d53c9c78c3f09462dd5c1ba9bf766e869858281'

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def source():
    raw=PARENT.read_bytes();need(hashlib.sha256(raw).hexdigest()==PARENT_SHA,'Exact prior full-row runner')
    text=raw.decode()
    for old,new,count in [
        ('One frozen full-row CPU convergence screen','One frozen full-row P2 all-product CPU control',1),
        ('Exact two prospective cases','Exact single prospective case',1),
        ('frame997-fullrow-solver-screen-v1','frame997-fullrow-P2-allproducts-control-v1',1),
        ("plan['scientific_attempts_total']==2","plan['scientific_attempts_total']==1",1),
        ('FAIL_FULLROW_SOLVER_CASE','FAIL_FULL_P2_HOST_CONTROL',2),
        ('inner_search_passes=1,inner_residual_passes=1','inner_search_passes=2,inner_residual_passes=2',1),
        ('Only the override chooses H arithmetic.','Both purposes use the full-row Neumaier override.',1),
    ]:
        need(text.count(old)==count,'Exact runner adaptation '+old);text=text.replace(old,new)
    compile(text,str(HERE/'run_case.py'),'exec');return text.encode()

if __name__=='__main__':
    target=HERE/'run_case.py';need(not target.exists(),'Exclusive runner derivation')
    raw=source()
    with target.open('xb') as stream:stream.write(raw)
    print(dict(status='PASS_LOCAL_P2_ALLPRODUCT_RUNNER_DERIVED_ONLY',sha256=hashlib.sha256(raw).hexdigest(),source_cases_run=0))
