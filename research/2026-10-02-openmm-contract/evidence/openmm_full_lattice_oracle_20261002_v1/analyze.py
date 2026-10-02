"""Full block-circulant direct Ewald readback of saved, nonuniform charges."""
import datetime as dt
import hashlib
import importlib.util
import itertools
import json
import math
from pathlib import Path
import time
import numpy as np

ROOT=Path(__file__).resolve().parent
RESPONSE=ROOT.parent/'openmm_static_response_20261002_v1'
E=1.602176634e-19;NA=6.02214076e23
C=1/(4*math.pi*(1e-6*8.8541878128e-12/(E*E*NA)))
A=.288;GAP=.288;WIDTH=.08;Z=4.;ALPHA=6.;CUT=.4

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def blocks(n,aliases,zbound):
    freq=np.fft.fftfreq(n)
    diagonal=np.zeros((n,n));cross=np.zeros((n,n))
    for mx,my in itertools.product(range(-aliases,aliases+1),repeat=2):
        kxy=(2*math.pi/A)**2*((freq[:,None]+mx)**2+(freq[None,:]+my)**2)
        for iz in range(zbound+1):
            kz=2*math.pi*iz/Z;k2=kxy+kz*kz
            weight=np.exp(-k2/(4*ALPHA**2))/np.where(k2==0,1,k2)
            if iz==0:weight=np.where(k2==0,0,weight)
            else:weight*=2
            diagonal+=weight;cross+=weight*math.cos(kz*GAP)
    factor=4*math.pi/(A*A*Z)
    diagonal*=factor;cross*=factor
    eta=1/(math.sqrt(2)*WIDTH)
    diagonal+=math.sqrt(2/math.pi)/WIDTH-2*ALPHA/math.sqrt(math.pi)
    span=math.ceil(CUT/A)+1
    for ix,iy,iz in itertools.product(range(-span,span+1),range(-span,span+1),range(-1,2)):
        angle=2*math.pi*(ix*freq[:,None]+iy*freq[None,:])
        radius=math.sqrt((ix*A)**2+(iy*A)**2+(iz*Z)**2)
        if 0<radius<CUT:diagonal+=(math.erfc(ALPHA*radius)-math.erfc(eta*radius))/radius*np.cos(angle)
        radius=math.sqrt((ix*A)**2+(iy*A)**2+(iz*Z+GAP)**2)
        if radius<CUT:cross+=(math.erfc(ALPHA*radius)-math.erfc(eta*radius))/radius*np.cos(angle)
    return C*diagonal,C*cross

def apply(q,n,d,c):
    q=np.asarray(q).reshape(2,n,n)
    q0,q1=np.fft.fft2(q[0]),np.fft.fft2(q[1])
    return np.concatenate([np.fft.ifft2(d*q0+c*q1).real.ravel(),np.fft.ifft2(c*q0+d*q1).real.ravel()])

def explicit_dense_phase_sum(q,n):
    """Separate Cartesian phase sum, not the folded Fourier-block helper."""
    positions=np.array([[(i+.5)*A,(j+.5)*A,2+(plane-.5)*GAP] for plane in range(2) for i in range(n) for j in range(n)])
    box=np.array([n*A,n*A,Z]);volume=float(np.prod(box))
    delta=positions[:,None,:]-positions[None,:,:]
    delta-=box*np.rint(delta/box)
    radius=np.sqrt(np.sum(delta*delta,axis=2));real=np.zeros(radius.shape)
    eta=1/(math.sqrt(2)*WIDTH)
    for i in range(len(q)):
        for j in range(len(q)):
            r=radius[i,j]
            if i==j:real[i,j]=math.sqrt(2/math.pi)/WIDTH-2*ALPHA/math.sqrt(math.pi)
            elif r<CUT:real[i,j]=(math.erfc(ALPHA*r)-math.erfc(eta*r))/r
    waves=np.array([h for h in itertools.product(range(-4*n,4*n+1),range(-4*n,4*n+1),range(-64,65)) if h!=(0,0,0)],dtype=float)
    k=2*math.pi*waves/box;k2=np.sum(k*k,axis=1)
    weights=4*math.pi/volume*np.exp(-k2/(4*ALPHA**2))/k2
    phase=positions@k.T;cos=np.cos(phase);sin=np.sin(phase)
    result=real@q+cos@(weights*(q@cos))+sin@(weights*(q@sin))
    return C*result

