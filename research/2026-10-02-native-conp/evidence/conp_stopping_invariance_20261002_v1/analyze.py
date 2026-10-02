"""Raw-hex/rational audit of every registered native run and the causal invariance claim."""
from fractions import Fraction as F
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
from guard import ROOT,now

OP=ROOT.parent/'conp_native_reproduction_20261002_v1/verify.py'
spec=importlib.util.spec_from_file_location('independent_binary64_oracle',OP)
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def hexword(s):
    m=re.fullmatch(r'(-?)0x([0-9a-f]+)(?:\.([0-9a-f]*))?p([+-]?\d+)',s.lower());assert m,'nonfinite or invalid hex: '+s
    sign,integer,frac,p=m.groups();frac=frac or '';n=int(integer+frac,16);e=int(p)-4*len(frac)
    x=F(n*(1<<e)) if e>=0 else F(n,1<<(-e))
    if sign:x=-x
    w=oracle.rounded(x)
    if x==0 and sign:w='8000000000000000'
    assert oracle.rational(w)==x
    return w
def val(w):return oracle.rational(w)
def norm_exact(words):return sum(val(w)**2 for w in words)
def native_check(pots,tol):
    verdict=True;errors=[]
    for tag,(q,energy,voltage) in pots.items():
        expected=oracle.mul(q,voltage)
        difference=abs(val(oracle.sub(expected,energy)))
        denom=max(abs(val(expected)),abs(val(energy)))
        limit=val(oracle.rounded(denom*val(tol)))
        good=difference<=limit;verdict=verdict and good
        errors.append((difference/denom if denom else F(0),tag))
    error,tag=max(errors)
    return verdict,float(error),tag
def read_run(name):
    directory=ROOT/'runs'/name;meta=json.loads((directory/'identity.json').read_text())
    rec=json.loads((ROOT/(name+'.json')).read_text());out=ROOT/(name+'.stdout');err=ROOT/(name+'.stderr')
    assert sha(out)==rec['stdout']['sha256'] and sha(err)==rec['stderr']['sha256']
    assert sha(directory/'input.in')==meta['input_sha256']
    assert meta['protocol_sha256']==sha(ROOT/'protocol.json')
    calls={};pots={};tol=None;checks=0;errors=[]
    for line in out.read_text().splitlines():
        s=line.split()
        if line.startswith('ERROR'):errors.append(line)
        if not s or not s[0].startswith('AUDIT_'):continue
        kind=s[0]
        if kind=='AUDIT_BEGIN':
            call,n,raw=map(int,s[1:]);assert call not in calls and n==32 and bool(raw)==meta['raw_rms']
            calls[call]={'initial':{},'states':{},'iterations':{},'final':{}}
        elif kind=='AUDIT_INITIAL':
            call,tag=map(int,s[1:3]);assert tag not in calls[call]['initial'];calls[call]['initial'][tag]=tuple(map(hexword,s[3:]))
        elif kind=='AUDIT_ITER':
            call,iteration=map(int,s[1:3]);assert iteration not in calls[call]['iterations'];calls[call]['iterations'][iteration]=tuple(map(hexword,s[3:]))
        elif kind=='AUDIT_STATE':
            call,it,tag=map(int,s[1:4]);state=calls[call]['states'].setdefault(it,{})
            assert tag not in state;state[tag]=tuple(map(hexword,s[4:]))
        elif kind=='AUDIT_END':
            call,curriter,products=map(int,s[1:4]);calls[call].update(curriter=curriter,products=products,uchem=hexword(s[4]))
        elif kind=='AUDIT_FINAL':
            call,tag=map(int,s[1:3]);assert tag not in calls[call]['final'];calls[call]['final'][tag]=hexword(s[3])
        elif kind=='AUDIT_CHECK':
            assert int(s[1])==0 and int(s[2])==32;tol=hexword(s[3]);checks+=1
        elif kind=='AUDIT_POT':
            tag=int(s[1]);assert tag not in pots;pots[tag]=tuple(map(hexword,s[2:]))
        else:raise AssertionError('unknown audit token')
    assert set(calls)=={1,2,3} and checks==1 and set(pots)==set(range(1,33))
    assert '[ConpGA] Switch to max_Q criterion to calculate inv_AAA_sumsum' in out.read_text()
    for call,c in calls.items():
        assert set(c['initial'])==set(range(1,33)) and set(c['final'])==set(range(1,33))
        # Call 1 is the native inverse-row-sum initialization, using MAX_Q.
        # Its accepted last update breaks before the shared RES audit point.
        stop=c['products'] if call==1 else c['products']+1
        assert list(c['iterations'])==list(range(1,stop))
        assert c['curriter'] in (c['products'],c['products']+1)
        assert c['curriter']==c['products'] or c['curriter']==100
        for it,(rho,rr,limit) in c['iterations'].items():
            state=c['states'][it];assert set(state)==set(range(1,33))
            exact=norm_exact([v[1] for v in state.values()])
            assert abs(val(rr)-exact)<=F(34,1<<52)*exact
            if call!=1:
                actual=abs(val(rr if meta['raw_rms'] else rho))<val(limit)
                assert not actual or it==c['products'],'source should stop at first satisfied check'
                if it==c['products'] and c['curriter']<100:assert actual
    for tag,(q,e,v) in pots.items():assert q==calls[3]['final'][tag]
    passed,worst,tag=native_check(pots,tol)
    assert passed==(rec['returncode']==0),'independent recorded-native-input gate disagrees with program exit'
    if passed:assert (directory/'endpoint.dump').exists() and 'STATIC_NATIVE_ENDPOINT_WRITTEN' in out.read_text()
    final=calls[3]['final'];solution_charge=0 if meta['case']=='balanced-solute' else 2
    net=sum(map(val,final.values()))+solution_charge
    row={'name':name,'case':meta['case'],'scale_log2':meta['scale_log2'],'raw_rms':meta['raw_rms'],
         'accepted':passed,'native_returncode':rec['returncode'],'errors':errors,'max_native_potential_relative_error':worst,'worst_tag':tag,
         'loop_H_products':sum(c['products'] for c in calls.values()),'per_call_H_products':[c['products'] for c in calls.values()],
         'initialization_H_products':calls[1]['products'],'charge_solves_H_products':calls[2]['products']+calls[3]['products'],
         'last_curriter':calls[3]['curriter'],'exact_total_charge':str(net),'total_charge_float':float(net),
         'stdout_sha256':sha(out),'final_q_words':final}
    return row,calls,pots,tol
