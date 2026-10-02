"""Static response analysis. Reads native outputs; never calls OpenMM."""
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
OLD=ROOT.parent/'openmm_official_reference_20261002_v2'
PLANAR=ROOT.parent/'openmm_planar_scaling_20261002_v1'
VOLT=1.602176634e-19*6.02214076e23/1000

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    started=time.monotonic()
    pro=json.loads((ROOT/'protocol.json').read_text())
    complete=json.loads((ROOT/'COHORT_COMPLETE.json').read_text())
    prior=json.loads((OLD/'RESULTS.json').read_text())
    c=prior['curvatures']['C-f1p0'];assert c['qualified']
    lam=c['matrix_curvature'];direct=c['direct_upper'];tol=pro['grid']['tolerance_kj_mol_e']
    assert complete['count']==36 and len(set(complete['jobs']))==36 and complete['charge_endpoints']==324
    for name in ['protocol.json','response.cpp','run.py']:assert sha(ROOT/name)==complete['hashes'][name]
    for variant,r in complete['binaries'].items():assert sha(ROOT/r['path'])==r['sha256']
    raw={};rows=[];receipts=[]
    for name in complete['jobs']:
        receipt=json.loads((ROOT/(name+'.json')).read_text());assert receipt['returncode']==0
        for suffix in ['stdout','stderr']:
            path=ROOT/(name+'.'+suffix);assert sha(path)==receipt[suffix]['sha256'] and path.stat().st_size==receipt[suffix]['bytes']
        sequence=[json.loads(line) for line in (ROOT/(name+'.stdout')).read_text().splitlines()]
        assert len(sequence)==9
        for point,r in enumerate(sequence):
            assert r['name']==name and r['point']==point and r['index']==pro['grid']['sequence_indices'][point]
            assert r['step_count']==0 and r['platform']=='Reference' and r['version']=='8.6.1'
            assert r['N']==len(r['charges_e'])==2*r['n']**2 and np.isfinite(r['charges_e']).all()
            assert r['half_potential_kj_mol_e']==pro['grid']['half_bias_kj_mol_e']+r['index']*r['increment_over_tol']*tol
            q=np.array(r['charges_e']);plane=r['n']**2
            negative=math.fsum(q[:plane])/plane;positive=math.fsum(q[plane:])/plane
            contrast=(positive-negative)/2
            uniform=max(float(np.max(abs(q[:plane]-negative))),float(np.max(abs(q[plane:]-positive))))
            uniform_limit=1e-14+1e-8*max(abs(negative),abs(positive))
            r.update(contrast_e=contrast,mean_negative_e=negative,mean_positive_e=positive,uniformity_max_e=uniform,
                     uniformity_limit_e=uniform_limit,oracle_uniformity_qualified=uniform<=uniform_limit,
                     matrix_rms_kj_mol_e=abs(lam*contrast-r['half_potential_kj_mol_e']),
                     direct_rms_kj_mol_e=abs(direct*contrast-r['half_potential_kj_mol_e']),
                     total_charge_e=math.fsum(q),max_charge_error_e=max(abs(q[:plane]+r['half_potential_kj_mol_e']/lam).max(),abs(q[plane:]-r['half_potential_kj_mol_e']/lam).max()))
        raw[name]=sequence;receipts.append({'name':name,'receipt_sha256':sha(ROOT/(name+'.json')),'stdout_sha256':receipt['stdout']['sha256']})
    cg_qualification=[]
    for n in pro['grid']['n']:
        for scale in pro['grid']['increment_over_tolerance']:
            name=f'n{n}-delta{scale}-original-cg-cold'
            for r in raw[name]:
                ideal=r['half_potential_kj_mol_e']/lam;direct_ideal=r['half_potential_kj_mol_e']/direct
                diff=abs(r['contrast_e']-ideal)/abs(ideal)
                direct_diff=abs(r['contrast_e']-direct_ideal)/abs(direct_ideal)
                cg_qualification.append({'name':name,'point':r['point'],'matrix_relative_error':diff,'direct_relative_error':direct_diff,
                                         'qualified':r['oracle_uniformity_qualified'] and diff<=1e-7 and direct_diff<=1e-4})
    all_cg=all(r['qualified'] for r in cg_qualification)
    summaries=[];exact_pairs=[]
    for name,sequence in raw.items():
        n=sequence[0]['n'];scale=sequence[0]['increment_over_tol'];mode=sequence[0]['mode']
        qualified=all_cg and all(r['oracle_uniformity_qualified'] for r in sequence)
        cold_name=name.rsplit('-',1)[0]+'-cold';cold=raw[cold_name]
        secants=[];history=[]
        for i,r in enumerate(sequence):
            row={k:v for k,v in r.items() if k!='charges_e'}
            row.update(oracle_qualified=qualified,qualified_residual_violation=qualified and r['matrix_rms_kj_mol_e']>1.01*tol,
                       rms_over_tol=r['matrix_rms_kj_mol_e']/tol,
                       warm_minus_cold_contrast_e=r['contrast_e']-cold[i]['contrast_e'],
                       relative_charge_error=r['max_charge_error_e']/(abs(r['half_potential_kj_mol_e'])/lam))
            if i:
                du=r['half_potential_kj_mol_e']-sequence[i-1]['half_potential_kj_mol_e']
                normalized=lam*(r['contrast_e']-sequence[i-1]['contrast_e'])/du
                envelope=2*tol/abs(du)
                secants.append(normalized)
                row.update(normalized_secant_susceptibility=normalized,
                           normalized_error_envelope_from_two_endpoint_tolerances=envelope,
                           secant_outside_tolerance_envelope=qualified and abs(normalized-1)>envelope+1e-5)
            rows.append(row)
        for i,j in itertools.combinations(range(9),2):
            x,y=sequence[i],sequence[j]
            dq=abs(x['contrast_e']-y['contrast_e'])
            if x['index']==y['index']:
                history.append({'points':[i,j],'contrast_gap_e':dq,'gap_over_two_tolerance_charge_radii':lam*dq/(2*tol)})
            same=all(struct.pack('>d',a)==struct.pack('>d',b) for a,b in zip(x['charges_e'],y['charges_e']))
            separation=abs(x['half_potential_kj_mol_e']-y['half_potential_kj_mol_e'])
            if same and separation>2*tol:
                exact_pairs.append({'name':name,'points':[i,j],'half_potential_separation':separation,
                                    'separation_over_two_tolerances':separation/(2*tol),
                                    'meaning':'Identical full charge words at two targets more than2tol apart: at least one endpoint violates projected RMS, regardless of the electrostatic operator. This does not identify which endpoint.'})
        selected=[r for r in rows if r['name']==name]
        summaries.append({'name':name,'n':n,'N':2*n*n,'increment_over_tolerance':scale,'mode':mode,
                          'oracle_qualified':qualified,'max_rms_over_tol':max(r['rms_over_tol'] for r in selected),
                          'qualified_residual_violations':sum(r['qualified_residual_violation'] for r in selected),
                          'max_absolute_charge_error_e':max(r['max_charge_error_e'] for r in selected),
                          'max_relative_charge_error':max(r['relative_charge_error'] for r in selected),
                          'max_abs_warm_cold_contrast_e':max(abs(r['warm_minus_cold_contrast_e']) for r in selected),
                          'normalized_secants':secants,
                          'secants_outside_two_endpoint_tolerance_envelope':sum(r.get('secant_outside_tolerance_envelope',False) for r in selected),
                          'repeated_target_history':history})
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'all_cg_cold_qualified':all_cg,'cg_qualification':cg_qualification,
            'curvature':c,'summaries':summaries,'rows':rows,'exact_two_endpoint_contradictions':exact_pairs,'native_receipts':receipts,
            'ideal_static_area_capacitance_F_per_m2':1.602176634e-19*1e18*VOLT/(2*lam*pro['fixture']['a_nm']**2),
            'counts':{'sequences':36,'endpoints':len(rows),'qualified_violations':sum(r['qualified_residual_violation'] for r in rows),
                      'exact_pair_contradictions':len(exact_pairs),'secants_outside_tolerance_envelope':sum(r.get('secant_outside_tolerance_envelope',False) for r in rows)},
            'hashes':{'protocol':sha(ROOT/'protocol.json'),'cohort':sha(ROOT/'COHORT_COMPLETE.json'),'analysis':sha(Path(__file__)),'prior_oracle_results':sha(OLD/'RESULTS.json')},
            'interpretation':'Nonzero residual and capacitance values are qualified uniform-mode inferences, not formal interval certificates. Exact identical-charge pair contradictions, if present, independently establish at least one false acceptance. Static ideal model at+/-1V with microvolt increments; no electrolyte, dynamics, production chemical capacitance, optimized CPU/GPU or speed claim.'}
    assert len(rows)==324 and time.monotonic()-started<900
    with (ROOT/'RESULTS.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result['counts']),flush=True)
    print('All CG cold qualification:',all_cg,flush=True)
    for r in summaries:
        print(json.dumps({k:v for k,v in r.items() if k!='repeated_target_history'}),flush=True)

if __name__=='__main__':main()
