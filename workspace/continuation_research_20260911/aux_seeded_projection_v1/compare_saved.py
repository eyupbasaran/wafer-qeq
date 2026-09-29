"""JSON-only independent endpoint/count readout; no scientific arrays or solves."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
LINEAR=HERE.parent/'linear_q_v1/review'
LINEAR_SHA='66703a41eca92d5ff1c284a3b8dbe8b525f61089e9d87f6ebca11ff8305864c0'
LINEAR_OUTER_SHA='48767b813726ddc3e868e0d8f8d808cfb2082083c0a8b37a64a44f9522d4ce7c'

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def need(ok,label):
    if not ok:raise ValueError(label)

def save(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')

def main():
    ap=argparse.ArgumentParser()
    for n in ('audit-sha256','outer-sha256'):ap.add_argument('--'+n,required=True)
    ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();a.output.mkdir(exist_ok=False)
    paths={HERE/'review/evidence-v1/result.json':a.audit_sha256,HERE/'review/launch-v1/result.json':a.outer_sha256,
        LINEAR/'evidence-v1/result.json':LINEAR_SHA,LINEAR/'launch-v1/result.json':LINEAR_OUTER_SHA}
    for p,pin in paths.items():need(sha(p)==pin,'Pinned saved result')
    h=json.loads((HERE/'review/evidence-v1/result.json').read_bytes());l=json.loads((LINEAR/'evidence-v1/result.json').read_bytes())
    for p in (HERE/'review/launch-v1/result.json',LINEAR/'launch-v1/result.json'):
        o=json.loads(p.read_bytes());need(o['passed'] and o['known_terminated'] and o['returncode']==0 and o['processes']==1 and o['failure'] is None,'Clean saved audit receipt')
    need(h['audit_correctness_pass'] and h['status']=='PASS_INDEPENDENT_AUXILIARY_SEEDED_PROJECTION_AUDIT','Audited hybrid sequence')
    need(l['scientific_gate_pass'] and l['status']=='PASS_INDEPENDENT_LINEAR_Q_SAVED_AUDIT','Qualified linear-q comparator')
    need([f['step'] for f in h['frames']]==[f['step'] for f in l['frames']]==list(range(997,1017)),'Complete matching window')
    rows=[]
    for hf,lf in zip(h['frames'],l['frames']):
        hc=hf['correction']['counts'];lc=lf['trace']['counts'];hq=hf['endpoint_quality'];lq=lf['trace']['endpoint_quality']
        aux=sum(f['updates']+1 for f in hf['auxiliary'].values())
        rows.append(dict(step=hf['step'],hybrid_aux_H=aux,hybrid_correction_H=hc.get('H32_krylov',0),hybrid_check_H=hc['H32_checkpoint'],
            hybrid_H=aux+hc.get('H32_krylov',0)+hc['H32_checkpoint'],linear_H=lc['H32_krylov']+lc['H32_checkpoint'],
            linear_correction_H=lc['H32_krylov'],linear_check_H=lc['H32_checkpoint'],
            hybrid_eta=hq['eta_true'],linear_eta=lq['eta_true'],hybrid_maxqerr=hq['max_charge_error'],linear_maxqerr=lq['max_charge_error'],
            hybrid_xi=hq['xi_true'],linear_xi=lq['xi_true'],hybrid_pass=hf['pointwise_joint_pass'],linear_pass=lf['independent_endpoint_pass'],
            hybrid_dependent_valid=hf['dependent_sequence_valid'],linear_dependent_valid=lf['dependent_sequence_valid'],
            hybrid_old_neutrality_pass=hq['old_absolute_neutrality_pass'],linear_old_neutrality_pass=lq['old_absolute_neutrality_pass'],
            raw_seed_pass=hf['raw_seed_quality']['joint_pass'],raw_seed_eta=hf['raw_seed_quality']['eta_true'],
            initial_checkpoint_accepted=hf['correction']['initial_checkpoint_accepted']))
    groups={}
    for name,rr in [('all',rows),('bootstrap',rows[:4]),('evaluation',rows[4:])]:
        hc=h['groups'][name];lc=l['groups'][name]['all_attempted_counts']
        hs=sum(r['hybrid_H'] for r in rr);ls=sum(r['linear_H'] for r in rr)
        need(hs==hc['total_candidate_H'],'Recount hybrid total H')
        need(ls==lc['H32_krylov']+lc['H32_checkpoint'],'Recount linear total H')
        hx=hc['candidate_counts'];ha=hx['auxiliary'];hp=hx['correction'];he=hx['extra']
        reductions=ha['logical_sum_reductions']+hp['global_scalar_reductions_fp32']+he['reconstruction_reductions']
        need(reductions==hc['total_logical_reductions'],'Recount hybrid reductions')
        valid=all(r['hybrid_pass'] and r['linear_pass'] and r['hybrid_dependent_valid'] and r['linear_dependent_valid'] for r in rr)
        groups[name]=dict(frames=len(rr),comparison_quality_valid=valid,hybrid_H=hs,linear_H=ls,
            H_change_percent=100*(hs/ls-1),hybrid_logical_reductions=reductions,linear_logical_reductions=lc['global_scalar_reductions_fp32'],
            reduction_change_percent=100*(reductions/lc['global_scalar_reductions_fp32']-1),
            hybrid_aux_H=sum(r['hybrid_aux_H'] for r in rr),hybrid_correction_H=sum(r['hybrid_correction_H'] for r in rr),
            hybrid_check_H=sum(r['hybrid_check_H'] for r in rr),linear_correction_H=sum(r['linear_correction_H'] for r in rr),
            linear_check_H=sum(r['linear_check_H'] for r in rr),
            hybrid_passes=sum(r['hybrid_pass'] for r in rr),linear_passes=sum(r['linear_pass'] for r in rr),
            raw_seed_passes=sum(r['raw_seed_pass'] for r in rr),initial_checkpoint_acceptances=sum(r['initial_checkpoint_accepted'] for r in rr),
            hybrid_max_eta=max(r['hybrid_eta'] for r in rr),linear_max_eta=max(r['linear_eta'] for r in rr),
            hybrid_max_charge_error=max(r['hybrid_maxqerr'] for r in rr),linear_max_charge_error=max(r['linear_maxqerr'] for r in rr),
            hybrid_max_xi=max(r['hybrid_xi'] for r in rr),linear_max_xi=max(r['linear_xi'] for r in rr),
            hybrid_old_neutrality_passes=sum(r['hybrid_old_neutrality_pass'] for r in rr),linear_old_neutrality_passes=sum(r['linear_old_neutrality_pass'] for r in rr))
    result=dict(status='PASS_AUDITED_JSON_COMPARISON',groups=groups,rows=rows,native_timing_claim=False,novelty_claim=False,
        scientific_sequence_quality_pass=h['scientific_sequence_quality_pass'],inputs={p.as_posix():pin for p,pin in paths.items()},
        comparison_script_sha256=sha(HERE/'compare_saved.py'),
        caveats=['An informed experiment on one already inspected trajectory, not held-out evidence.',
            'Every auxiliary solve and correction is paid; no standalone duplicate initial check.',
            'CSR and Kahan H products have different arithmetic costs; H counts are not native time.',
            'Hybrid s/t history uses 96000 bytes; linear-q history uses 24000 bytes. Neither is full per-PE memory.',
            'Current algebraic gates differ from the separately reported old absolute-neutrality criterion.'])
    for p,pin in paths.items():need(sha(p)==pin,'Immutable saved result after readout')
    save(a.output/'comparison.json',result)
    print(json.dumps(groups,indent=2,allow_nan=False))

if __name__=='__main__':main()
