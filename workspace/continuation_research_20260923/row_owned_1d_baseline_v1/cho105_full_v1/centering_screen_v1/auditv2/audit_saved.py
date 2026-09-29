"""Independent, saved-only centered auxiliary replay and prospective pairing ledger.

No candidate imports, solver calls, factorization, new iterates or native work.
"""
import os
for _k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'): os.environ[_k]='1'
import argparse, hashlib, importlib.util, json, re, time, zipfile
from pathlib import Path
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent
SCREEN=HERE.parent
OLD=SCREEN.parent/'auxiliary_baseline_v1'
PLAN_SHA='dd2906813a86356cbb2aa362dfc54b6bbca5a5ce503dde28c1e2d165e3791b17'
RESULT_SHA='f606dbf10cc71e282232ea48dc20a147af0ea43b5b0c060a0e07b05ef0b0453a'
AUDITOR_SHA='6c3aa2d3a2409bb2a272a5bc4899ed3ac9a72ab2ff6eff1aeb46bfe461bf08f5'
SCHEDULE_SHA='59723434f0b4c595d4486499c58ea46cb4370ee23662701e1bc5e98e0724c0f4'

def need(ok,label):
    if not bool(ok): raise ValueError(label)
def raw(path,limit=2*1024**2):
    p=Path(path);need(p.is_file() and not p.is_symlink() and p.stat().st_size<=limit,'Bounded regular input '+str(p));return p.read_bytes()
def identity(path):
    b=raw(path);return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def read(path,expected=None):
    b=raw(path)
    if expected: need(hashlib.sha256(b).hexdigest()==expected,'Pinned JSON '+str(path))
    return json.loads(b)
def load(path,sha,name):
    need(identity(path)['sha256']==sha,'Pinned independent helper')
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def helpers():
    a=load(OLD/'audit_saved.py',AUDITOR_SHA,'center_independent_old_audit')
    m,calls=a.helpers()
    source=a.function(a.PARENT.read_text(),'audit_frame_events')
    source=source.replace("audit_H['saved_CSR_H32']+=k+1","audit_H['saved_CSR_H32']+=k").replace('charge_Kahan_H32','charge_Neumaier_H32').replace('fresh_auxiliary_Kahan_H32','fresh_auxiliary_Neumaier_H32')
    source=a.once(source,"else () if k=='den' else (n,)","else () if k in ('den','center_sum','center') else (n,)")
    source=a.once(source,"('sh','th','s0','t0','b_s','b_t','projected_rhs','den')","('sh','th','s0','t0','b_s','b_t','projected_rhs','den','center_sum','center','centered_chi')")
    source=a.once(source,"s,t=old.predict(sh,th);bs=np.negative(z['chi'],dtype=F);bt=np.full(n,-1,F)",
        "s,t=old.predict(sh,th)\n    center_sum=sum32(z['chi']);center=div(center_sum,F(n));centered_chi=sub(z['chi'],center)\n    bs=np.negative(centered_chi,dtype=F);bt=np.full(n,-1,F)")
    source=a.once(source,"('projected_rhs',pr),('den',den)]","('projected_rhs',pr),('den',den),('center_sum',center_sum),('center',center),('centered_chi',centered_chi)]")
    # Checkpoint and refinement functions remain exactly those of the independent
    # baseline auditor; only the s RHS and prediction's exact work are changed.
    exec(compile(source,'independent_centered_event_replay','exec'),m.__dict__)
    parent=m.Ledger
    class Ledger(parent):
        def prediction(self):
            super().prediction()
            self.inc('extra',centering_logical_SUM=1,centering_divisions=1,centering_subtractions=self.n)
    m.Ledger=Ledger
    return a,m,calls,source

def load_events(result):
    folder=SCREEN/'case-v1';events=[];pins={};names=set()
    need(1<=len(result['events'])<=128,'Bounded complete event count')
    for i,e in enumerate(result['events']):
        need(set(e)=={'index','kind','label','path','identity','metadata'} and e['index']==i,'Closed event receipt')
        need(re.fullmatch(r'events/[0-9]{3}-[A-Za-z0-9_-]+\.npz',e['path']) is not None,'Closed event path')
        need(e['path']==f"events/{i:03d}-{e['label']}.npz" and e['path'] not in names,'Exact unique event path')
        names.add(e['path']);p=folder/e['path'];need(identity(p)==e['identity'],'Event bytes');pins[str(p)]=identity(p)
        need(e['metadata']['kind']==e['kind'] and e['metadata']['label']==e['label'],'Event metadata labels')
        with zipfile.ZipFile(p) as z:
            members=z.infolist();need(len(members)<=32 and len({v.filename for v in members})==len(members) and sum(v.file_size for v in members)<=2*1024**2,'Bounded NPZ inventory')
        with np.load(p,allow_pickle=False) as z: arrays={k:z[k].copy() for k in z.files}
        events.append((arrays,e['metadata']))
    need({str(p.relative_to(folder)).replace('\\','/') for p in (folder/'events').iterdir()}==names,'Closed event directory')
    return events,pins

