"""Freeze all20 existing matrices and both997 ownership maps, no analysis."""
import hashlib,json,types
from pathlib import Path
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;ROOT=BASE.parents[1]
FRAMES=tuple(range(997,1017));NAMES=('geometric_rcb','current_random')
PRIOR=BASE/'frozen_mapping_temporal_1016_v1'
PREP_SHA='4d5f3e4c226cce3449bed09f12ed715ceeb7695f3039c85b58d571a0b408ebf4'
RUN_SHA='0752d23284aa8d406669448eedebe4f5f25cb804566d65ec8955bee23699f6a7'
REP=ROOT/'continuation_research_20260911/warm_start_v1/inputs/evidence-v1'
SOURCE=ROOT/'continuation_research_20260911/temporal_source_v1/validation_v2/evidence-v1'
REP_SHA='2d4bb46381517a74dc7d1187e910792a5b29084532615feedbebffabc90584cb'
SOURCE_SHA='ba2530d8436dcaa8667af3264bca8ec47c49b00c3f10a17dd311c84a9a24fc32'
FILES=('prepare.py','run.py','test_control.py','PROTOCOL.md')
COMMON=('mapping_result','mapping_audit','mapping_plan','geometric_rcb','current_random','screen','counter','metadata','schedule','encoder','memory','memory_receipt')
def need(v,s):
 if not bool(v):raise ValueError(s)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):
 path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=64*1024**2,'Bounded regular file')
 a=path.stat();raw=path.read_bytes();b=path.stat();need((a.st_size,a.st_mtime_ns)==(b.st_size,b.st_mtime_ns),'Stable file');return raw
def pin(path,expected=None):
 v=ident(read(path));need(expected is None or v==expected or v['sha256']==expected,'Exact input '+str(path));return dict(path=str(Path(path).resolve()),**v)
def write(path,value):
 with Path(path).open('x',encoding='utf8') as f:json.dump(value,f,indent=2,allow_nan=False)
def parent():
 path=PRIOR/'prepare.py';raw=read(path);need(ident(raw)['sha256']==PREP_SHA,'Frozen prior preparation helper')
 m=types.ModuleType('union_prior_prepare');m.__file__=str(path);exec(compile(raw,str(path),'exec'),m.__dict__);return m
def prospective():
 prior=parent();rw=pin(REP/'result.json',REP_SHA);sw=pin(SOURCE/'result.json',SOURCE_SHA)
 represented=json.loads(read(rw['path']));source=json.loads(read(sw['path']))
 need(represented['status']=='PASS_TWENTY_REPRESENTED_REFERENCES' and source['status']=='PASS_TWENTY_TEMPORAL_SOURCE_FRAMES','Two complete qualified windows')
 need([r['step'] for r in represented['frames']]==list(FRAMES) and [r['timestep'] for r in source['frames']]==list(FRAMES),'All20 in unchanged fixed order')
 frames=[]
 for step,rr,sr in zip(FRAMES,represented['frames'],source['frames']):
  rp=pin(REP/f'frame-{step}/result.json',rr['result_sha256']);vp=pin(SOURCE/f'frame-{step}/validation.json',sr['validation_sha256'])
  r=json.loads(read(rp['path']));v=json.loads(read(vp['path']))
  need(r['timestep']==v['timestep']==step and r['status']=='PASS_REPRESENTED_H32_REFERENCE' and v['status']=='PASS_SOURCE_FRAME'
   and not r['failed_gates'] and not v['failed_gates'] and all(v['gates'].values()),'Complete per-frame validation')
  need(r['source_validation_sha256']==vp['sha256'] and r['source_outputs']==v['outputs'],'Source/represented frame join')
  frames.append(dict(frame=step,nnz=r['geometry']['nnz'],represented=rp,validation=vp,
   H32=pin(REP/f'frame-{step}/solver-only/h32_csr.npz',r['outputs']['solver-only/h32_csr.npz']),
   H64=pin(SOURCE/f'frame-{step}/source_hessian_csr.npz',v['outputs']['source_hessian_csr.npz']),
   geometry=pin(SOURCE/f'frame-{step}/source_vectors.npz',v['outputs']['source_vectors.npz'])))
 inputs={n:pin(*prior.PINS[n]) for n in COMMON}
 inputs.update(prior_prepare=pin(PRIOR/'prepare.py',PREP_SHA),prior_run=pin(PRIOR/'run.py',RUN_SHA),represented_window=rw,source_window=sw)
 return dict(schema='all20-fixed997-union-halo-v1',frames=frames,frame_order=list(FRAMES),names=list(NAMES),mapping_frame=997,
  selection='All20 already validated997..1016 frames and both saved997 maps, no subset/refit',
  inputs=inputs,local_files={n:ident(read(HERE/n)) for n in FILES},geometry=[40,25],rows_per_owner=3,rhs=[1,2],
  outer_seconds=120,cooperative_seconds=110,attempts=1,automatic_retry=False,elapsed_source_fs=9.5,
  prior_development=True,statistically_independent=False,RCB_calls=0,matrix_construction=False,reference_solves=0,solver_runs=0,
  capacity_policy='Maximum actual three-row CSR NNZ over all20 frames, not union CSR',
  metadata_policy='Union demand once/map; uniform max descriptor capacity per map; full aligned4(6D+1232)',
  old_metadata_bytes=968,unknown_code_reserve=4096,static_proxy_ceiling=48128,minimum_link_reduction_both_widths=.25,
  data_dependent_finite_checks_amortized=False,CSR_updates_per_frame_still_required=True,compiled_CAP_mechanism_proven=False)
def prepare():
 need(not(HERE/'plan.json').exists() and not(HERE/'result-v1').exists(),'Exclusive prospective plan')
 t=json.loads(read(HERE/'tests-v2/result.json'));need(t['passed'] is True and t['known_terminated'] is True and t['returncode']==0 and t['failure'] is None,'Tiny tests passed')
 tested=json.loads(read(HERE/'tests-v2/stdout.txt').decode().splitlines()[0])['tested_sources'];need(tested=={n:ident(read(HERE/n)) for n in FILES},'Exact tested sources')
 plan=prospective();plan['test_capture']=pin(HERE/'tests-v2/result.json');write(HERE/'plan.json',plan)
 print(json.dumps(dict(status='PASS_PROSPECTIVE_ALL20_UNION_PLAN_ONLY',plan=ident(read(HERE/'plan.json')))))
if __name__=='__main__':prepare()
