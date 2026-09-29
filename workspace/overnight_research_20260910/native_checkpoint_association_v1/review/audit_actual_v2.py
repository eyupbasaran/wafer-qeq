"""Independent saved-output audit v2. No evaluator/model/solver import or trajectory.

Prospectively authorized cost: seven blocked reconstructions and seven canonical
H32-as-FP64 products. Full-row controls reuse authenticated saved checkpoint bits.
"""
import time
START=time.perf_counter()
import argparse
import ctypes
import hashlib
import json
import math
from pathlib import Path
import traceback
import numpy as np
from scipy import sparse
from independent_association import SegmentedBlockAudit,bits,online,gap_metrics,need

HERE=Path(__file__).resolve().parents[1]
RESIDENT=HERE.parent/'resident_fp32_stopping_v1'
STEPS=[16,32,48,52,55,57,58]
KEYS=('Hq32','g32','r_fresh32','eta32','charge_sum32','charge_l1_32','xi32')
PINS={
 'execution_contract':'b8118dbb0031a4e777b5565a55c6320ba522bdf0f85b44588ddd4815e8f9a6cb',
 'plan':'c35c2638f57e855ffc8ca05ca87f6dccf65ac43b58e10d5d85a5853723705455',
 'matrix':'824d251cf7d32de89a8e72a0c28b7335859d893336abb515f121e569cca1bce7',
 'bundle':'8322ff51aefb96e3954974320bad668c263baa3adf277a0b17d6d37e3f321ed3',
 'inputs':'6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331',
 'batch':'b644e1de8ca857af2448fb0e2fa18bcf0727cbfed0b0269fa688542a8a15dbcf',
 'case':'783afe251722212530d55ce58adc3511e6a53f7de020b9cf1f9c8df8d5168439',
 'vectors':'b936d8a23ebce9ed1a5bdd3d458a49c7fc38c3379706ed69e741f1b085578b62',
 'prior_audit':'c1d3484010d25e7fccba2630f8765ef13edd7bd561f1e235e925aca7c54094fe',
 'reference':'fedcad89360869545834ecddb446490e1d069d6984b32f96868bbaa918b56c36',
 'reference_gate':'97ef3d3e3b2031d24da677e7a76dd144f0f84a9c6c7a67b23726b108f901c9c1'}
CONTRACT_SHA='b8118dbb0031a4e777b5565a55c6320ba522bdf0f85b44588ddd4815e8f9a6cb'


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()


def read(path):return json.loads(Path(path).read_text(encoding='utf8'))


def rss():
    from ctypes import wintypes
    class C(ctypes.Structure):
        _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(k,ctypes.c_size_t) for k in
          ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
    a=C();a.cb=ctypes.sizeof(a);fn=ctypes.windll.psapi.GetProcessMemoryInfo
    fn.argtypes=[wintypes.HANDLE,ctypes.POINTER(C),wintypes.DWORD]
    need(fn(wintypes.HANDLE(-1),ctypes.byref(a),a.cb)!=0,'audit RSS inspection')
    return int(a.WorkingSetSize)


def expected_counts(i,nnz,full,blocked):
    return dict(production_full_H_attempts=i,production_full_H_completed=i,full_active_products_completed=i*nnz,
        full_tree_additions_completed=i*full['tree_additions'],production_blocked_H_attempts=i,
        local_block_product_attempts=40*i,local_block_products_completed=40*i,blocked_active_products_completed=i*nnz,
        blocked_local_tree_additions_completed=i*blocked['local_tree_additions'],
        blocked_global_tree_additions_completed=i*blocked['global_tree_additions'],production_blocked_H_completed=i,online_policy_evaluations=2*i)


def verify_arrays(a,source_q,saved,partials,hq,chi,den):
    need(set(a)=={'q_after','block_partials'}|{'full_'+k for k in KEYS}|{'blocked_'+k for k in KEYS},'exact checkpoint array inventory')
    bits(a['q_after'],source_q,'unchanged saved postprojection q')
    bits(a['block_partials'],partials,'every independent block partial')
    actual,decision=online(hq,chi,source_q,den)
    for k in KEYS:
        bits(a['full_'+k],np.asarray(saved[k]),'sealed full-row '+k)
        bits(a['blocked_'+k],actual[k],'independent blocked '+k)
    return decision