def schedule(events,calls):
    old=load(OLD/'batched_ledger_v1/schedule.py',SCHEDULE_SHA,'center_saved_schedule')
    groups={0:dict(round=0,solves={},fresh={})};checks={};cursor=0
    def product(index,inp,out,purpose,arm):
        nonlocal cursor
        need(cursor<len(calls),'Saved H bound');h=calls[cursor];cursor+=1
        need(h['index']==cursor and h['purpose']==purpose and h['arm']==arm and h['completed'] is True and h['rows_completed']==105
            and h['coefficient_terms']==4239 and h['owner_merge'] is False and h['accumulation_order']=='increasing_column'
            and h['input_bits_sha256']==old.array_sha(inp) and h['output_bits_sha256']==old.array_sha(out),'Saved product identity')
        return dict(source_H_call=cursor,event=index,input_bits_sha256=h['input_bits_sha256'],output_bits_sha256=h['output_bits_sha256'],arithmetic=arm)
    for i,(v,m) in enumerate(events):
        kind=m['kind']
        if kind=='solve':
            g=groups.setdefault(m['round'],dict(round=m['round'],solves={},fresh={}));rhs=m['rhs'];need(rhs not in g['solves'],'Unique solve')
            need(np.all(v['x0'].view('u4')==0) and np.all(v['Hx0'].view('u4')==0),'Elided positive-zero initial H')
            g['solves'][rhs]=dict(event=i,updates=m['updates'],budget=m['budget'],initial_H_elided=True,
                H=[product(i,v['d'][j],v['Hd'][j],'krylov_H_products','naive') for j in range(m['updates'])])
        elif kind=='residual':
            g=groups.setdefault(m['round'],dict(round=m['round'],solves={},fresh={}));rhs=m['rhs'];need(rhs not in g['fresh'],'Unique residual')
            item=dict(event=i,disposition=m['disposition'])
            if m['disposition']!='BUDGET_EXHAUSTED':item['H']=product(i,v['x'],v['Hx'],'fresh_residual','neumaier')
            g['fresh'][rhs]=item
        elif kind=='check':
            need(m['round'] not in checks,'Unique check');checks[m['round']]=dict(round=m['round'],accepted=m['accepted'],H=product(i,v['q'],v['Hq'],'checkpoint','neumaier'))
        else:need(kind in ('prediction','commit'),'Known event type')
    need(cursor==len(calls),'All saved H consumed')
    value=old.build([groups[i] for i in sorted(groups)],[checks[i] for i in sorted(checks)],range(1,len(calls)+1))
    # Centering precedes the original denominator projections. It is a paid,
    # shared one-lane collective, not amortized into a simultaneous lane.
    value['scalar_phases'].insert(0,dict(index=0,stage='center_chi',lanes=[dict(rhs='shared',purpose='center_chi')],mathematical_width=1))
    for i,phase in enumerate(value['scalar_phases']):phase['index']=i
    c=value['counts'];c['useful_scalar_SUM_lanes']+=1;c['paired_mathematical_SUM_phases']+=1;c['scalar_phase_width_counts'][1]=c['scalar_phase_width_counts'].get(1,0)+1
    c.update(centering_SUM_phases=1,centering_divisions=1,centering_FP32_subtractions=105)
    value['claim']='Prospective dependency schedule of authenticated saved arithmetic, not a batched execution or timing prediction'
    return value

