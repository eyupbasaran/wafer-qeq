"""Integer/source ledger only: no solver imports, arrays, H products or network."""
import argparse
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import time

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]/'continuation_research_20260911'
STEPS=list(range(997,1017))
PINS={
 'reliable_auxiliary_v1/kernel.py':'1be1488d1fed68389222d90d21b119cafb7c074d7bf88d0ea2fb55337c099aba',
 'reliable_auxiliary_v1/driver.py':'c5f574da2a39b96c7f1e53a128e2e671ab983c3d29a5f0b0a8e81644fd379735',
 'linear_q_v1/candidate/core.py':'0da944a435fd174bb8fd42b8e4ddb9c3b48a4a50e4ceb4c650e395a965d5220a',
 'native_checkpoint_v1/phase_ledger/ledger.py':'b36de4d55796ac032b3b826caab2295d7182d1ab841762b0256e8e6b10305261',
 'native_checkpoint_v1/phase_ledger/evidence-v2/result.json':'a16838b7d023beab09185a57877f2767c91b7e5812c0aaf80251b931ca8bbabb',
 'reliable_auxiliary_v1/evidence-v1/result.json':'d2c28515e95651a7beaee14824953c539dbd6f3b72ebb482f07d8e15cf49ebb7',
 'reliable_auxiliary_v1/review/evidence-v1/result.json':'2378772f7f6c54965b72d8b768cf421879188862bf8486dedc81882e3dd0ac7f',
 'reliable_auxiliary_v1/comparison-v1/comparison.json':'fc9620dbf245341d2f252f2718fbe0f05ea2c9f9a14dc9b00cc9cbf7a3bbe2ed',
}
LIMITATIONS=[
 'Prospective successful-path SUM schedule; no observed native collective count or time.',
 'Same macro-operation packing as old ledger; no cross-solve/residual/branch batching or global optimality claim.',
 'Guard order must be retained before using packed results; distributed failure/finite/positivity consensus is unqualified and unpriced.',
 'SpMV communication, barriers, vector operations, history traffic and dynamic memory costs are outside the phase count.',
 'Native reassociation can alter accepted trajectories, so these saved host counts cannot transfer automatically to a native solver.',
 'No 192-row timing extrapolation, solver rerun, endpoint requalification or speedup claim.',
 'Csum is a simplifying equal-cost-per-packed-phase symbol. Width-resolved costs are provided; no physical calibration is assumed.',
]


def need(ok,label):
    if not ok:raise ValueError(label)


def nn(value,label):
    need(type(value) is int and value>=0,'Nonnegative integer '+label)
    return value


def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


class Reader:
    def __init__(self,base=BASE):self.base=Path(base).resolve();self.inputs={}
    def raw(self,name):
        path=(self.base/name).resolve()
        need(path.is_relative_to(self.base) and path.suffix in ('.json','.py','.md'),'Bounded source/JSON path only')
        need(path.is_file() and not path.is_symlink() and path.stat().st_size<5*1024**2,'Bounded regular file')
        raw=path.read_bytes();self.inputs[name]=identity(raw)
        if name in PINS:need(self.inputs[name]['sha256']==PINS[name],'Frozen input '+name)
        return raw
    def json(self,name):return json.loads(self.raw(name))
    def bound(self,name,audit):
        value=self.json(name)
        need(audit['inputs'].get((self.base/name).as_posix())==self.inputs[name],'Prior audit input binding '+name)
        return value
    def verify(self):
        for name,pin in self.inputs.items():need(identity((self.base/name).read_bytes())==pin,'Input unchanged '+name)