def check_final_receipt(receipt,result_sha,budget):
    need(set(receipt)=={'status','result_sha256','budget'} and receipt['status']=='EVALUATION_RETURN_READY' and receipt['result_sha256']==result_sha,'producer final receipt')
    final=receipt['budget']
    for k in ('prior_wall_seconds','prior_cpu_seconds','cap_seconds','cutoff_utc'):
        need(final[k]==budget[k],'final budget invariant '+k)
    for k in ('aggregate_wall_seconds','aggregate_cpu_seconds','new_active_wall_seconds','new_process_cpu_seconds','checks'):
        need(final[k]>=budget[k],'final budget progression '+k)
    need(final['aggregate_wall_seconds']<30 and final['aggregate_cpu_seconds']<30,'producer final budget bound')
    return final


def audit(args):
    out=args.evidence;result=read(out/'result.json');intent=read(out/'intent.json');inventory=read(out/'inventory.json')
    need(sha(out/'result.json')==args.result_sha256,'parent-returned producer result')
    need(result['status'] in ('PASS_BLOCKED_ASSOCIATION_FEASIBILITY','BLOCKED_ASSOCIATION_GATE_NOT_MET'),'complete scientific disposition')
    need(result['steps']==STEPS and len(result['records'])==7,'exact7 saved states')
    need(sha(HERE/'EXECUTION_CONTRACT.md')==CONTRACT_SHA,'approved28-total H-equivalent contract')
    need(sha(HERE/'model.py')==args.model_sha256 and sha(HERE/'evaluate.py')==args.evaluate_sha256,'frozen production sources')
    need(intent['source_files']=={'model.py':args.model_sha256,'evaluate.py':args.evaluate_sha256},'source entry intent')
    need(intent['production_H_evaluations']==14 and intent['independent_audit_H_equivalents']==14,'prospective evaluation accounting')
    need(set(result['sources'])==set(PINS) and result['sources']==intent['sources'],'source closure keys')
    for name,pin in PINS.items():
        entry=result['sources'][name];need(entry['sha256']==pin and sha(entry['path'])==pin and Path(entry['path']).stat().st_size==entry['bytes'],'authenticated input '+name)
    budget=result['budget'];final_receipt=read(out/'final-receipt.json')
    final_budget=check_final_receipt(final_receipt,args.result_sha256,budget)
    need(all(math.isfinite(v) and 0<=v<30 for v in (args.prior_wall,args.prior_cpu)),'trusted finite audit prior')
    need(args.prior_wall>=final_budget['aggregate_wall_seconds'] and args.prior_cpu>=final_budget['aggregate_cpu_seconds'],'outer audit prior covers producer final')
    initial_rss=rss();peak=initial_rss
    def guard():
        nonlocal peak
        need(args.prior_wall+time.perf_counter()-START<30,'inclusive30 activewall budget')
        need(args.prior_cpu+time.process_time()<30,'inclusive30 processCPU budget')
        peak=max(peak,rss());need(peak<2*1024**3,'audit sampled2GiB RSS ceiling')
    guard()
    H=sparse.load_npz(result['sources']['matrix']['path']);need(H.shape==(3000,3000) and H.nnz==1259866,'fixed matrix structure')
    with np.load(result['sources']['inputs']['path'],allow_pickle=False) as z:chi=z['chi'].copy()
    with np.load(result['sources']['vectors']['path'],allow_pickle=False) as z:
        qs=z['checkpoint_q_after'].copy();saved={k:z['checkpoint_'+k].copy() for k in KEYS};den=z['denominator'].copy()
        bits(z['last_q'],qs[-1],'original terminal q')
    prior=read(result['sources']['prior_audit']['path']);old=next(c for c in prior['cases'] if c['case_id']=='jacobi_pairwise_checkpoint')
    need(result['previous_audited_quality_scalars']==old['checkpoint_quality'],'unchanged old audited scalar evidence')
    need(prior['status']=='PASS_INDEPENDENT_RESIDENT_FP32_SAVED_AUDIT' and old['first_online_step']==58,'prior independent gate')
    case=read(result['sources']['case']['path']);need([c['step'] for c in case['checkpoints']]==STEPS,'preserved step ordering')
    with np.load(result['sources']['reference']['path'],allow_pickle=False) as z:qref=z['q_reference_h32'].copy()
    need(read(result['sources']['reference_gate']['path'])['status']=='PASS_FROZEN_PREPARATION','old reference qualification')
    segment=SegmentedBlockAudit(H);H64=H.astype(np.float64);chi64=chi.astype(np.float64)
    lengths=np.diff(H.indptr);widths=np.asarray([1<<(max(1,int(n))-1).bit_length() for n in lengths])
    full=dict(active_products=H.nnz,tree_additions=int(np.sum(widths-1)),positive_zero_padding=int(np.sum(widths)-H.nnz),
              maximum_row_width=int(widths.max()),nonempty_rows=int(np.count_nonzero(lengths)))
    need(inventory['full']==full and inventory['blocked']==segment.stats,'independent full/blocked operation inventory')
    localbytes=segment.widths.reshape(3000,40).reshape(25,120,40).sum(axis=1)*4
    need(inventory['local_tree_storage_per_pe_bytes']==localbytes.tolist(),'perPE local-tree component allocation')
    for k,v in dict(local_tree_storage_max_bytes=int(localbytes.max()),local_tree_storage_median_bytes=float(np.median(localbytes)),
        one_local_row_scratch_max_bytes=4*segment.maxwidth,resident_75_x_values_bytes=300,
        final_three_rows_40_partials_bytes=480,padded_three_rows_64_partials_bytes=768).items():need(inventory[k]==v,'memory component '+k)
    true_chi=chi64-math.fsum(chi64)/len(chi64);den64=math.sqrt(math.fsum(float(v)*float(v) for v in true_chi))
    observations=[];newarrays={};blocked_h=canonical_h=0;closure={'intent.json','inventory.json','result.json','final-receipt.json'}
    for i,step in enumerate(STEPS):
        guard();record=result['records'][i];need(record['step']==step,'record fixed order')
        name=f'checkpoint-{step:03d}.npz';jsonname=f'checkpoint-{step:03d}.json';closure.update((name,jsonname))
        need(record==read(out/jsonname) and record['arrays_file']==name and record['arrays_sha256']==sha(out/name),'checkpoint capture custody')
        with np.load(out/name,allow_pickle=False) as z:a={k:z[k].copy() for k in z.files}
        partial,hq=segment.apply(qs[i]);blocked_h+=1
        decision=verify_arrays(a,qs[i],{k:saved[k][i] for k in KEYS},partial,hq,chi,den)
        need(record['counts_after']==expected_counts(i+1,H.nnz,full,segment.stats),'exact progressive operation counts')
        for arm in ('full','blocked'):
            summary=record[arm]
            for key,arr in [('eta_online','eta32'),('xi_online','xi32'),('charge_sum_online','charge_sum32')]:need(summary[key]==float(a[arm+'_'+arr]),arm+' summary scalar')
            dec=bool(a[arm+'_eta32']<=np.float32(5e-7) and a[arm+'_xi32']<=np.float32(2**-24))
            need(summary['candidate'] is dec,arm+' candidate bit')
        need(record['full']['candidate']==case['checkpoints'][i]['online_candidate'],'preserved full-row decision')
        need(record['blocked']['candidate'] is decision and record['decision_changed']==(record['full']['candidate']!=decision),'reported decision change')
        hd=a['full_Hq32'].astype(np.float64)-a['blocked_Hq32'].astype(np.float64)
        rd=a['full_r_fresh32'].astype(np.float64)-a['blocked_r_fresh32'].astype(np.float64)
        need(record['Hq_difference_max']==float(np.max(abs(hd))) and record['Hq_difference_l2']==float(np.linalg.norm(hd)) and
             record['residual_difference_l2']==float(np.linalg.norm(rd)),'reported inter-association differences')
        # The only canonical H evaluation for this fixed state. It is audit-only.
        gradient=H64@qs[i].astype(np.float64)+chi64;canonical_h+=1
        true_residual=-(gradient-math.fsum(gradient)/len(gradient))
        q64=qs[i].astype(np.float64);charge_sum=math.fsum(q64);l1=math.fsum(abs(v) for v in q64)
        eta=math.sqrt(math.fsum(float(v)*float(v) for v in true_residual))/den64
        qerr=float(np.max(np.abs(q64-qref)));xi=abs(charge_sum)/l1 if l1 else 0.
        quality=dict(step=step,eta_true=eta,max_charge_error=qerr,charge_sum=charge_sum,xi_true=xi,
            joint_pass=bool(eta<=1e-6 and qerr<=1e-6 and xi<=2**-24),old_absolute_neutrality_pass=bool(abs(charge_sum)<=1e-10))
        need(quality==old['checkpoint_quality'][i],'recomputed fixed-q quality against old audit')
        observations.append(dict(step=step,full_online=record['full'],blocked_online=record['blocked'],
            decision_changed=record['decision_changed'],fixed_q_quality=quality,
            full_residual_gap=gap_metrics(a['full_r_fresh32'],true_residual),
            blocked_residual_gap=gap_metrics(a['blocked_r_fresh32'],true_residual),
            inter_association_Hq_max=record['Hq_difference_max'],inter_association_Hq_l2=record['Hq_difference_l2'],
            inter_association_residual_max=float(np.max(abs(rd))),inter_association_residual_l2=record['residual_difference_l2']))
        newarrays[f'checkpoint_{step}_canonical_true_residual']=true_residual
        guard()
    need(blocked_h==canonical_h==7 and result['counts']==expected_counts(7,H.nnz,full,segment.stats),'14 audit/14production counts')
    need(result['practical_gate_pass']==observations[-1]['blocked_online']['candidate'],'predeclared final-state gate')
    expected_status='PASS_BLOCKED_ASSOCIATION_FEASIBILITY' if result['practical_gate_pass'] else 'BLOCKED_ASSOCIATION_GATE_NOT_MET'
    need(result['status']==expected_status and result['full_row_all_saved_bits_match'] is True and result['all_blocked_values_finite'] is True,'scientific producer disposition')
    need({p.name for p in out.iterdir() if p.is_file()}==closure,'exact output closure')
    for entry in result['sources'].values():need(sha(entry['path'])==entry['sha256'],'preserved input remains unchanged')
    guard()
    with (args.output/'canonical-residuals.npz').open('xb') as f:np.savez_compressed(f,**newarrays)
    return dict(status='PASS_INDEPENDENT_SAVED_ASSOCIATION_AUDIT',scientific_gate_pass=result['practical_gate_pass'],
        producer_status=result['status'],observations=observations,inventory=inventory,
        producer_H_evaluations=14,independent_blocked_H_equivalents=blocked_h,canonical_audit_H_products=canonical_h,
        all_new_H_equivalents=28,source_solver_calls=0,full_row_H_recomputations_by_audit=0,
        canonical_residuals_sha256=sha(args.output/'canonical-residuals.npz'),producer_result_sha256=args.result_sha256,
        producer_budget=budget,producer_final_budget=final_budget,root_bound_prior_wall_seconds=args.prior_wall,root_bound_prior_cpu_seconds=args.prior_cpu,audit_sampled_initial_rss_bytes=initial_rss,audit_sampled_peak_rss_bytes=peak,
        audit_sampled_additional_rss_bytes=peak-initial_rss,
        scope='Same7 saved q values; no new trajectory, native emulation, device execution or speed claim')


