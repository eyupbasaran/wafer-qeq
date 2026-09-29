"""Source-conditioned integer ledger from saved JSON; never import/run solvers.

No network, subprocess, NPZ access, scientific libraries, H application, new
trajectory, native invocation or hardware-performance estimate is performed.
"""
import argparse
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import time

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
STEPS = list(range(997, 1017))
PINS = {
    'linear_q_v1/candidate/core.py':'0da944a435fd174bb8fd42b8e4ddb9c3b48a4a50e4ceb4c650e395a965d5220a',
    'source_dual_history_v1/kernel.py':'43baf050c591daf14b062f3fdb605f833f0c50039decdcfe018ed7ca828e54f8',
    'aux_seeded_projection_v1/driver.py':'14b84545358c7575f3f2169171cad35c7663afea4ad1ce87ec1ea99ef6e54e66',
}
LIMITATIONS = [
    'Prospective source-conditioned packing schedule, not observed native allreduce calls or latency.',
    'Preserves source macro-operation and algorithmic checkpoint/return boundaries; not a globally optimal schedule or a lower bound.',
    'Same competent within-operation packing is applied to both host controls, without speculative branch work or batching the separately invoked s/t solves.',
    'A packed phase corresponds to one prospective vector SUM only if ownership, FP32 association, synchronization and failure semantics are qualified natively.',
    'Counts exclude SpMV transport, wrapper/entrypoint barriers, finite/positivity/error aggregation, copies, local vector work, and reference/audit operations.',
    'Scalar pHp remains a positivity guard; pPHp remains the alpha denominator. Both two-pass projections are retained.',
    'No multiplication by native192 cycle measurements: full-water mapping, complete Kahan checkpoint implementation and end-to-end cost remain unqualified.',
    'Saved accepted branch trajectories are conditioned on the existing host arithmetic; native reassociation could change branches and counts.',
    'Packing pHp with sum(Hp), or auxiliary bnorm with rho, moves available reductions across intermediate numeric guard checks. Guard order can be retained before consuming results, but failed-path work and failure-status precedence need separate qualification; this ledger covers saved successful paths only.',
]


def need(ok, message):
    if not ok:
        raise ValueError(message)


def nonnegative(value, label):
    need(type(value) is int and value >= 0, 'Nonnegative integer: ' + label)
    return value


def phase(sums, needs):
    return dict(sums=sums, dependency=needs)


CATALOG = {
 'projected_setup': [
   phase(['sum(chi)'], 'Resident chi and w; first chi projection.'),
   phase(['sum(rounded first-pass Pchi)'], 'First mean subtracted in FP32.'),
   phase(['sum((-P2chi)^2)', 'sum(w)'], 'Second projection rounded; both local norm and w terms available. Setup guard precedes checkpoint.')],
 'projected_checkpoint': [
   phase(['sum(q_before)'], 'Checkpoint branch has been taken.'),
   phase(['sum(rounded first-pass Pq)'], 'First charge projection rounded.'),
   phase(['sum(H(P2q)+chi)'], 'Second charge projection rounded, then complete Hq and gradient addition.'),
   phase(['sum(rounded first-pass Pg)'], 'First gradient projection rounded.'),
   phase(['sum(fresh^2)', 'sum(q_after)', 'sum(abs(q_after))'], 'Second gradient projection/negation rounded; all final statistic terms available.')],
 'projected_update_before_branch': [
   phase(['sum(p_candidate)'], 'Existing r, p and rho.'),
   phase(['sum(rounded first-pass Pp)'], 'First search projection rounded.'),
   phase(['dot(p,Hp)', 'sum(Hp)'], 'Second search projection and H product complete. Preserve pHp guard before consuming mean to form PHp.'),
   phase(['dot(p,PHp)'], 'Rounded PHp formed from previous mean; alpha uses this value, not pHp.'),
   phase(['sum(r-alpha*PHp)'], 'Alpha known; rounded residual update.'),
   phase(['sum(rounded first-pass Pr)'], 'First residual projection rounded.'),
   phase(['sum(r_after^2)'], 'Second residual projection rounded; norm/eta must precede checkpoint decision.')],
 'constrained_preconditioner': [
   phase(['sum(B*r)'], 'Chosen residual known after checkpoint/no-checkpoint branch; local B*r formed.'),
   phase(['dot(r,z)'], 'Constraint scalar known and z=B*r-w*sum(B*r)/d rounded.')],
 'auxiliary_initialization': [
   phase(['sum(b*b)', 'dot(r,B*r)'], 'Initial Hx, r=b-Hx and z=B*r exist before reduction. Preserve bnorm and rho validation before eta.')],
 'auxiliary_update': [
   phase(['dot(d,Hd)'], 'Current d and H product available.'),
   phase(['dot(r_new,B*r_new)'], 'Curvature determined alpha, then rounded x/r/z updates. Not packable with old curvature.')],
 'charge_reconstruction': [
   phase(['sum(s)', 'sum(t)'], 'Both separately invoked auxiliary solves returned SOURCE_TARGET; denominator check precedes q=s-(sum(s)/sum(t))*t.')],
}


