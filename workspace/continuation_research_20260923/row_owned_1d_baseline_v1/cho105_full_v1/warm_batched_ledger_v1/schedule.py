"""Prospective pairing of authenticated saved warm events; no numerical reruns."""
import argparse,ast,copy,hashlib,json,re,types
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
CHO=HERE.parent; WARM=CHO/'warm_start_falsifier_v1'
PARENT=CHO/'auxiliary_baseline_v1/batched_ledger_v1/schedule.py'
PARENT_SHA='59723434f0b4c595d4486499c58ea46cb4370ee23662701e1bc5e98e0724c0f4'
AUDIT_SHA='638913006d1d3c4b91de99af79ebbf46dcf9d71c5ea961d897a1bbafaec47016'
AUDIT_CAPTURE_SHA='58da5ddc83221cb5d094aeab828527e3755b8b9600f1d52752ee4e51d6c8b4fb'
PLAN_SHA='c29032fa2e6d844c064a3ba28b505d846d639ca5dd2cddac83affb79cc33de8c'
CASE='frame-1-reliable_auxiliary-warm'

def need(ok,label):
    if not ok:raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def raw(path,limit=2*1024**2):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=limit,'Bounded regular file '+str(path));return path.read_bytes()
def read(path,pin=None):
    data=raw(path)
    if pin is not None:need(identity(data)==pin if isinstance(pin,dict) else identity(data)['sha256']==pin,'Pinned file '+str(path))
    return json.loads(data)
def base():
    data=raw(PARENT);need(identity(data)['sha256']==PARENT_SHA,'Exact preserved cold schedule')
    m=types.ModuleType('saved_cold_schedule');m.__file__=str(PARENT);exec(compile(data,str(PARENT),'exec'),m.__dict__);return m,data.decode()

def builder():
    m,text=base();node=next(x for x in ast.parse(text).body if isinstance(x,ast.FunctionDef) and x.name=='build')
    source=ast.get_source_segment(text,node)
    replacements=[
      ("need(len(x['H'])==x['updates'] and x['initial_H_elided'] is True,'Every ordinary H and zero-H elision')",
       "need(len(x['H'])==x['updates'],'Every ordinary update H')\n            if 'initial_H' in x:\n                need(r==0 and x['initial_H_elided'] is False,'Paid initial H only for warm initial solve')\n            else:need(x['initial_H_elided'] is True,'Explicit positive-zero correction elision')"),
      ("        active=[rhs for rhs in ('s','t') if rhs in solves]",
       "        initial=[dict(rhs=rhs,**solves[rhs]['initial_H']) for rhs in ('s','t') if rhs in solves and 'initial_H' in solves[rhs]]\n        if initial:product(f'group{r}:initial_Hx',initial)\n        active=[rhs for rhs in ('s','t') if rhs in solves]")]
    for before,after in replacements:
        need(source.count(before)==1,'Exact narrow warm scheduling anchor');source=source.replace(before,after,1)
    scope=dict(m.__dict__);exec(compile(source,str(PARENT)+':warm-initial-H-only','exec'),scope)
    return scope['build']

def build(groups,checks,expected_H_ids):
    result=builder()(groups,checks,expected_H_ids)
    initial=[x for g in groups for x in g['solves'].values() if 'initial_H' in x]
    need(len(initial)==2 and set(groups[0]['solves'])=={'s','t'} and all('initial_H' in groups[0]['solves'][rhs] for rhs in ('s','t')),'Exactly two paid own-history initial products')
    count=result['counts'];count['paid_warm_initial_H_products']=2;count['paired_warm_initial_H_traversals']=1
    count['ordinary_update_H_products']=sum(x['updates'] for g in groups for x in g['solves'].values())
    count['accurate_fresh_H_products']=sum('H' in x for g in groups for x in g.get('fresh',{}).values())
    count['accurate_charge_H_products']=len(checks)
    need(count['useful_H_products']==2+count['ordinary_update_H_products']+count['accurate_fresh_H_products']+len(checks),'Independent warm H decomposition')
    result['guard_phases']=dict(included_in_mathematical_SUM=False,native_execution=False,
      conditional_three_H_protocol_collectives=3*count['true_two_RHS_matrix_traversals'],
      startup_and_terminal_collectives_included=False,
      scope='Only a prospective 3-per-H guard model; no native warm solver or packed-SUM protocol is qualified.')
    return result

def closed_watchdog(value,script,args):
    need(value['passed'] is True and value['known_terminated'] is True and type(value['returncode']) is int and value['returncode']==0 and value['failure'] is None and value['processes']==1 and value['limit_seconds']==120,'One closed bounded successful watchdog')
    cmd=value['command'];need(len(cmd)==3+len(args) and cmd[1]=='-B' and Path(cmd[2]).resolve()==script.resolve() and cmd[3:]==args,'Exact saved watchdog command')