def main():
    p=argparse.ArgumentParser();p.add_argument('--evidence',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    for name in ('result','model','evaluate'):p.add_argument('--'+name+'-sha256',required=True)
    p.add_argument('--prior-wall',type=float,required=True);p.add_argument('--prior-cpu',type=float,required=True)
    a=p.parse_args();a.output.mkdir()
    try:r=audit(a)
    except BaseException as exc:r=dict(status='FAIL_INDEPENDENT_ASSOCIATION_AUDIT',error=repr(exc),traceback=traceback.format_exc())
    wall=time.perf_counter()-START;cpu=time.process_time()
    r.update(auditor_sha256=sha(__file__),independent_model_sha256=sha(Path(__file__).with_name('independent_association.py')),
        audit_active_wall_seconds=wall,audit_whole_process_cpu_seconds=cpu)
    if 'producer_budget' in r:
        r['aggregate_wall_seconds_after_audit']=a.prior_wall+wall
        r['aggregate_cpu_seconds_after_audit']=a.prior_cpu+cpu
    if r.get('aggregate_wall_seconds_after_audit',0)>=30 or r.get('aggregate_cpu_seconds_after_audit',0)>=30:
        r['status']='FAIL_FINAL_AUDIT_BUDGET_EXCEEDED'
    with (a.output/'result.json').open('x',encoding='utf8') as f:json.dump(r,f,indent=2,allow_nan=False)
    print(json.dumps({k:v for k,v in r.items() if k not in ('observations','inventory')},indent=2))
    return 0 if r['status'].startswith('PASS_') else 2

if __name__=='__main__':raise SystemExit(main())
