"""Independent endpoint/identity audit, not a replay of the PCG recurrence."""
import argparse
from collections import Counter
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import re
import struct
from guard import ROOT,now

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def word(x):return struct.pack('>d',x).hex()
def parse_dump(p):
    lines=p.read_text().splitlines()
    assert lines[0]=='ITEM: TIMESTEP' and int(lines[1])==0
    assert lines[2]=='ITEM: NUMBER OF ATOMS' and int(lines[3])==34
    assert lines[8]=='ITEM: ATOMS id type q x y z c_ep fx fy fz'
    rows=[]
    for line in lines[9:]:
        z=line.split();assert len(z)==10
        row={'id':int(z[0]),'type':int(z[1]),**dict(zip(['q','x','y','z','ep','fx','fy','fz'],map(float,z[2:])))}
        assert all(math.isfinite(v) for v in row.values())
        rows.append(row)
    assert len(rows)==34 and sorted(r['id'] for r in rows)==list(range(1,35))
    assert Counter(r['type'] for r in rows)=={1:16,2:16,3:1,4:1}
    return rows
def energy_gate(rows,mu):
    # Exact rational arithmetic over the returned binary64 values. Native real-units qe2f.
    scale=F(23.060549)/2
    differences=[];potentials=[]
    for r in rows:
        if r['type'] not in (1,2):continue
        target=F(-1 if r['type']==1 else 1)+F(mu)
        expected=F(r['q'])*target*scale;observed=F(r['ep'])
        denom=max(abs(expected),abs(observed))
        differences.append(abs(expected-observed)/denom if denom else F(0))
        if r['q']!=0:potentials.append(F(r['ep'])/F(r['q'])/scale-target)
    return max(differences),float(math.sqrt(float(sum(x*x for x in potentials)/len(potentials))))
def audit(name):
    d=ROOT/'static-runs'/name
    meta=json.loads((d/'identity.json').read_text())
    rec=json.loads((ROOT/(name+'.json')).read_text())
    out=ROOT/(name+'.stdout');err=ROOT/(name+'.stderr')
    assert sha(out)==rec['stdout']['sha256'] and sha(err)==rec['stderr']['sha256']
    assert sha(d/'input.in')==meta['input_sha256']
    assert sha(Path(meta['binary']))==meta['binary_sha256']
    source=out.read_text();errors=[s for s in source.splitlines() if s.startswith('ERROR')]
    result={'name':name,'case':meta['arguments']['case'],'solver':meta['arguments']['solver'],'stopping':meta['arguments']['stopping'],
            'returncode':rec['returncode'],'errors':errors,'accepted':False,'endpoint_present':(d/'endpoint.dump').exists()}
    if rec['returncode']!=0:return result
    assert 'STATIC_NATIVE_ENDPOINT_WRITTEN' in source and not errors
    rows=parse_dump(d/'endpoint.dump')
    lines=source.splitlines();header=next(i for i,s in enumerate(lines) if s.startswith('Step Atoms PotEng'))
    thermo=lines[header+1].split();assert int(thermo[0])==0 and int(thermo[1])==34
    mu=float(thermo[6]);assert math.isfinite(mu)
    emax,prms=energy_gate(rows,mu)
    result.update(accepted=emax<=F(1e-8),finite=True,mu_volt=mu,last_curriter=float(thermo[7]),
                  energy_relative_error_max=float(emax),potential_error_rms_volt=prms,
                  exact_total_charge=str(sum(F(r['q']) for r in rows)),exact_total_charge_float=float(sum(F(r['q']) for r in rows)),
                  electrode_charge_sums={str(t):float(sum(F(r['q']) for r in rows if r['type']==t)) for t in [1,2]},
                  endpoint_sha256=sha(d/'endpoint.dump'),q_words={str(r['id']):word(r['q']) for r in rows})
    # Demonstrate that the endpoint check rejects a finite, plausible charge mutation.
    changed=[r.copy() for r in rows];changed[0]['q']*=2
    assert energy_gate(changed,mu)[0]>F(1e-8)
    result['finite_charge_mutation_rejected']=True
    return result
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);ap.add_argument('names',nargs='+');a=ap.parse_args()
    results=[audit(n) for n in a.names]
    record={'generated_utc':now().isoformat(),'status':'ENDPOINT_AUDIT','review_scope':'All named returned atoms and binary/log/input identities. No fresh force-engine readback and no total-work or speedup claim.',
            'units':'charges e; potentials V; c_ep kcal/mol','results':results}
    with (ROOT/a.output).open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
    print(json.dumps({'output':a.output,'results':[{k:v for k,v in r.items() if k!='q_words'} for r in results]}))
if __name__=='__main__':main()
