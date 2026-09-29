"""Derive one local-only runner from its preserved directional predecessor."""
import hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'directional_solver_screen_v1/run_case.py'
PARENT_SHA='870acaebad253c508dd187731019423fb6f761b0b1e0ca2cdd745c8c55fca33f'

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def replace(raw,old,new,count=1):
    need(raw.count(old)==count,'Exact runner derivation anchor '+old[:65]);return raw.replace(old,new)

def source():
    raw=PARENT.read_bytes();need(hashlib.sha256(raw).hexdigest()==PARENT_SHA,'Preserved parent runner')
    text=raw.decode()
    for old,new,count in [
        ('One frozen CPU convergence screen, externally bounded; no reference or native call.','One frozen owner-first CPU convergence screen; no reference or native call.',1),
        ("plan['dependencies']['directional_model']['path']","plan['dependencies']['owner_first_model']['path']",1),
        ("'frame997-directional-solver-screen-v1'","'frame997-owner-first-solver-screen-v1'",1),
        ("'FAIL_DIRECTIONAL_SOLVER_CASE'","'FAIL_OWNER_FIRST_SOLVER_CASE'",2),
        ("case['mode'],case['own'],case['owner']","case['arm'],case['owner_interleave']",1),
        ("directional_model_calls=getattr(state.get('op'),'directional_model_calls',[])",
         "owner_first_model_calls=getattr(state.get('op'),'owner_first_model_calls',[])",1),
    ]:text=replace(text,old,new,count)
    compile(text,str(HERE/'run_case.py'),'exec');return text.encode()

if __name__=='__main__':
    out=HERE/'run_case.py';need(not out.exists(),'Fresh additive runner')
    raw=source()
    with out.open('xb') as stream:stream.write(raw)
    print(dict(status='PASS_LOCAL_RUNNER_DERIVATION_ONLY',sha256=hashlib.sha256(raw).hexdigest(),source_cases_run=0))
