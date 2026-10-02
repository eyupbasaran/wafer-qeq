"""Qualify native unmodified source against all preserved wheel endpoints."""
import datetime as dt
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def flat(v):
    if isinstance(v,list):return [x for item in v for x in flat(item)]
    return [float(v)]
def error(a,b):
    a=flat(a);b=flat(b);assert len(a)==len(b)
    return max(abs(x-y) for x,y in zip(a,b))/max(1.0,max(abs(v) for v in b))

def main():
    receipt=json.loads((ROOT/'native-original.json').read_text())
    assert receipt['returncode']==0 and sha(ROOT/'native-original.stdout')==receipt['stdout']['sha256']
    actual=[json.loads(s) for s in (ROOT/'native-original.stdout').read_text().splitlines() if s.strip()]
    assert len(actual)==132 and len({r['name'] for r in actual})==132
    keyed={r['name']:r for r in actual};admission=json.loads((ROOT/'DRIVER_ADMISSION.json').read_text())
    assert sha(ROOT/'static_driver.cpp')==admission['source'] and sha(ROOT/'cohort.txt')==admission['cohort']
    rows=[]
    for identity in admission['endpoints']:
        p=ROOT.parent/identity['source'];assert sha(p)==identity['sha256']
        expected=json.loads(p.read_text());observed=keyed[identity['name']]
        assert observed['step_count']==0 and observed['platform']=='Reference' and observed['version']=='8.6.1'
        q=error(observed['charges_e'],expected['charges_e'])
        f=error(observed['forces_kj_mol_nm'],expected['forces_kj_mol_nm'])
        e=error(observed['grand_energy_kj_mol'],expected['grand_energy_kj_mol'])
        zero_expected=all(v==0 for v in expected['charges_e']);zero_actual=all(v==0 for v in observed['charges_e'])
        rows.append({'name':identity['name'],'charge_scaled_error':q,'force_scaled_error':f,'energy_scaled_error':e,
                     'zero_classification_match':zero_expected==zero_actual,'passed':q<=1e-7 and f<=1e-6 and e<=1e-6 and zero_expected==zero_actual})
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'qualified':all(r['passed'] for r in rows),'count':len(rows),
            'max_charge_scaled_error':max(r['charge_scaled_error'] for r in rows),'max_force_scaled_error':max(r['force_scaled_error'] for r in rows),
            'max_energy_scaled_error':max(r['energy_scaled_error'] for r in rows),'rows':rows,
            'hashes':{p.name:sha(p) for p in [ROOT/'static_driver.cpp',ROOT/'static-original.exe',ROOT/'native-original.stdout',ROOT/'protocol.json',Path(__file__)]},
            'scope':'Same-host second-compiler native source qualification against132 preserved unmodified official-wheel endpoints. Not fresh-machine or independent human replication.'}
    with (ROOT/'ORIGINAL_QUALIFICATION.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='rows'}),flush=True)

if __name__=='__main__':main()