def source_catalog(text):
    """Read literal phase declarations by AST; never import the old generator."""
    assign=[x for x in ast.parse(text).body if isinstance(x,ast.Assign)
            and any(isinstance(t,ast.Name) and t.id=='CATALOG' for t in x.targets)]
    need(len(assign)==1 and isinstance(assign[0].value,ast.Dict),'Literal old catalog')
    catalog={}
    for key,seq in zip(assign[0].value.keys,assign[0].value.values):
        need(isinstance(seq,ast.List),'Phase list');phases=[]
        for call in seq.elts:
            need(isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and call.func.id=='phase'
                 and len(call.args)==2 and not call.keywords,'Literal phase constructor')
            phases.append(dict(sums=ast.literal_eval(call.args[0]),dependency=ast.literal_eval(call.args[1])))
        catalog[ast.literal_eval(key)]=phases
    return catalog


def coordinates(counts):
    need(set(counts)=={'auxiliary','charge','extra'},'Exact counter groups')
    for group in counts.values():
        need(type(group) is dict,'Counter group mapping')
        for key,value in group.items():nn(value,key)
    a,c,e=(counts[k] for k in ('auxiliary','charge','extra'))
    sums={k:v for k,v in c.items() if k.startswith('sum32_') and v}
    need(sum(sums.values())==c.get('global_scalar_reductions_fp32',0),'Named charge scalar sums')
    return dict(aux_sums=a.get('logical_sum_reductions',0),charge_sums=sum(sums.values()),
        reconstruction_sums=e.get('reconstruction_reductions',0),ordinary_H=a.get('initial_H_products',0)+a.get('krylov_H_products',0),
        accurate_H=a.get('fresh_residual_H_products',0)+c.get('H32_checkpoint',0),
        initial_H=a.get('initial_H_products',0),krylov_H=a.get('krylov_H_products',0),
        fresh_H=a.get('fresh_residual_H_products',0),check_H=c.get('H32_checkpoint',0),
        updates=a.get('completed_updates',0),invocations=a.get('pcg_invocations',0),**sums)


def difference(after,before):
    return {k:after.get(k,0)-before.get(k,0) for k in set(after)|set(before) if after.get(k,0)!=before.get(k,0)}


def delta(event):
    d=difference(coordinates(event['counts_after']),coordinates(event['counts_before']))
    need(all(v>=0 for v in d.values()),'Monotone event counters')
    return d


def nonzero(d):return {k:v for k,v in d.items() if v}


def units(event,catalog):
    """Validate every sum/H delta and attach width-resolved macro-operation phases."""
    kind=event['kind'];d=delta(event);u=0
    expected={};parts=[]
    if kind=='prediction':
        expected=dict(charge_sums=3,sum32_projection_initial=2,sum32_recursive_denominator=1)
        parts=[('auxiliary_charge_setup',1)]
    elif kind=='solve':
        need(event['status']=='INNER_CANDIDATE','Accepted inner invocation')
        u=nn(event['updates'],'updates');nn(event['budget'],'budget')
        need(u<=event['budget'],'Invocation update budget')
        need(event['role'] in ('initial','refinement') and event['target_mode']==
             ('SOURCE_ETA_1E6' if event['role']=='initial' else 'RHO_FRACTION_001'),'Executed target mode')
        expected=dict(aux_sums=2+2*u,ordinary_H=1+u,initial_H=1,krylov_H=u,updates=u,invocations=1)
        parts=[('auxiliary_initialization',1),('auxiliary_update',u)]
    elif kind=='residual':
        need(event['disposition']=='ACTIVE','Only observed ACTIVE residual branch admitted')
        expected=dict(aux_sums=1,accurate_H=1,fresh_H=1)
        parts=[('fresh_auxiliary_residual',1)]
    elif kind=='check':
        need(type(event['accepted']) is bool,'Explicit checkpoint decision')
        expected=dict(charge_sums=7,reconstruction_sums=2,accurate_H=1,check_H=1,
            sum32_projection_charge_checkpoint=2,sum32_projection_replacement=2,
            sum32_online_norm=1,sum32_online_charge=1,sum32_online_abs_charge=1)
        parts=[('charge_reconstruction',1),('projected_checkpoint',1)]
    else:raise ValueError('Only non-overlapping paid event units')
    need(d==nonzero(expected),'Exact sum/H delta for '+event['label'])
    widths=Counter()
    for name,multiplicity in parts:
        for phase in catalog[name]:widths[len(phase['sums'])]+=multiplicity
    logical=d.get('aux_sums',0)+d.get('charge_sums',0)+d.get('reconstruction_sums',0)
    need(logical==sum(width*count for width,count in widths.items()),'Packed payload preserves logical sums')
    return dict(kind=kind,label=event['label'],logical_scalar_sums=logical,
        prospective_sum_phases=sum(widths.values()),phase_width_counts=dict(widths),parts=parts,
        ordinary_H=d.get('ordinary_H',0),accurate_H=d.get('accurate_H',0),updates=u,
        invocations=d.get('invocations',0),fresh_H=d.get('fresh_H',0),check_H=d.get('check_H',0))


