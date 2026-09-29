"""One fresh pairwise stopping-policy source derivative; no plan or trajectory execution."""
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'pairwise_checkpoint_host_v1'
RUNNER_SHA='3da8ba497112e868692eb3ea5e97610ba95ef59cadacf6917ec7c204a3394326'
ADAPTER_SHA='fd0b8daf44bb42f34b00a6f494d5f6bd6ca695c99992f8c2f69f0063b301f39a'


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def pinned(name,pin):
    raw=(PARENT/name).read_bytes();need(hashlib.sha256(raw).hexdigest()==pin,'Exact strict pairwise source '+name);return raw


def replace(text,old,new,count=1):
    need(text.count(old)==count,'Exact threshold derivative anchor '+old[:85]);return text.replace(old,new)


def source():
    text=pinned('run_case.py',RUNNER_SHA).decode()
    for old,new,count in [
        ('One frozen full-row P2 pairwise-checkpoint CPU control','One frozen full-row P2 pairwise stopping-policy CPU control',1),
        ('frame997-fullrow-P2-pairwise-checkpoint-v1','frame997-fullrow-P2-pairwise-stop-policy-v1',1),
        ('FAIL_P2_PAIRWISE_CHECKPOINT_CONTROL','FAIL_P2_PAIRWISE_STOP_POLICY_CONTROL',2),
    ]:text=replace(text,old,new,count)
    anchor="             and core.U32==np.float32(2**-24),'Unchanged recurrence gates')"
    text=replace(text,anchor,anchor+"\n"
        "        need(plan['online_eta']==1e-6 and plan['parent_online_eta']==5e-7\n"
        "             and plan['offline_eta']==plan['offline_charge_max']==1e-6\n"
        "             and plan['neutrality']==2**-24,'Only the prospective online policy changes')\n"
        "        core.ONLINE_TOL=np.float32(1e-6)\n"
        "        result.update(online_eta=float(core.ONLINE_TOL),stop_policy_sensitivity=True,\n"
        "            original_online_policy_qualified=False)")
    compile(text,str(HERE/'run_case.py'),'exec');return text.encode()


def outputs():return {'run_case.py':source(),'adapter.py':pinned('adapter.py',ADAPTER_SHA)}


if __name__=='__main__':
    items=outputs();need(all(not(HERE/name).exists() for name in items),'Exclusive source-only derivative')
    for name,raw in items.items():
        with (HERE/name).open('xb') as stream:stream.write(raw)
    print(json.dumps(dict(status='PASS_PAIRWISE_STOP_POLICY_SOURCES_ONLY',plan_frozen=False,scientific_cases_run=0),indent=2))
