import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
R=Path(__file__).resolve().parent;W=R.parent
s=importlib.util.spec_from_file_location('guard_v2',W/'local_log_integrity_20261002_v1/guard_v2.py')
G=importlib.util.module_from_spec(s);s.loader.exec_module(G);G.ROOT=R;G.END=dt.datetime.fromisoformat('2026-10-02T08:00:00+00:00')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    pro=json.loads((R/'protocol.json').read_text());end=dt.datetime.fromisoformat(pro['overall_deadline_utc'].replace('Z','+00:00'))
    assert (end-G.now()).total_seconds()>4500 and shutil.disk_usage(R).free>12*1024**3 and G.guard_free()>5*1024**3
    paths=[R/'protocol.json',R/'run.py',R/'worker.py',R/'analyze.py',W/'openmm_official_response_challenge_20261002_v1/worker.py']
    hashes={str(p.relative_to(W)):sha(p) for p in paths}
    with (R/'ADMISSION.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'full_bound_seconds':4500,'hashes':hashes},f,indent=2)
    jobs=[]
    for n in pro['n_values']:
        for rep in pro['replicates']:
            for group in pro['groups']:
                for path,h in hashes.items():assert sha(W/path)==h
                name=f'n{n}-r{rep}-{group}'
                G.run(name,[sys.executable,'-B',R/'worker.py',str(n),group,str(rep)],pro['per_group_bounds_seconds'][group],cwd=R)
                jobs.append(name)
                assert sum(p.stat().st_size for p in R.rglob('*') if p.is_file())<256*1024**2
    with (R/'COHORT_COMPLETE.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'jobs':jobs,'expected_endpoints':30,'expected_contexts':18,'hashes':hashes},f,indent=2)
    G.run('analysis',[sys.executable,'-B',R/'analyze.py'],120,cwd=R)
if __name__=='__main__':main()
