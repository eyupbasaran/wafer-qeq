"""Metadata/source-only stopping-scope audit. No array imports, H products or solves."""
import collections,hashlib,json,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
EVIDENCE=Path('D:/CodexResearch/wafer-qeq/fsai_dense_gather_20260930_v2/standard_minres_control_v1/evidence-v1')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_bytes())
start=time.perf_counter();sources={}
def pin(p,h=None):
    assert time.perf_counter()-start<30
    value=sha(p);assert h is None or value==h;sources[str(p)]=value
pin(EVIDENCE/'terminal.json','6e0f140db2372a0d408a3cb1cc71f7b4f9d89ced1f29769eb915ed33438c2475')
terminal=read(EVIDENCE/'terminal.json');assert terminal['status']=='COMPLETE' and terminal['record_count']==216
records=[]
for entry in terminal['frames']:
    path=EVIDENCE/entry['result_path'];pin(path,entry['result_sha256']);r=read(path)
    if r['arm']=='minres-kkt-cubic':records.append(r)
assert len(records)==108
assert all(r['stop']['endpoint']['label']=='periodic' and r['stop']['library_info'] is None and r['updates']%16==0 for r in records)
core=ROOT/'continuation_research_20260911/linear_q_v1/candidate/core.py'
control=ROOT/'standard_minres_control_20260930_v1/control.py'
freeze=read(ROOT/'standard_minres_control_20260930_v1/FREEZE.json')
pin(core,freeze['files'][str(core)]);pin(control,freeze['files'][str(control)])
cases={}
for case in ('water','cho'):
    rs=[r for r in records if r['case']==case]
    cases[case]=dict(records=len(rs),update_histogram=dict(collections.Counter(r['updates'] for r in rs)),
        penultimate_eta_range=[min(r['checkpoints'][-2]['eta'] for r in rs),max(r['checkpoints'][-2]['eta'] for r in rs)],
        accepted_eta_range=[min(r['checkpoints'][-1]['eta'] for r in rs),max(r['checkpoints'][-1]['eta'] for r in rs)])
result=dict(status='PASS_METADATA_AND_FROZEN_SOURCE_SCOPE',cases=cases,all108_stop_at_periodic=True,all108_library_info_null=True,
    sources=sources,solver_invocations=0,matrix_products=0,counterfactual_runtime_measured=False,full_minres_replay=False,
    interpretation='Measured implementation comparison only; unequal opportunities to invoke acceptance. Equal-trigger performance is unmeasured.')
with (HERE/'result.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
print(json.dumps({k:v for k,v in result.items() if k!='sources'},indent=2))