def logical_count(catalog):
    return sum(len(p['sums']) for p in CATALOG[catalog])


def expected_sum_counts(updates, checkpoints, preconditioners):
    u, c, p = updates, checkpoints, preconditioners
    return dict(sum32_projection_initial=2, sum32_recursive_denominator=1, sum32_constraint_setup=1,
        sum32_projection_charge_checkpoint=2*c, sum32_projection_replacement=2*c,
        sum32_online_norm=c, sum32_online_charge=c, sum32_online_abs_charge=c,
        sum32_projection_search=2*u, sum32_pHp=u, sum32_projection_operator=u,
        sum32_pPHp=u, sum32_projection_residual=2*u, sum32_recursive_norm=u,
        sum32_constraint=p, sum32_rho=p)


def projected(record):
    need(record['status']=='ONLINE_CANDIDATE_RETURNED', 'Only complete accepted saved projected traces')
    counts = record['counts']
    need(not record.get('partial_costs_not_certified', False), 'No partial projected ledger')
    u = nonnegative(counts.get('completed_updates', 0), 'completed updates')
    checkpoints, events, pres = record['checkpoints'], record['steps'], record['preconditioner_events']
    c, p = len(checkpoints), len(pres)
    need(c>=1 and len(events)==u, 'Saved update/checkpoint counts')
    need([e['step'] for e in events]==list(range(1,u+1)) and all(e['completed'] is True for e in events), 'Complete contiguous steps')
    expected = expected_sum_counts(u,c,p)
    actual = {k:nonnegative(v,k) for k,v in counts.items() if k.startswith('sum32_')}
    need({k:v for k,v in actual.items() if v}=={k:v for k,v in expected.items() if v}, 'All named scalar sums reconcile exactly')
    logical = 4 + 7*c + 8*u + 2*p
    need(counts['global_scalar_reductions_fp32']==logical==sum(actual.values()), 'Global logical scalar counter')
    need(counts['H32_checkpoint']==c and counts.get('H32_krylov',0)==u, 'Saved H counts')
    need(counts.get('constrained_inverse_actions',0)==p, 'Saved constrained inverse count')
    cpsteps=[cp['step'] for cp in checkpoints]
    need(cpsteps==sorted(set(cpsteps)) and cpsteps[0]==0 and cpsteps[-1]==u, 'Initial and terminal checkpoint sequence')
    need(checkpoints[0]['reasons']==['INITIAL_PAID_CHECKPOINT'], 'Paid initial checkpoint')
    need(checkpoints[-1]['online_candidate'] is True and not checkpoints[-1]['restart'], 'Terminal accepted checkpoint')
    need(all(cp['online_candidate'] is False for cp in checkpoints[:-1]), 'No continuing accepted checkpoint')
    checkpoint_delta={k:v for k,v in expected_sum_counts(0,1,0).items() if k not in ('sum32_projection_initial','sum32_recursive_denominator','sum32_constraint_setup') and v}
    for cp in checkpoints:
        before,after=cp['counts_before'],cp['counts_after_online']
        delta={k:after.get(k,0)-before.get(k,0) for k in set(before)|set(after) if k.startswith('sum32_') and after.get(k,0)!=before.get(k,0)}
        need(delta==checkpoint_delta and after['global_scalar_reductions_fp32']-before['global_scalar_reductions_fp32']==7, 'Each checkpoint paid seven scalar sums')
        if cp['restart']:
            restart=cp['counts_after_restart']
            rd={k:restart.get(k,0)-after.get(k,0) for k in set(after)|set(restart) if k.startswith('sum32_') and restart.get(k,0)!=after.get(k,0)}
            need(rd=={'sum32_constraint':1,'sum32_rho':1}, 'Restart preconditioner retains two dependent sums')
    expected_pres=[] if u==0 else [('INITIAL',0)]
    for e in events:
        step=e['step'];transition=e['transition']
        if step==u:
            need(transition=='RETURN_ONLINE_CANDIDATE', 'Terminal transition')
        elif step in cpsteps:
            need(transition=='RESTART', 'Checkpoint continuation must restart')
            expected_pres.append(('RESTART',step))
        else:
            need(transition=='BETA', 'Ordinary continuation must use beta')
            expected_pres.append(('RECURRENCE',step))
    need([(e['origin'],e['step']) for e in pres]==expected_pres, 'Exact executed preconditioner events; no speculative preconditioner')
    restarts=sum(cp['restart'] for cp in checkpoints)
    need(restarts==counts.get('restarts',0)==counts.get('residual_replacements',0), 'Restart counts')
    ordinary=sum(e['transition']=='BETA' for e in events)
    need(ordinary==counts.get('division32_beta',0), 'Ordinary beta count')
    parts=dict(setup=3,checkpoint=5*c,update_before_branch=7*u,preconditioner=2*p)
    return dict(updates=u, checkpoints=c, preconditioners=p, ordinary_continuations=ordinary,
        restarts=restarts, logical_scalar_sums=logical, prospective_sum_phases=sum(parts.values()),
        phase_parts=parts, H_products=u+c, saved_checkpoint_steps=cpsteps,
        saved_checkpoint_reasons=[cp['reasons'] for cp in checkpoints],
        sum_counter_checks=len(expected), checkpoint_delta_checks=c,
        formulas=dict(logical='4+7*C+8*U+2*P',phases='3+5*C+7*U+2*P'))


