"""Independent unequal-width full Ewald readback and exact pair checks."""
import datetime as dt
import hashlib
import importlib.util
import itertools
import json
import math
from pathlib import Path
import struct
import time
import numpy as np

ROOT=Path(__file__).resolve().parent;W=ROOT.parent
spec=importlib.util.spec_from_file_location('exact_contracts',W/'openmm_contract_artifact_20261002_v1/contracts.py')
EX=importlib.util.module_from_spec(spec);spec.loader.exec_module(EX)
E=1.602176634e-19;NA=6.02214076e23
C=1/(4*math.pi*(1e-6*8.8541878128e-12/(E*E*NA)))
A=.288;GAP=.288;Z=4.;ALPHA=6.;CUT=.4

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def blocks(n,factor,aliases,zbound):
    freq=np.fft.fftfreq(n);diag=np.zeros((n,n));cross=np.zeros((n,n))
    widths=[.08,.08*factor]
    for mx,my in itertools.product(range(-aliases,aliases+1),repeat=2):
        kxy=(2*math.pi/A)**2*((freq[:,None]+mx)**2+(freq[None,:]+my)**2)
        for iz in range(zbound+1):
            kz=2*math.pi*iz/Z;k2=kxy+kz*kz
            weight=np.exp(-k2/(4*ALPHA**2))/np.where(k2==0,1,k2)
            weight=np.where(k2==0,0,weight) if iz==0 else 2*weight
            diag+=weight;cross+=weight*math.cos(kz*GAP)
    diag*=4*math.pi/(A*A*Z);cross*=4*math.pi/(A*A*Z)
    diagonals=[diag+math.sqrt(2/math.pi)/w-2*ALPHA/math.sqrt(math.pi) for w in widths]
    etac=1/math.sqrt(sum(w*w for w in widths));span=math.ceil(CUT/A)+1
    for ix,iy,iz in itertools.product(range(-span,span+1),range(-span,span+1),range(-1,2)):
        cosine=np.cos(2*math.pi*(ix*freq[:,None]+iy*freq[None,:]))
        r=math.sqrt((ix*A)**2+(iy*A)**2+(iz*Z)**2)
        if 0<r<CUT:
            for i,w in enumerate(widths):
                diagonals[i]+=(math.erfc(ALPHA*r)-math.erfc(r/(math.sqrt(2)*w)))/r*cosine
        r=math.sqrt((ix*A)**2+(iy*A)**2+(iz*Z+GAP)**2)
        if r<CUT:cross+=(math.erfc(ALPHA*r)-math.erfc(etac*r))/r*cosine
    return C*diagonals[0],C*diagonals[1],C*cross

def normop(values):
    d0,d1,c=values;mean=(d0+d1)/2;rad=np.sqrt(((d0-d1)/2)**2+c*c)
    return max(float(np.max(abs(mean+rad))),float(np.max(abs(mean-rad))))

def apply(q,n,b):
    d0,d1,c=b;q=np.asarray(q).reshape(2,n,n)
    a,z=np.fft.fft2(q[0]),np.fft.fft2(q[1])
    return np.concatenate([np.fft.ifft2(d0*a+c*z).real.ravel(),np.fft.ifft2(c*a+d1*z).real.ravel()])

def dense(q,factor):
    n=4;positions=np.array([[(i+.5)*A,(j+.5)*A,2+(plane-.5)*GAP] for plane in range(2) for i in range(n) for j in range(n)])
    widths=np.array([.08]*16+[.08*factor]*16);box=np.array([n*A,n*A,Z])
    dr=positions[:,None,:]-positions[None,:,:];dr-=box*np.rint(dr/box)
    distances=np.sqrt(np.sum(dr*dr,axis=2));real=np.zeros((32,32))
    for i,j in itertools.product(range(32),repeat=2):
        r=distances[i,j]
        if i==j:real[i,j]=math.sqrt(2/math.pi)/widths[i]-2*ALPHA/math.sqrt(math.pi)
        elif r<CUT:real[i,j]=(math.erfc(ALPHA*r)-math.erfc(r/math.sqrt(widths[i]**2+widths[j]**2)))/r
    h=np.array([h for h in itertools.product(range(-16,17),range(-16,17),range(-64,65)) if h!=(0,0,0)],dtype=float)
    k=2*math.pi*h/box;k2=np.sum(k*k,axis=1)
    weights=4*math.pi/float(np.prod(box))*np.exp(-k2/(4*ALPHA**2))/k2
    phase=positions@k.T;co=np.cos(phase);si=np.sin(phase)
    return C*(real@q+co@(weights*(q@co))+si@(weights*(q@si)))

