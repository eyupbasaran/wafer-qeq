"""Full prospective and exposed factorial; all classifications remain visible."""
import collections
import datetime as dt
import hashlib
import importlib.util
import itertools
import json
import math
from pathlib import Path
import struct
R=Path(__file__).resolve().parent;W=R.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(folder,name):
    receipt=json.loads((folder/(name+'.json')).read_text());p=folder/(name+'.stdout')
    assert receipt['returncode']==0 and sha(p)==receipt['stdout']['sha256']
    return [json.loads(line) for line in p.read_text().splitlines()]
def main():
    pro=json.loads((R/'protocol.json').read_text());complete=json.loads((R/'COHORT_COMPLETE.json').read_text())
    assert len(complete['jobs'])==10 and json.loads((R/'QUALIFICATION.json').read_text())['all_passed']
    native=W/'openmm_native_residual_readback_20261002_v1';official=W/'openmm_official_response_challenge_20261002_v1'
    spec=importlib.util.spec_from_file_location('exact_contract',W/'openmm_contract_artifact_20261002_v1/contracts.py')
    EX=importlib.util.module_from_spec(spec);spec.loader.exec_module(EX)
    fixtures=[(c['name'],c['bias_volts'],c['gauge_volts'],True) for c in pro['new_fixtures']]
    fixtures += [('unequal-pos',1,0,False),('unequal-neg-gauge',-1,10,False)]
    data={};rows=[];summaries=[];pairs=[];cold_controls=[];gauge_pairs=[]
    for fixture,sign,gauge,is_new in fixtures:
        for method in pro['methods']:
            for mode in pro['modes']:
                name=f'{fixture}-{method}-{mode}'
                charges=read(R if is_new else official,name)
                readname='readback-'+name if is_new else 'official-'+name
                if readname=='official-unequal-neg-gauge-cg-warm':readname+='-readback-recovery-v1'
                gradients=read(R if is_new else native,readname)
                assert len(charges)==len(gradients)==9
                data[name]=charges
                group=[]
                for q,g in zip(charges,gradients):
                    assert q['point']==g['point'] and q['N']==32768 and len(q['charges_e'])==len(g['gradient'])==32768
                    assert q['target_low_kj_mol_e']==g['low'] and q['target_high_kj_mol_e']==g['high']
                    assert q['step_count']==g['solver_calls']==g['integration_steps']==0 and g['charges_bitwise_unchanged']
                    assert g['factor']==q['width_factor']==1.01 and g['n']==128
                    assert all(math.isfinite(x) for x in q['charges_e']+g['gradient'])
                    mean=math.fsum(g['gradient'])/32768;rms=math.sqrt(math.fsum((v-mean)**2 for v in g['gradient'])/32768)
                    ratio=rms/1e-4;verdict='passes_native_pme' if ratio<=1 else 'violates_native_pme' if ratio>1.01 else 'borderline'
                    row={'name':name,'fixture':fixture,'bias_volts':sign,'gauge_volts':gauge,'new_endpoint':is_new,
                        'method':method,'mode':mode,'point':q['point'],'native_rms':rms,'rms_over_tolerance':ratio,
                        'verdict':verdict,'charge_sum_e':math.fsum(q['charges_e'])}
                    rows.append(row);group.append(row)
                summaries.append({'name':name,'new_endpoints':is_new,'pass':sum(r['verdict']=='passes_native_pme' for r in group),
                    'violation':sum(r['verdict']=='violates_native_pme' for r in group),'borderline':sum(r['verdict']=='borderline' for r in group),
                    'max_rms_over_tolerance':max(r['rms_over_tolerance'] for r in group)})
                if is_new:
                    for i,j in itertools.combinations(range(9),2):
                        a,b=charges[i],charges[j]
                        if struct.pack('<32768d',*a['charges_e'])!=struct.pack('<32768d',*b['charges_e']):continue
                        va=[a['target_low_kj_mol_e']]*16384+[a['target_high_kj_mol_e']]*16384
                        vb=[b['target_low_kj_mol_e']]*16384+[b['target_high_kj_mol_e']]*16384
                        witness=EX.identical_charge_pair_witness(a['charges_e'],b['charges_e'],va,vb,1e-4)
                        if witness['verdict']=='proven_inconsistent_pair':pairs.append({'name':name,'points':[i,j],'exact':witness,
                            'robust_1percent_margin':witness['separation_over_two_tolerances_squared']>=1.01**2})
        for a,b in zip(data[fixture+'-cg-cold'],data[fixture+'-pcg-cold']):
            error=max(abs(x-y)/max(1.,abs(x),abs(y)) for x,y in zip(a['charges_e'],b['charges_e']))
            cold_controls.append({'fixture':fixture,'point':a['point'],'new_endpoints':is_new,'scaled_max_charge_difference':error,'passed':error<=1e-7})
    for sign,left,right in [(1,'unequal-pos','unequal-pos-gauge'),(-1,'unequal-neg','unequal-neg-gauge')]:
        for method in pro['methods']:
            for mode in pro['modes']:
                for a,b in zip(data[f'{left}-{method}-{mode}'],data[f'{right}-{method}-{mode}']):
                    assert a['point']==b['point'] and a['index']==b['index'] and a['half_potential_kj_mol_e']==b['half_potential_kj_mol_e']
                    dq=[x-y for x,y in zip(a['charges_e'],b['charges_e'])]
                    gauge_pairs.append({'bias_volts':sign,'method':method,'mode':mode,'point':a['point'],
                        'max_abs_charge_difference_e':max(map(abs,dq)),'rms_charge_difference_e':math.sqrt(math.fsum(v*v for v in dq)/32768),
                        'scope':'Descriptive common-target-shift comparison; no new physical-materiality threshold.'})
    assert len(rows)==144 and sum(r['new_endpoint'] for r in rows)==72
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'new_endpoint_counts':dict(collections.Counter(r['verdict'] for r in rows if r['new_endpoint'])),
        'exposed_comparator_counts':dict(collections.Counter(r['verdict'] for r in rows if not r['new_endpoint'])),
        'rows':rows,'summaries':summaries,'cold_controls':cold_controls,'all_cold_controls_passed':all(r['passed'] for r in cold_controls),
        'gauge_pairs':gauge_pairs,'new_exact_pairs':pairs,'new_robust_pair_count':sum(p['robust_1percent_margin'] for p in pairs),
        'hashes':{'analysis':sha(Path(__file__)),'protocol':sha(R/'protocol.json'),'cohort':sha(R/'COHORT_COMPLETE.json')},
        'limits':'Four corners include two exposed earlier corners and two prospective corners. Same host and operator, zero MD. No repaired arm or production platform. Repeated endpoints are not independent chemical trials. Bias reversal with the same index convention is not a mirror of the entire warm history.'}
    with (R/'RESULTS.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in ['rows','summaries','cold_controls','gauge_pairs','new_exact_pairs','hashes']}))
    for s in summaries:print(json.dumps(s))
if __name__=='__main__':main()