def auxiliary(record):
    need(record['status']=='SOURCE_TARGET', 'Complete source-target auxiliary solve')
    u=nonnegative(record['updates'],'auxiliary updates')
    counts=record['counts']
    need(counts['completed_updates']==u and counts['logical_sum_reductions']==2+2*u, 'Auxiliary logical sum formula')
    need(counts['initial_H_products']==1 and counts['krylov_H_products']==u, 'Auxiliary H formula')
    return dict(updates=u,logical_scalar_sums=2+2*u,prospective_sum_phases=1+2*u,H_products=1+u,
                phase_parts=dict(initialization=1,updates=2*u))


class Reader:
    def __init__(self,base):
        self.base=Path(base);self.inputs={}
    def raw(self,name):
        path=self.base/name
        need(path.suffix in ('.json','.py','.md'), 'Only bounded source/JSON reads; no arrays')
        need(path.is_file() and not path.is_symlink() and path.stat().st_size<5*1024**2,'Bounded regular source')
        raw=path.read_bytes()
        self.inputs[name]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
        return raw
    def json(self,name):
        return json.loads(self.raw(name))
    def pin(self,name,expected):
        raw=self.raw(name)
        need(self.inputs[name]['sha256']==expected,'Pinned source: '+name)
        return raw.decode('utf8')


def aggregate(rows):
    return {key:sum(r[key] for r in rows) for key in ('logical_scalar_sums','prospective_sum_phases','H_products')}