def read(name):
    p=ROOT/(name+'.stdout');receipt=json.loads((ROOT/(name+'.json')).read_text())
    assert receipt['returncode']==0 and sha(p)==receipt['stdout']['sha256']
    return [json.loads(line) for line in p.read_text().splitlines()]

def main():
    started=time.monotonic();pro=json.loads((ROOT/'protocol.json').read_text())
    complete=json.loads((ROOT/'COHORT_COMPLETE.json').read_text());assert len(complete['jobs'])==15
    tolerance=pro['tolerance_kj_mol_e'];qualification=[];coefficients={}
    rng=np.random.default_rng(20261002)
    for factor in [1.,1.01]:
        for n in [4,128]:
            lo=blocks(n,factor,3,48);hi=blocks(n,factor,4,64)
            relative=normop([a-b for a,b in zip(hi,lo)])/normop(hi)
            qualification.append({'test':'operator_cutoffs','factor':factor,'n':n,'relative':relative,'passed':relative<=1e-10})
            coefficients[n,factor]=hi
        for test in range(2):
            q=rng.normal(size=32)*(.001 if test==0 else .05);q-=np.mean(q)
            folded=apply(q,4,coefficients[4,factor]);explicit=dense(q,factor)
            relative=float(np.max(abs(folded-explicit)))/max(1,float(np.max(abs(explicit))))
            qualification.append({'test':'explicit_cartesian_phase_sum','factor':factor,'pattern':test,'relative':relative,'passed':relative<=1e-10})
        assert time.monotonic()-started<600
    curvatures={}
    for fixture in pro['fixtures']:
        r=read(fixture['name']+'-matrix')[0];q=np.asarray(r['charges_e'])
        amplitude=(float(np.mean(q[16:]))-float(np.mean(q[:16])))/2
        native=(r['target_high_kj_mol_e']-r['target_low_kj_mol_e'])/(2*amplitude)
        d0,d1,c=coefficients[4,fixture['width_factor']]
        direct=float((d0[0,0]+d1[0,0]-2*c[0,0])/2)
        relative=abs(native-direct)/abs(native)
        qualification.append({'test':'matrix_curvature','fixture':fixture['name'],'native':native,'direct':direct,'relative':relative,'passed':relative<=1e-4})
        curvatures[fixture['name']]=native
    qualified=all(r['passed'] for r in qualification)
    assert qualified,'No endpoint interpretation before frozen independent qualification'
    rows=[];pairs=[];summaries=[];raw={};controls=[]
    for fixture in pro['fixtures']:
        for method in pro['methods']:
            for mode in pro['modes']:
                name=fixture['name']+'-'+method+'-'+mode
                sequence=read(name);raw[name]=sequence;assert len(sequence)==9
                n=sequence[0]['n'];half=n*n
                words=[b''.join(struct.pack('>d',v) for v in r['charges_e']) for r in sequence]
                for r in sequence:
                    q=np.asarray(r['charges_e']);b=coefficients[n,fixture['width_factor']]
                    target=np.concatenate([np.full(half,r['target_low_kj_mol_e']),np.full(half,r['target_high_kj_mol_e'])])
                    gradient=apply(q,n,b)-target;gradient-=math.fsum(gradient)/len(gradient)
                    rms=float(np.linalg.norm(gradient)/math.sqrt(len(q)))
                    m0,m1=float(np.mean(q[:half])),float(np.mean(q[half:]))
                    uniformity=max(float(np.max(abs(q[:half]-m0))),float(np.max(abs(q[half:]-m1))))
                    uniform=uniformity<=1e-14+1e-8*max(abs(m0),abs(m1))
                    verdict='passes_direct_model' if rms<=tolerance else ('violates_direct_model' if rms>1.01*tolerance else 'borderline')
                    rows.append({'name':name,'point':r['point'],'full_direct_rms_over_tolerance':rms/tolerance,'verdict':verdict,
                                 'uniform_mode_qualified':uniform,'charge_amplitude_e':(m1-m0)/2,'max_nonuniformity_e':uniformity})
                for i,j in itertools.combinations(range(9),2):
                    if words[i]!=words[j]:continue
                    a,b=sequence[i],sequence[j]
                    va=[a['target_low_kj_mol_e']]*half+[a['target_high_kj_mol_e']]*half
                    vb=[b['target_low_kj_mol_e']]*half+[b['target_high_kj_mol_e']]*half
                    witness=EX.identical_charge_pair_witness(a['charges_e'],b['charges_e'],va,vb,tolerance)
                    if witness['verdict']=='proven_inconsistent_pair':
                        pairs.append({'name':name,'points':[i,j],'exact':witness,'robust_1percent_margin':witness['separation_over_two_tolerances_squared']>=1.01**2})
                selected=[r for r in rows if r['name']==name]
                slopes=[]
                for a,b,ra,rb in zip(sequence,sequence[1:],selected,selected[1:]):
                    delta=(b['target_high_kj_mol_e']-b['target_low_kj_mol_e']-a['target_high_kj_mol_e']+a['target_low_kj_mol_e'])/2
                    slope=curvatures[fixture['name']]*(rb['charge_amplitude_e']-ra['charge_amplitude_e'])/delta
                    slopes.append({'slope':slope,'allowed_error':2*tolerance/abs(delta),'uniform_qualified':ra['uniform_mode_qualified'] and rb['uniform_mode_qualified'],
                                   'outside_envelope':abs(slope-1)>2*tolerance/abs(delta)+1e-6})
                summaries.append({'name':name,'direct_pass':sum(r['verdict']=='passes_direct_model' for r in selected),
                                  'direct_violation':sum(r['verdict']=='violates_direct_model' for r in selected),
                                  'max_rms_over_tolerance':max(r['full_direct_rms_over_tolerance'] for r in selected),
                                  'uniformly_qualified_points':sum(r['uniform_mode_qualified'] for r in selected),'normalized_secants':slopes,
                                  'robust_exact_pairs':sum(p['name']==name and p['robust_1percent_margin'] for p in pairs)})
        for point in range(9):
            a=np.asarray(raw[fixture['name']+'-pcg-cold'][point]['charges_e'])
            b=np.asarray(raw[fixture['name']+'-cg-cold'][point]['charges_e'])
            error=float(np.max(abs(a-b)))/max(1,float(np.max(abs(b))))
            controls.append({'fixture':fixture['name'],'point':point,'scaled_charge_difference':error,'passed':error<=1e-7})
    assert len(rows)==108 and time.monotonic()-started<600
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'qualification':qualification,'all_oracle_qualification_passed':qualified,
            'cold_controls':controls,'all_cold_controls_agree':all(c['passed'] for c in controls),'rows':rows,'summaries':summaries,'exact_pairs':pairs,
            'counts':{'endpoints':len(rows),'direct_pass':sum(r['verdict']=='passes_direct_model' for r in rows),
                      'direct_violation':sum(r['verdict']=='violates_direct_model' for r in rows),'borderline':sum(r['verdict']=='borderline' for r in rows),
                      'robust_exact_pairs':sum(p['robust_1percent_margin'] for p in pairs)},
            'hashes':{'protocol':sha(ROOT/'protocol.json'),'worker':sha(ROOT/'worker.py'),'analysis':sha(Path(__file__)),
                      'native_cohort':sha(ROOT/'COHORT_COMPLETE.json'),'exact_checker':sha(W/'openmm_contract_artifact_20261002_v1/contracts.py')},
            'limits':'All Reference-only and same host. Exact pairs overlap and are one-sided; direct Ewald is not an interval certificate of native PME. Two parameter challenges are not independent chemistry. No MD, optimized CPU/GPU, force or energy response studied.'}
    with (ROOT/'RESULTS.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result['counts']),flush=True)
    for s in summaries:print(json.dumps(s),flush=True)

if __name__=='__main__':main()
