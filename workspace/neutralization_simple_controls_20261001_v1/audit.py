"""Independent proposal and represented-equation audit, no solver imports."""
import argparse
from common import *
from check_proposals_v2 import replay,accurate
def run(case,part):
    freeze=verify();need(read(HERE/'science-driver-v1/result.json')['status']=='COMPLETE','All workers terminal before reference reads')
    out=HERE/f'audit-{case}-p{part}-v1';out.mkdir();start=time.perf_counter();rows=[]
    def guard():need(time.perf_counter()-start<150 and (DEADLINE-datetime.now(timezone.utc)).total_seconds()>600,'Audit bound')
    old=load('independent_simple_controls_quality',ROOT/'fsai_reuse_decision_20260929_v1/audit.py');old.guard=guard
    def refpin(path):need(sha(path)==freeze['references'][path.relative_to(ROOT).as_posix()],'Separate frozen reference')
    refindex=INPUT/'references-v1'/case/'INDEX.json';refpin(refindex);refs={x['step']:x for x in read(refindex)['frames']}
    p,inv=geometry(case)
    terminal=read(HERE/f'evidence-{case}-p{part}-v1/terminal.json');need(terminal['status']=='COMPLETE','Complete worker')
    capture=read(HERE/f'capture-{case}-p{part}-v1/result.json');need(capture['passed'] and capture['known_terminated'],'Known worker termination')
    entries={e['path']:e['sha256'] for e in terminal['records']};need(len(entries)==5*len(frames(case,part)),'Full worker census')
    def scalar(g,a,prefix,chi,den):
        q,hp,raw,r=(a[prefix+'_'+k] for k in ('q','Hq','raw','r'))
        exact(raw,np.add(hp,chi,dtype=np.float32),'Saved gradient arithmetic')
        exact(r,-old.p2(raw),'Saved projected residual arithmetic')
        eta=np.divide(old.norm32(r),den,dtype=np.float32) if den else old.norm32(r)
        charge=np.sum(q,dtype=np.float32);l1=np.sum(abs(q),dtype=np.float32);xi=np.divide(abs(charge),l1,dtype=np.float32) if l1 else np.float32(0)
        expected=dict(eta=float(eta),xi=float(xi),charge=float(charge),l1=float(l1),accepted=bool(eta<=np.float32(5e-7) and xi<=np.float32(2**-24)))
        need(expected==g,'Exact original scalar gate reconstruction')
    for frame in frames(case,part):
        guard();H,chi=matrix(frame);den=old.norm32(-old.p2(chi[p]));rp=INPUT/refs[frame['step']]['path'];refpin(rp)
        with np.load(rp,allow_pickle=False) as z:reference=z['q_reference'].copy()
        rq=old.quality(H,chi.astype(np.float64),reference,reference);need(rq['eta']<1e-11 and rq['scaled_neutrality']<1e-11,'Reference quality')
        for arm in ARMS:
            guard();path=HERE/f"evidence-{case}-p{part}-v1/{arm}/frame-{frame['step']}/result.json"
            need(sha(path)==entries[path.relative_to(HERE).as_posix()],'Worker record hash');r=read(path);ap=path.parent/'arrays.npz';need(sha(ap)==r['arrays_sha256'],'Raw array hash')
            with np.load(ap,allow_pickle=False) as z:a={k:z[k].copy() for k in z.files}
            pp,parent,tp=parent_record(case,arm,frame['step']);idx=baseline_index(parent)
            need(r['parent_record_sha256']==sha(pp) and r['parent_trace_sha256']==sha(tp) and r['baseline_index']==idx and r['input_sha256']==frame['sha256'],'Exact original provenance')
            need((r['case'],r['arm'],r['step'],r['reference_reads'])==(case,arm,frame['step'],0),'Endpoint identity and reference isolation')
            with np.load(tp,allow_pickle=False) as z:
                for k,v in (('q','q'),('Hq','Hq'),('raw','raw'),('r','r')):exact(a['baseline_'+k],z['checkpoint_'+v][idx],'Parent baseline '+k)
                parent_final=z['final_q'].copy()
            scalar(r['baseline'],a,'baseline',chi[p],den);q=a['baseline_q']
            eligible=not r['baseline']['accepted'] and r['baseline']['eta']<=float(np.float32(5e-7)) and r['baseline']['xi']>2**-24
            need(r['eligible']==eligible and [x['rule'] for x in r['rules']]==list(RULES),'Fixed eligibility and five rules')
            baseq=old.quality(H,chi.astype(np.float64),q[inv].astype(np.float64),reference);baseexact=accurate(q)
            result=dict(case=case,arm=arm,step=frame['step'],eligible=eligible,baseline_online=r['baseline']['accepted'],baseline_quality=baseq,baseline_exact=baseexact,rules=[])
            Hcount=1
            for rule in r['rules']:
                guard();name=rule['rule'];need(rule['eligible']==eligible,'Rule eligibility')
                need(all(isinstance(rule[k],int) and rule[k]>=0 for k in ('proposal_wall_ns','proposal_cpu_ns','gate_wall_ns','gate_cpu_ns','H_products')),'Finite integer diagnostic costs')
                if not eligible:
                    need(rule['proposal'] is None and rule['H_products']==rule['proposal_wall_ns']==rule['proposal_cpu_ns']==rule['gate_wall_ns']==rule['gate_cpu_ns']==0,'No artificial correction work')
                    need(rule['array_prefix']=='baseline' and rule['gate']==r['baseline'],'Unchanged baseline in every rule')
                    quality,charge=baseq,baseexact
                else:
                    v=replay(q,name,rule['proposal'],guard)
                    if v is None:
                        need(rule['status']=='NO_PROPOSAL' and rule['array_prefix'] is None and rule['gate'] is None and rule['H_products']==0,'Preserved no-proposal outcome')
                        quality=charge=None
                    else:
                        need(rule['array_prefix']==name and rule['H_products']==1,'Single proposed H check');exact(v,a[name+'_q'],'Independent correction reconstruction');Hcount+=1
                        if rule['gate'] is not None:scalar(rule['gate'],a,name,chi[p],den)
                        else:need(rule['status']=='NUMERIC_GATE_FAILURE','Explicit finite-proposal numerical failure')
                        quality=old.quality(H,chi.astype(np.float64),v[inv].astype(np.float64),reference);charge=accurate(v)
                    if name=='prefix':
                        need(len(parent['neutrality_repair'])==1 and rule['proposal']==parent['neutrality_repair'][0],'Unchanged original prefix search')
                        need(v is not None,'Previously qualified prefix exists');exact(v,parent_final,'Exact preserved parent prefix result')
                accepted=bool(rule['gate'] is not None and rule['gate']['accepted'])
                joint=bool(accepted and quality is not None and quality['joint_pass'])
                result['rules'].append(dict(rule=name,status=rule['status'],online_accepted=accepted,quality=quality,exact=charge,joint_pass=joint))
            need(Hcount==r['H_products'],'Every saved H paid');rows.append(result)
    guard();need(len(rows)==5*len(frames(case,part)),'Independent exact endpoint union part')
    save(out/'result.json',dict(status='PASS_RECONSTRUCTION_AND_CLASSIFICATION',endpoints=rows,records=len(rows),wall_seconds=time.perf_counter()-start,
        full_library_recurrence_replayed=False,new_H_products_independently_bitwise_recomputed=False,freeze_sha256=sha(HERE/'FREEZE.json')))
    print('PASS_RECONSTRUCTION_AND_CLASSIFICATION',case,part,len(rows),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('case',choices=CASES);p.add_argument('part',type=int);a=p.parse_args();run(a.case,a.part)