def build(base=BASE):
    reader=Reader(base)
    sources={name:reader.pin(name,pin) for name,pin in PINS.items()}
    source_functions={name:{n.name:dict(start=n.lineno,end=n.end_lineno) for n in ast.walk(ast.parse(text))
                           if isinstance(n,ast.FunctionDef)} for name,text in sources.items()}
    reader.raw('native_reduction_packing_v1/FEASIBILITY.md')
    linear_summary=reader.json('linear_q_v1/candidate/evidence-v1/result.json')
    aux_summary=reader.json('aux_seeded_projection_v1/evidence-v1/result.json')
    linear_audit=reader.json('linear_q_v1/review/evidence-v1/result.json')
    aux_audit=reader.json('aux_seeded_projection_v1/review/evidence-v1/result.json')
    need(linear_summary['status']=='COMPLETE_ONLINE_CANDIDATE_SEQUENCE','Complete linear sequence')
    need(aux_summary['status']=='COMPLETE_AUXILIARY_SEEDED_SEQUENCE','Complete auxiliary-seeded sequence')
    for summary in (linear_summary,aux_summary):
        need(summary['expected_steps']==STEPS and summary['bootstrap_steps']==STEPS[:4]
             and summary['evaluation_steps']==STEPS[4:] and not summary['uncompleted_steps'],'Exact common twenty-frame cohort')
        need([f['step'] for f in summary['frames']]==STEPS,'Exact saved frame order')
    need(linear_audit['status']=='PASS_INDEPENDENT_LINEAR_Q_SAVED_AUDIT' and linear_audit['scientific_gate_pass'] is True,'Prior qualified linear control')
    need(aux_audit['status']=='PASS_INDEPENDENT_AUXILIARY_SEEDED_PROJECTION_AUDIT'
         and aux_audit['audit_correctness_pass'] is True and aux_audit['scientific_sequence_quality_pass'] is True,'Prior qualified auxiliary-seeded control')
    need(linear_audit['candidate_result_sha256']==reader.inputs['linear_q_v1/candidate/evidence-v1/result.json']['sha256'],'Linear audit binds saved sequence')
    aux_audit_input={Path(k).as_posix():v for k,v in aux_audit['inputs'].items()}
    aux_summary_path=(Path(base)/'aux_seeded_projection_v1/evidence-v1/result.json').as_posix()
    need(aux_audit_input[aux_summary_path]==reader.inputs['aux_seeded_projection_v1/evidence-v1/result.json'],'Auxiliary audit binds saved sequence')
    frames=[]
    for ls,aus in zip(linear_summary['frames'],aux_summary['frames']):
        step=ls['step']
        lp=f'linear_q_v1/candidate/evidence-v1/frame-{step}/result.json'
        ap=f'aux_seeded_projection_v1/evidence-v1/frame-{step}/result.json'
        cp=f'aux_seeded_projection_v1/evidence-v1/frame-{step}/correction/result.json'
        linear=reader.json(lp);aux=reader.json(ap);correction=reader.json(cp)
        need(reader.inputs[lp]['sha256']==ls['result_sha256'] and ls['counts']==linear['counts'],'Linear frame parent binding')
        need(reader.inputs[ap]['sha256']==aus['result_sha256'],'Auxiliary frame parent binding')
        need(reader.inputs[cp]['sha256']==aux['correction']['result_sha256'] and correction['counts']==aux['correction']['counts'],'Correction parent binding')
        need(aux['auxiliary']==aus['auxiliary'] and aux['extra_counts']==aus['extra_counts'],'Auxiliary copied ledger binding')
        need(aux['status']=='ONLINE_CANDIDATE_RETURNED' and aux['history_committed'] is True,'Accepted committed auxiliary frame')
        need(linear['bundle_sha256']==aux['bundle_sha256'],'Same input bundle')
        need(aux['extra_counts']['reconstruction_reductions']==2,'Paid reconstruction scalar sums')
        l=projected(linear);p=projected(correction)
        a={label:auxiliary(aux['auxiliary'][label]) for label in ('s','t')}
        rec=dict(logical_scalar_sums=2,prospective_sum_phases=1,H_products=0)
        combined=aggregate([p,*a.values(),rec])
        frames.append(dict(step=step,cohort='bootstrap' if step<=1000 else 'evaluation',linear_q_v1=l,
            aux_seeded_projection_v1=dict(projected_correction=p,auxiliary=a,reconstruction=rec,**combined)))
    groups={}
    for name,selected in [('bootstrap',frames[:4]),('evaluation',frames[4:]),('all',frames)]:
        lin=aggregate([f['linear_q_v1'] for f in selected])
        aux=aggregate([f['aux_seeded_projection_v1'] for f in selected])
        correction=aggregate([f['aux_seeded_projection_v1']['projected_correction'] for f in selected])
        auxiliary_only=aggregate([v for f in selected for v in f['aux_seeded_projection_v1']['auxiliary'].values()])
        need(lin['logical_scalar_sums']==linear_summary['aggregate_counts'][name]['global_scalar_reductions_fp32'],'Linear whole/cohort counter reconciliation')
        upstream=aux_summary['aggregate'][name]
        need(upstream['complete_cost_ledger'] is True and upstream['frames']==len(selected),'Complete auxiliary group')
        need(correction['logical_scalar_sums']==upstream['correction']['global_scalar_reductions_fp32'],'Correction cohort reconciliation')
        need(auxiliary_only['logical_scalar_sums']==upstream['auxiliary']['logical_sum_reductions'],'Auxiliary cohort reconciliation')
        need(aux['logical_scalar_sums']==correction['logical_scalar_sums']+auxiliary_only['logical_scalar_sums']+upstream['extra']['reconstruction_reductions'],'Combined cohort reconciliation')
        groups[name]=dict(steps=[f['step'] for f in selected],frames=len(selected),linear_q_v1=lin,
            aux_seeded_projection_v1=aux,auxiliary_only=auxiliary_only,projected_correction_only=correction,
            reconstruction=dict(logical_scalar_sums=2*len(selected),prospective_sum_phases=len(selected)),
            auxiliary_seeded_minus_linear=dict(logical_scalar_sums=aux['logical_scalar_sums']-lin['logical_scalar_sums'],
                prospective_sum_phases=aux['prospective_sum_phases']-lin['prospective_sum_phases'],H_products=aux['H_products']-lin['H_products']))
    return dict(status='PASS_SOURCE_CONDITIONED_PHASE_LEDGER',schema='collective-phase-ledger-v1',
        groups=groups,frames=frames,phase_catalog=CATALOG,source_functions=source_functions,
        limitations=LIMITATIONS,inputs=reader.inputs,source_pins=PINS,
        ordinary_projected_continuation_phases=9,isolated_checkpoint_phases=5,
        native_allreduce_calls_observed=None,solver_invocations=0,H_applications=0,scientific_array_reads=0,
        scientific_array_operations=0,network_calls=0,
        arithmetic_scope='Only integer bookkeeping on existing counters and trace-event metadata; no solver or scientific arithmetic rerun')


