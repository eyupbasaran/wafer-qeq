import datetime as dt
import hashlib
import json
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/'openmm_static_control_20261002_v1'
sys.path.insert(0,str(OLD))
import direct_ewald_oracle as E
import model as M
import numpy as np
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def scaled(a,b):return float(np.max(np.abs(np.asarray(a)-np.asarray(b))/np.maximum(1,np.abs(np.asarray(b)))))
def maximum(a,b):return float(np.max(np.abs(np.asarray(a)-np.asarray(b))))
def main():
    start=time.monotonic()
    previous=json.loads((OLD/'RESULTS.json').read_text());assert not previous['oracle_qualified']
    prior={r['charged_solute']:r['levels'][-1] for r in json.loads((OLD/'DIRECT_EWALD.json').read_text())['cases']}
    new=[]
    for charged in [False,True]:
        x,fixed,widths,potentials=M.fixture(charged);x=np.array(x)
        levels=[]
        for bounds in [(24,24,36),(28,28,42)]:
            terms=E.reciprocal_terms(bounds)
            q,energy,h,eb,fb=E.solve(x,fixed,widths,potentials,terms)
            force=E.electro_force(x,q,widths,terms)+fb
            levels.append({'bounds':bounds,'charges_e':q.tolist(),'forces_kj_mol_nm':force.tolist(),'grand_energy_kj_mol':float(energy),'kernel_kj_mol_e2':h.tolist(),'bonded_energy_kj_mol':float(eb),'bonded_forces_kj_mol_nm':fb.tolist()})
        fields=['charges_e','forces_kj_mol_nm','grand_energy_kj_mol','kernel_kj_mol_e2']
        convergence={k:scaled(levels[0][k],levels[1][k]) for k in fields}
        prior_difference={k:scaled(prior[charged][k],levels[1][k]) for k in fields}
        new.append({'charged_solute':charged,'levels':levels,'convergence':convergence,'prior_high_difference':prior_difference,'qualified':max([*convergence.values(),*prior_difference.values()])<=1e-10})
    refs={r['charged_solute']:r['levels'][-1] for r in new};checks=[]
    for path in sorted((OLD/'runs').glob('*/endpoint.json')):
        r=json.loads(path.read_text());ref=refs[r['charged_solute']];q=np.array(r['charges_e']);p=r['polarity'];g=r['gauge_volt'];f=np.array(r['forces_kj_mol_nm'])
        _,_,_,u=M.fixture(r['charged_solute'],p,g)
        residual=np.array(ref['kernel_kj_mol_e2'])[:32]@q-u;residual-=np.mean(residual)
        fratio=float(np.max(np.abs(f-ref['forces_kj_mol_nm'])/(.0005+.000001*np.abs(np.array(ref['forces_kj_mol_nm'])))))
        dq=maximum(q,p*np.array(ref['charges_e']))
        de=abs(r['grand_energy_kj_mol']-(ref['grand_energy_kj_mol']-g*M.VOLT*sum(ref['charges_e'][:32])))
        rms=float(np.sqrt(np.mean(residual**2)))
        checks.append({'name':r['name'],'endpoint_sha256':sha(path),'charge_abs_e':dq,'force_tolerance_fraction':fratio,'energy_abs_kj_mol':de,'direct_projected_rms_kj_mol_e':rms,'passed':dq<=1e-5 and fratio<=1 and de<=1e-3 and rms<=1e-3})
    assert len(checks)==36
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'status':'REFINED_DIRECT_EWALD_QUALIFICATION','prior_v1_qualification_failed_and_preserved':True,'oracle_qualified':all(r['qualified'] for r in new),'cases':new,'direct_endpoint_checks':checks,'direct_pass_count':sum(v['passed'] for v in checks),'existing_invariant_force_fd_counts':previous['counts'],'seconds':time.monotonic()-start,'hashes':{str(p.relative_to(ROOT.parent)):sha(p) for p in [Path(__file__),ROOT/'protocol.json',OLD/'direct_ewald_oracle.py',OLD/'model.py',OLD/'RESULTS.json',OLD/'DIRECT_EWALD.json']}}
    result['all_passed']=result['oracle_qualified'] and result['direct_pass_count']==36 and all(v==36 for v in previous['counts'].values())
    with (ROOT/'RESULTS.json').open('x',encoding='utf-8') as out:json.dump(result,out,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in ['cases','direct_endpoint_checks']}),flush=True)
    print(json.dumps([{k:v for k,v in r.items() if k!='levels'} for r in new]),flush=True)
if __name__=='__main__':main()
