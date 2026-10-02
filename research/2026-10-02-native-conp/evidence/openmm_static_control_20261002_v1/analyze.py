"""Audit all registered results; failures are retained rather than tuned away."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import numpy as np
import model as M
ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def a(x):return np.asarray(x,dtype=float)
def scaled(x,y):return float(np.max(np.abs(a(x)-a(y))/np.maximum(1,np.abs(a(y)))))
def maximum(x,y):return float(np.max(np.abs(a(x)-a(y))))
def fd_checks(record,forces):
    rows=[]
    for level in record['finite_differences']:
        ref=[forces[v['particle']][v['axis']] for v in level['components']];fd=[v['force'] for v in level['components']]
        ratio=float(np.max(np.abs(a(fd)-a(ref))/(.002+.0005*np.abs(a(ref)))))
        rows.append({'h_nm':level['h_nm'],'max_absolute_error_kj_mol_nm':maximum(fd,ref),'max_tolerance_fraction':ratio,'passed':ratio<=1})
    return rows
def main():
    complete=json.loads((ROOT/'COHORT_COMPLETE.json').read_text());assert complete['count']==36
    pro=json.loads((ROOT/'protocol.json').read_text())
    oracle=json.loads((ROOT/'DIRECT_EWALD.json').read_text())
    refs={v['charged_solute']:v['levels'][-1] for v in oracle['cases']}
    oracle_tests=[]
    for v in oracle['cases']:
        low,high=v['levels'];fields=['charges_e','forces_kj_mol_nm','grand_energy_kj_mol','kernel_kj_mol_e2']
        differences={key:scaled(low[key],high[key]) for key in fields};fd=fd_checks(v,high['forces_kj_mol_nm'])
        oracle_tests.append({'charged_solute':v['charged_solute'],'reciprocal_convergence':differences,'finite_differences':fd,'passed':max(differences.values())<=1e-10 and all(t['passed'] for t in fd)})
    results=[json.loads(p.read_text()) for p in sorted((ROOT/'runs').glob('*/endpoint.json'))];assert len(results)==36
    base={(r['charged_solute'],r['method']):r for r in results if r['gauge_volt']==0 and r['polarity']==1}
    rows=[]
    for r in results:
        d=ROOT/'runs'/r['name'];receipt=json.loads((ROOT/(r['name']+'.json')).read_text());assert receipt['returncode']==0
        assert r['step_count']==0 and r['platform']=='Reference' and r['openmm_version']=='8.6.1'
        assert r['actual_pme']==[M.ALPHA,*M.MESH]
        for key,digest in r['hashes'].items():assert sha(ROOT/key)==digest
        for suffix in ['stdout','stderr']:assert sha(ROOT/(r['name']+'.'+suffix))==receipt[suffix]['sha256']
        ref=refs[r['charged_solute']];same=base[r['charged_solute'],r['method']];matrix=base[r['charged_solute'],'matrix']
        q=a(r['charges_e']);force=a(r['forces_kj_mol_nm']);p=r['polarity'];g=r['gauge_volt']
        expected_q=p*a(ref['charges_e']);expected_energy=ref['grand_energy_kj_mol']-g*M.VOLT*sum(ref['charges_e'][:32])
        _,_,_,u=M.fixture(r['charged_solute'],p,g)
        residual=a(ref['kernel_kj_mol_e2'])[:32]@q-a(u);residual-=np.mean(residual)
        force_ratio=float(np.max(np.abs(force-a(ref['forces_kj_mol_nm']))/(.0005+.000001*np.abs(a(ref['forces_kj_mol_nm'])))))
        gauge_q=scaled(q,p*a(same['charges_e']));gauge_f=scaled(force,same['forces_kj_mol_nm'])
        gauge_expected_energy=same['grand_energy_kj_mol']-g*M.VOLT*sum(same['charges_e'][:32])
        gauge_e=scaled(r['grand_energy_kj_mol'],gauge_expected_energy)
        mq=maximum(q,p*a(matrix['charges_e']));mf=maximum(force,matrix['forces_kj_mol_nm'])
        fd=fd_checks(r,force)
        row={'name':r['name'],'charged_solute':r['charged_solute'],'method':r['method'],'gauge_volt':g,'polarity':p,'total_charge_abs_e':abs(float(sum(q))),'gauge_polarity_scaled_errors':{'q':gauge_q,'force':gauge_f,'grand_energy':gauge_e},'matrix_comparison':{'charge_abs_e':mq,'force_abs_kj_mol_nm':mf},'direct_comparison':{'charge_abs_e':maximum(q,expected_q),'force_max_tolerance_fraction':force_ratio,'force_max_absolute_kj_mol_nm':maximum(force,ref['forces_kj_mol_nm']),'grand_energy_abs_kj_mol':abs(r['grand_energy_kj_mol']-expected_energy),'projected_potential_rms_kj_mol_e':float(np.sqrt(np.mean(residual**2)))},'bonded_scaled_force_error':scaled(r['bonded_forces_kj_mol_nm'],ref['bonded_forces_kj_mol_nm']),'finite_difference':fd,'endpoint_sha256':sha(d/'endpoint.json')}
        row['invariants_passed']=row['total_charge_abs_e']<=1e-10 and max(gauge_q,gauge_f,gauge_e)<=1e-8
        row['matrix_cg_passed']=mq<=1e-7 and mf<=1e-5
        direct=row['direct_comparison'];row['direct_passed']=direct['charge_abs_e']<=1e-5 and force_ratio<=1 and direct['grand_energy_abs_kj_mol']<=1e-3 and direct['projected_potential_rms_kj_mol_e']<=1e-3
        row['bonded_passed']=row['bonded_scaled_force_error']<=1e-10
        row['finite_difference_passed']=all(t['passed'] for t in fd)
        rows.append(row)
    summary={key:sum(r[key] for r in rows) for key in ['invariants_passed','matrix_cg_passed','direct_passed','bonded_passed','finite_difference_passed']}
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'status':'STATIC_INDEPENDENT_CONTROL_AUDIT','contexts':36,'geometry_count':1,'charge_variants':2,'oracle_qualified':all(r['passed'] for r in oracle_tests),'oracle_tests':oracle_tests,'counts':summary,'rows':rows,'hashes':{p.name:sha(p) for p in [Path(__file__),ROOT/'protocol.json',ROOT/'model.py',ROOT/'DIRECT_EWALD.json',ROOT/'COHORT_COMPLETE.json',ROOT/'PREPARATION.json']},'limitations':pro['limitations']}
    result['all_passed']=result['oracle_qualified'] and all(n==36 for n in summary.values())
    with (ROOT/'RESULTS.json').open('x',encoding='utf-8') as out:json.dump(result,out,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in ['rows','hashes']}),flush=True)
if __name__=='__main__':main()
