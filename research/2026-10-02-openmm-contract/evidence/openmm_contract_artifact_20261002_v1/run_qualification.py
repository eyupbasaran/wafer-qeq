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
    assert (G.END-G.now()).total_seconds()>510
    assert (ROOT.parent/'openmm_static_response_20261002_v1/COHORT_COMPLETE.json').exists(),'No overlapping native science'
    paths=[ROOT/x for x in ['contracts.py','test_contracts.py','reproduce.py','protocol.json','run_qualification.py']]
    hashes={p.name:sha(p) for p in paths}
    with (ROOT/'ADMISSION.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'hashes':hashes,'bound_seconds':510},f,indent=2)
    G.run('unit-tests',[sys.executable,'-B',ROOT/'test_contracts.py'],30,cwd=ROOT)
    G.run('official-reference-reproducer',[sys.executable,'-B',ROOT/'reproduce.py','--site',ROOT.parent/'openmm_static_control_20261002_v1/site','--output',ROOT/'native-output.json'],180,cwd=ROOT)
    result=json.loads((ROOT/'native-output.json').read_text())
    assert [r['exact_witness']['verdict'] for r in result['cases']]==['not_applicable_nonzero_charge','not_applicable_nonzero_charge','proven_violation']
    receipt={'utc':G.now().isoformat(),'same_host_portability_test_passed':True,'unit_tests':10,'native_cases':3,'hashes':hashes,'native_output_sha256':sha(ROOT/'native-output.json'),'limits':'No fresh machine, upstream acceptance or general solver certification implied'}
    with (ROOT/'QUALIFICATION.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
    print(json.dumps(receipt),flush=True)

if __name__=='__main__':main()
