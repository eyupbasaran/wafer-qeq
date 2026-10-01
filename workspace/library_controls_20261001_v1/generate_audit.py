"""Adapt the preserved independent auditor to the prospectively different gates."""
from common import *
source=(ROOT/'equal_stop_controls_20261001_v1/audit.py').read_text()
changes=[
 ("need(quality['joint_pass'],'Independent original equations and charge reference')", "r['independent_joint_pass']=bool(quality['joint_pass'])"),
 ("if iterative:\n                    steps=", "if ispcg:\n                    steps="),
 ("need(r['counts']['H32_checkpoint']==len(r['checkpoints']),'Every checkpoint H charged')", """need(r['counts']['H32_checkpoint']==len(r['checkpoints']),'Every checkpoint H charged')
                if r['arm'] in ('minres-kkt','projected-cg'):
                    labels=[c['label'] for c in r['checkpoints']]
                    need(labels in (['initial'],['initial','library_return']),'Initial/return gate opportunities')
                    need(r['stop']['library_info'] in (None,0),'Successful library return')
                    need((labels==['initial'])==(r['stop']['library_info'] is None),'No hidden library invocation')
                    callbacks=t['callback_kkt'] if r['arm']=='minres-kkt' else t['callback_q64']
                    need(len(callbacks)==r['updates'],'All completed callback iterates')
                    if len(callbacks):exact(callbacks[-1],t['library_x'],'Library endpoint is last completed iterate')
                if ispcg:
                    oldpath=ROOT/'equal_stop_controls_20261001_v1/evidence-v1'/f'{case}-r0'/r['arm']/f"frame-{r['step']}"
                    oldrecord=read(oldpath/'result.json');pin(oldpath/'result.json')
                    pin(oldpath/'trace.npz',oldrecord['trace_sha256'])
                    with np.load(oldpath/'trace.npz',allow_pickle=False) as oldtrace:
                        need(set(t.files)==set(oldtrace.files),'Hoisted real-frame same fields')
                        for name in t.files:exact(t[name],oldtrace[name],'Hoisted real-frame bitwise '+name)
                    need(r['counts']==oldrecord['counts'],'Hoisted real-frame counters')"""),
 ("elif r['arm']=='minres-kkt':source=t['callback_kkt'][c['updates']-1,:-1].astype(np.float32)", "elif r['arm'] in ('minres-kkt','projected-cg'):source=t['library_x'][:info['n']].astype(np.float32)"),
 ("endpoints.append(dict(case=case,repeat=r['repeat'],arm=r['arm'],step=r['step'],**quality))", """if r['arm']=='projected-cg':
                    source=cqs[0].astype(np.float64)
                    exact(t['x_initial'],source-np.mean(source,dtype=np.float64),'Projected CG start from checked q')
                endpoints.append(dict(case=case,repeat=r['repeat'],arm=r['arm'],step=r['step'],**quality))"""),
 ("history=[];steps=[]\n            for r in sorted", "history=[];steps=[];preparations=0\n            for r in sorted"),
 ("with np.load(OUT/r['trace_path'],allow_pickle=False) as t:\n                    exact(t['history_incoming']", """preparations+=int(r['components_seconds']['solver_prepare']>0)
                need((r['components_seconds']['solver_prepare']>0)==(arm.endswith('pcg') and not steps),'Exactly once paid preparation')
                with np.load(OUT/r['trace_path'],allow_pickle=False) as t:
                    exact(t['history_incoming']"""),
 ("comparisons.append(dict(candidate=candidate,baseline=baseline,reduction_of_medians_percent=saving,", "comparisons.append(dict(candidate=candidate,baseline=baseline,eligible_accepted_solution_comparison=all(r['independent_joint_pass'] for r in rows if r['arm'] in (candidate,baseline)),reduction_of_medians_percent=saving,"),
 ("result=dict(status='PASS_ALL_ENDPOINTS',case=case,count=len(rows),", "result=dict(status='PASS_ALL_ENDPOINTS' if all(e['joint_pass'] for e in endpoints) else 'FAIL_INDEPENDENT_ACCEPTANCE',case=case,count=len(rows),failed_endpoints=[e for e in endpoints if not e['joint_pass']],"),
 ("all_checkpoint_H_replayed=False,full_minres_recurrence_replayed=False,native_result=False,unseen_evaluation=False,", "all_checkpoint_H_replayed=False,full_minres_recurrence_replayed=False,full_cg_recurrence_replayed=False,all_pcg_traces_bitwise_equal_to_preserved_r0=True,native_result=False,unseen_evaluation=False,"),
 ("print('PASS_ALL_ENDPOINTS',case,len(rows),totals,flush=True)", "print(result['status'],case,len(rows),'failures',len(result['failed_endpoints']),totals,flush=True)")]
for before,after in changes:
    need(source.count(before)==1,'Unique audit anchor '+before);source=source.replace(before,after)
compile(source,'generated-library-audit','exec')
with (HERE/'audit.py').open('x',encoding='utf-8',newline='\n') as f:f.write(source)
print('GENERATED_AUDIT',sha(HERE/'audit.py'))