def aggregate(rows):
    out={k:sum(r[k] for r in rows) for k in ('logical_scalar_sums','prospective_sum_phases','ordinary_H','accurate_H','updates','invocations','fresh_H','check_H')}
    widths=Counter()
    for row in rows:widths.update({int(k):v for k,v in row['phase_width_counts'].items()})
    out['phase_width_counts']=dict(widths);out['total_H']=out['ordinary_H']+out['accurate_H']
    return out


def frame_ledger(frame,records,catalog):
    need(frame['status']=='FIRST_ACCEPTED' and frame['history_committed'] is True
         and not frame.get('partial_costs_not_certified',False),'Completed accepted frame')
    rounds=nn(frame['refinement_rounds'],'rounds');need(rounds==2,'Observed frozen two-round trajectory')
    grammar=[('prediction','predictor'),('solve','s-initial'),('solve','t-initial'),('check','check-00')]
    for r in range(1,rounds+1):
        grammar += [('residual',f's-residual-{r:02d}'),('solve',f's-refine-{r:02d}'),
                    ('residual',f't-residual-{r:02d}'),('solve',f't-refine-{r:02d}'),
                    ('commit',f'round-{r:02d}'),('check',f'check-{r:02d}')]
    need([(e['kind'],e['label']) for e in records]==grammar,'Exact executed event order')
    need(records==frame['kernel_events'],'Frame event metadata equals bound receipts')
    need([e for e in records if e['kind']=='solve']==frame['solves'],'Solve list agrees')
    checks=[e for e in records if e['kind']=='check'];need(checks==frame['checks'],'Check list agrees')
    need([e['accepted'] for e in checks]==[False,False,True],'First accepted checkpoint; rejected work paid')
    last={};paid=[];round_start={};updated=dict(s=0,t=0)
    for e in records:
        before=coordinates(e['counts_before']);after=coordinates(e['counts_after'])
        if e['kind']=='commit':
            need(nonzero(before)==nonzero(round_start[e['round']]),'Commit starts at nested round boundary')
            need(nonzero(after)==nonzero(last),'Commit overlaps nested counts; no new sum/H work')
            need(e['counts_scope']=='entire_round_including_nested_residual_and_solve_events'
                 and e['dispositions']=={'s':'ACTIVE','t':'ACTIVE'},'Declared commit overlap')
        else:
            need(nonzero(before)==nonzero(last),'Counter chain between paid events')
            if e['kind']=='residual' and e['rhs']=='s':round_start[e['round']]=before
            unit=units(e,catalog);paid.append(unit)
            if e['kind']=='solve':updated[e['rhs']]+=e['updates']
        need(e['cumulative_updates']==updated,'Per-RHS cumulative executed updates')
        last=after
    need(nonzero(last)==nonzero(coordinates(frame['counts'])),'Final saved frame counters')
    need(frame['updates']==updated,'Frame update totals')
    total=aggregate(paid)
    need(total['ordinary_H']==last['ordinary_H'] and total['accurate_H']==last['accurate_H'],'All frame H work accounted')
    need(total['logical_scalar_sums']==last['aux_sums']+last['charge_sums']+last['reconstruction_sums'],'All frame logical sums accounted')
    return dict(step=frame['step'],cohort='bootstrap' if frame['step']<=1000 else 'evaluation',
        paid_events=paid,commit_events_not_double_counted=rounds,event_metadata_count=len(records),
        rejected_checks=2,accepted_checks=1,vector_history_counts_unpriced=frame['counts']['extra'],**total)


