"""Read-only scheduling of one audited trace; no solver or arithmetic imports."""
import argparse,hashlib,json,re,zipfile
from collections import Counter
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
AUDIT_SHA='534a0e9be9967c0373ad8f5bab44660dd12424217afaffbdeb9f8bacb8d70976'
AUDIT_CAPTURE_SHA='9637fdfbf06ad1b2fa20dc31bc86118e2ce0358556bd0f5fccf81243bf325f10'
CASE='reliable_auxiliary_cold'
def need(ok,label):
    if not ok:raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def raw(path,limit=2*1024**2):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=limit,'Bounded regular input '+str(path));return path.read_bytes()
def read(path,expected=None):
    data=raw(path)
    if expected:need(identity(data)==expected,'Authenticated record '+str(path))
    return json.loads(data)
def array_sha(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def event_arrays(path,metadata):
    data=raw(path);need(identity(data)['sha256']==metadata['arrays_sha256'],'Event archive identity')
    with zipfile.ZipFile(path) as z:
        names=z.namelist();need(len(names)<=32 and len(set(names))==len(names) and sum(v.file_size for v in z.infolist())<2*1024**2,'Bounded event members')
    with np.load(path,allow_pickle=False) as z:a={n:z[n].copy() for n in z.files}
    need(set(a)==set(metadata['array_inventory']),'Closed event arrays')
    for n,x in a.items():
        need(list(x.shape)==metadata['array_inventory'][n]['shape'] and str(x.dtype)==metadata['array_inventory'][n]['dtype']
             and not x.dtype.hasobject,'Event array inventory '+n)
    return a

def build(groups,checks,expected_H_ids=None):
    """Interleave independent lanes at corresponding dependency boundaries."""
    need(groups and groups[0]['round']==0 and [g['round'] for g in groups]==list(range(len(groups))),'Contiguous groups')
    need(len(checks)==len(groups) and [c['round'] for c in checks]==list(range(len(groups))),'One ordered check per group')
    need([bool(c['accepted']) for c in checks]==[False]*(len(checks)-1)+[True],'First accepted endpoint only')
    sums=[];products=[];summary=[]
    def scalar(stage,lanes):
        need(lanes and len(lanes)<=2,'One or two active scalar lanes')
        sums.append(dict(index=len(sums),stage=stage,lanes=lanes,mathematical_width=len(lanes)))
    def product(stage,lanes):
        need(lanes and len(lanes)<=2,'One or two active H lanes')
        products.append(dict(index=len(products),stage=stage,lanes=lanes,active_vector_width=len(lanes)))
    for name in ('initial_project_1','initial_project_2','denominator_norm'):scalar(name,[dict(rhs='shared',purpose=name)])
    for group,check in zip(groups,checks):
        r=group['round'];solves=group['solves'];fresh=group.get('fresh',{})
        need(set(solves)<=set(('s','t')) and set(fresh)<=set(('s','t')),'Fixed lane labels')
        if r==0:need(set(solves)=={'s','t'} and not fresh,'Initial pair only')
        else:
            need(set(fresh)=={'s','t'},'Both replacement dispositions retained')
            for rhs,event in fresh.items():
                disposition=event['disposition'];need(disposition in ('ACTIVE','EXACT_ZERO','BUDGET_EXHAUSTED'),'Known replacement branch')
                need((rhs in solves)==(disposition=='ACTIVE'),'Correction only for active fresh residual')
                need(('H' in event)==(disposition!='BUDGET_EXHAUSTED'),'Fresh H retained unless budget exhausted')
            lanes=[dict(rhs=rhs,**fresh[rhs]['H']) for rhs in ('s','t') if 'H' in fresh[rhs]]
            if lanes:
                product(f'refine{r}:fresh_H',lanes)
                scalar(f'refine{r}:fresh_rho',[dict(rhs=rhs,event=fresh[rhs]['event'],purpose='fresh_rho') for rhs in ('s','t') if 'H' in fresh[rhs]])
        for rhs,x in solves.items():
            need(type(x['updates']) is int and 0<=x['updates']<=x['budget']<=400,'Bounded lane updates')
            need(len(x['H'])==x['updates'] and x['initial_H_elided'] is True,'Every ordinary H and zero-H elision')
        active=[rhs for rhs in ('s','t') if rhs in solves]
        if active:
            for purpose in ('bnorm','initial_rho'):
                scalar(f'group{r}:{purpose}',[dict(rhs=rhs,event=solves[rhs]['event'],purpose=purpose) for rhs in active])
        maximum=max((x['updates'] for x in solves.values()),default=0)
        for j in range(maximum):
            lanes=[rhs for rhs in ('s','t') if rhs in solves and j<solves[rhs]['updates']]
            product(f'group{r}:update{j+1}:H',[dict(rhs=rhs,**solves[rhs]['H'][j]) for rhs in lanes])
            for purpose in ('curvature','new_rho'):
                scalar(f'group{r}:update{j+1}:{purpose}',[dict(rhs=rhs,event=solves[rhs]['event'],update=j+1,purpose=purpose) for rhs in lanes])
        scalar(f'check{r}:reconstruction',[dict(rhs=rhs,purpose='SUM_solution') for rhs in ('s','t')])
        for purpose in ('q_project_1','q_project_2'):scalar(f'check{r}:{purpose}',[dict(rhs='charge',purpose=purpose)])
        product(f'check{r}:accurate_Hq',[dict(rhs='charge',**check['H'])])
        for purpose in ('gradient_project_1','gradient_project_2','residual_norm','charge_sum','charge_L1'):
            scalar(f'check{r}:{purpose}',[dict(rhs='charge',purpose=purpose)])
        summary.append(dict(round=r,lane_updates={rhs:solves[rhs]['updates'] if rhs in solves else 0 for rhs in ('s','t')},
            paired_ordinary_traversals=maximum,ordinary_vector_products=sum(x['updates'] for x in solves.values()),
            dispositions={k:v['disposition'] for k,v in fresh.items()},accepted=check['accepted']))
    ids=[lane['source_H_call'] for p in products for lane in p['lanes']]
    need(len(ids)==len(set(ids)),'No product duplicated')
    if expected_H_ids is not None:need(sorted(ids)==list(expected_H_ids),'Every original H product exactly once')
    scalar_widths=Counter(s['mathematical_width'] for s in sums);H_widths=Counter(p['active_vector_width'] for p in products)
    A=sum(len(g['solves']) for g in groups);K=sum(x['updates'] for g in groups for x in g['solves'].values())
    F=sum('H' in x for g in groups for x in g.get('fresh',{}).values());C=len(checks)
    lanes=sum(p['mathematical_width'] for p in sums);formula=3+2*A+2*K+F+9*C
    phases=3+2*sum(bool(g['solves']) for g in groups)+2*sum(max((x['updates'] for x in g['solves'].values()),default=0) for g in groups)+sum(any('H' in x for x in g.get('fresh',{}).values()) for g in groups)+8*C
    need(lanes==formula and len(sums)==phases,'Independent symbolic ledger agrees explicit schedule')
    return dict(groups=summary,scalar_phases=sums,H_traversals=products,
        counts=dict(useful_H_products=len(ids),useful_scalar_SUM_lanes=lanes,paired_mathematical_SUM_phases=len(sums),
            scalar_phase_width_counts=dict(scalar_widths),true_two_RHS_matrix_traversals=len(products),H_active_width_counts=dict(H_widths),
            serial_H_with_paired_reductions_H_traversals=len(ids),additional_full_replica_bytes_per_PE_CHO105=420,
            additional_full_replica_bytes_per_PE_N3000=12000),
        all_saved_H_calls_scheduled_once=True,per_lane_arithmetic_reexecuted=False,new_trajectories=0,
        native_protocol_phases_included=False,native_cycles_predicted=False,performance_claimed=False)

def authenticated():
    audit_path=BASE/'audit-result-v1.json';a=raw(audit_path);need(identity(a)['sha256']==AUDIT_SHA,'Exact qualified auxiliary audit')
    audit=json.loads(a);need(audit['status']=='PASS_COMPLETE_CHO_AUXILIARY_SAVED_REPLAY' and audit['qualified'] is True
        and audit['all_saved_H_and_event_arithmetic_replayed'] is True and audit['first_online_return_verified'] is True,'Independent complete accepted replay')
    cap=raw(BASE/'audit-capture-v1/result.json');need(identity(cap)['sha256']==AUDIT_CAPTURE_SHA,'Exact audit execution capture')
    capture=json.loads(cap);need(capture['passed'] and capture['known_terminated'] and capture['returncode']==0 and capture['failure'] is None,'Successful bounded audit')
    plan=read(BASE/'plan.json',audit['plan']);case=BASE/'cases'/CASE;r=read(case/'result.json',audit['result'])
    need(r['status']==audit['candidate_status']=='FIRST_ACCEPTED' and r['case_id']==CASE and r['scientific_attempts']==1,'One preserved accepted case')
    need(plan['online_tolerance']==5e-7 and plan['offline_residual_tolerance']==plan['offline_charge_tolerance']==1e-6
        and plan['neutrality_tolerance']==2**-24 and plan['geometry']==[7,5,3],'Unchanged fixed gates/geometry')
    read(BASE/'capture-v1/result.json',audit['capture'])
    need(identity(raw(BASE/'audit_saved.py'))==audit['source_auditor'],'Qualified auditor source preserved')
    endpoint=raw(case/r['endpoint_arrays']['arrays_file']);need(identity(endpoint)['sha256']==r['endpoint_arrays']['arrays_sha256'],'Accepted endpoint preserved')
    groups={0:dict(round=0,solves={},fresh={})};checks={};Hcalls=r['fullrow_model_calls'];cursor=0;event_ids=[]
    def H(event,inp,out,purpose,arm):
        nonlocal cursor
        need(cursor<len(Hcalls),'Existing H-call bound');h=Hcalls[cursor];cursor+=1
        need(h['index']==cursor and h['purpose']==purpose and h['arm']==arm and h['completed'] is True
            and h['rows_completed']==105 and h['coefficient_terms']==4239 and h['owner_merge'] is False
            and h['accumulation_order']=='increasing_column' and h['input_bits_sha256']==array_sha(inp)
            and h['output_bits_sha256']==array_sha(out),'Exact saved product/event binding')
        return dict(source_H_call=cursor,event=event,input_bits_sha256=h['input_bits_sha256'],output_bits_sha256=h['output_bits_sha256'],arithmetic=arm)
    receipts=r['event_receipts'];need(len(receipts)==len(r['kernel_events'])<=128,'Bounded complete events')
    for index,(e,k) in enumerate(zip(receipts,r['kernel_events'])):
        need(e['index']==index and e['kind']==k['kind'] and e['label']==k['label'],'Ordered event label')
        for name in ('arrays_file','metadata_file'):need(re.fullmatch(r'events/[0-9]{3}-[A-Za-z0-9_-]+\.(npz|json)',e[name]) is not None,'Closed event path')
        md=raw(case/e['metadata_file']);need(identity(md)['sha256']==e['metadata_sha256'],'Event metadata hash');m=json.loads(md)
        need(m['metadata']==k and m['index']==index and m['arrays_sha256']==e['arrays_sha256'],'Result/event metadata join')
        arrays=event_arrays(case/e['arrays_file'],m);kind=e['kind'];event_ids.append(dict(metadata=identity(md),arrays=identity(raw(case/e['arrays_file']))))
        if kind=='solve':
            rr=k['round'];g=groups.setdefault(rr,dict(round=rr,solves={},fresh={}));rhs=k['rhs'];need(rhs not in g['solves'],'Unique solve lane')
            need(np.all(arrays['x0'].view('u4')==0) and np.all(arrays['Hx0'].view('u4')==0),'Exact positive-zero initialization elided')
            products=[H(index,arrays['d'][j],arrays['Hd'][j],'krylov_H_products','naive') for j in range(k['updates'])]
            g['solves'][rhs]=dict(event=index,updates=k['updates'],budget=k['budget'],H=products,initial_H_elided=True)
        elif kind=='residual':
            rr=k['round'];g=groups.setdefault(rr,dict(round=rr,solves={},fresh={}));rhs=k['rhs'];need(rhs not in g['fresh'],'Unique fresh lane')
            row=dict(event=index,disposition=k['disposition'])
            if k['disposition']!='BUDGET_EXHAUSTED':row['H']=H(index,arrays['x'],arrays['Hx'],'fresh_residual','neumaier')
            g['fresh'][rhs]=row
        elif kind=='check':
            need(k['round'] not in checks,'Unique charge check');checks[k['round']]=dict(round=k['round'],accepted=k['accepted'],H=H(index,arrays['q'],arrays['Hq'],'checkpoint','neumaier'))
        else:need(kind in ('prediction','commit'),'Known event grammar')
    need(cursor==len(Hcalls),'All sequential H call identities joined')
    out=build([groups[i] for i in sorted(groups)],[checks[i] for i in sorted(checks)],range(1,len(Hcalls)+1))
    need(out['counts']['useful_H_products']==audit['counts']['total_H'] and out['counts']['useful_scalar_SUM_lanes']==audit['counts']['logical_SUM_lanes'],'Original audited work preserved')
    out.update(status='PASS_AUTHENTICATED_SAVED_TRACE_BATCH_SCHEDULE',audit_identity=identity(a),audit_capture_identity=identity(cap),
        original_counts=audit['counts'],endpoint_identity=identity(endpoint),event_identities=event_ids,source_identity=identity(raw(__file__)),
        endpoint_unchanged=True,claim='Prospective dependency schedule of the same saved successful arithmetic, not a batched solver execution',
        limits=['Four-word value/value/census/error collective needs native qualification','Inactive lane padding can increase transmitted data',
        'Every useful coefficient product remains paid','No native timing or fit claim','No complete gather proof'])
    return out
def main(output):
    output=Path(output);need(not output.exists(),'Fresh read-only-analysis output');value=authenticated()
    with output.open('x') as f:json.dump(value,f,indent=2,allow_nan=False)
    print(json.dumps(dict(status=value['status'],groups=value['groups'],counts=value['counts']),indent=2));return value
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();main(a.output)
