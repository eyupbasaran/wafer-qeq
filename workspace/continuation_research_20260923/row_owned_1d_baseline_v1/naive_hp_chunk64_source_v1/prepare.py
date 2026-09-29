"""Deferred full source freezer; generating source is not compiler authorization."""
import argparse,copy,json
from pathlib import Path
import derive as d
HERE=d.HERE
REVIEW_SHA='c7d111a6fcbf799f825f1cd13279240176096f8cc6afc12ec85cffdb52c86379'
SCHEMA='row-owned1d-naive-hp-chunk64-operator-source-v1'
def read(path):return Path(path).read_bytes()
def prepared():
    pm,parent=d.inputs();raw=read(HERE/'review-v1/manifest.json')
    d.need(d.identity(raw)['sha256']==REVIEW_SHA,'Exact reviewed chunk64 preview')
    review=json.loads(raw);kernel=d.transform(parent)
    d.need(read(HERE/'review-v1/kernel.csl')==kernel and d.identity(kernel)==review['kernel'],'Reviewed reversible kernel')
    tests=read(HERE/'tests-v1/result.json');t=json.loads(tests)
    d.need(t['passed'] is True and t['known_terminated'] is True and t['returncode']==0 and t['failure'] is None,'Source/toy tests passed')
    source={n:read(d.PARENT/'source'/n) for n in pm['sources']};source['kernel.csl']=kernel
    d.need({n for n in source if d.identity(source[n])!=pm['sources'][n]}=={'kernel.csl'},'Only product materialization source changed')
    m=copy.deepcopy(pm);m.update(schema=SCHEMA,status='PASS_LOCAL_SOURCE_GENERATION_ONLY',
        source_parent_manifest_sha256=d.PARENT_SHA,source_parent_sources=pm['sources'],source_review_manifest_sha256=REVIEW_SHA,
        sources={n:d.identity(v) for n,v in source.items()},changed_source_files=['kernel.csl'],unchanged_source_file_count=1003,
        kernel_template=d.identity(kernel),generator=d.identity(read(__file__)),deriver=d.identity(read(HERE/'derive.py')),
        source_tests=d.identity(tests),source_test_file=d.identity(read(HERE/'test_source_model.py')),
        arithmetic='64-word separately rounded FP32 product materialization followed by unchanged forward naive FP32 additions in complete CSR row order',
        source_payload_floor_bytes=pm['source_payload_floor_bytes']+256,
        product_chunk_words=64,declared_added_product_payload_bytes=256,accumulation_association_unchanged=True,
        every_product_checked_in_original_order=True,exact_gather_engine_unchanged=True,
        compiled_memory_requires_independent_measurement=True,native_arithmetic_equivalence_proven=False)
    for n in ('fit_proven','native_execution','numerical_product_qualified','performance_claimed','full_solver_qualified','numerical_thresholds_changed','automatic_retry'):
        d.need(m[n] is False,'No expanded claim '+n)
    d.need(m['abi']==pm['abi'] and m['timing_scope']==pm['timing_scope'],'Same readback/timing ABI')
    return pm,source,m
def manifest_bytes(m):return (json.dumps(m,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
def check(output):
    output=Path(output);pm,source,m=prepared();raw=read(output/'manifest.json')
    d.need(raw==manifest_bytes(m),'Exact frozen complete-candidate metadata')
    extras={'manifest.json','initializer-manifest.json','matrix-arrays.npz','parent-manifest.json','review-manifest.json','changes.diff'}
    allpaths=list(output.rglob('*'));d.need(not any(p.is_symlink() for p in allpaths),'No source links')
    d.need({p.relative_to(output).as_posix() for p in allpaths if p.is_file()}==extras|{'source/'+n for n in source},'Closed candidate')
    for n,v in source.items():d.need(read(output/'source'/n)==v,'Exact source '+n)
    for n,key in [('initializer-manifest.json','initializer_manifest'),('matrix-arrays.npz','matrix_array_archive')]:
        d.need(d.identity(read(output/n))==pm[key],'Unchanged matrix '+n)
    for n,p in [('parent-manifest.json',d.PARENT/'manifest.json'),('review-manifest.json',HERE/'review-v1/manifest.json'),('changes.diff',HERE/'review-v1/changes.diff')]:
        d.need(read(output/n)==read(p),'Exact source ancestry '+n)
    return dict(status='PASS_FROZEN_NAIVE_CHUNK64_SOURCE_ONLY',manifest=d.identity(raw),source_files=1004,native_qualified=False)
def generate(output):
    output=Path(output).resolve();d.need(output==HERE/'candidate-v1' and not output.exists(),'Fresh candidate-v1 only')
    t=json.loads(read(HERE/'prepare-tests-v1/result.json'));d.need(t['passed'] is True and t['known_terminated'] is True and t['returncode']==0 and t['failure'] is None,'Freezer tests passed')
    pm,source,m=prepared();output.mkdir();blobs={'source/'+n:v for n,v in source.items()}
    for n in ('initializer-manifest.json','matrix-arrays.npz'):blobs[n]=read(d.PARENT/n)
    blobs.update({'manifest.json':manifest_bytes(m),'parent-manifest.json':read(d.PARENT/'manifest.json'),
        'review-manifest.json':read(HERE/'review-v1/manifest.json'),'changes.diff':read(HERE/'review-v1/changes.diff')})
    for n,v in blobs.items():
        path=output/n;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(v)
    result=check(output);print(json.dumps(result,indent=2));return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);generate(p.parse_args().output)
