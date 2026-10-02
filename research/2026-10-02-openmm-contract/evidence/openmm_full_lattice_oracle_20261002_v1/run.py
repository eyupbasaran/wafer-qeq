import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('guard',ROOT.parent/'conp_setup_force_repair_20261002_v1/guard.py')
G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
G.ROOT=ROOT;G.END=dt.datetime.fromisoformat('2026-10-02T08:00:00+00:00')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    assert (G.END-G.now()).total_seconds()>2100
    hashes={p.name:sha(p) for p in [ROOT/'protocol.json',ROOT/'analyze.py',ROOT/'run.py']}
    with (ROOT/'ADMISSION.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'bound_seconds':2100,'hashes':hashes},f,indent=2)
    G.run('full-vector-oracle',[sys.executable,'-B',ROOT/'analyze.py'],1800,cwd=ROOT)
    with (ROOT/'COMPLETE.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'hashes':hashes,'results_sha256':sha(ROOT/'RESULTS.json')},f,indent=2)
if __name__=='__main__':main()
