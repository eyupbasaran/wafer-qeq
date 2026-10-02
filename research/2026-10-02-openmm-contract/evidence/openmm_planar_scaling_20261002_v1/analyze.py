"""Exact zero-return witnesses and independent primitive-lattice checks."""
import datetime as dt
import hashlib
import itertools
import json
import math
from pathlib import Path
import struct
import time
import numpy as np
ROOT=Path(__file__).resolve().parent
E=1.602176634e-19;NA=6.02214076e23;VOLT=E*NA/1000
COULOMB=1/(4*math.pi*(1e-6*8.8541878128e-12/(E*E*NA)))

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def direct_curvature(a,gap,width,bounds):
    alpha=6.;cut=.4;eta=1/(math.sqrt(2)*width)
    real=math.sqrt(2/math.pi)/width-2*alpha/math.sqrt(math.pi)
    span=math.ceil(cut/a)+1
    for nx,ny,nz in itertools.product(range(-span,span+1),range(-span,span+1),range(-1,2)):
        r=math.sqrt((nx*a)**2+(ny*a)**2+(nz*4)**2)
        if r>0 and r<cut:real+=(math.erfc(alpha*r)-math.erfc(eta*r))/r
        r=math.sqrt((nx*a)**2+(ny*a)**2+(nz*4+gap)**2)
        if r<cut:real-=(math.erfc(alpha*r)-math.erfc(eta*r))/r
    ns=np.array([n for n in itertools.product(*[range(-b,b+1) for b in bounds]) if n!=(0,0,0)],dtype=float)
    k=2*math.pi*ns/np.array([a,a,4]);k2=np.sum(k*k,axis=1)
    reciprocal=4*math.pi/(a*a*4)*float(np.sum(np.exp(-k2/(4*alpha*alpha))/k2*2*np.sin(k[:,2]*gap/2)**2))
    return COULOMB*(real+reciprocal)

def words(values):return [struct.pack('>d',float(x)) for x in np.asarray(values).ravel()]

