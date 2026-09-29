"""Two fixed qualifier-only source previews and a deferred complete freezer."""
import argparse,copy,difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;CHO=HERE.parent
PARENT=CHO/'centered_auxiliary_source_v1/candidate-v1'
PARENT_SHA='8ee7cd919e482d866741b08232c8183327f8fdb58131fe352e417e62be136feb'
KERNEL_SHA='25a61065b1ef7592ea731b0900159129a6290372b5dc26c418d04949e413eb07'
PLAN=CHO/'auxiliary_symbol_diagnosis_v1/PLAN.md'
PLAN_SHA='ae0eece92e62dd039a3491dc037d52a73f4232de200f0808ba45d2dd3eb865ea'
VARIANTS={
 'A':dict(directory='centered_checked_outline_source_v1',functions=('checked',),schema='cho105-centered-checked-outline-source-v1'),
 'B':dict(directory='centered_fpops_outline_source_v1',functions=('fp_add','fp_mul'),schema='cho105-centered-fpops-outline-source-v1')}
def need(v,s):
 if not v:raise ValueError(s)
def identity(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def read(p):
 p=Path(p);need(p.is_file() and not p.is_symlink(),'Regular source '+str(p));return p.read_bytes()
def pinned(p,h):
 b=read(p);need(identity(b)['sha256']==h,'Source pin '+str(p));return b
def passed(p):
 b=read(p);r=json.loads(b);need(r['passed'] is True and r['known_terminated'] is True and r['returncode']==0 and r['failure'] is None,'Bounded local tests '+str(p));return identity(b)
def source():
 meta=json.loads(pinned(PARENT/'manifest.json',PARENT_SHA));pinned(PLAN,PLAN_SHA)
 need(meta['schema']=='cho105-centered-paired-auxiliary-source-v1' and meta['abi_version']==8 and meta['rhs_policy']=='centered first-projection cached chi','Fixed centered ABI8 parent')
 need(len(meta['sources'])==39 and len(meta['carried_parent_files'])==4,'Complete39-source/four-artifact parent')
 files={n:read(PARENT/'source'/n) for n in meta['sources']}
 need({n:identity(b) for n,b in files.items()}==meta['sources'],'All39 source identities')
 need(identity(files['kernel.csl'])['sha256']==KERNEL_SHA,'Exact centered kernel')
 carried={n:read(PARENT/n) for n in meta['carried_parent_files']}
 need({n:identity(b) for n,b in carried.items()}==meta['carried_parent_files'],'Same four matrix/ownership artifacts')
 return meta,files,carried
def transform(raw,variant):
 need(variant in VARIANTS,'Exactly two fixed source variants')
 need(identity(raw)['sha256']==KERNEL_SHA,'Frozen source transform input')
 out=raw
 for name in VARIANTS[variant]['functions']:
  old=('fn '+name+'(').encode();new=b'noinline '+old
  need(out.count(old)==1 and new not in out,'One initially unannotated helper '+name)
  out=out.replace(old,new,1)
 reverse=out
 for name in VARIANTS[variant]['functions']:reverse=reverse.replace(('noinline fn '+name+'(').encode(),('fn '+name+'(').encode(),1)
 need(reverse==raw,'Only the fixed qualifiers changed')
 return out
def preview(variant):
 meta,files,carried=source();new=transform(files['kernel.csl'],variant)
 passed(HERE/'tests-v1/result.json')
 directory=CHO/VARIANTS[variant]['directory'];out=directory/'review-v1'
 need(not out.exists(),'Exclusive preview')
 diff=''.join(difflib.unified_diff(files['kernel.csl'].decode().splitlines(True),new.decode().splitlines(True),fromfile='centered-parent/kernel.csl',tofile=variant+'/kernel.csl')).encode()
 qualification={n:identity(read(HERE/n)) for n in ('derive.py','scalar_model.py','test_source_model.py','test_freezer.py','tests-v1/result.json')}
 record=dict(schema=VARIANTS[variant]['schema']+'-preview',status='PASS_SOURCE_PREVIEW_ONLY',variant=variant,
  parent_manifest_sha256=PARENT_SHA,parent_kernel_sha256=KERNEL_SHA,prospective_plan_sha256=PLAN_SHA,
  outlined_functions=list(VARIANTS[variant]['functions']),non_cumulative=True,maximum_variants=2,
  required_maximum_compute_text_saving_bytes=6144,parent_max_compute_text_bytes=39316,
  files={n:identity(b) for n,b in {'kernel.csl':new,'layout.csl':files['layout.csl'],'changes.diff':diff}.items()},
  unchanged_sources={n:p for n,p in meta['sources'].items() if n!='kernel.csl'},unchanged_matrix_artifacts=meta['carried_parent_files'],
  qualifiers_only_inverse_proven=True,math_bodies_and_callbacks_unchanged=True,guards_clocks_exports_unchanged=True,
  qualification_files=qualification,no_CSL_call_ABI_proof_from_CPU_tests=True,compiled_fit_proven=False,
  native_numerics_qualified=False,native_timing_qualified=False,compiler_calls=0,SDK_calls=0,network_connections=0)
 out.mkdir(parents=True)
 for n,b in {'kernel.csl':new,'layout.csl':files['layout.csl'],'changes.diff':diff}.items():
  with (out/n).open('xb') as f:f.write(b)
 with (out/'manifest.json').open('x') as f:json.dump(record,f,indent=2)
 return dict(variant=variant,preview=str(out),manifest=identity(read(out/'manifest.json')),kernel=identity(new))
def candidate_contents(variant,preview_sha):
 meta,files,carried=source();directory=CHO/VARIANTS[variant]['directory'];preview=directory/'review-v1'
 record=json.loads(pinned(preview/'manifest.json',preview_sha))
 need(record['variant']==variant and record['parent_manifest_sha256']==PARENT_SHA and record['prospective_plan_sha256']==PLAN_SHA,'Reviewed preview ancestry')
 for n,pin in record['qualification_files'].items():need(identity(read(HERE/n))==pin,'Frozen preview qualification '+n)
 new=transform(files['kernel.csl'],variant)
 for n,b in {'kernel.csl':new,'layout.csl':files['layout.csl']}.items():need(read(preview/n)==b and identity(b)==record['files'][n],'Reviewed exact source '+n)
 need(identity(read(preview/'changes.diff'))==record['files']['changes.diff'],'Exact source diff')
 files=dict(files,**{'kernel.csl':new});result=copy.deepcopy(meta)
 parent_history={}
 for n in ('generator_inputs','local_qualification_files','variant_contract','reviewed_preview_manifest_sha256'):
  if n in result:parent_history[n]=result.pop(n)
 result.update(schema=VARIANTS[variant]['schema'],status='PASS_LOCAL_SOURCE_GENERATION_ONLY',
  immediate_parent_candidate=dict(path=str(PARENT.resolve()),manifest_sha256=PARENT_SHA),
  immediate_parent_qualification_records=parent_history,reviewed_preview_manifest_sha256=preview_sha,
  sources={n:identity(b) for n,b in files.items()},changed_sources=['kernel.csl'],unchanged_sources=38,
  helper_outline_variant=variant,outlined_scalar_helpers=list(VARIANTS[variant]['functions']),
  aux_launch_h_outlined=False,rhs_policy='centered first-projection cached chi',added_declared_bytes_per_PE=0,
  maximum_compute_text_saving_target_bytes=6144,non_cumulative_same_parent=True,maximum_variant_count=2,
  candidate_compiled=False,compiled_memory_fit_proven=False,native_qualified=False,full_solver_qualified=False,native_timing_qualified=False,source_only=True)
 names=('derive.py','scalar_model.py','test_source_model.py','test_freezer.py','tests-v1/result.json','freezer-tests-v1/result.json')
 result['local_qualification_files']={'../'+HERE.name+'/'+n:identity(read(HERE/n)) for n in names}
 result['local_qualification_files'].update({'review-v1/manifest.json':identity(read(preview/'manifest.json')),'review-v1/changes.diff':identity(read(preview/'changes.diff')),
  '../auxiliary_symbol_diagnosis_v1/PLAN.md':identity(read(PLAN))})
 result['variant_contract']=dict(qualifiers_only=True,math_and_all_checks_unchanged=True,clocks_unchanged=True,
  expected_outputs_embedded=False,source_call_lifetime_only=True,CSL_call_ABI_and_dynamic_stack_unqualified=True)
 return result,files,carried
def freeze(variant,preview_sha):
 passed(HERE/'freezer-tests-v1/result.json')
 result,files,carried=candidate_contents(variant,preview_sha)
 out=CHO/VARIANTS[variant]['directory']/'candidate-v1';need(not out.exists(),'Exclusive candidate; explicit reviewed preview required')
 out.mkdir();(out/'source').mkdir()
 for n,b in files.items():
  p=out/'source'/n;p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('xb') as f:f.write(b)
 for n,b in carried.items():
  with (out/n).open('xb') as f:f.write(b)
 with (out/'manifest.json').open('x') as f:json.dump(result,f,indent=2,sort_keys=True)
 source()
 print(json.dumps(dict(variant=variant,status=result['status'],manifest=identity(read(out/'manifest.json'))),indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--variant',choices=VARIANTS,required=True);p.add_argument('--preview',action='store_true');p.add_argument('--freeze-reviewed-preview-sha256')
 args=p.parse_args();need(args.preview != bool(args.freeze_reviewed_preview_sha256),'Exactly preview or explicitly reviewed freeze')
 if args.preview:print(json.dumps(preview(args.variant),indent=2))
 else:freeze(args.variant,args.freeze_reviewed_preview_sha256)
