"""All-outcome, exact-word native acceptance and invariance audit for held-out cells."""
from fractions import Fraction as F
import importlib.util
import json
import math
from pathlib import Path
import re
import struct
from prepare import ROOT,sha
from guard import now

P=ROOT.parent/'conp_native_reproduction_20261002_v1/verify.py'
spec=importlib.util.spec_from_file_location('exact_word_oracle',P);O=importlib.util.module_from_spec(spec);spec.loader.exec_module(O)
PRO=json.loads((ROOT/'protocol.json').read_text());IDENT=json.loads((ROOT/'IDENTITY.json').read_text())
def word(x):return struct.pack('>d',x).hex()
def number(w):return struct.unpack('>d',bytes.fromhex(w))[0]
def hx(s):
    m=re.fullmatch(r'(-?)0x([0-9a-f]+)(?:\.([0-9a-f]*))?p([+-]?\d+)',s.lower());assert m,'nonfinite/invalid trace word '+s
    sign,integer,frac,p=m.groups();frac=frac or '';n=int(integer+frac,16);e=int(p)-4*len(frac)
    v=F(n*(1<<e)) if e>=0 else F(n,1<<(-e));v=-v if sign else v
    w=O.rounded(v)
    if v==0 and sign:w='8000000000000000'
    assert O.rational(w)==v;return w
def gate(pots):
    errors=[];accepted=True
    for tag,(q,e,v) in pots.items():
        expected=O.mul(q,v);difference=abs(O.rational(O.sub(expected,e)));denom=max(abs(O.rational(expected)),abs(O.rational(e)))
        limit=O.rational(O.rounded(denom*F(1e-8)));accepted=accepted and difference<=limit
        errors.append(difference/denom if denom else F(0))
    return accepted,float(max(errors))
def dump(path,case):
    lines=path.read_text().splitlines();assert lines[:3]==['ITEM: TIMESTEP','0','ITEM: NUMBER OF ATOMS'] and int(lines[3])==PRO['cases'][case]['atoms']
    assert lines[8]=='ITEM: ATOMS id type q x y z c_ep fx fy fz'
    rows={int(z[0]):{'type':int(z[1]),'q':word(float(z[2])),'ep':word(float(z[6])),'xyz':list(map(float,z[3:6])),'force':list(map(float,z[7:10]))} for z in map(str.split,lines[9:])}
    assert len(rows)==PRO['cases'][case]['atoms'];return rows
def read(name):
    d=ROOT/'runs'/name;meta=json.loads((d/'identity.json').read_text());record=json.loads((ROOT/(name+'.json')).read_text());out=ROOT/(name+'.stdout')
    assert sha(out)==record['stdout']['sha256'] and sha(ROOT/(name+'.stderr'))==record['stderr']['sha256']
    assert sha(d/'input.in')==meta['input_sha256'] and sha(d/'data.lammpsdata')==meta['data_sha256'] and sha(Path(meta['binary']))==meta['binary_sha256']
    case=meta['case'];N=PRO['cases'][case]['electrode_atoms'];tags=set(IDENT['cases'][case]['electrode_tags']);text=out.read_text();calls={};pots={};checks=0
    errors=[s for s in text.splitlines() if s.startswith('ERROR')]
    for line in text.splitlines():
        s=line.split()
        if not s or not s[0].startswith('AUDIT_'):continue
        kind=s[0]
        if kind=='AUDIT_BEGIN':
            call,n,raw=map(int,s[1:]);assert call not in calls and n==N and bool(raw)==meta['raw_rms'];calls[call]={'initial':{},'states':{},'iterations':{},'final':{}}
        elif kind=='AUDIT_INITIAL':
            call,tag=map(int,s[1:3]);assert tag not in calls[call]['initial'];calls[call]['initial'][tag]=tuple(map(hx,s[3:]))
        elif kind=='AUDIT_ITER':
            call,it=map(int,s[1:3]);assert it not in calls[call]['iterations'];calls[call]['iterations'][it]=tuple(map(hx,s[3:]))
        elif kind=='AUDIT_STATE':
            call,it,tag=map(int,s[1:4]);state=calls[call]['states'].setdefault(it,{});assert tag not in state;state[tag]=tuple(map(hx,s[4:]))
        elif kind=='AUDIT_END':
            call,curriter,products=map(int,s[1:4]);calls[call].update(curriter=curriter,products=products,uchem=hx(s[4]))
        elif kind=='AUDIT_FINAL':
            call,tag=map(int,s[1:3]);assert tag not in calls[call]['final'];calls[call]['final'][tag]=hx(s[3])
        elif kind=='AUDIT_CHECK':
            assert int(s[1])==0 and int(s[2])==N and hx(s[3])==word(1e-8);checks+=1
        elif kind=='AUDIT_POT':
            tag=int(s[1]);assert tag not in pots;pots[tag]=tuple(map(hx,s[2:]))
        else:raise AssertionError(kind)
    row={**{k:meta[k] for k in ['name','case','arm','scale_log2','raw_rms','stopping']},'returncode':record['returncode'],'errors':errors,'native_accepted':record['returncode']==0,'endpoint_available':(d/'endpoint.dump').exists(),'stdout_sha256':sha(out)}
    if calls:
        assert set(calls)=={1,2,3} and checks==1 and set(pots)==tags
        assert 'Switch to max_Q criterion to calculate inv_AAA_sumsum' in text
        for call,c in calls.items():
            assert set(c['initial'])==tags and set(c['final'])==tags
            end=c['products'] if call==1 else c['products']+1
            assert list(c['iterations'])==list(range(1,end)) and c['curriter']==c['products']
            for it,(rho,rr,lim) in c['iterations'].items():
                state=c['states'][it];assert set(state)==tags
                exact=sum(O.rational(r)**2 for q,r in state.values())
                assert abs(O.rational(rr)-exact)<=F(N+2,1<<52)*exact
                if call!=1:
                    stop=abs(O.rational(rr if meta['raw_rms'] else rho))<O.rational(lim)
                    assert stop==(it==c['products'])
        assert all(pots[t][0]==calls[3]['final'][t] for t in tags)
        passed,error=gate(pots);assert passed==row['native_accepted']
        row.update(independent_gate_pass=passed,max_native_relative_error=error,loop_H_products=sum(c['products'] for c in calls.values()),per_call_H_products=[c['products'] for c in calls.values()],initialization_H_products=calls[1]['products'],charge_solves_H_products=calls[2]['products']+calls[3]['products'],final_q_words=calls[3]['final'])
        ref=dump(ROOT/'runs'/(case+'-inverse')/'endpoint.dump',case)
        diff=[O.rational(pots[t][0])-O.rational(ref[t]['q']) for t in tags]
        row.update(max_charge_deviation_e=float(max(map(abs,diff))),rms_charge_deviation_e=math.sqrt(float(sum(x*x for x in diff)/N)))
    if row['native_accepted']:
        assert not errors and 'HELDOUT_NATIVE_ENDPOINT_WRITTEN' in text
        returned=dump(d/'endpoint.dump',case);assert all(math.isfinite(number(r[k])) for r in returned.values() for k in ['q','ep'])
        lines=text.splitlines();idx=next(i for i,s in enumerate(lines) if s.startswith('Step Atoms PotEng'));thermo=lines[idx+1].split();assert int(thermo[0])==0
        mu=F(float(thermo[6]));factor=F(1)/2 if PRO['cases'][case]['units']=='metal' else F(23.060549)/2
        targets=dict(zip(PRO['cases'][case]['electrode_types'],PRO['cases'][case]['targets_volt']))
        epots={i:(r['q'],r['ep'],O.rounded((F(targets[r['type']])+mu)*factor)) for i,r in returned.items() if i in tags}
        eaccepted,emax=gate(epots);assert eaccepted
        row.update(independent_dump_gate_pass=eaccepted,dump_relative_error_max=emax,last_curriter=int(float(thermo[7])),endpoint_sha256=sha(d/'endpoint.dump'))
        if calls:assert all(returned[t]['q']==calls[3]['final'][t] for t in tags)
    return row,calls,pots
