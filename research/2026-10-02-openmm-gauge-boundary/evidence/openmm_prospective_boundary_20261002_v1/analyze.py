import datetime as dt
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import struct
R=Path(__file__).resolve().parent;W=R.parent
s=importlib.util.spec_from_file_location('exact_contract',W/'openmm_contract_artifact_20261002_v1/contracts.py')
EX=importlib.util.module_from_spec(s);s.loader.exec_module(EX)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(name):
    receipt=json.loads((R/(name+'.json')).read_text());p=R/(name+'.stdout')
    assert receipt['returncode']==0 and receipt['stdout']['sha256']==sha(p)
    rows=[json.loads(line) for line in p.read_text().splitlines()]
    for r in rows:
        assert len(r['charges_e'])==r['N'] and all(math.isfinite(v) for v in r['charges_e']) and r['step_count']==0
    return rows
def error(a,b):return max(abs(x-y)/max(1.,abs(x),abs(y)) for x,y in zip(a,b))
def bits(q):return struct.pack('<'+str(len(q))+'d',*q)
def main():
    pro=json.loads((R/'protocol.json').read_text());complete=json.loads((R/'COHORT_COMPLETE.json').read_text());assert len(complete['jobs'])==18
    data={name:read(name) for name in complete['jobs']};assert sum(map(len,data.values()))==30
    rows=[];controls=[];repeatability=[]
    for n in pro['n_values']:
        for rep in pro['replicates']:
            for method in ['pcg','cg']:
                name=f'n{n}-r{rep}-{method}-warm';a,b=data[name];N=a['N'];assert N==2*n*n and a['index']==-2 and b['index']==-1
                va=[a['target_low']]*(N//2)+[a['target_high']]*(N//2);vb=[b['target_low']]*(N//2)+[b['target_high']]*(N//2)
                witness=EX.identical_charge_pair_witness(a['charges_e'],b['charges_e'],va,vb,1e-4)
                identical=bits(a['charges_e'])==bits(b['charges_e']);predicted=n==100 and method=='pcg'
                rows.append({'n':n,'N':N,'replicate':rep,'method':method,'word_identical':identical,'predicted_identical':predicted,
                    'prediction_matched':identical==predicted,'witness':witness,'charge_step_max_e':max(abs(x-y) for x,y in zip(a['charges_e'],b['charges_e']))})
            pcg=data[f'n{n}-r{rep}-pcg-warm'];cg=data[f'n{n}-r{rep}-cg-warm'];cold=data[f'n{n}-r{rep}-pcg-cold-control'][0]
            first=error(pcg[0]['charges_e'],cg[0]['charges_e']);second=error(cold['charges_e'],cg[1]['charges_e'])
            controls.append({'n':n,'replicate':rep,'first_point_cg_pcg_scaled_error':first,'second_cold_pcg_vs_cg_scaled_error':second,'passed':first<=1e-7 and second<=1e-7})
        for group in pro['groups']:
            reference=data[f'n{n}-r0-{group}']
            for rep in [1,2]:
                other=data[f'n{n}-r{rep}-{group}']
                repeatability.append({'n':n,'group':group,'replicate':rep,'all_endpoint_charge_words_identical_to_rep0':all(bits(a['charges_e'])==bits(b['charges_e']) for a,b in zip(reference,other))})
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'endpoints':30,'contexts':18,'rows':rows,'controls':controls,'repeatability':repeatability,
        'all_predictions_matched':all(r['prediction_matched'] for r in rows),'all_control_gates_passed':all(c['passed'] for c in controls),
        'all_repetitions_word_identical':all(r['all_endpoint_charge_words_identical_to_rep0'] for r in repeatability),
        'exact_inconsistent_pairs':sum(r['witness']['verdict']=='proven_inconsistent_pair' for r in rows),
        'limits':pro['claim_limits'],'analysis_sha256':sha(Path(__file__)),'protocol_sha256':sha(R/'protocol.json')}
    with (R/'RESULTS.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in ['rows','controls','repeatability']}))
    for r in rows:print(json.dumps(r))
if __name__=='__main__':main()