def build(base=BASE):
    reader=Reader(base)
    source={name:reader.raw(name).decode('utf8') for name in PINS if name.endswith('.py')}
    old=reader.json('native_checkpoint_v1/phase_ledger/evidence-v2/result.json')
    need(old['status']=='PASS_SOURCE_CONDITIONED_PHASE_LEDGER','Completed old ledger')
    original=source_catalog(source['native_checkpoint_v1/phase_ledger/ledger.py'])
    need(original==old['phase_catalog'],'Old phase catalog source binding')
    catalog={k:original[k] for k in ('auxiliary_initialization','auxiliary_update','charge_reconstruction','projected_checkpoint')}
    catalog['auxiliary_charge_setup']=[*original['projected_setup'][:2],
        dict(sums=['sum((-P2chi)^2)'],dependency='Both chi projections complete; norm defines common checkpoint denominator. No sum(w) is executed by this auxiliary source.')]
    catalog['fresh_auxiliary_residual']=[dict(sums=['dot(r,B*r)'],dependency='Fresh accurate Hx completed, r=b-Hx and B*r exist; rho0 defines the subsequent correction target. Preserve residual/solve boundary.')]
    summary=reader.json('reliable_auxiliary_v1/evidence-v1/result.json')
    audit=reader.json('reliable_auxiliary_v1/review/evidence-v1/result.json')
    compare=reader.json('reliable_auxiliary_v1/comparison-v1/comparison.json')
    need(summary['status']=='COMPLETE_RELIABLE_AUXILIARY_SEQUENCE' and summary['passed'] is True,'Completed saved sequence')
    need(summary['expected_steps']==STEPS and summary['bootstrap_steps']==STEPS[:4]
         and summary['evaluation_steps']==STEPS[4:] and summary['uncompleted_steps']==[],'Exact frozen cohort')
    need(audit['status']=='PASS_INDEPENDENT_RELIABLE_AUXILIARY_AUDIT' and audit['audit_correctness_pass'] is True
         and audit['scientific_sequence_quality_pass'] is True and audit['first_invalid_quality_step'] is None,'Prior accepted independent audit')
    need(audit['inputs'][(reader.base/'reliable_auxiliary_v1/evidence-v1/result.json').as_posix()]==reader.inputs['reliable_auxiliary_v1/evidence-v1/result.json'],'Audit binds sequence')
    need(compare['status']=='PASS_THREE_QUALIFIED_SAVED_SEQUENCES','Qualified three-way comparison')
    need([r['step'] for r in summary['frames']]==STEPS and [r['step'] for r in audit['frames']]==STEPS,'Prior frame order')
    frames=[]
    for item,checked in zip(summary['frames'],audit['frames']):
        step=item['step'];prefix=f'reliable_auxiliary_v1/evidence-v1/frame-{step}'
        frame=reader.bound(prefix+'/result.json',audit)
        need(reader.inputs[prefix+'/result.json']['sha256']==item['result_sha256'] and frame['counts']==item['counts']==checked['candidate_counts'],'Parent and independent frame bindings')
        need(checked['pointwise_joint_pass'] is True and checked['dependent_sequence_valid'] is True
             and checked['false_online_acceptance'] is False and checked['all_events_consumed'] is True,'Qualified frame endpoint/event audit')
        records=[]
        for i,receipt in enumerate(frame['event_receipts']):
            name=f"events/{i:03d}-{receipt['label']}.json"
            need(receipt['index']==i and receipt['metadata_file']==name,'Canonical event metadata path')
            event=reader.bound(prefix+'/'+name,audit)
            need(reader.inputs[prefix+'/'+name]['sha256']==receipt['metadata_sha256'],'Frame binds event metadata')
            need(event['index']==i and event['kind']==receipt['kind'] and event['label']==receipt['label'],'Event identity')
            need('events/'+event['arrays_file']==receipt['arrays_file'] and event['arrays_sha256']==receipt['arrays_sha256'],'Array identity metadata only; arrays not reread')
            records.append(event['metadata'])
        frames.append(frame_ledger(frame,records,catalog))
    groups={}
    for name,selected in [('bootstrap',frames[:4]),('evaluation',frames[4:]),('all',frames)]:
        row=aggregate(selected);saved=compare['groups'][name]['methods']['reliable_auxiliary'];upstream=audit['groups'][name]
        for key in ('ordinary_H','accurate_H','total_H','logical_scalar_sums'):
            prior_key={'accurate_H':'kahan_H','logical_scalar_sums':'logical_scalar_reductions'}.get(key,key)
            need(row[key]==saved[prior_key],'Three-way saved '+name+' '+key)
        need(row['ordinary_H']==upstream['ordinary_CSR_H'] and row['accurate_H']==upstream['fresh_auxiliary_Kahan_H']+upstream['charge_checkpoint_Kahan_H']
             and row['logical_scalar_sums']==upstream['total_logical_reductions'],'Independent audited cohort sums')
        methods={'reliable_auxiliary':row}
        for short,old_name in [('linear_q','linear_q_v1'),('hybrid','aux_seeded_projection_v1')]:
            matched=compare['groups'][name]['methods'][short];prior=old['groups'][name][old_name]
            need(prior['logical_scalar_sums']==matched['logical_scalar_reductions'] and prior['H_products']==matched['total_H'],'Old matching ledger/cost binding')
            methods[short]=dict(ordinary_H=matched['ordinary_H'],accurate_H=matched['kahan_H'],total_H=matched['total_H'],
                logical_scalar_sums=matched['logical_scalar_reductions'],prospective_sum_phases=prior['prospective_sum_phases'])
        frontier={}
        for a,b in [('hybrid','linear_q'),('reliable_auxiliary','linear_q'),('reliable_auxiliary','hybrid')]:
            frontier[a+'_minus_'+b]={symbol:methods[a][key]-methods[b][key] for symbol,key in
                [('Ch','ordinary_H'),('Caccurate','accurate_H'),('Csum','prospective_sum_phases')]}
        groups[name]=dict(steps=[r['step'] for r in selected],methods=methods,
            symbolic_cost_difference_coefficients=frontier,omitted_cost_difference='V_method_a - V_method_b: vector/history/guard/barrier/setup and residency costs')
    reader.verify()
    return dict(status='PASS_RELIABLE_AUXILIARY_SAVED_PHASE_LEDGER',groups=groups,frames=frames,phase_catalog=catalog,
        inputs=reader.inputs,source_pins=PINS,source_functions={name:{n.name:dict(start=n.lineno,end=n.end_lineno)
        for n in ast.walk(ast.parse(text)) if isinstance(n,ast.FunctionDef)} for name,text in source.items()},limitations=LIMITATIONS,
        ordinary_H=groups['all']['methods']['reliable_auxiliary']['ordinary_H'],accurate_H=groups['all']['methods']['reliable_auxiliary']['accurate_H'],
        logical_scalar_sums=groups['all']['methods']['reliable_auxiliary']['logical_scalar_sums'],
        prospective_sum_phases=groups['all']['methods']['reliable_auxiliary']['prospective_sum_phases'],
        scientific_array_reads=0,H_applications=0,solver_invocations=0,network_calls=0,native_calls_observed=None,
        prior_linear_hybrid_ledger_rerun=False,performance_claimed=False)


