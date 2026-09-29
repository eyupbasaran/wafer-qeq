"""Additive source-only single-case stopping-policy derivative; never solve or freeze a plan."""
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'full_p2_arithmetic_ablation_v1'
RUNNER_SHA='12f7fbf3ebcb01066927c0ae44a55b11a2599eedfe6b9ead134b579a4b05598f'
ADAPTER_SHA='0d28e0ebe67d3e040930c597d5fd678571a5d94ea40996753d6eb08cf243dce3'

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def pinned(name,pin):
    raw=(PARENT/name).read_bytes();need(hashlib.sha256(raw).hexdigest()==pin,'Pinned arithmetic parent '+name);return raw

def replace(text,old,new,count=1):
    need(text.count(old)==count,'Exact stop-policy anchor '+old[:85]);return text.replace(old,new)

def source():
    text=pinned('run_case.py',RUNNER_SHA).decode()
    for old,new,count in [
        ('One frozen full-row P2 arithmetic-ablation CPU case','One frozen full-row P2 stopping-policy CPU case',1),
        ('Exact two prospective arithmetic cases','Exactly one prospective stopping-policy case',1),
        ('frame997-fullrow-P2-arithmetic-ablation-v1','frame997-fullrow-P2-stop-policy-v1',1),
        ("plan['scientific_attempts_total']==2","plan['scientific_attempts_total']==1",1),
        ('Fixed two-case per-attempt execution limits','Fixed single-case per-attempt execution limits',1),
        ('FAIL_P2_ARITHMETIC_ABLATION_CASE','FAIL_P2_STOP_POLICY_CASE',2),
    ]:text=replace(text,old,new,count)
    anchor="             and core.U32==np.float32(2**-24),'Unchanged recurrence gates')"
    text=replace(text,anchor,anchor+"\n"
        "        need(plan['online_eta']==1e-6 and plan['parent_online_eta']==5e-7\n"
        "             and plan['offline_eta']==plan['offline_charge_max']==1e-6\n"
        "             and plan['neutrality']==2**-24,'Frozen stopping-policy sensitivity only')\n"
        "        core.ONLINE_TOL=np.float32(1e-6)\n"
        "        result.update(online_eta=float(core.ONLINE_TOL),stop_policy_sensitivity=True,\n"
        "            original_online_policy_qualified=False)")
    compile(text,str(HERE/'run_case.py'),'exec');return text.encode()

def outputs():return {'run_case.py':source(),'adapter.py':pinned('adapter.py',ADAPTER_SHA)}

if __name__=='__main__':
    items=outputs();need(all(not(HERE/n).exists() for n in items),'Exclusive local source derivation')
    for name,raw in items.items():
        with (HERE/name).open('xb') as f:f.write(raw)
    print(json.dumps(dict(status='PASS_LOCAL_P2_STOP_POLICY_SOURCE_DERIVATION_ONLY',plan_frozen=False,source_cases_run=0,
        files={n:dict(bytes=len(v),sha256=hashlib.sha256(v).hexdigest()) for n,v in items.items()}),indent=2))