def main():
    start=time.monotonic();pro=json.loads((ROOT/'protocol.json').read_text())
    cohort=json.loads((ROOT/'COHORT_COMPLETE.json').read_text());assert cohort['count']==132
    for name in ['protocol.json','planar.cpp','run.py']:assert sha(ROOT/name)==cohort['hashes'][name]
    actual={};identities=[]
    for name in cohort['jobs']:
        receipt=json.loads((ROOT/(name+'.json')).read_text());assert receipt['returncode']==0
        p=ROOT/(name+'.stdout');assert sha(p)==receipt['stdout']['sha256']
        r=json.loads(p.read_text());assert r['name']==name and r['step_count']==0 and r['version']=='8.6.1' and r['platform']=='Reference'
        assert len(r['charges_e'])==r['N']==2*r['n']**2
        assert np.isfinite(r['charges_e']).all() and np.isfinite(r['forces_kj_mol_nm']).all() and math.isfinite(r['grand_energy_kj_mol'])
        actual[name]=r;identities.append({'name':name,'stdout_sha256':sha(p),'receipt_sha256':sha(ROOT/(name+'.json'))})
    curvature={}
    for g in pro['geometries']:
        a,gap,w=g['lateral_spacing_nm'],g['plane_gap_nm'],g['gaussian_width_nm']
        c1=direct_curvature(a,gap,w,(6,6,48));c2=direct_curvature(a,gap,w,(8,8,64))
        curvature[g['id']]={'cutoff_6_6_48':c1,'cutoff_8_8_64':c2,'relative_convergence':abs(c2-c1)/abs(c2)}
    rows=[]
    for name,r in actual.items():
        parts=name.split('-');gid=parts[0];variant=parts[-1]
        base_name='-'.join([parts[0],parts[1],'n4','matrix',variant]);base=actual[base_name]
        q=np.array(r['charges_e']);plane=r['n']**2;positive=float(np.mean(q[plane:]));negative=float(np.mean(q[:plane]))
        matrix_q=float(np.mean(base['charges_e'][16:]));u=r['u_kj_mol_e'];lam=u/matrix_q;tol=pro['grid']['cg_tolerance_kj_mol_e']
        c=curvature[gid];direct=c['cutoff_8_8_64'];disagreement=abs(lam-direct)/abs(direct)
        uniformity=max(float(np.max(abs(q[:plane]-negative))),float(np.max(abs(q[plane:]-positive))))
        uniformity_limit=1e-14+1e-8*max(abs(negative),abs(positive))
        qualified=c['relative_convergence']<=1e-10 and disagreement<=1e-4 and uniformity<=uniformity_limit
        zero=bool(np.all(q==0));inferred=abs(lam*(positive-negative)/2-u)
        exact_violation=r['method']!='matrix' and zero and u>tol
        numerical=r['method']!='matrix' and not zero and qualified and inferred>1.01*tol
        old=actual[name.rsplit('-',1)[0]+'-original'];repaired=actual[name.rsplit('-',1)[0]+'-repaired']
        unchanged=all(words(old[k])==words(repaired[k]) for k in ['charges_e','forces_kj_mol_nm','grand_energy_kj_mol'])
        prediction=(abs(lam*u/(r['N'] if r['method']=='pcg' else 1))<=tol) if r['method']!='matrix' else False
        row={'name':name,'geometry':gid,'variant':variant,'method':r['method'],'n':r['n'],'N':r['N'],'half_potential_kj_mol_e':u,'half_potential_volts':u/VOLT,
             'zero_charge_endpoint':zero,'exact_zero_contract_violation':exact_violation,'qualified_nonzero_witness':numerical,'uniform_mode_rms_kj_mol_e':u if zero else inferred,
             'rms_over_tolerance':(u if zero else inferred)/tol,'oracle_qualified':qualified,'matrix_direct_curvature_relative_disagreement':disagreement,
             'matrix_curvature_kj_mol_e2':lam,'source_predicts_original_zero':prediction,'original_prediction_matches_observed':prediction==bool(np.all(np.array(old['charges_e'])==0)),
             'mean_negative_charge_e':negative,'mean_positive_charge_e':positive,'plane_nonuniformity_max_e':uniformity,'uniformity_limit_e':uniformity_limit,
             'charge_replication_error_e':max(abs(negative+matrix_q),abs(positive-matrix_q)),'charge_replication_relative_error':max(abs(negative+matrix_q),abs(positive-matrix_q))/abs(matrix_q),
             'total_charge_e':float(np.sum(q)),'grand_energy_kj_mol':r['grand_energy_kj_mol'],'grand_energy_per_atom_kj_mol':r['grand_energy_kj_mol']/r['N'],
             'max_absolute_force_kj_mol_nm':float(np.max(abs(np.asarray(r['forces_kj_mol_nm'])))),'original_repaired_endpoint_words_identical':unchanged}
        rows.append(row)
    summary={variant:{method:{'count':sum(r['variant']==variant and r['method']==method for r in rows),
                               'exact_zero_violations':sum(r['variant']==variant and r['method']==method and r['exact_zero_contract_violation'] for r in rows),
                               'qualified_nonzero_violations':sum(r['variant']==variant and r['method']==method and r['qualified_nonzero_witness'] for r in rows),
                               'oracle_qualification_failures':sum(r['variant']==variant and r['method']==method and not r['oracle_qualified'] for r in rows)} for method in ['matrix','cg','pcg']} for variant in ['original','repaired']}
    assert time.monotonic()-start<900
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'summary':summary,'curvatures':curvature,'rows':rows,'native_receipts':identities,
            'all_original_iterative_zero_classifications_predicted':all(r['original_prediction_matches_observed'] for r in rows if r['variant']=='original' and r['method']!='matrix'),
            'hashes':{p.name:sha(p) for p in [ROOT/'protocol.json',ROOT/'COHORT_COMPLETE.json',Path(__file__)]},
            'interpretation':'Exact zero-charge counterexamples need no Ewald oracle. Nonzero residuals are inferred for qualified nearly uniform plane modes, not formally interval-certified full residual vectors. Independent primitive-lattice checks include the registered finite real cutoff. Near-threshold microvolt tests and ideal vacuum electrode arrays do not establish production chemistry or MD impact.'}
    with (ROOT/'RESULTS.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(summary),flush=True)
    print(json.dumps({'curvatures':curvature,'all_original_zero_classifications_predicted':result['all_original_iterative_zero_classifications_predicted']}),flush=True)
    for r in rows:
        if r['exact_zero_contract_violation'] or r['qualified_nonzero_witness']:print(json.dumps({k:r[k] for k in ['name','rms_over_tolerance','oracle_qualified','charge_replication_relative_error']}),flush=True)

if __name__=='__main__':main()
