"""Freeze the reviewed fill-only source; no compilation or native execution."""
import argparse,copy,json
from pathlib import Path
import derive as d
HERE=d.HERE
REVIEW_SHA='721ff550dc69fccb1edf6940a2aa0ceaa309cebdb4b32f626880b15d864073c7'
SCHEMA='row-owned1d-vector-fill-profile-operator-source-v1'
def need(ok,label):
    if not ok:raise ValueError(label)
def read(p):return Path(p).read_bytes()
def passed(p):
    t=json.loads(read(p));need(t['passed'] is True and t['known_terminated'] is True and t['returncode']==0 and t['failure'] is None,'Passing bounded tests '+str(p));return t
def prepared():
    old,new=d.derive();pm=json.loads(d.authenticated(d.PARENT/'manifest.json',d.PARENT_SHA))
    review=json.loads(d.authenticated(HERE/'review-v1/manifest.json',REVIEW_SHA))
    need(review['source_files']=={n:d.identity(v) for n,v in new.items()},'Reviewed complete source inventory')
    need(read(HERE/'review-v1/kernel.csl')==new['kernel.csl'],'Exact reviewed kernel')
    for name,pin in review['source_inputs'].items():need(d.identity(read(HERE/name))==pin,'Reviewed source input '+name)
    passed(HERE/'tests-v2/result.json')
    need({n for n in old if old[n]!=new[n]}=={'kernel.csl'} and len(new)==1004,'Only fill kernel changes')
    for name,key in [('initializer-manifest.json','initializer_manifest'),('matrix-arrays.npz','matrix_array_archive')]:need(d.identity(read(d.PARENT/name))==pm[key],'Exact inherited matrix evidence '+name)
    m=copy.deepcopy(pm);m.update(schema=SCHEMA,status='PASS_LOCAL_SOURCE_GENERATION_ONLY',
      source_parent_manifest_sha256=d.PARENT_SHA,source_parent_sources=pm['sources'],source_review_manifest_sha256=REVIEW_SHA,
      sources={n:d.identity(v) for n,v in new.items()},changed_source_files=['kernel.csl'],unchanged_source_file_count=1003,
      kernel_template=d.identity(new['kernel.csl']),generator=d.identity(read(__file__)),deriver=d.identity(read(HERE/'derive.py')),
      source_tests=d.identity(read(HERE/'tests-v2/result.json')),source_test_file=d.identity(read(HERE/'test_source.py')),
      zero_fill='Synchronous @load_to_dsr(dst,global_q_fill_dsd); @fmovs(dst,@as(f32,0)); unchanged owned insertion',
      new_data_array_bytes=0,descriptor_and_code_fit_unknown=True,all_timing_hooks_unchanged=True,all_validation_checks_unchanged=True,
      initializer_evidence_scope='Original unchanged CSR values/columns/rowptr initialization; parent source identities retained, not reinterpreted as new kernel identity',
      original_initializer_source_hashes_not_reinterpreted=True,whole_operation_decision_threshold=.20,
      expected_native_output_bitwise_unchanged=True,expected_native_output_not_supplied_to_device=True)
    for key in ('fit_proven','native_execution','numerical_product_qualified','performance_claimed','full_solver_qualified'):
        need(m[key] is False,'No unearned claim '+key)
    return pm,new,m
def check(output):
    output=Path(output);pm,new,m=prepared();need(json.loads(read(output/'manifest.json'))==m,'Exact generated manifest')
    extras={'manifest.json','parent-manifest.json','review-manifest.json','changes.diff','initializer-manifest.json','matrix-arrays.npz'}
    files=list(output.rglob('*'));need(not any(p.is_symlink() for p in files),'No links')
    need({p.relative_to(output).as_posix() for p in files if p.is_file()}==extras|{'source/'+n for n in new},'Closed candidate inventory')
    for n,v in new.items():need(read(output/'source'/n)==v,'Exact generated source '+n)
    for n in ('initializer-manifest.json','matrix-arrays.npz'):need(read(output/n)==read(d.PARENT/n),'Unchanged initializer bytes '+n)
    for n,p in [('parent-manifest.json',d.PARENT/'manifest.json'),('review-manifest.json',HERE/'review-v1/manifest.json'),('changes.diff',HERE/'review-v1/changes.diff')]:need(read(output/n)==read(p),'Exact ancestry/diff')
    return dict(status='PASS_FROZEN_VECTOR_FILL_PROFILE_SOURCE_ONLY',manifest=d.identity(read(output/'manifest.json')),source_files=1004,changed_sources=['kernel.csl'],compiler_invocations=0,runtime_sessions=0,scientific_products_evaluated=0)
def generate(output):
    output=Path(output).resolve();need(output==HERE/'candidate-v1' and not output.exists(),'Exclusive fixed candidate')
    passed(HERE/'prepare-tests-v1/result.json');pm,new,m=prepared();output.mkdir()
    blobs={'source/'+n:v for n,v in new.items()}
    blobs.update({n:read(d.PARENT/n) for n in ('initializer-manifest.json','matrix-arrays.npz')})
    blobs.update({'manifest.json':(json.dumps(m,indent=2,sort_keys=True,allow_nan=False)+'\n').encode(),
      'parent-manifest.json':read(d.PARENT/'manifest.json'),'review-manifest.json':read(HERE/'review-v1/manifest.json'),'changes.diff':read(HERE/'review-v1/changes.diff')})
    for n,v in blobs.items():
        p=output/n;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(v)
    result=check(output);print(json.dumps(result,indent=2));return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();generate(a.output)