def main():
    assert hx('0x1p+0')=='3ff0000000000000' and hx('-0x0p+0')=='8000000000000000'
    index=json.loads((ROOT/'COHORT_INDEX.json').read_text());assert len(index['names'])==22
    names=index['names']+[c+'-'+a for c in PRO['cases'] for a in ['inverse','original-res']]
    assert len(set(names))==26;data={n:read(n) for n in names};prefix=[];controls=[]
    for case in PRO['cases']:
        ref=data[case+'-scaled-upstream-kp00'][1]
        selected=[d for d in data.values() if d[0]['case']==case and d[0]['arm']=='scaled']
        for row,calls,pots in selected:
            common=min(calls[2]['products'],ref[2]['products']);same=calls[2]['initial']==ref[2]['initial'] and all(calls[2]['states'][i]==ref[2]['states'][i] for i in range(1,common+1))
            init=calls[1]['states']==ref[1]['states'] and calls[1]['final']==ref[1]['final'] and calls[1]['products']==ref[1]['products']
            prefix.append({'name':row['name'],'common_first_charge_steps':common,'q_r_prefix_equal':same,'initialization_equal':init})
        raw=[d[0] for d in selected if d[0]['raw_rms']];first=raw[0]
        controls.append({'case':case,'all_five_accepted':all(r['native_accepted'] for r in raw),'all_five_q_words_equal':all(r['final_q_words']==first['final_q_words'] for r in raw),'all_five_loop_counts_equal':all(r['per_call_H_products']==first['per_call_H_products'] for r in raw)})
    result={'status':'HELDOUT_AUDIT_COMPLETE','generated_utc':now().isoformat(),'hashes':{'protocol':sha(ROOT/'protocol.json'),'analyzer':sha(Path(__file__)),'oracle':sha(P)},'rows':[d[0] for d in data.values()],'prefix_checks':prefix,'raw_control_invariance':controls,
      'limitations':['Two adapted upstream static geometries; no MD','Work counts only include instrumented PCG loop products, not entire cold setup/force cost','No wall-time speedup','Original REL_B rejected endpoints may not expose full final arrays','Native potential gate is unchanged; fresh fixed-charge readback and physical materiality require additional evidence']}
    with (ROOT/'RESULTS.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in ['rows','prefix_checks']}))
    for row in result['rows']:print(json.dumps({k:v for k,v in row.items() if k!='final_q_words'}))
    print(json.dumps({'all_prefixes_equal':all(r['q_r_prefix_equal'] and r['initialization_equal'] for r in prefix)}))
if __name__=='__main__':main()