def main():
    # Independent codec and tie-rounding known answers; no float parser on scientific trace.
    assert hexword('0x1p+0')=='3ff0000000000000'
    assert hexword('-0x0p+0')=='8000000000000000'
    assert hexword('0x0.0000000000001p-1022')=='0000000000000001'
    assert oracle.rounded(F(1)+F(1,1<<53))=='3ff0000000000000'
    index=json.loads((ROOT/'COHORT_INDEX.json').read_text());assert len(index['names'])==20 and len(set(index['names']))==20
    data={name:read_run(name) for name in index['names']};rows=[x[0] for x in data.values()]
    prefix=[];raw_invariance=[]
    for case in ['balanced-solute','positive-solute']:
        subset=[d for d in data.values() if d[0]['case']==case]
        baseline=next(d for d in subset if d[0]['scale_log2']==0 and not d[0]['raw_rms'])
        for d in subset:
            bc=baseline[1][2];c=d[1][2];common=min(bc['products'],c['products'])
            equal=c['initial']==bc['initial'] and all(c['states'][i]==bc['states'][i] for i in range(1,common+1))
            init_equal=d[1][1]['initial']==baseline[1][1]['initial'] and d[1][1]['states']==baseline[1][1]['states'] and d[1][1]['final']==baseline[1][1]['final'] and d[1][1]['products']==baseline[1][1]['products']
            prefix.append({'name':d[0]['name'],'first_charge_solve_common_steps':common,'q_and_recursive_r_bitwise_equal':equal,'initialization_recorded_states_final_and_work_equal':init_equal})
        controls=[d for d in subset if d[0]['raw_rms']];ref=controls[0]
        raw_invariance.append({'case':case,'all_five_final_words_equal':all(d[0]['final_q_words']==ref[0]['final_q_words'] for d in controls),
                               'all_five_work_counts_equal':all(d[0]['per_call_H_products']==ref[0]['per_call_H_products'] for d in controls),
                               'all_five_accepted':all(d[0]['accepted'] for d in controls)})
        # Positive-control mutation: a factor-two charge perturbation must fail the same native gate.
        mutated=dict(baseline[2]);q,e,v=mutated[1];mutated[1]=(oracle.rounded(val(q)*2),e,v)
        assert not native_check(mutated,baseline[3])[0]
    result={'status':'NATIVE_INVARIANCE_AUDIT_COMPLETE','generated_utc':now().isoformat(),'source_and_protocol_hashes':{'protocol':sha(ROOT/'protocol.json'),'analyzer':sha(Path(__file__)),'oracle':sha(OP)},
            'scope':'20 registered run-0 outcomes on two charged variants of one small geometry. Total PCG loop H includes inverse-row-sum initialization and both charge solves; it excludes matrix assembly and force/validation work. No wall-time speedup or physical-trajectory claim.',
            'native_acceptance_independently_reproduced':True,'mutation_rejected':True,'rows':rows,'prefix_checks':prefix,'raw_control_invariance':raw_invariance,
            'interpretation_limits':['One geometry, not 20 independent physical cases','Elementary residual-norm control is prior art','A lower count for a native-rejected endpoint is not speedup','No fresh separate force-engine readback in this audit','Frozen protocol incorrectly anticipated two total PCG calls: see AUDIT_ACCOUNTING_ERRATUM.json; all three observed calls are retained']}
    with (ROOT/'RESULTS.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in ('rows','prefix_checks')}))
    for row in rows:print(json.dumps({k:v for k,v in row.items() if k not in ('final_q_words','stdout_sha256','errors')}))
    print(json.dumps({'all_first_call_prefixes_equal':all(x['q_and_recursive_r_bitwise_equal'] for x in prefix)}))
if __name__=='__main__':main()