def inputs():
    audit=read(WARM/'audit-result-v2.json',AUDIT_SHA)
    need(audit['status']=='PASS_TWO_OWNED_WARM_OUTCOMES_AUDITED' and audit['qualified_cases']==2 and audit['case_denominator']==2,'Complete two-case accepted warm audit')
    matches=[x for x in audit['cases'] if x['case_id']==CASE];need(len(matches)==1,'Exactly one selected preserved case');a=matches[0]
    need(a['qualified'] is True and a['complete_path_qualified'] is True and a['all_saved_H_and_event_arithmetic_replayed'] is True and a['status']=='PASS_COMPLETE_CHO_AUXILIARY_SAVED_REPLAY','Already qualified full H/event arithmetic')
    plan=read(WARM/'plan.json',PLAN_SHA);need(audit['plan_sha256']==PLAN_SHA,'Exact warm plan')
    read(WARM/'audit-inputs.json',audit['audit_inputs_sha256'])
    for field,val in dict(online_tolerance=5e-7,offline_residual_tolerance=1e-6,offline_charge_tolerance=1e-6,neutrality_tolerance=2**-24).items():need(plan[field]==val,'Original gate '+field)
    auditcap=read(WARM/'audit-capture-v2/result.json',AUDIT_CAPTURE_SHA)
    closed_watchdog(auditcap,WARM/'audit_capture_paths_v2.py',['--output','continuation_research_20260923/row_owned_1d_baseline_v1/cho105_full_v1/warm_start_falsifier_v1/audit-result-v2.json'])
    case=WARM/'cases'/CASE
    for name,pin in a['source_case_files'].items():need(identity(raw(case/name))==pin,'Original case '+name)
    cap=read(WARM/(CASE+'-capture-v1')/'result.json',a['watchdog'])
    closed_watchdog(cap,WARM/'run_case.py',['--plan-sha256',PLAN_SHA,'--case-id',CASE])
    r=read(case/'result.json');need(r['status']=='FIRST_ACCEPTED' and r['case_id']==CASE and r['scientific_attempts']==1 and 'error' not in r and 'traceback' not in r,'One error-free accepted case')
    sources={str(WARM/'audit-result-v2.json'):identity(raw(WARM/'audit-result-v2.json')),str(WARM/'audit-capture-v2/result.json'):identity(raw(WARM/'audit-capture-v2/result.json')),
      str(WARM/'plan.json'):identity(raw(WARM/'plan.json')),str(WARM/'audit-inputs.json'):identity(raw(WARM/'audit-inputs.json')),str(WARM/(CASE+'-capture-v1')/'result.json'):identity(raw(WARM/(CASE+'-capture-v1')/'result.json'))}
    for name in a['source_case_files']:sources[str(case/name)]=identity(raw(case/name))
    for e in r['event_receipts']:
        for field,pin in (('arrays_file','arrays_sha256'),('metadata_file','metadata_sha256')):
            name=e[field];need(re.fullmatch(r'events/[0-9]{3}-[A-Za-z0-9_-]+\.(npz|json)',name),'Closed event path')
            data=raw(case/name);need(identity(data)['sha256']==e[pin],'Event hash');sources[str(case/name)]=identity(data)
    return r,a,case,sources