def audit():
    start=time.monotonic()
    def guard():need(time.monotonic()-start<110,'Bounded saved replay')
    p=read(SCREEN/'plan.json',PLAN_SHA);r=read(SCREEN/'case-v1/result.json',RESULT_SHA)
    need(p['cases']==1 and p['automatic_retry'] is False and p['cooperative_seconds']==110 and p['outer_seconds']==120,'Fixed case policy')
    pins=dict(p['pins'])
    for path,pin in pins.items():need(identity(path)==pin,'Frozen source/input')
    a,m,calls,replay_source=helpers();oldplan=read(OLD/'plan.json');refs=read(OLD/'audit-inputs.json')
    need(p['parent_plan']==identity(OLD/'plan.json') and oldplan['online_tolerance']==5e-7
        and oldplan['offline_residual_tolerance']==oldplan['offline_charge_tolerance']==1e-6
        and oldplan['neutrality_tolerance']==2**-24,'Original acceptance policy')
    q=a.load(a.QUALITY,a.QUALITY_SHA,'center_quality');h,v,src,references,reference_validation=q.problem(oldplan,refs)
    need(r['plan']==identity(SCREEN/'plan.json') and r['source']==identity(SCREEN/'screen.py'),'Result source/plan')
    intent=read(SCREEN/'case-v1/intent.json');need(intent==dict(plan=identity(SCREEN/'plan.json'),case='frame0-cold-centered',attempts=1),'Single cold case intent')
    cap=read(SCREEN/'run-capture-v1/result.json');cmd=cap['command']
    need(cap['processes']==1 and cap['known_terminated'] and cap['failure'] is None and cap['limit_seconds']==120 and cap['returncode']==0,'Single bounded resolved host case')
    need(len(cmd)==6 and cmd[1]=='-B' and Path(cmd[2]).resolve()==(SCREEN/'screen.py').resolve() and cmd[3:]==['run','--plan-sha256',PLAN_SHA],'Exact production command')
    need(r['status']=='FIRST_ACCEPTED' and r['scientific_attempts']==1 and r['reference_read_by_solver'] is False and r['native_execution'] is False and not r.get('error'),'Complete saved centered case')
    events,event_pins=load_events(r);pins.update(event_pins)
    record=dict(r,kernel_events=[meta for _,meta in events]);zero=np.zeros((4,105),dtype='f4')
    replay=m.audit_frame_events(h,v,zero,zero,events,record,None,guard)
    m.exact(r['counts'],replay['kernel_counts'],'Complete centered work ledger');need(calls==r['fullrow_model_calls'],'Every ordered H argument/output replayed')
    endpoint_path=SCREEN/'case-v1/endpoint.npz';need(identity(endpoint_path)==r['endpoint'],'Endpoint custody')
    with np.load(endpoint_path,allow_pickle=False) as z:endpoints={k:z[k].copy() for k in z.files}
    need(set(endpoints)=={'s','t','q'},'Closed endpoint arrays')
    for k in endpoints:a.same(endpoints[k],replay['endpoint'][k],'Replayed endpoint '+k)
    quality=q.quality(h.astype('f8'),v['chi'].astype('f8'),endpoints['q'].astype('f8'),references['represented']['q_kkt'])
    source=q.quality(sparse.csr_matrix(src['h64']),src['chi64'],endpoints['q'].astype('f8'),references['source']['q_kkt'])
    batched=schedule(events,calls);counts=r['counts'];aux,ch,extra=(counts[k] for k in ('auxiliary','charge','extra'))
    ordinary=aux['source_returned_matvecs'];accurate=aux.get('fresh_residual_H_products',0)+ch['H32_checkpoint']
    lanes=aux['logical_sum_reductions']+ch['global_scalar_reductions_fp32']+extra['reconstruction_reductions']+extra['centering_logical_SUM']
    need(extra['centering_logical_SUM']==extra['centering_divisions']==1 and extra['centering_subtractions']==105,'Exactly paid centering')
    need(lanes==2*(aux['completed_updates']+aux['pcg_invocations'])+aux.get('fresh_residual_H_products',0)+4+9*ch['H32_checkpoint'],'Independent scalar lane grammar')
    need(len(calls)==ordinary+accurate==batched['counts']['useful_H_products'] and lanes==batched['counts']['useful_scalar_SUM_lanes'],'Replay and schedule preserve complete work')
    baseline=read(OLD/'audit-result-v1.json');need(baseline['qualified'] is True and baseline['counts']['total_H']==113,'Qualified baseline')
    for path,pin in pins.items():need(identity(path)==pin,'Preserved inputs after replay')
    need(identity(SCREEN/'case-v1/result.json')['sha256']==RESULT_SHA and identity(endpoint_path)==r['endpoint'],'Preserved result after replay')
    guard()
    result=dict(status='PASS_COMPLETE_CENTERED_AUXILIARY_SAVED_REPLAY',qualified=bool(quality['offline_joint_pass']),
        first_online_return_verified=True,all_saved_H_and_event_arithmetic_replayed=True,complete_cost_grammar_replayed=True,
        represented_quality=quality,source_H64_diagnostic=source,reference_validation=reference_validation,
        counts=dict(updates=aux['completed_updates'],per_rhs_updates=r['updates'],ordinary_H=ordinary,accurate_H=accurate,total_H=len(calls),
                    logical_SUM_lanes=lanes,checks=ch['H32_checkpoint'],refinement_rounds=r['refinement_rounds'],pcg_invocations=aux['pcg_invocations'],centering_SUM=1,centering_divisions=1,centering_subtractions=105),
        baseline_H=113,H_reduction_fraction=1-len(calls)/113,promote=bool(quality['offline_joint_pass'] and len(calls)<=.9*113),
        all_H_identities=calls,charge_checks=replay['charge_checks'],solve_traces=replay['solve_traces'],schedule=batched,
        production_solver_calls=0,new_trajectories=0,audit_product_replays=len(calls),factorizations=0,native_execution=False,native_prediction=False,performance_claimed=False,
        source=identity(__file__),replay_function_sha256=hashlib.sha256(replay_source.encode()).hexdigest(),independent_auditor=identity(OLD/'audit_saved.py'),
        schedule_helper=identity(OLD/'batched_ledger_v1/schedule.py'),plan=identity(SCREEN/'plan.json'),case_result=identity(SCREEN/'case-v1/result.json'),
        production_capture=identity(SCREEN/'run-capture-v1/result.json'),endpoint=identity(endpoint_path),baseline_audit=identity(OLD/'audit-result-v1.json'))
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);args=ap.parse_args();need(not args.output.exists(),'Exclusive new audit output')
    value=audit()
    with args.output.open('x') as f:json.dump(value,f,indent=2,allow_nan=False)
    print(json.dumps({k:value[k] for k in ('status','qualified','counts','represented_quality','H_reduction_fraction','promote')},indent=2))
    print(json.dumps(value['schedule']['counts'],indent=2))
