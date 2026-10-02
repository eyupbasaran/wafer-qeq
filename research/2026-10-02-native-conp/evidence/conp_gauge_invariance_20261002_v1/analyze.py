"""Exact-word native gate replay and same-method gauge comparisons."""
import datetime as dt
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import struct
ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def word(x):return struct.pack('>d',x).hex()
def get(name):
    block={};count=0;eps=None;work=[]
    for line in (ROOT/(name+'.stdout')).read_text().splitlines():
        z=line.split()
        if z and z[0] in ['CAPTURE_CHECK','AUDIT_CHECK']:
            block={};count=int(z[2]);eps=float.fromhex(z[3])
        if z and z[0] in ['CAPTURE_POT','AUDIT_POT']:block[int(z[1])]=list(map(float.fromhex,z[2:5]))
        if z and z[0]=='AUDIT_END':work.append({'call':int(z[1]),'updates_logged_curriter':int(z[2]),'h_products':int(z[3])})
    assert len(block)==count and count>0 and eps==1e-8
    failures=[];errors=[]
    for tag,(q,e,u) in block.items():
        assert all(map(math.isfinite,[q,e,u]))
        control=float(F(q)*F(u));left=abs(float(F(control)-F(e)));right=float(F(max(abs(control),abs(e)))*F(eps))
        if left>right:failures.append(tag)
        errors.append(left/max(abs(control),abs(e)) if max(abs(control),abs(e)) else 0)
    return block,work,failures,max(errors)
def main():
    cohort=json.loads((ROOT/'COHORT_COMPLETE.json').read_text());assert cohort['count']==48
    parsed={r['name']:get(r['name']) for r in cohort['jobs']};bases={(r['case'],r['arm']):parsed[r['name']][0] for r in cohort['jobs'] if r['shift_volt']==0}
    rows=[]
    for r in cohort['jobs']:
        name=r['name'];block,work,failures,maxrel=parsed[name];base=bases[r['case'],r['arm']]
        assert block.keys()==base.keys()
        record=json.loads((ROOT/(name+'.json')).read_text());assert record['returncode'] in [0,1] and 'guard_failure' not in record
        accepted=record['returncode']==0;assert accepted==(len(failures)==0)
        assert sha(ROOT/'runs'/name/'input.in')==r['input_sha256']
        for suffix in ['stdout','stderr']:assert sha(ROOT/(name+'.'+suffix))==record[suffix]['sha256']
        differences=[F(block[i][0])-F(base[i][0]) for i in block]
        maximum=float(max(map(abs,differences)));rel=math.sqrt(float(sum(x*x for x in differences)/sum(F(v[0])**2 for v in base.values())))
        row={'name':name,'case':r['case'],'arm':r['arm'],'shift_volt':r['shift_volt'],'constrained':r['constrained'],'native_accepted':accepted,'exact_gate_agrees':True,'gate_max_relative_error':maxrel,'gate_failed_electrodes':len(failures),'same_method_max_charge_difference_e':maximum,'same_method_relative_l2_charge_difference':rel,'all_q_words_equal':all(word(block[i][0])==word(base[i][0]) for i in block),'gauge_charge_invariant':maximum<=1e-10 and rel<=1e-8,'work':work,'total_h_products':sum(v['h_products'] for v in work) if work else None,'electrode_charge_total_exact_as_float':float(sum(F(v[0]) for v in block.values())),'stdout_sha256':sha(ROOT/(name+'.stdout'))}
        rows.append(row)
    summary=[]
    for case,arm in sorted(bases):
        group=[r for r in rows if r['case']==case and r['arm']==arm]
        summary.append({'case':case,'arm':arm,'native_acceptance':[r['native_accepted'] for r in group],'shift_volt':[r['shift_volt'] for r in group],'h_products':[r['total_h_products'] for r in group],'max_charge_difference_e':max(r['same_method_max_charge_difference_e'] for r in group),'max_relative_l2':max(r['same_method_relative_l2_charge_difference'] for r in group),'all_gauge_invariant':all(r['gauge_charge_invariant'] for r in group),'constrained':group[0]['constrained']})
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'status':'GAUGE_INVARIANCE_AUDIT_COMPLETE','native_attempts':48,'all_exact_gate_replays_agree':True,'summary':summary,'rows':rows,'hashes':{p.name:sha(p) for p in [ROOT/'protocol.json',ROOT/'COHORT_COMPLETE.json',Path(__file__)]},'limits':json.loads((ROOT/'protocol.json').read_text())['limitations']}
    with (ROOT/'RESULTS.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='rows'}),flush=True)
if __name__=='__main__':main()