def events(r,case):
    old,_=base();groups={0:dict(round=0,solves={},fresh={})};checks={};cursor=0;hcalls=r['fullrow_model_calls']
    def H(event,inp,out,purpose,arm):
        nonlocal cursor
        need(cursor<len(hcalls),'Saved H bound');h=hcalls[cursor];cursor+=1
        need(h['index']==cursor and h['purpose']==purpose and h['arm']==arm and h['completed'] is True and h['rows_completed']==105 and h['coefficient_terms']==4239 and h['owner_merge'] is False and h['accumulation_order']=='increasing_column' and h['input_bits_sha256']==old.array_sha(inp) and h['output_bits_sha256']==old.array_sha(out),'Every saved H input/output/role identity')
        return dict(source_H_call=cursor,event=event,input_bits_sha256=h['input_bits_sha256'],output_bits_sha256=h['output_bits_sha256'],arithmetic=arm)
    need(len(r['event_receipts'])==len(r['kernel_events'])<=128,'Closed bounded event sequence')
    for i,(e,k) in enumerate(zip(r['event_receipts'],r['kernel_events'])):
        need(e['index']==i and e['kind']==k['kind'] and e['label']==k['label'],'Ordered event labels')
        m=read(case/e['metadata_file']);need(m['metadata']==k and m['index']==i and m['arrays_sha256']==e['arrays_sha256'],'Event metadata join')
        arrays=old.event_arrays(case/e['arrays_file'],m);kind=e['kind']
        if kind=='solve':
            rr=k['round'];g=groups.setdefault(rr,dict(round=rr,solves={},fresh={}));rhs=k['rhs'];need(rhs in ('s','t') and rhs not in g['solves'],'Unique solve lane')
            init={}
            if rr==0:
                need(np.any(arrays['x0'].view('u4') & 0x7fffffff),'Nonzero method-owned warm seed')
                init['initial_H']=H(i,arrays['x0'],arrays['Hx0'],'initial_H_products','naive')
            else:need(np.all(arrays['x0'].view('u4')==0) and np.all(arrays['Hx0'].view('u4')==0),'Correction positive-zero initial H elision')
            products=[H(i,arrays['d'][j],arrays['Hd'][j],'krylov_H_products','naive') for j in range(k['updates'])]
            g['solves'][rhs]=dict(event=i,updates=k['updates'],budget=k['budget'],H=products,initial_H_elided=rr!=0,**init)
        elif kind=='residual':
            rr=k['round'];g=groups.setdefault(rr,dict(round=rr,solves={},fresh={}));rhs=k['rhs'];need(rhs in ('s','t') and rhs not in g['fresh'],'Unique fresh lane')
            row=dict(event=i,disposition=k['disposition'])
            if k['disposition']!='BUDGET_EXHAUSTED':row['H']=H(i,arrays['x'],arrays['Hx'],'fresh_residual','neumaier')
            g['fresh'][rhs]=row
        elif kind=='check':
            need(k['round'] not in checks,'Unique charge check');checks[k['round']]=dict(round=k['round'],accepted=k['accepted'],H=H(i,arrays['q'],arrays['Hq'],'checkpoint','neumaier'))
        else:need(kind in ('prediction','commit'),'Closed event grammar')
    need(cursor==len(hcalls),'Every recorded H joined')
    return [groups[i] for i in sorted(groups)],[checks[i] for i in sorted(checks)],range(1,cursor+1)

def prospective():
    _,a,_,sources=inputs();test=read(HERE/'tests-v1/result.json');need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0 and test['failure'] is None,'Bounded passing toy tests')
    return dict(schema='cho105-owned-warm-saved-event-schedule-v1',case_id=CASE,inputs=sources,
      local_files={str(p):identity(raw(p)) for p in (Path(__file__),HERE/'test_schedule.py',HERE/'PLAN.md',HERE/'tests-v1/result.json',PARENT)},
      expected_original_ledger=a['ledger'],solver_reruns=0,reference_solves=0,native_calls=0)
def write(path,value):
    path=Path(path);need(not path.exists(),'No clobber output')
    with path.open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,allow_nan=False)
def prepare():
    plan=prospective();write(HERE/'plan.json',plan);print(json.dumps(identity(raw(HERE/'plan.json'))));return plan
def run(plan_sha,output):
    plan=read(HERE/'plan.json',plan_sha);need(plan==prospective(),'Exact prospective records/source')
    r,a,case,_=inputs();g,c,ids=events(r,case);result=build(g,c,ids);counts=result['counts']
    need(counts['useful_H_products']==a['ledger']['H'] and counts['useful_scalar_SUM_lanes']==a['ledger']['logical_SUM_lanes'],'All independently audited H and SUM work preserved')
    need(counts['paid_warm_initial_H_products']==r['counts']['auxiliary']['initial_H_products'] and counts['ordinary_update_H_products']==a['ledger']['updates'] and counts['accurate_fresh_H_products']+counts['accurate_charge_H_products']==a['ledger']['accurate_H'],'Independent category counts')
    need(plan==prospective(),'Inputs/source unchanged after analysis')
    result.update(status='PASS_AUTHENTICATED_WARM_SAVED_TRACE_BATCH_SCHEDULE',plan_sha256=plan_sha,audit_sha256=AUDIT_SHA,original_ledger=a['ledger'],endpoint_unchanged=True,
      scope='Prospective dependency schedule of previously audited FP32 events; no batched warm solver execution, no latency claim.')
    write(output,result);print(json.dumps(dict(status=result['status'],groups=result['groups'],counts=counts),indent=2));return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('prepare','run'));p.add_argument('--plan-sha256');p.add_argument('--output',type=Path);a=p.parse_args()
    if a.mode=='prepare':need(a.plan_sha256 is None and a.output is None,'Fixed preparation output');prepare()
    else:need(a.plan_sha256 and a.output,'Explicit plan and fresh result');run(a.plan_sha256,a.output)
