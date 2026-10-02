"""Read all prospective endpoints, recompute RMS, compare matched Matrix solves."""
import collections
import datetime as dt
import hashlib
import importlib.util
import itertools
import json
import math
from pathlib import Path
import struct
import time
ROOT=Path(__file__).resolve().parent;W=ROOT.parent
spec=importlib.util.spec_from_file_location('exact_witness',W/'openmm_contract_artifact_20261002_v1/contracts.py')
EX=importlib.util.module_from_spec(spec);spec.loader.exec_module(EX)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(name):
    p=ROOT/(name+'.stdout');r=json.loads((ROOT/(name+'.json')).read_text())
    assert r['returncode']==0 and sha(p)==r['stdout']['sha256']
    return [json.loads(line) for line in p.read_text().splitlines()]
def main():
    started=time.monotonic();pro=json.loads((ROOT/'protocol.json').read_text());complete=json.loads((ROOT/'COHORT_COMPLETE.json').read_text())
    assert json.loads((ROOT/'QUALIFICATION.json').read_text())['all_passed']
    assert len(complete['jobs'])==32
    data={name:read(name) for name in complete['jobs']};rows=[];pairs=[];comparisons=[];secants=[]
    for name,records in data.items():
        assert len(records)==9
        for r in records:
            assert r['step_count']==r['step_attempts']==0 and r['readback_preserved_charge_words'] and r['fixed_charges_unchanged']
            assert len(r['gradient'])==len(r['electrode_ids'])==len(r['targets'])==300 and len(r['charges_e'])==966
            values=r['gradient'];mean=math.fsum(values)/300
            rms=math.sqrt(math.fsum((v-mean)**2 for v in values)/300);ratio=rms/1e-4
            verdict='passes_native_pme' if ratio<=1 else 'violates_native_pme' if ratio>1.01 else 'borderline'
            rows.append({'name':name,'point':r['point'],'native_rms':rms,'rms_over_tolerance':ratio,'verdict':verdict,
                         'source_order_rms_difference':abs(r['native_rms']-rms),'electrode_charge_sum_e':math.fsum(r['charges_e'][i] for i in r['electrode_ids'])})
        for i,j in itertools.combinations(range(9),2):
            a,b=records[i],records[j]
            qa=[a['charges_e'][k] for k in a['electrode_ids']];qb=[b['charges_e'][k] for k in b['electrode_ids']]
            if struct.pack('<300d',*qa)!=struct.pack('<300d',*qb):continue
            witness=EX.identical_charge_pair_witness(qa,qb,a['targets'],b['targets'],1e-4)
            if witness['verdict']=='proven_inconsistent_pair':pairs.append({'name':name,'points':[i,j],'exact':witness,
                'robust_1percent_margin':witness['separation_over_two_tolerances_squared']>=1.01**2})
    for fixture in pro['fixtures']:
        for scale in pro['grid']['half_increment_over_tolerance']:
            for mode in pro['grid']['modes']:
                refname=f'{fixture}-delta{scale}-original-matrix-{mode}';ref=data[refname]
                for arm in pro['grid']['arms']:
                    name=f'{fixture}-delta{scale}-{arm}-{mode}';records=data[name]
                    for r,m in zip(records,ref):
                        assert r['targets']==m['targets'] and r['electrode_ids']==m['electrode_ids']
                        delta=[r['charges_e'][k]-m['charges_e'][k] for k in r['electrode_ids']]
                        comparisons.append({'name':name,'point':r['point'],'matrix_max_abs_charge_difference_e':max(map(abs,delta)),
                            'matrix_rms_charge_difference_e':math.sqrt(math.fsum(v*v for v in delta)/300),
                            'matrix_reference_qualified':next(v['native_rms'] for v in rows if v['name']==refname and v['point']==m['point'])<=1e-7})
                    for point,(a,b,ma,mb) in enumerate(zip(records,records[1:],ref,ref[1:])):
                        high=[i for i,v in zip(a['electrode_ids'],a['targets']) if v==a['target_high']]
                        change=math.fsum(b['charges_e'][i]-a['charges_e'][i] for i in high)
                        reference_change=math.fsum(mb['charges_e'][i]-ma['charges_e'][i] for i in high)
                        qualified=all(v['native_rms']<=1e-7 for v in rows if v['name']==refname and v['point'] in [ma['point'],mb['point']])
                        secants.append({'name':name,'step':point,'matrix_charge_increment_e':reference_change,
                            'charge_increment_e':change,'ratio_to_matrix':change/reference_change if reference_change and qualified else None,
                            'matrix_reference_qualified':qualified,
                            'scope':'Numerical static electrode response; not a thermodynamic capacitance or a proof from this ratio alone.'})
    summaries=[]
    for name in complete['jobs']:
        group=[r for r in rows if r['name']==name];errors=[r for r in comparisons if r['name']==name];slopes=[r['ratio_to_matrix'] for r in secants if r['name']==name]
        summaries.append({'name':name,'pass':sum(r['verdict']=='passes_native_pme' for r in group),'violation':sum(r['verdict']=='violates_native_pme' for r in group),
            'borderline':sum(r['verdict']=='borderline' for r in group),'max_rms_over_tolerance':max(r['rms_over_tolerance'] for r in group),
            'max_matrix_charge_difference_e':max(r['matrix_max_abs_charge_difference_e'] for r in errors),
            'min_secant_ratio_to_matrix':min((v for v in slopes if v is not None),default=None),'max_secant_ratio_to_matrix':max((v for v in slopes if v is not None),default=None)})
    assert len(rows)==288 and time.monotonic()-started<300
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'counts':dict(collections.Counter(r['verdict'] for r in rows)),
        'rows':rows,'matrix_comparisons':comparisons,'secants':secants,'summaries':summaries,'exact_pairs':pairs,
        'robust_exact_pair_count':sum(p['robust_1percent_margin'] for p in pairs),
        'all_matrix_sequence_residuals_qualified':all(r['native_rms']<=1e-7 for r in rows if '-original-matrix-' in r['name']),
        'hashes':{'analysis':sha(Path(__file__)),'protocol':sha(ROOT/'protocol.json'),'cohort':sha(ROOT/'COHORT_COMPLETE.json')},
        'limits':'Source-built Reference on a single existing static snapshot with two parameter settings. Same-engine direct Matrix and same-engine fresh derivative evaluation are complementary controls, not independent chemistry, MD, independent operator or official-wheel reproduction. No physical materiality threshold is invented.'}
    with (ROOT/'RESULTS.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in ['rows','matrix_comparisons','secants','summaries','exact_pairs','hashes']}))
    for r in summaries:print(json.dumps(r))
if __name__=='__main__':main()
