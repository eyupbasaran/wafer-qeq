"""Post-hoc descriptive mechanism table; no new proposals or H products."""
from collections import defaultdict
from common import *
def main():
    need(read(HERE/'SUMMARY.json')['status']=='COMPLETE_FIXED_CONTROL_CLASSIFICATION','All outcomes preserved first')
    groups=defaultdict(list);sources={};costs={rule:dict(proposal_wall_ns=0,proposal_cpu_ns=0,gate_wall_ns=0,gate_cpu_ns=0) for rule in RULES}
    seen=set();rule_count=0;h=0;exact_pass=0
    for case,part in SHARDS:
        audit=read(HERE/f'audit-{case}-p{part}-v1/result.json');lookup={(r['arm'],r['step']):r for r in audit['endpoints']}
        for ent in read(HERE/f'evidence-{case}-p{part}-v1/terminal.json')['records']:
            path=HERE/ent['path'];need(sha(path)==ent['sha256'],'Unchanged outcome');sources[ent['path']]=sha(path);r=read(path);key=(case,r['arm'],r['step']);need(key not in seen,'No duplicate');seen.add(key);h+=r['H_products']
            with np.load(path.parent/'arrays.npz',allow_pickle=False) as z:arrays={k:z[k].copy() for k in z.files}
            ar=lookup[(r['arm'],r['step'])]
            for rule,aud in zip(r['rules'],ar['rules']):
                need(rule['rule']==aud['rule'],'Rule order');rule_count+=1
                if not r['eligible']:need(rule['status']==('UNCHANGED_ACCEPTED' if r['baseline']['accepted'] else 'UNCHANGED_REJECTED'),'Explicit unchanged classification')
                elif rule['gate'] is not None:need(rule['status']==('PROPOSED_ACCEPTED' if rule['gate']['accepted'] else 'PROPOSED_REJECTED'),'Explicit proposed classification')
                for k in costs[rule['rule']]:costs[rule['rule']][k]+=rule[k]
                if aud['joint_pass']:need(aud['exact']['exact_neutrality_pass'],'All accepted classifications also exact-rational neutral');exact_pass+=1
            if r['eligible']:
                detail=dict(arm=r['arm'],baseline_q_sha256=hashlib.sha256(arrays['baseline_q'].tobytes()).hexdigest(),baseline=r['baseline'],baseline_quality=ar['baseline_quality'],rules=[])
                for rule,aud in zip(r['rules'],ar['rules']):
                    q=arrays[rule['array_prefix']+'_q'] if rule['array_prefix'] else None
                    detail['rules'].append(dict(rule=rule['rule'],gate=rule['gate'],quality=aud['quality'],exact=aud['exact'],joint_pass=aud['joint_pass'],
                        changed_coordinates=len(rule['proposal'].get('changed_indices',[])),max_change=rule['proposal'].get('max_change'),
                        q_sha256=hashlib.sha256(q.tobytes()).hexdigest() if q is not None else None))
                groups[(case,r['step'])].append(detail)
    need(len(seen)==420 and rule_count==2100 and h<=2520,'Independent complete classification counts')
    items=[dict(case=c,step=s,method_endpoints=len(rows),unique_baseline_vectors=len({r['baseline_q_sha256'] for r in rows}),rows=rows) for (c,s),rows in groups.items()]
    save(HERE/'POSTHOC_DIAGNOSIS.json',dict(status='PASS_POSTHOC_SAVED_OUTCOME_CLASSIFICATION',
        endpoints=len(seen),rule_endpoints=rule_count,H_products=h,accepted_exact_neutrality_checks=exact_pass,
        geometric_cases=items,costs=costs,sources=sources,posthoc=True,new_proposals=0,new_H_products=0))
    print('PASS_POSTHOC_SAVED_OUTCOME_CLASSIFICATION',[(x['case'],x['step'],x['unique_baseline_vectors']) for x in items],flush=True)
if __name__=='__main__':main()