def markdown(result):
    text=['# Source-conditioned collective phase ledger','',
      'Both qualified host controls receive the same dependency-preserving packing. These are prospective SUM phases, not observed native calls or a latency estimate.','',
      '| Cohort | Control | Saved logical scalar sums | Prospective packed SUM phases | Saved H products |',
      '|---|---|---:|---:|---:|']
    for group in ('bootstrap','evaluation','all'):
        g=result['groups'][group]
        for control in ('linear_q_v1','aux_seeded_projection_v1'):
            r=g[control]
            text.append(f"| {group} ({g['steps'][0]}–{g['steps'][-1]}) | {control} | {r['logical_scalar_sums']} | {r['prospective_sum_phases']} | {r['H_products']} |")
    text += ['', 'For one projected invocation, C is the number of checkpoints, U completed updates and P actually executed preconditioners. Logical sums = 4 + 7C + 8U + 2P; packed phases = 3 + 5C + 7U + 2P. An ordinary continuation has seven pre-branch phases plus two preconditioner phases. A checkpoint-terminal update has seven plus five; a checkpoint-restart update adds another two. Initial paid checkpoint and initial preconditioning are counted separately.', '',
      'Each auxiliary solve has 2 + 2U logical sums and 1 + 2U packed phases. The s and t solves remain sequential source invocations. Reconstruction has two logical sums and one packed phase after both endpoints. This is the auxiliary-seeded projected control, not a pure auxiliary competitor.', '',
      '## Explicit phase dependencies','']
    for name,phases in CATALOG.items():
        text += [f"### {name}: {logical_count(name)} logical sums → {len(phases)} phases",'']
        text += [f"{i}. [{'; '.join(p['sums'])}] — {p['dependency']}" for i,p in enumerate(phases,1)]
        text.append('')
    text += ['## Limits',''] + ['- '+v for v in LIMITATIONS]
    text += ['', 'Every saved per-frame logical counter, checkpoint delta, restart preconditioner delta and cohort aggregate is reconciled. Source hashes, input hashes, source-function line locations and every frame are retained in result.json. Existing independent audit receipts bind the saved sequences; this ledger does not repeat their scientific computations.', '']
    return '\n'.join(text)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=False)
    started=time.monotonic();result={'status':'FAIL_PHASE_LEDGER'}
    try:
        result=build()
        with (args.output/'LEDGER.md').open('x',encoding='utf8') as f:f.write(markdown(result))
        returncode=0
    except BaseException as exc:
        result['error']=repr(exc);returncode=2
    result['wall_seconds']=time.monotonic()-started
    result['ledger_source_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    with (args.output/'result.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:v for k,v in result.items() if k in ('status','error','groups','wall_seconds')},indent=2))
    return returncode


if __name__=='__main__':raise SystemExit(main())
