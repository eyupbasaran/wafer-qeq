"""Mechanical local-only derivation; never execute a scientific case."""
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'owner_first_solver_screen_v1'
RUNNER_SHA='77447d16e45e555ace879ac33581c9e9f7f08e62248708dd8f43945b229e4eb4'
ADAPTER_SHA='31dcd57a4ab43f5b88b15ebad8f65a05a58db9f6597dd176026976e741ebddbb'

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def pinned(name,sha):
    raw=(PARENT/name).read_bytes();need(hashlib.sha256(raw).hexdigest()==sha,'Pinned parent '+name);return raw

def replace(text,old,new,count=1):
    need(text.count(old)==count,'Exact adaptation '+old[:70]);return text.replace(old,new)

def runner_source():
    text=pinned('run_case.py',RUNNER_SHA).decode()
    text=replace(text,'One frozen owner-first CPU convergence screen; no reference or native call.',
        'One frozen online-tolerance sensitivity case; no reference or native call.')
    text=replace(text,"'frame997-owner-first-solver-screen-v1'","'frame997-stop-policy-sensitivity-v1'")
    text=replace(text,"'FAIL_OWNER_FIRST_SOLVER_CASE'","'FAIL_STOP_POLICY_SENSITIVITY_CASE'",2)
    # The original module and every recurrence function remain byte-identical.
    # Both reasons() and the checkpoint gate read this single module constant.
    anchor="             and core.U32==np.float32(2**-24),'Unchanged recurrence gates')"
    text=replace(text,anchor,anchor+"\n"
        "        need(plan['online_eta']==1e-6 and plan['parent_online_eta']==5e-7\n"
        "             and plan['offline_eta']==plan['offline_charge_max']==1e-6\n"
        "             and plan['neutrality']==2**-24,'Separately frozen stop-policy sensitivity')\n"
        "        core.ONLINE_TOL=np.float32(1e-6)\n"
        "        result.update(online_eta=float(core.ONLINE_TOL),stop_policy_sensitivity=True,\n"
        "            original_online_policy_qualified=False)")
    compile(text,str(HERE/'run_case.py'),'exec');return text.encode()

def outputs():
    return {'run_case.py':runner_source(),'adapter.py':pinned('adapter.py',ADAPTER_SHA)}

if __name__=='__main__':
    items=outputs();need(all(not(HERE/name).exists() for name in items),'Fresh derivation only')
    for name,raw in items.items():
        with (HERE/name).open('xb') as stream:stream.write(raw)
    print(json.dumps(dict(status='PASS_LOCAL_SENSITIVITY_SOURCE_DERIVATION_ONLY',source_cases_run=0,
        files={name:dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()) for name,raw in items.items()}),indent=2))
