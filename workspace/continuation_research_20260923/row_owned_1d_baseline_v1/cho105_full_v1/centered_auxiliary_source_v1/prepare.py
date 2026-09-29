"""Complete candidate from one reviewed local preview; preserves parent provenance."""
import argparse,hashlib,json
from pathlib import Path
import derive as d
HERE=Path(__file__).resolve().parent
VARIANTS={
 'centered_auxiliary_source_v1':dict(preview='d85b3444cfbbc984a0635a0b84e5e58a75108b435db522cd52255154c0e164bb',
  kernel='25a61065b1ef7592ea731b0900159129a6290372b5dc26c418d04949e413eb07',
  schema='cho105-centered-paired-auxiliary-source-v1',policy='centered first-projection cached chi',added=12,outlined=False),
 'outlined_aux_launch_source_v1':dict(preview='9e680932ab082bc0c7723bb1cd273e504c96a93ecb32bb44d09317024018d323',
  kernel='ca521d2be6d44e1f57cc819e688202f315f080c1096b355f0e85d0b9b25fe42f',
  schema='cho105-outlined-uncentered-paired-auxiliary-source-v1',policy='original uncentered chi',added=0,outlined=True)}
V=VARIANTS[HERE.name]

def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def need(v,s):
 if not bool(v):raise ValueError(s)
def passed(path):
 raw=path.read_bytes();v=json.loads(raw)
 need(v.get('passed') is True and v.get('known_terminated') is True and v.get('returncode')==0 and v.get('failure') is None,'Bounded source qualification '+str(path))
 return identity(raw)
def collect():
 meta,old,new,plan=d.collect()
 preview=json.loads(d.pinned(HERE/'review-v1/manifest.json',V['preview']))
 need(d.identity(new)['sha256']==V['kernel'],'Exact reviewed variant kernel')
 need((HERE/'review-v1/kernel.csl').read_bytes()==new,'Materialized reviewed kernel')
 need((HERE/'review-v1/layout.csl').read_bytes()==old['layout.csl'],'Unchanged reviewed layout')
 for name,pin in preview['qualification_files'].items():
  need(identity((HERE/name).read_bytes())==pin,'Frozen preview qualification '+name)
 passed(HERE/'preview-capture-v1/result.json');passed(HERE/'tests-v1/result.json')
 sources=dict(old,**{'kernel.csl':new})
 need(sum(old[n]!=sources[n] for n in old)==1,'Kernel-only variant')
 carried={n:(d.PARENT/n).read_bytes() for n in meta['carried_parent_files']}
 need({n:identity(v) for n,v in carried.items()}==meta['carried_parent_files'],'Exact four carried artifacts')
 return meta,sources,carried,preview
def prepare(output):
 meta,sources,carried,preview=collect();passed(HERE/'prepare-tests-v1/result.json')
 result=dict(meta)
 ancestor={}
 for key in ('generator_inputs','local_qualification_files','identifier_correction_inputs'):
  if key in result:ancestor[key]=result.pop(key)
 result.update(schema=V['schema'],status='PASS_LOCAL_SOURCE_GENERATION_ONLY',
  immediate_parent_candidate=dict(path=str(d.PARENT.resolve()),manifest_sha256=d.PARENT_SHA),
  immediate_parent_qualification_records=ancestor,reviewed_preview_manifest_sha256=V['preview'],
  sources={n:identity(v) for n,v in sources.items()},changed_sources=['kernel.csl'],unchanged_sources=38,
  rhs_policy=V['policy'],aux_launch_h_outlined=V['outlined'],added_declared_bytes_per_PE=V['added'],
  candidate_compiled=False,compiled_memory_fit_proven=False,native_qualified=False,full_solver_qualified=False,
  native_timing_qualified=False,source_only=True)
 files=('PLAN.md','derive.py','prepare.py','test_source.py','test_prepare.py','tests-v1/result.json',
        'prepare-tests-v1/result.json','preview-capture-v1/result.json','review-v1/manifest.json','review-v1/changes.diff')
 if not V['outlined']:files+=('startup_model.py',)
 result['local_qualification_files']={n:identity((HERE/n).read_bytes()) for n in files}
 result['generator_inputs']={n:identity((HERE/n).read_bytes()) for n in ('prepare.py','test_prepare.py')}
 result['variant_contract']=dict(kernel_only=True,no_expected_outputs_embedded=True,
  original_chi_endpoint_checks=True,additional_collectives=0,additional_arithmetic=0,
  cache_copies_per_PE=0 if V['outlined'] else 3,
  maximum_compute_text_reduction_target=0.25 if V['outlined'] else None,
  native_division_and_trajectory_still_unqualified=True)
 output.mkdir();(output/'source').mkdir()
 for name,raw in sources.items():
  path=output/'source'/name;path.parent.mkdir(parents=True,exist_ok=True)
  with path.open('xb') as f:f.write(raw)
 for name,raw in carried.items():
  with (output/name).open('xb') as f:f.write(raw)
 with (output/'changes.diff').open('xb') as f:f.write((HERE/'review-v1/changes.diff').read_bytes())
 with (output/'manifest.json').open('xb') as f:f.write((json.dumps(result,indent=2,sort_keys=True)+'\n').encode())
 collect()
 print(json.dumps(dict(status=result['status'],manifest=identity((output/'manifest.json').read_bytes()))))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);prepare(p.parse_args().output)
