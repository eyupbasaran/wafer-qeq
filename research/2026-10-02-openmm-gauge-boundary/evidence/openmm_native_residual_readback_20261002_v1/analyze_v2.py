"""Reconcile complete saved-vector native readback without rerunning a solver."""
import collections
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
import struct
import time

ROOT=Path(__file__).resolve().parent;W=ROOT.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    started=time.monotonic();cohort=json.loads((ROOT/'COHORT_COMPLETE.json').read_text())
    qualification=json.loads((ROOT/'QUALIFICATION.json').read_text());assert qualification['all_passed']
    items=json.loads((ROOT/'INPUTS.json').read_text());assert sha(ROOT/'INPUTS.json')==cohort['inputs_sha256']
    old=json.loads((W/'openmm_full_lattice_oracle_20261002_v1/RESULTS.json').read_text())
    official=json.loads((W/'openmm_official_response_challenge_20261002_v1/RESULTS.json').read_text())
    direct={('native-'+r['name'],r['point']):(r['rms_over_tolerance'],r['verdict']) for r in old['rows']}
    direct.update({('official-'+r['name'],r['point']):(r['full_direct_rms_over_tolerance'],r['verdict']) for r in official['rows']})
    rows=[];max_reduction_disagreement=0.;max_neutrality=0.;native_count=0;official_count=0
    for item in items:
        name=item['name'];readname=name+'-readback-recovery-v1' if name=='official-unequal-neg-gauge-cg-warm' else name
        receipt=json.loads((ROOT/(readname+'.json')).read_text());out=ROOT/(readname+'.stdout')
        assert receipt['returncode']==0 and sha(out)==receipt['stdout']['sha256']
        records=[json.loads(line) for line in out.read_text().splitlines()];assert len(records)==len(item['points'])
        data=(ROOT/(name+'.bin')).read_bytes();assert hashlib.sha256(data).hexdigest()==item['input_sha256']
        n,count,factor=struct.unpack_from('<IId',data,8);assert (n,count,factor)==(item['n'],len(records),item['factor'])
        offset=24;length=2*n*n
        for record,point in zip(records,item['points']):
            index,low,high=struct.unpack_from('<Idd',data,offset);offset+=20
            words=data[offset:offset+8*length];offset+=8*length
            assert hashlib.sha256(words).hexdigest()==point['q_words_sha256']
            assert record['point']==index==point['point'] and record['low']==low and record['high']==high
            assert record['n']==n and record['factor']==factor and len(record['gradient'])==length
            assert record['charges_bitwise_unchanged'] and record['solver_calls']==record['integration_steps']==0
            charges=struct.unpack('<'+str(length)+'d',words);neutrality=abs(math.fsum(charges));max_neutrality=max(max_neutrality,neutrality)
            values=record['gradient'];assert all(math.isfinite(v) for v in values)
            mean=math.fsum(values)/length;rms=math.sqrt(math.fsum((v-mean)**2 for v in values)/length)
            disagreement=abs(record['source_order_projected_rms']-rms)
            max_reduction_disagreement=max(max_reduction_disagreement,disagreement)
            if n==4:continue
            ratio=rms/1e-4
            verdict='passes_native_pme' if ratio<=1 else 'violates_native_pme' if ratio>1.01 else 'borderline'
            other,other_verdict=direct[name,index]
            rows.append({'name':name,'point':index,'N':length,'native_projected_rms':rms,'native_rms_over_tolerance':ratio,
                         'source_order_projected_rms':record['source_order_projected_rms'],'reduction_abs_disagreement':disagreement,
                         'max_projected_gradient':max(abs(v-mean) for v in values),'charge_sum_e':math.fsum(charges),'verdict':verdict,
                         'independent_direct_rms_over_tolerance':other,'independent_direct_verdict':other_verdict,
                         'native_minus_direct_rms_over_tolerance':ratio-other,'raw_gradient_stdout_sha256':sha(out)})
            native_count+=name.startswith('native-');official_count+=name.startswith('official-')
        assert offset==len(data) and time.monotonic()-started<300
    assert len(rows)==432 and native_count==324 and official_count==108 and len(cohort['jobs'])==51
    summaries=[]
    for name in dict.fromkeys(r['name'] for r in rows):
        selected=[r for r in rows if r['name']==name]
        summaries.append({'name':name,'count':len(selected),'pass':sum(r['verdict']=='passes_native_pme' for r in selected),
                          'violation':sum(r['verdict']=='violates_native_pme' for r in selected),'borderline':sum(r['verdict']=='borderline' for r in selected),
                          'max_rms_over_tolerance':max(r['native_rms_over_tolerance'] for r in selected)})
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'counts':dict(collections.Counter(r['verdict'] for r in rows)),
        'saved_native_endpoints':native_count,'saved_official_endpoints':official_count,'qualification_readbacks':9,
        'all_input_charge_words_preserved':True,'max_absolute_charge_sum_e':max_neutrality,
        'readback_record_recovery':json.loads((ROOT/'READBACK_RECOVERY_VALIDATION.json').read_text()),
        'max_native_vs_fsum_rms_disagreement':max_reduction_disagreement,'rows':rows,'summaries':summaries,
        'hashes':{'analysis':sha(Path(__file__)),'protocol':sha(ROOT/'protocol.json'),'inputs':sha(ROOT/'INPUTS.json'),
                  'cohort':sha(ROOT/'COHORT_COMPLETE.json'),'qualification':sha(ROOT/'QUALIFICATION.json')},
        'limits':'True-residual recomputation with unchanged source-built native Reference PME function bodies, not a new solve, public API, interval proof, external replication or independent operator. Physical-model Ewald and exact-word pair evidence remain separate. No production repair, MD impact or optimized-platform claim.'}
    with (ROOT/'RESULTS.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in ['rows','summaries','hashes']}))
    for row in summaries:print(json.dumps(row))
if __name__=='__main__':main()