def markdown(result):
    out=['# Reliable auxiliary packed SUM-phase ledger','',
        'Saved successful host paths only. These are prospective dependency-preserving phases, not observed native calls or timings.','',
        '| Window | Method | Ordinary H | Accurate H | Logical sums | Packed phases |','|---|---|---:|---:|---:|---:|']
    for name,g in result['groups'].items():
        for method,r in g['methods'].items():out.append(f"| {name} | {method} | {r['ordinary_H']} | {r['accurate_H']} | {r['logical_scalar_sums']} | {r['prospective_sum_phases']} |")
    out += ['', '## Auxiliary dependencies','']
    for name,phases in result['phase_catalog'].items():
        out += [f'### {name}','']
        out += [f"{i}. {', '.join(p['sums'])}. {p['dependency']}" for i,p in enumerate(phases,1)]
        out.append('')
    a=result['groups']['all']['methods']['reliable_auxiliary']
    out += ['## Counts and symbolic frontier','',
        f"The complete auxiliary schedule has {a['phase_width_counts']} phases by payload width. There are 120 initialization packs, 60 reconstruction packs, and 60 three-lane checkpoint-statistic packs. Each fresh auxiliary residual retains its own scalar phase. All 40 rejected checks are paid. Commit summaries overlap nested work and add no second charge.", '',
        'T_method = Hordinary*Ch + Haccurate*Caccurate + Nphase*Csum + V_method. V contains unpriced vector/history work, barriers, guards, residency and other omitted costs. Csum assumes equal phase cost; the width-resolved auxiliary reduction cost is N1*Csum1 + N2*Csum2 + N3*Csum3.', '',
        'The following expressions are T_left - T_right, before adding V_left - V_right. A negative total favors the left method. They are not measured speedups.','']
    for cohort,g in result['groups'].items():
        for pair,c in g['symbolic_cost_difference_coefficients'].items():out.append(f"- {cohort}, {pair}: {c['Ch']}*Ch + {c['Caccurate']}*Caccurate + {c['Csum']}*Csum.")
    out += ['', '## Limits','']+['- '+x for x in LIMITATIONS]+['',
        'The reliable auxiliary method trades more H products for fewer phases. No overall winner follows without matched costs and native endpoint qualification. Existing linear/hybrid ledger outputs were read, not rerun. No scientific arrays or solver operations were read or executed.','']
    return '\n'.join(out)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);args=p.parse_args()
    output=args.output.resolve();need(output.is_relative_to(HERE) and output!=HERE and not output.exists(),'Fresh owned result directory')
    output.mkdir();started=time.monotonic();status={'status':'FAIL_AUXILIARY_PHASE_LEDGER'};rc=2
    pins={name:identity((HERE/name).read_bytes()) for name in ('PROTOCOL.md','ledger.py','test_ledger.py')}
    with (output/'intent.json').open('x',encoding='utf8') as f:json.dump(dict(source_identities=pins,source_pins=PINS),f,indent=2)
    try:
        status=build();need(time.monotonic()-started<105,'Cooperative local cap')
        for name,pin in pins.items():need(identity((HERE/name).read_bytes())==pin,'Frozen local source')
        with (output/'LEDGER.md').open('x',encoding='utf8') as f:f.write(markdown(status))
        rc=0
    except BaseException as exc:status=dict(status='FAIL_AUXILIARY_PHASE_LEDGER',error=repr(exc))
    status.update(source_identities=pins,operational_wall_seconds=time.monotonic()-started)
    with (output/'result.json').open('x',encoding='utf8') as f:json.dump(status,f,indent=2,allow_nan=False)
    print(json.dumps({k:status[k] for k in ('status','error','ordinary_H','accurate_H','logical_scalar_sums','prospective_sum_phases','operational_wall_seconds') if k in status},indent=2))
    return rc


if __name__=='__main__':raise SystemExit(main())
