"""Additive complete candidate from the exact reviewed RX-UT4 preview."""
import argparse,copy,json
from pathlib import Path
import derive as d
HERE=d.HERE
REVIEWS={'abi6':'86badbfd735a05270158eb85331049c5d58e0ae9d4def8966478c3d283b1eb53',
         'centered':'bd84d05cc98ed236d296df5b80cf49d84915175307077a9b31d731d569960dcf'}

def passed(path):
 raw=d.read(path);v=json.loads(raw)
 d.need(v.get('passed') is True and v.get('returncode')==0 and v.get('known_terminated') is True and v.get('failure') is None,'Bounded qualification '+str(path))
 return d.ident(raw)
def packet(variant,reviewed_sha):
 d.need(reviewed_sha==REVIEWS[variant],'Explicit reviewed preview SHA')
 v=d.VARIANTS[variant];root=d.CHO/v['output'];review=root/'review-v1'
 raw=d.read(review/'manifest.json');d.need(d.ident(raw)['sha256']==reviewed_sha,'Frozen reviewed preview')
 preview=json.loads(raw);meta,old,new,carried=d.collect(variant)
 d.need(preview['sources']=={n:d.ident(b) for n,b in new.items()},'Source derivation equals reviewed identities')
 for n,pin in preview['files'].items():d.need(d.ident(d.read(review/n))==pin,'Preview file '+n)
 for n,pin in preview['qualification_files'].items():d.need(d.ident(d.read(HERE/n))==pin,'Frozen source qualification '+n)
 d.need(d.read(review/'kernel.csl')==new['kernel.csl'] and d.read(review/'layout.csl')==new['layout.csl'],'Exact reviewed kernel and layout')
 passed(HERE/'tests-v1/result.json');passed(HERE/f'preview-{variant}-v1/result.json')
 result=copy.deepcopy(meta)
 ancestry={}
 for key in ('local_qualification_files','generator_inputs','source_generator','source_deriver','source_review_manifest','reviewed_preview_manifest_sha256','immediate_parent_candidate'):
  if key in result:ancestry[key]=result.pop(key)
 result.update(schema=v['schema'],status='PASS_LOCAL_SOURCE_GENERATION_ONLY',
  immediate_parent_candidate=dict(path=str((d.CHO/v['parent']/'candidate-v1').resolve()),manifest_sha256=v['manifest']),
  preserved_parent_provenance=ancestry,reviewed_preview_manifest_sha256=reviewed_sha,
  sources={n:d.ident(b) for n,b in new.items()},carried_parent_files={n:d.ident(b) for n,b in carried.items()},
  changed_sources=['kernel.csl'],unchanged_source_files=38,
  microthread_correction=preview['correction'],compiled=False,candidate_compiled=False,
  compiled_memory_fit_proven=False,native_execution=False,native_qualified=False,full_solver_qualified=False,
  native_timing_qualified=False,source_only=True,complete_replica_native_proof=False,
  source_generator=d.ident(d.read(Path(__file__))))
 result['local_qualification_files']={str((HERE/n).resolve()):d.ident(d.read(HERE/n)) for n in ('PLAN.md','derive.py','test_source.py','tests-v1/result.json','freeze_reviewed.py','test_freezer.py',f'preview-{variant}-v1/result.json')}
 result['local_qualification_files'][str((review/'manifest.json').resolve())]=d.ident(raw)
 return result,{'source/'+n:b for n,b in new.items()}|carried|{'changes.diff':d.read(review/'changes.diff')}
def prepare(variant,reviewed_sha,output):
 result,files=packet(variant,reviewed_sha);result['freezer_tests']=passed(HERE/'freezer-tests-v1/result.json')
 files['manifest.json']=d.encode(result);output=Path(output);d.need(not output.exists(),'Exclusive complete candidate')
 output.mkdir()
 for n,b in files.items():
  path=output/n;path.parent.mkdir(parents=True,exist_ok=True)
  with path.open('xb') as f:f.write(b)
 d.need({p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()}==set(files),'Complete closed candidate')
 d.need(all(d.read(output/n)==b for n,b in files.items()),'Every candidate byte preserved')
 d.collect(variant)
 return dict(status=result['status'],variant=variant,manifest=d.ident(files['manifest.json']),kernel=result['sources']['kernel.csl'])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--variant',choices=tuple(d.VARIANTS),required=True);p.add_argument('--reviewed-sha256',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 print(json.dumps(prepare(a.variant,a.reviewed_sha256,a.output),indent=2))