def main():
    start=time.monotonic()
    protocol=json.loads((ROOT/'protocol.json').read_text())
    previous=json.loads((RESPONSE/'RESULTS.json').read_text())
    complete=json.loads((RESPONSE/'COHORT_COMPLETE.json').read_text())
    assert complete['count']==36
    direct_reference=previous['curvature']['direct_upper'];matrix=previous['curvature']['matrix_curvature']
    coefficients={};qualification=[]
    for n in [4,32,64,128]:
        low=blocks(n,3,48);high=blocks(n,4,64)
        norm=max(float(np.max(abs(high[0]+high[1]))),float(np.max(abs(high[0]-high[1]))))
        diff=max(float(np.max(abs((high[0]+high[1])-(low[0]+low[1])))),float(np.max(abs((high[0]-high[1])-(low[0]-low[1])))))
        lam=float(high[0][0,0]-high[1][0,0])
        row={'n':n,'operator_relative_cutoff_difference':diff/norm,'operator_norm_upper_numerical':norm,
             'uniform_mode_curvature':lam,'prior_direct_relative_difference':abs(lam-direct_reference)/abs(direct_reference),
             'native_matrix_relative_difference':abs(lam-matrix)/abs(matrix)}
        row['qualified']=row['operator_relative_cutoff_difference']<=1e-10 and row['prior_direct_relative_difference']<=1e-10 and row['native_matrix_relative_difference']<=1e-4
        coefficients[n]=high;qualification.append(row)
        print(json.dumps({'operator_qualification':row}),flush=True)
        assert time.monotonic()-start<1800
    dense_checks=[]
    rng=np.random.default_rng(20261002)
    for index in range(2):
        q=rng.normal(size=32)*(.001 if index==0 else .05);q-=np.mean(q)
        folded=apply(q,4,*coefficients[4]);explicit=explicit_dense_phase_sum(q,4)
        relative=float(np.max(abs(folded-explicit)))/max(1,float(np.max(abs(explicit))))
        dense_checks.append({'pattern':index,'seed':20261002,'relative_max_difference':relative,'qualified':relative<=1e-10})
    qualified=all(r['qualified'] for r in qualification+dense_checks)
    assert qualified,'Full operator must qualify before endpoint interpretation'
    rows=[];raw={}
    tolerance=protocol['fixed_residual_tolerance_kj_mol_e']
    for name in complete['jobs']:
        p=RESPONSE/(name+'.stdout');receipt=json.loads((RESPONSE/(name+'.json')).read_text())
        assert receipt['returncode']==0 and sha(p)==receipt['stdout']['sha256']
        sequence=[json.loads(line) for line in p.read_text().splitlines()];assert len(sequence)==9
        raw[name]=sequence
        for r in sequence:
            n=r['n'];phi=apply(r['charges_e'],n,*coefficients[n]);u=r['half_potential_kj_mol_e']
            gradient=phi-np.concatenate([np.full(n*n,-u),np.full(n*n,u)])
            gradient-=math.fsum(gradient)/len(gradient)
            rms=float(np.linalg.norm(gradient)/math.sqrt(len(gradient)))
            verdict='passes_direct_model' if rms<=tolerance else ('violates_direct_model' if rms>1.01*tolerance else 'borderline')
            rows.append({'name':name,'point':r['point'],'N':r['N'],'mode':r['mode'],'method':r['method'],
                         'full_direct_projected_rms_kj_mol_e':rms,'rms_over_tolerance':rms/tolerance,
                         'full_direct_projected_max_kj_mol_e':float(np.max(abs(gradient))),
                         'verdict':verdict,'saved_stdout_sha256':receipt['stdout']['sha256']})
    spec=importlib.util.spec_from_file_location('exact_contracts',ROOT.parent/'openmm_contract_artifact_20261002_v1/contracts.py')
    checker=importlib.util.module_from_spec(spec);spec.loader.exec_module(checker)
    pairs=[]
    for candidate in previous['exact_two_endpoint_contradictions']:
        name=candidate['name'];i,j=candidate['points'];a,b=raw[name][i],raw[name][j];plane=a['n']**2
        va=[-a['half_potential_kj_mol_e']]*plane+[a['half_potential_kj_mol_e']]*plane
        vb=[-b['half_potential_kj_mol_e']]*plane+[b['half_potential_kj_mol_e']]*plane
        verdict=checker.identical_charge_pair_witness(a['charges_e'],b['charges_e'],va,vb,tolerance)
        assert verdict['verdict']=='proven_inconsistent_pair'
        pairs.append({'name':name,'points':[i,j],'exact_check':verdict,
                      'separation_exceeds_two_tolerances_by_at_least_1_percent':verdict['separation_over_two_tolerances_squared']>=1.01**2})
    summaries=[]
    for name in complete['jobs']:
        selected=[r for r in rows if r['name']==name]
        summaries.append({'name':name,'max_full_direct_rms_over_tolerance':max(r['rms_over_tolerance'] for r in selected),
                          'pass':sum(r['verdict']=='passes_direct_model' for r in selected),
                          'violation':sum(r['verdict']=='violates_direct_model' for r in selected),
                          'borderline':sum(r['verdict']=='borderline' for r in selected)})
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'operator_qualification':qualification,'dense_phase_checks':dense_checks,
            'all_operator_qualification_passed':qualified,'rows':rows,'summaries':summaries,'exact_pair_checks':pairs,
            'counts':{'endpoints':len(rows),'direct_pass':sum(r['verdict']=='passes_direct_model' for r in rows),
                      'direct_violation':sum(r['verdict']=='violates_direct_model' for r in rows),'borderline':sum(r['verdict']=='borderline' for r in rows),
                      'exact_pairs_reconciled':len(pairs),'exact_pairs_at_least_1percent_beyond_boundary':sum(r['separation_exceeds_two_tolerances_by_at_least_1_percent'] for r in pairs),
                      'old_uniformity_unqualified_sequences':sum(not r['oracle_qualified'] for r in previous['summaries'])},
            'hashes':{'protocol':sha(ROOT/'protocol.json'),'analysis':sha(Path(__file__)),'native_cohort':sha(RESPONSE/'COHORT_COMPLETE.json'),
                      'preserved_uniform_analysis':sha(RESPONSE/'RESULTS.json'),'exact_checker':sha(ROOT.parent/'openmm_contract_artifact_20261002_v1/contracts.py')},
            'limitations':'Full direct-Ewald model, not an interval certificate for native PME. All old uniformity qualification failures retained. Exact pair checks are one-sided and overlapping pairs are not independent experiments. No new solver execution or MD.'}
    assert len(rows)==324 and time.monotonic()-start<1800
    with (ROOT/'RESULTS.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result['counts']),flush=True)
    for s in summaries:print(json.dumps(s),flush=True)

if __name__=='__main__':main()
