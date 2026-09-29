"""Thin deterministic derivation of the preserved reference-free P1 runner."""
import hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parents[1]/'owner_first_solver_screen_v1/run_case.py'
PARENT_SHA='77447d16e45e555ace879ac33581c9e9f7f08e62248708dd8f43945b229e4eb4'

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def source():
    raw=PARENT.read_bytes();need(hashlib.sha256(raw).hexdigest()==PARENT_SHA,'Exact preserved P1 runner')
    text=raw.decode()
    for old,new,count in [
        ('owner-first CPU convergence screen','full-row CPU convergence screen',1),
        ("['owner_first_model']","['fullrow_model']",1),
        ('Exact four prospective cases','Exact two prospective cases',1),
        ('frame997-owner-first-solver-screen-v1','frame997-fullrow-solver-screen-v1',1),
        ("plan['scientific_attempts_total']==4","plan['scientific_attempts_total']==2",1),
        ('FAIL_OWNER_FIRST_SOLVER_CASE','FAIL_FULLROW_SOLVER_CASE',2),
        ("case['arm'],case['owner_interleave'],guard","case['arm'],guard",1),
        ("owner_first_model_calls=getattr(state.get('op'),'owner_first_model_calls',[])",
         "fullrow_model_calls=getattr(state.get('op'),'fullrow_model_calls',[])",1),
    ]:
        need(text.count(old)==count,'Unique runner derivation anchor '+old);text=text.replace(old,new)
    compile(text,str(HERE/'run_case.py'),'exec');return text.encode()

if __name__=='__main__':
    target=HERE/'run_case.py';need(not target.exists(),'Exclusive additive runner')
    raw=source()
    with target.open('xb') as stream:stream.write(raw)
    print(dict(status='PASS_LOCAL_RUNNER_DERIVATION_ONLY',sha256=hashlib.sha256(raw).hexdigest(),source_cases_run=0))
