"""Exact dyadic aggregation of every restored accepted native gradient vector."""
import collections
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
R=Path(__file__).resolve().parent
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while b:=f.read(1024*1024):h.update(b)
    return h.hexdigest()
def rms_squared_exact(values):
    ratios=[x.as_integer_ratio() for x in values]
    k=max(d.bit_length()-1 for _,d in ratios)
    words=[n<<(k-(d.bit_length()-1)) for n,d in ratios]
    S=sum(words);T=sum(x*x for x in words);N=len(words)
    numerator=N*T-S*S;denominator=N*N*(1<<(2*k))
    assert numerator>=0
    return numerator,denominator
def main():
    root=Path(sys.argv[1]).resolve();assert root==R/'restored-complete-v1'
    native=root/'openmm_native_residual_readback_20261002_v1'
    factorial=root/'openmm_gauge_factorial_20261002_v1'
    old=json.loads((native/'RESULTS.json').read_text(encoding='utf-8'))
    new=json.loads((factorial/'RESULTS.json').read_text(encoding='utf-8'))
    groups=collections.defaultdict(list)
    for row in old['rows']:
        name=row['name'];name=name+'-readback-recovery-v1' if name=='official-unequal-neg-gauge-cg-warm' else name
        groups[(native,name,row['name'])].append({'point':row['point'],'N':row['N'],'verdict':row['verdict'],
            'old_rms':row['native_projected_rms'],'raw_sha256':row['raw_gradient_stdout_sha256']})
    for row in new['rows']:
        if row['new_endpoint']:
            groups[(factorial,'readback-'+row['name'],row['name'])].append({'point':row['point'],'N':32768,'verdict':row['verdict'],
                'old_rms':row['native_rms'],'raw_sha256':None})
    tn,td=float(1e-4).as_integer_ratio();mn,md=float(1.01).as_integer_ratio()
    rows=[];counts=collections.Counter();vector_components=0;all_files=[]
    for (folder,name,inputname),expected in groups.items():
        out=folder/(name+'.stdout');receipt=json.loads((folder/(name+'.json')).read_text(encoding='utf-8'))
        digest=sha(out);assert receipt['returncode']==0 and receipt['stdout']['sha256']==digest
        values=[json.loads(line) for line in out.read_text(encoding='utf-8').splitlines()]
        assert len(values)==len(expected)==9
        inp=folder/(inputname+'.bin');payload=inp.read_bytes();assert payload[:8]==b'CPRBV1\0\0'
        n,points,factor=struct.unpack('<IId',payload[8:24]);N=2*n*n;assert points==9
        cursor=24
        for e,g in zip(expected,values):
            point,low,high=struct.unpack('<Idd',payload[cursor:cursor+20]);cursor+=20
            q=struct.unpack('<'+str(N)+'d',payload[cursor:cursor+N*8]);cursor+=N*8
            assert point==g['point']==e['point'] and g['low']==low and g['high']==high and g['factor']==factor
            assert g['n']==n and len(g['gradient'])==N==e['N'] and all(math.isfinite(x) for x in g['gradient']) and all(math.isfinite(x) for x in q)
            assert g['charges_bitwise_unchanged'] and g['solver_calls']==g['integration_steps']==0
            if e['raw_sha256']:assert e['raw_sha256']==digest
            num,den=rms_squared_exact(g['gradient'])
            passes=num*td*td<=den*tn*tn
            violates=num*td*td*md*md>den*tn*tn*mn*mn
            verdict='passes_native_pme' if passes else 'violates_native_pme' if violates else 'borderline'
            assert verdict==e['verdict'],'Exact aggregation disagrees; preserve and report instead of adjusting gate'
            approximate=math.sqrt(num/den)
            rows.append({'name':inputname,'point':point,'N':N,'verdict':verdict,'exact_squared_rms_numerator':str(num),
                'exact_squared_rms_denominator':str(den),'approximate_rms':approximate,
                'previous_fsum_rms_absolute_difference':abs(approximate-e['old_rms'])})
            counts[verdict]+=1;vector_components+=N
        assert cursor==len(payload)
        all_files.append({'stdout':str(out.relative_to(root)),'sha256':digest,'input':str(inp.relative_to(root)),'input_sha256':sha(inp)})
    assert len(rows)==504 and counts=={'passes_native_pme':460,'violates_native_pme':44}
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'source':'Only restored complete-follow-up archive files',
      'distinct_response_vectors':len(rows),'raw_gradient_components':vector_components,'exact_classification_counts':dict(counts),
      'all_fsum_classifications_reconciled':True,'accepted_gradient_groups':len(groups),
      'maximum_rms_difference_from_previous_fsum':max(r['previous_fsum_rms_absolute_difference'] for r in rows),
      'rows':rows,'raw_files':all_files,'audit_sha256':sha(Path(__file__)),
      'scope':'Integer sums and sums of squares of exact binary64 gradient words; comparisons use exact represented tolerance and margin. This certifies aggregation of the saved computed words, NOT the native PME derivative arithmetic, exact electrostatics, charge-solve acceptance under a different model, or independent-machine reproduction. The documented replacement readback is used once and the malformed original remains preserved.'}
    with (R/'EXACT_GRADIENT_WORD_AUDIT.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in ['rows','raw_files']}),flush=True)
if __name__=='__main__':main()
