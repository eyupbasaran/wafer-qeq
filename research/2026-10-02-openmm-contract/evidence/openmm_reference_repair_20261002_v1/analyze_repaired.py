"""Matched causal comparison, with the original stopping tolerance unchanged."""
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
import struct
ROOT=Path(__file__).resolve().parent

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def flatten(v):
    if isinstance(v,list):return [x for item in v for x in flatten(item)]
    return [float(v)]
def same(a,b):return [struct.pack('>d',v) for v in flatten(a)]==[struct.pack('>d',v) for v in flatten(b)]
def error(a,b):
    a=flatten(a);b=flatten(b);assert len(a)==len(b)
    return max(abs(x-y) for x,y in zip(a,b))/max(1.,max(abs(v) for v in b))
def load(variant):
    receipt=json.loads((ROOT/('native-'+variant+'.json')).read_text());assert receipt['returncode']==0
    p=ROOT/('native-'+variant+'.stdout');assert sha(p)==receipt['stdout']['sha256']
    rows=[json.loads(s) for s in p.read_text().splitlines() if s.strip()]
    assert len(rows)==132 and len({r['name'] for r in rows})==132
    for r in rows:assert r['step_count']==0 and all(math.isfinite(x) for key in ['charges_e','forces_kj_mol_nm','grand_energy_kj_mol'] for x in flatten(r[key]))
    return {r['name']:r for r in rows}

def main():
    original=load('original');repaired=load('repaired')
    source=json.loads((ROOT/'REPAIR_SOURCE_MANIFEST.json').read_text())
    for r in source['files']:assert sha(ROOT/'source-repaired'/r['path'])==r['sha256']
    probe=json.loads((ROOT.parent/'openmm_cg_exit_probe_20261002_v1/RESULTS.json').read_text())
    lookup={r['name']:r for r in probe['rows']}
    rows=[];witnesses=[]
    for name,a in original.items():
        b=repaired[name]
        values={key:error(b[key],a[key]) for key in ['charges_e','forces_kj_mol_nm','grand_energy_kj_mol']}
        identical=all(same(a[key],b[key]) for key in values)
        old_witness=name in lookup and lookup[name]['exact_zero_charge_contract_violation']
        r={'name':name,'original_exact_witness':old_witness,'all_endpoint_numbers_word_identical':identical,'changes_scaled':values}
        if a['family']=='pair':
            data=lookup[name];matrix=repaired[name.rsplit('-',1)[0]+'-matrix']
            u=data['half_potential_kj_mol_e'];lam=u/matrix['charges_e'][1]
            rms=abs(lam*b['charges_e'][1]-u)
            predicted=(abs(lam*u*(.5 if a['method']=='pcg' else 1.))<=1e-6) if a['method']!='matrix' else False
            r.update(repaired_projected_gradient_rms_kj_mol_e=rms,repaired_charge_error_vs_matrix_max_e=max(abs(x-y) for x,y in zip(b['charges_e'],matrix['charges_e'])),source_small_Ap_predicts_original_zero=predicted)
            if a['method']!='matrix':
                assert predicted==old_witness,'Source-derived branch prediction mismatch'
                r['passed']=rms<=1e-6
            else:r['passed']=identical
            if old_witness:witnesses.append(name)
        else:
            r['passed']=values['charges_e']<=1e-7 and values['forces_kj_mol_nm']<=1e-6 and values['grand_energy_kj_mol']<=1e-6
        if not old_witness:r['passed']=r['passed'] and values['charges_e']<=1e-7 and values['forces_kj_mol_nm']<=1e-6 and values['grand_energy_kj_mol']<=1e-6
        rows.append(r)
    assert len(witnesses)==13
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'all_passed':all(r['passed'] for r in rows),'count':len(rows),'exact_witnesses_corrected':len(witnesses),
            'unaffected_endpoints':len(rows)-len(witnesses),'unaffected_word_identical':sum(r['all_endpoint_numbers_word_identical'] for r in rows if not r['original_exact_witness']),
            'strong_controls_word_identical':sum(r['all_endpoint_numbers_word_identical'] for r in rows if original[r['name']]['family']=='control'),
            'maximum_repaired_pair_rms_kj_mol_e':max(r.get('repaired_projected_gradient_rms_kj_mol_e',0) for r in rows),
            'all_64_original_iterative_outcomes_match_source_branch_prediction':True,'rows':rows,
            'hashes':{p.name:sha(p) for p in [ROOT/'protocol.json',ROOT/'ORIGINAL_QUALIFICATION.json',ROOT/'REPAIR_SOURCE_MANIFEST.json',ROOT/'static_driver.cpp',ROOT/'static-original.exe',ROOT/'static-repaired.exe',ROOT/'guarded-exit.patch',Path(__file__)]},
            'scope':'Same-host matched native Reference source intervention. Small-Ap is no longer labeled success; breakdown throws and the actual projected-gradient tolerance is unchanged. Synthetic overlap discovery cases are exposed, not held-out. No MD, material production effect, general algorithm novelty, or publication readiness.'}
    with (ROOT/'RESULTS.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='rows'}),flush=True)

if __name__=='__main__':main()
