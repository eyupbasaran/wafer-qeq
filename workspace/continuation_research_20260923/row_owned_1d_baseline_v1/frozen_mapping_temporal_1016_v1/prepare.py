"""Freeze one temporal structure check, never constructs or solves a matrix."""
import argparse,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;ROOT=BASE.parents[1]
MAP=BASE/'mapping_bitset_screen_v1';DESC=BASE/'all_owner_descriptor_metadata_v1'
SOURCE=ROOT/'continuation_research_20260911/temporal_source_v1/validation_v2/evidence-v1'
REP=ROOT/'continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-1016'
NAMES=('geometric_rcb','current_random')
PINS={
 'H32':(REP/'solver-only/h32_csr.npz','f1439e5342f4a04b6c013e470615d94e614af167f2256cca61c19f130aae3e7a'),
 'represented':(REP/'result.json','77879567938dd6a0c57b47b45b1e8a1873a4ec3d7c8435f0794fa7d6e81a73a0'),
 'H64':(SOURCE/'frame-1016/source_hessian_csr.npz','24f7e94163436a4396e3151da6765bfcab4ffb6fa12e2d342fff87dbe05f460b'),
 'geometry':(SOURCE/'frame-1016/source_vectors.npz','390413f39f25830fa41bf43de5051de365daf3299f56d93f0ffef3b4adbbd134'),
 'validation':(SOURCE/'frame-1016/validation.json','94b6caa13714753e8e5113de3ee880cf8d1d19a2982a445a8bf835b34ee4d820'),
 'window_validation':(SOURCE/'result.json','ba2530d8436dcaa8667af3264bca8ec47c49b00c3f10a17dd311c84a9a24fc32'),
 'geometry997':(SOURCE/'frame-997/source_vectors.npz','2396bc57d83458453b5bcbb19923f9f82f44c655bbc5b05ef09bd57fcd943946'),
 'mapping_result':(MAP/'result-v1/result.json','a8b47831410b069fd7f40f4758c884e83fe2543e230e050791739cd8edee490d'),
 'mapping_audit':(MAP/'saved-audit-v1.json','454e3780b7108750b77b660314af292fcd62dc0e39bffe298f2cf7d045a19cf9'),
 'mapping_plan':(MAP/'plan-v1.json','90311ebb5c0c278ff13e316d771507fd8a62a31d38522613db9207888e34930a'),
 'geometric_rcb':(MAP/'result-v1/geometric_rcb/tables.npz','eadc108f3b4602dcdd3481dea2a11537eab91246bd630e61acd55b0fb7530541'),
 'current_random':(MAP/'result-v1/current_random/tables.npz','8865a4206114fcb3a777ffdbb1289a0600671197a51d46f9d360ff67e744f037'),
 'descriptor_result':(DESC/'result-v1/result.json','121c3dc26d79eea347696247347055a1f8028cc9d9c92d751b522f3be70d2ebf'),
 'descriptor_audit':(DESC/'saved-audit-v1.json','4ae21b74021cdbc97c1433777cb070e30295288070cec30f64ad97e8c94e3666'),
 'screen':(MAP/'screen.py','735a4e676d31ffcc3c85dda3dd3320a1fcb3ad2b2fbcbd6e6920ec82b0ad1354'),
 'counter':(MAP/'audit_saved.py','11dba2134113ef9c735b9daeca4bee516b616c310be821734d20dacd84a34820'),
 'metadata':(DESC/'screen.py','ad3a0d4012ceb1551c15289ff1364bd0aedb6d68f2a5f9b976cca29c43815263'),
 'schedule':(BASE/'concurrent_halo_feasibility_v1/schedule.py','1564646891d65517ec0e1b263a1d009906d77932e348ca7c65f55e8315a6ee79'),
 'encoder':(BASE/'packing_tax_falsifier_v1/descriptor_preview_v1/encoder.py','0ddb4491b5bf74f16202bc349ad35e721d66a358d606abae196d2b2e53dd3a83'),
 'memory':(BASE/'strict_full_progress_compile_v1/attempt-v1/retrieved/memory.json','a7f6a25db604729360f67913ff2de8ca4ef73c582b918363f80b8a6a7016041d'),
 'memory_receipt':(BASE/'strict_full_progress_compile_v1/attempt-v1/retrieved/retrieval-manifest.json','0c12b5d27e3cac11a166db585fd9a83b3ce1dcd3460c7047ef21c7eda5bc5208')}
FILES=('prepare.py','run.py','test_control.py','PROTOCOL.md')
def need(v,s):
 if not bool(v):raise ValueError(s)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):
 path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=64*1024**2,'Bounded regular input')
 a=path.stat();raw=path.read_bytes();b=path.stat();need((a.st_size,a.st_mtime_ns)==(b.st_size,b.st_mtime_ns),'Stable input');return raw
def write(path,obj):
 with Path(path).open('x',encoding='utf8') as f:json.dump(obj,f,indent=2,allow_nan=False)
def prospective():
 inputs={}
 for n,(path,sha) in PINS.items():
  pin=ident(read(path));need(pin['sha256']==sha,'Frozen input '+n);inputs[n]=dict(path=str(path.resolve()),**pin)
 return dict(schema='frozen-997-mappings-frame1016-structure-v1',frame=1016,mapping_frame=997,names=list(NAMES),
  selection='Farthest already preserved frame in fixed997..1016 development window; no scout selection',
  same_trajectory=True,elapsed_source_fs=9.5,statistically_independent=False,held_out_chemistry=False,
  geometry=[40,25],n=3000,nnz=1259746,rows_per_owner=3,rhs=[1,2],MAX_RHS=2,
  outer_seconds=120,cooperative_seconds=110,attempts=1,automatic_retry=False,
  inputs=inputs,local_files={n:ident(read(HERE/n)) for n in FILES},
  policy=dict(minimum_link_word_reduction_both_widths=.25,static_proxy_ceiling=48128,unknown_code_reserve=4096,
    descriptor_metadata='aligned4(6D+1232)',old_bitset_metadata=968,capacity='per-mapping uniform maximum'),
  matrix_construction=False,reference_solves=0,numerical_products=0,solver_runs=0,RCB_calls=0,native_execution=False)
def prepare():
 need(not(HERE/'plan.json').exists() and not(HERE/'result-v1').exists(),'Exclusive prospective plan')
 r=json.loads(read(HERE/'tests-v2/result.json'));need(r['passed'] is True and r['known_terminated'] is True and r['returncode']==0 and r['failure'] is None,'Tiny tests passed')
 tested=json.loads(read(HERE/'tests-v2/stdout.txt').decode().splitlines()[0])['tested_sources']
 need(tested=={n:ident(read(HERE/n)) for n in FILES},'Exact tested source identities')
 plan=prospective();plan['test_capture']=ident(read(HERE/'tests-v2/result.json'));write(HERE/'plan.json',plan)
 print(json.dumps(dict(status='PASS_PROSPECTIVE_FRAME1016_PLAN_ONLY',plan=ident(read(HERE/'plan.json')))))
if __name__=='__main__':prepare()
