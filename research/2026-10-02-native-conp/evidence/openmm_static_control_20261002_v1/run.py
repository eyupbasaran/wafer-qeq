"""Fixed 36-arm cohort with no retries, 4GB Windows job and static-only child."""
import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
source=ROOT.parent/'conp_setup_force_repair_20261002_v1/guard.py'
spec=importlib.util.spec_from_file_location('bounded_guard',source);G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
G.ROOT=ROOT
G.END=dt.datetime.fromisoformat('2026-10-02T05:30:00+00:00')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    pro=json.loads((ROOT/'protocol.json').read_text());assert (G.END-G.now()).total_seconds()>pro['bounds']['whole_admission_seconds']
    prep=json.loads((ROOT/'PREPARATION.json').read_text());assert prep['commit']=='b399af4725573963b46d6c1083fdcf7a37615857'
    for r in prep['extracted']:assert sha(ROOT/'site'/r['path'])==r['sha256']
    roots=ROOT/'runs';roots.mkdir();(ROOT/'disabled-plugins').mkdir()
    frozen={p.name:sha(p) for p in [ROOT/'protocol.json',ROOT/'model.py',ROOT/'worker.py',ROOT/'run.py',source]}
    with (ROOT/'RUN_ADMISSION.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'remaining_seconds':(G.END-G.now()).total_seconds(),'whole_bound_seconds':pro['bounds']['whole_admission_seconds'],'hashes':frozen},f,indent=2)
    count=0
    for charged in [0,1]:
        for method in ['matrix','cg','pcg']:
            for gauge in [0,-10,10]:
                for polarity in [1,-1]:
                    count+=1;assert count<=36
                    name=f'c{charged}-{method}-g{gauge:+d}-p{polarity:+d}'.replace('+','p').replace('-10','m10').replace('-1','m1')
                    (roots/name).mkdir()
                    for p in [ROOT/'protocol.json',ROOT/'model.py',ROOT/'worker.py']:assert sha(p)==frozen[p.name]
                    G.run(name,[sys.executable,'-B',ROOT/'worker.py',name,str(charged),method,str(gauge),str(polarity)],120,cwd=ROOT)
    with (ROOT/'COHORT_COMPLETE.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'count':count,'hashes':frozen},f,indent=2)
    print('36 STATIC CONTEXTS COMPLETED',flush=True)
if __name__=='__main__':main()
