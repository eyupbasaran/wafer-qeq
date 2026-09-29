"""Thin two-arm runner derivation; no scientific execution."""
import hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'full_p2_host_control_v1/run_case.py'
PARENT_SHA='74dc9887c93f9828baee4da8ad14a85035f7b04042f5d1252635a927645dc036'


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def source():
    raw=PARENT.read_bytes();need(hashlib.sha256(raw).hexdigest()==PARENT_SHA,'Pinned original P2 all-product runner')
    text=raw.decode()
    for old,new,count in [
        ('One frozen full-row P2 all-product CPU control','One frozen full-row P2 arithmetic-ablation CPU case',1),
        ('Exact single prospective case','Exact two prospective arithmetic cases',1),
        ('frame997-fullrow-P2-allproducts-control-v1','frame997-fullrow-P2-arithmetic-ablation-v1',1),
        ("plan['scientific_attempts_total']==1","plan['scientific_attempts_total']==2",1),
        ('Fixed one-case execution limits','Fixed two-case per-attempt execution limits',1),
        ('FAIL_FULL_P2_HOST_CONTROL','FAIL_P2_ARITHMETIC_ABLATION_CASE',2),
        ('Both purposes use the full-row Neumaier override.','Both purposes use the frozen full-row arithmetic policy override.',1),
    ]:
        need(text.count(old)==count,'Exact runner anchor '+old);text=text.replace(old,new)
    compile(text,str(HERE/'run_case.py'),'exec');return text.encode()


if __name__=='__main__':
    target=HERE/'run_case.py';need(not target.exists(),'Fresh derived runner')
    with target.open('xb') as f:f.write(source())
    print(dict(status='PASS_TWO_ARITHMETIC_CASE_RUNNER_DERIVED_ONLY',source_cases_run=0))
