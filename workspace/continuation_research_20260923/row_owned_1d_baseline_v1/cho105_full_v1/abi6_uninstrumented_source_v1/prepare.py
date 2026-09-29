"""Complete isolated ABI6 QFP-removal candidate; local source freeze only."""
import argparse,json
from pathlib import Path
import derive as d
HERE=Path(__file__).resolve().parent
PREVIEW_SHA='e438ef28a35e9ec8b54aca0c6ab953f60b909acd52a19887f323c528a0206d95'
KERNEL_SHA='175545bcef8d613e413a4bbef711cbb730c4dbfdb43ab7e8104ccb64e974b4bf'

def passed(path):
 raw=path.read_bytes();v=json.loads(raw)
 d.need(v.get('passed') is True and v.get('known_terminated') is True and v.get('returncode')==0 and v.get('failure') is None,'Bounded qualification '+str(path))
 return d.ident(raw)
def collect():
 meta,old,kernel,edits=d.collect();raw=(HERE/'review-v1/manifest.json').read_bytes()
 d.need(d.ident(raw)['sha256']==PREVIEW_SHA,'Exact reviewed QFP removal');preview=json.loads(raw)
 for n,pin in preview['files'].items():d.need(d.ident((HERE/n).read_bytes())==pin,'Frozen reviewed source '+n)
 d.need(d.ident(kernel)['sha256']==KERNEL_SHA and (HERE/'review-v1/kernel.csl').read_bytes()==kernel,'Exact reviewed kernel')
 d.need((HERE/'review-v1/layout.csl').read_bytes()==old['layout.csl'],'Unchanged layout')
 pins={'h32_csr.npz':{k:meta['source_inputs']['matrix'][k] for k in ('bytes','sha256')},
       'permutation.npz':{k:meta['source_inputs']['permutation'][k] for k in ('bytes','sha256')},
       'initializer-manifest.json':meta['initializer_manifest'],'matrix-arrays.npz':meta['matrix_array_archive']}
 carried={n:(d.PARENT/n).read_bytes() for n in pins}
 d.need({n:d.ident(raw) for n,raw in carried.items()}==pins,'Exact four carried input artifacts')
 passed(HERE/'tests-v2/result.json');passed(HERE/'preview-capture-v1/result.json')
 return meta,dict(old,**{'kernel.csl':kernel}),carried,preview
def prepare(out):
 meta,sources,carried,preview=collect();passed(HERE/'prepare-tests-v1/result.json')
 result=dict(meta);history={}
 for key in ('simulator_progress','source_deriver','source_generator','source_review_manifest','source_tests','solver_math','source_parent_manifest_sha256','instrumentation_timing_overhead_unmeasured'):
  if key in result:history[key]=result.pop(key)
 result.update(schema='cho105-full-frame0-ABI6-uninstrumented-source-v1',status='PASS_LOCAL_SOURCE_GENERATION_ONLY',
  immediate_parent_candidate=dict(path=str(d.PARENT.resolve()),manifest_sha256=d.PARENT_SHA),
  immediate_parent_descriptions=history,reviewed_preview_manifest_sha256=PREVIEW_SHA,
  sources={n:d.ident(raw) for n,raw in sources.items()},carried_parent_files={n:d.ident(raw) for n,raw in carried.items()},
  changed_sources=['kernel.csl'],unchanged_source_files=38,QFP_progress_enabled=False,removed_QFP_calls=12,
  removed_simprint_imports=1,unchanged_resident_clock_boundaries=True,unchanged_arithmetic_and_control=True,
  new_native_acceptance_required=True,source_only=True)
 files=('PLAN.md','derive.py','prepare.py','test_source.py','test_prepare.py','tests-v2/result.json',
        'prepare-tests-v1/result.json','preview-capture-v1/result.json','review-v1/manifest.json','review-v1/changes.diff')
 result['local_qualification_files']={n:d.ident((HERE/n).read_bytes()) for n in files}
 result['source_deriver']=d.ident((HERE/'derive.py').read_bytes());result['source_generator']=d.ident(Path(__file__).read_bytes())
 out.mkdir();(out/'source').mkdir()
 for n,raw in sources.items():
  path=out/'source'/n;path.parent.mkdir(parents=True,exist_ok=True)
  with path.open('xb') as f:f.write(raw)
 for n,raw in carried.items():
  with (out/n).open('xb') as f:f.write(raw)
 with (out/'changes.diff').open('xb') as f:f.write((HERE/'review-v1/changes.diff').read_bytes())
 with (out/'manifest.json').open('xb') as f:f.write((json.dumps(result,indent=2,sort_keys=True)+'\n').encode())
 collect();print(json.dumps(dict(status=result['status'],manifest=d.ident((out/'manifest.json').read_bytes()))))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);prepare(p.parse_args().output)
