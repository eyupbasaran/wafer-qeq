"""Freeze the reviewed ABI5 sources locally; no compiler, runtime, cleanup or network."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import derive
HERE=Path(__file__).resolve().parent
REVIEW=HERE/'review-v1'
REVIEW_SHA='26d2e573a292d256dabfd00cb9552b69a2b8860b954e7b2eee7d6bf4c662832f'
DERIVE_SHA='90c3d525d2d0fe99decea6cf22567b482700e579177b13100c75d287aef384f8'
KERNEL_SHA='27a2293de455b5f502927634ae516ecf531663f13f7d119caa3d2c1b717d4734'
SOURCE_TEST_SHA='b03822e4265dfef29119fb40daee4a0070fa67fc1726eeb42008476e3d0e4f07'
need=derive.need
read=derive.read
ident=derive.ident

def reviewed():
    need(ident(read(HERE/'derive.py'))['sha256']==DERIVE_SHA,'Reviewed full-source deriver unchanged')
    raw=read(REVIEW/'manifest.json');need(ident(raw)['sha256']==REVIEW_SHA,'Exact reviewed preview manifest')
    review=json.loads(raw)
    for name,pin in review['files'].items():need(ident(read(REVIEW/name))==pin,'Every reviewed artifact unchanged '+name)
    need(ident(read(HERE/'test_source.py'))['sha256']==SOURCE_TEST_SHA,'Preserved original source tests')
    p,op,original,pilot,parent_source,source,old_fragment,fragment,edits,diff=derive.derivation()
    need(source['kernel.csl']==read(REVIEW/'kernel.csl') and source['layout.csl']==read(REVIEW/'layout.csl')
        and fragment==read(REVIEW/'solver_math.csl') and diff==read(REVIEW/'changes-from-ABI4.diff'),'Exact regeneration of reviewed source bytes')
    need(ident(source['kernel.csl'])['sha256']==KERNEL_SHA,'Reviewed kernel identity')
    need(len(source)==1004 and {name for name in source if source[name]!=original[name]}=={'kernel.csl','layout.csl'},'Closed source delta')
    return p,op,pilot,source,fragment,review

def abi(op,pilot):
    out=dict(op['abi']);out['operator_lifecycle']=dict(extent=4,dtype='u4',bytes=16)
    types={'f32':'f4','u16':'u2','u32':'u4'}
    for name,record in pilot['abi']['exports'].items():
        need(name not in out,'No exported ABI collision')
        out[name]=dict(extent=record['elements'],dtype=types[record['element_type']],bytes=record['bytes'])
    need(len(out)==19 and sum(v['bytes'] for v in out.values())==op['exported_array_bytes']+280,'Exact preserved exports plus 280 bytes')
    return out

def write(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as stream:stream.write(raw)

def candidate_check(output):
    output=Path(output);p,op,pilot,source,fragment,review=reviewed()
    manifest=json.loads(read(output/'manifest.json'))
    need(manifest['schema']=='row-owned1d-resident-P2-full-source-v1' and manifest['status']=='PASS_LOCAL_SOURCE_GENERATION_ONLY'
        and manifest['abi_version']==5,'Full-source ABI5 manifest')
    need(manifest['source_review_manifest_sha256']==REVIEW_SHA and manifest['sources']=={n:ident(v) for n,v in source.items()},'Every frozen source identity')
    need(manifest['source_parent_sources']==op['sources'] and manifest['source_parent_manifest_sha256']==p.OP_SHA,'Preserved standalone source provenance')
    need(manifest['abi']==abi(op,pilot) and manifest['geometry']==op['geometry'] and manifest['parameters']==op['parameters'],'Unchanged mapping and exact extended ABI')
    expected={'manifest.json','initializer-manifest.json','matrix-arrays.npz','solver_math.csl',
        'changes-from-ABI4.diff','changes-from-standalone.diff','source-review-manifest.json'}|{'source/'+n for n in source}
    paths=list(output.rglob('*'));need(not any(path.is_symlink() for path in paths),'No links in frozen candidate')
    need({path.relative_to(output).as_posix() for path in paths if path.is_file()}==expected,'Closed complete candidate inventory')
    for name,raw in source.items():need(read(output/'source'/name)==raw,'Exact frozen source '+name)
    for name,key in [('initializer-manifest.json','initializer_manifest'),('matrix-arrays.npz','matrix_array_archive')]:
        need(ident(read(output/name))==manifest[key]==op[key],'Exact unchanged matrix artifact '+name)
    need(read(output/'solver_math.csl')==fragment and ident(fragment)==manifest['solver_math'],'Exact ABI5 fragment')
    for name in ('changes-from-ABI4.diff','changes-from-standalone.diff'):
        need(read(output/name)==read(REVIEW/name) and ident(read(output/name))==manifest['reviewed_diffs'][name],'Exact reviewed delta '+name)
    need(read(output/'source-review-manifest.json')==read(REVIEW/'manifest.json'),'Preserved review binding')
    for name,value in [('maximum_completed_updates',200),('maximum_H_calls',400),('period',16),('external_starts_max',1),('ordinary_mode',0),('matrix_h2d_operations',0)]:
        need(type(manifest[name]) is int and manifest[name]==value,'Exact full-source policy '+name)
    need(manifest['epoch_range']==[1,400] and 'epoch' not in manifest,'Monotone multi-product lifecycle, not epoch1-only')
    for key in ('fit_proven','native_execution','numerical_product_qualified','full_solver_qualified','native_fullsolve_accepted','performance_claimed'):
        need(manifest[key] is False,'No execution qualification claimed '+key)
    return dict(status='PASS_FROZEN_ABI5_SOURCE_CANDIDATE_ONLY',manifest=ident(read(output/'manifest.json')),
        sources=1004,changed_from_standalone=['kernel.csl','layout.csl'],unchanged_sources=1002,
        matrix_artifacts_unchanged=True,compiler_invocations=0,runtime_sessions=0)

def generate(output,review_sha):
    output=Path(output).resolve()
    need(review_sha==REVIEW_SHA,'Explicit reviewed-source SHA required')
    need(output.parent==HERE and output.name=='candidate-v1' and not output.exists(),'One fresh direct full-source candidate')
    p,op,pilot,source,fragment,review=reviewed()
    tests=read(HERE/'freeze-tests-v1/result.json');test=json.loads(tests)
    need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0 and test['failure'] is None,'Bounded offline freeze tests passed')
    exported=abi(op,pilot);record=dict(op);record.pop('epoch')
    record.update(schema='row-owned1d-resident-P2-full-source-v1',status='PASS_LOCAL_SOURCE_GENERATION_ONLY',abi_version=5,
        sources={name:ident(raw) for name,raw in source.items()},source_file_count=1004,source_parent_sources=op['sources'],
        source_parent_manifest_sha256=p.OP_SHA,pilot_abi4_parent_manifest_sha256=p.PILOT_SHA,
        source_review_manifest_sha256=REVIEW_SHA,source_review_files=review['files'],solver_math=ident(fragment),
        reviewed_diffs={name:ident(read(REVIEW/name)) for name in ('changes-from-ABI4.diff','changes-from-standalone.diff')},
        generator=ident(read(Path(__file__))),deriver=ident(read(HERE/'derive.py')),kernel_template=ident(source['kernel.csl']),
        pre_generation_tests=ident(tests),freeze_test_source=ident(read(HERE/'test_freeze.py')),
        abi=exported,exported_array_bytes=sum(v['bytes'] for v in exported.values()),pilot_abi=pilot['abi'],
        declared_added_pilot_and_lifecycle_bytes_excluding_pointers_descriptors_code_alignment_stack=380,
        epoch_range=[1,400],maximum_completed_updates=200,maximum_H_calls=400,period=16,
        initial_projection_passes=2,search_projection_passes=2,residual_projection_passes=2,checkpoint_projection_passes=2,
        online_relative_residual=5e-7,neutrality=2**-24,offline_relative_residual=1e-6,offline_charge_max=1e-6,
        terminal_reasons={'1':'online candidate requiring independent audit','2':'update cap','3':'error','4':'zero-RHS checkpoint failure'},
        zero_rhs_checkpoint_H_calls=1,automatic_retry=False,full_solver_qualified=False,native_fullsolve_accepted=False,
        standalone_source_payload_floor_bytes=op['source_payload_floor_bytes'],
        timing_scope=op['timing_scope'],
        full_solver_timing_scope='Root pilot timestamp before startup reductions to terminal consensus callback; host transfers excluded; no timing result yet',
        snapshot_semantics=['first Hp[3]','last q before checkpoint P2[3]','last raw checkpoint Hq[3]'],
        terminal_vector_semantics=['q[3]','fresh r[3]','last p[3]','projected checkpoint gradient[3]'],
        complete_native_trajectory_replay_available=False,previous_versions_preserved=True)
    output.mkdir()
    for name,raw in source.items():write(output/'source'/name,raw)
    for name in ('initializer-manifest.json','matrix-arrays.npz'):write(output/name,read(p.OP/name))
    write(output/'solver_math.csl',fragment)
    for name in ('changes-from-ABI4.diff','changes-from-standalone.diff'):write(output/name,read(REVIEW/name))
    write(output/'source-review-manifest.json',read(REVIEW/'manifest.json'))
    write(output/'manifest.json',(json.dumps(record,indent=2,sort_keys=True,allow_nan=False)+'\n').encode())
    result=candidate_check(output)
    print(json.dumps(result,indent=2));return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--review-sha256',required=True)
    args=parser.parse_args();generate(args.output,args.review_sha256)
