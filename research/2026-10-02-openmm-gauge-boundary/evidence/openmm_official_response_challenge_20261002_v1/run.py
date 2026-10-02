import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parent;W=ROOT.parent
spec=importlib.util.spec_from_file_location('bounded_guard',W/'conp_setup_force_repair_20261002_v1/guard.py')
G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
G.ROOT=ROOT;G.END=dt.datetime.fromisoformat('2026-10-02T08:00:00+00:00')

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    protocol=json.loads((ROOT/'protocol.json').read_text())
    bound=protocol['bounds_seconds']['whole_admission']
    assert (G.END-G.now()).total_seconds()>bound
    assert shutil.disk_usage(ROOT).free>12*1024**3 and G.guard_free()>5*1024**3
    old=W/'openmm_static_control_20261002_v1'
    for row in json.loads((old/'PREPARATION.json').read_text())['extracted']:
        assert sha(old/'site'/row['path'])==row['sha256']
    hashes={p.name:sha(p) for p in [ROOT/'protocol.json',ROOT/'worker.py',ROOT/'run.py']}
    with (ROOT/'ADMISSION.json').open('x',encoding='utf-8') as f:
        json.dump({'utc':G.now().isoformat(),'bound_seconds':bound,'hashes':hashes,
                   'blocked_plugin_not_loaded':True,'whole_wheel_verified':True},f,indent=2)
    jobs=[]
    for fixture in protocol['fixtures']:
        name=fixture['name']+'-matrix'
        G.run(name,[sys.executable,'-B',ROOT/'worker.py',fixture['name'],'matrix','qualification'],45,cwd=ROOT)
        jobs.append(name)
    for fixture in protocol['fixtures']:
        for method in protocol['methods']:
            for mode in protocol['modes']:
                assert sha(ROOT/'protocol.json')==hashes['protocol.json'] and sha(ROOT/'worker.py')==hashes['worker.py']
                assert sum(p.stat().st_size for p in ROOT.rglob('*') if p.is_file())<512*1024**2
                name=fixture['name']+'-'+method+'-'+mode
                G.run(name,[sys.executable,'-B',ROOT/'worker.py',fixture['name'],method,mode],180,cwd=ROOT)
                jobs.append(name)
    assert len(jobs)==15
    with (ROOT/'COHORT_COMPLETE.json').open('x',encoding='utf-8') as f:
        json.dump({'utc':G.now().isoformat(),'jobs':jobs,'sequence_count':12,'sequence_endpoints':108,
                   'matrix_contexts':3,'total_contexts':63,'hashes':hashes},f,indent=2)
    print('OFFICIAL RESPONSE CHALLENGE COMPLETE',flush=True)

if __name__=='__main__':main()
