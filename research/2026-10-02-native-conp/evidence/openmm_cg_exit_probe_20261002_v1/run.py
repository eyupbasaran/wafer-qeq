import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent;OLD=ROOT.parent/'openmm_static_control_20261002_v1'
spec=importlib.util.spec_from_file_location('bounded_guard',ROOT.parent/'conp_setup_force_repair_20261002_v1/guard.py');G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
G.ROOT=ROOT;G.END=dt.datetime.fromisoformat('2026-10-02T06:00:00+00:00')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    assert (G.END-G.now()).total_seconds()>3780
    pro=json.loads((ROOT/'protocol.json').read_text());manifest=json.loads((OLD/'PREPARATION.json').read_text())
    for r in manifest['extracted']:assert sha(OLD/'site'/r['path'])==r['sha256']
    parent=ROOT/'runs';parent.mkdir();jobs=[]
    identities={p.name:sha(p) for p in [ROOT/'protocol.json',ROOT/'worker.py',ROOT/'run.py',OLD/'PREPARATION.json']}
    with (ROOT/'ADMISSION.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'bound_seconds':3780,'remaining_seconds':(G.END-G.now()).total_seconds(),'hashes':identities},f,indent=2)
    for i,d in enumerate(pro['grid']['separation_nm']):
        for j,u in enumerate(pro['grid']['half_potential_kj_mol_e']):
            for method in pro['grid']['solvers']:
                name=f'd{i}-u{j}-{method}';(parent/name).mkdir();assert len(jobs)<96
                assert sha(ROOT/'protocol.json')==identities['protocol.json'] and sha(ROOT/'worker.py')==identities['worker.py']
                G.run(name,[sys.executable,'-B',ROOT/'worker.py',name,format(d,'.17g'),format(u,'.17g'),method],30,cwd=ROOT)
                jobs.append(name)
    with (ROOT/'COHORT_COMPLETE.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'count':len(jobs),'jobs':jobs,'hashes':identities},f,indent=2)
    print('96 STATIC EXIT-CONTRACT PROBES COMPLETE',flush=True)
if __name__=='__main__':main()
