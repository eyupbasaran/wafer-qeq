"""Derive the one-case runner without changing the P2 recurrence or execution guards."""
import hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'full_p2_host_control_v1/run_case.py'
PARENT_SHA='74dc9887c93f9828baee4da8ad14a85035f7b04042f5d1252635a927645dc036'


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def source():
    raw=PARENT.read_bytes();need(hashlib.sha256(raw).hexdigest()==PARENT_SHA,'Pinned original single-case P2 runner')
    text=raw.decode()
    for old,new,count in [
        ('One frozen full-row P2 all-product CPU control','One frozen full-row P2 pairwise-checkpoint CPU control',1),
        ('frame997-fullrow-P2-allproducts-control-v1','frame997-fullrow-P2-pairwise-checkpoint-v1',1),
        ('FAIL_FULL_P2_HOST_CONTROL','FAIL_P2_PAIRWISE_CHECKPOINT_CONTROL',2),
        ('Both purposes use the full-row Neumaier override.','Hp is forward naive; Hq uses the fixed adjacent FP32 pair tree.',1),
    ]:
        need(text.count(old)==count,'Exact one-case runner anchor '+old);text=text.replace(old,new)
    compile(text,str(HERE/'run_case.py'),'exec');return text.encode()


if __name__=='__main__':
    target=HERE/'run_case.py';need(not target.exists(),'Fresh derived runner only')
    with target.open('xb') as stream:stream.write(source())
    print(dict(status='PASS_PAIRWISE_RUNNER_SOURCE_ONLY',scientific_cases_run=0))
