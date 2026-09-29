"""Narrow one-case derivative of the existing online1e-6 P2 runner."""
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'full_p2_arithmetic_ablation_v1'
RUNNER=HERE.parent/'full_p2_stop_policy_v1/run_case.py'
RUNNER_SHA='7cf128d0189ec380b2afe3f92521236e82d11ef1fe70f09158e1d921ceb662e9'
ADAPTER_SHA='0d28e0ebe67d3e040930c597d5fd678571a5d94ea40996753d6eb08cf243dce3'


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def pinned(path,sha):
    raw=Path(path).read_bytes();need(hashlib.sha256(raw).hexdigest()==sha,'Exact prior source '+str(path));return raw


def source():
    text=pinned(RUNNER,RUNNER_SHA).decode()
    for old,new,count in [
        ('One frozen full-row P2 stopping-policy CPU case','One frozen full-row P2 selective stopping-policy CPU case',1),
        ('frame997-fullrow-P2-stop-policy-v1','frame997-fullrow-P2-selective-stop-policy-v1',1),
        ('FAIL_P2_STOP_POLICY_CASE','FAIL_P2_SELECTIVE_STOP_POLICY_CASE',2),
    ]:
        need(text.count(old)==count,'Exact selective label/schema anchor '+old);text=text.replace(old,new)
    compile(text,str(HERE/'run_case.py'),'exec');return text.encode()


def outputs():return {'run_case.py':source(),'adapter.py':pinned(PARENT/'adapter.py',ADAPTER_SHA)}


if __name__=='__main__':
    items=outputs();need(all(not(HERE/name).exists() for name in items),'Exclusive local source derivative')
    for name,raw in items.items():
        with (HERE/name).open('xb') as stream:stream.write(raw)
    print(json.dumps(dict(status='PASS_SELECTIVE_STOP_POLICY_SOURCES_ONLY',plan_frozen=False,scientific_cases_run=0),indent=2))
