"""Freeze only the reviewed standalone naive-Hp profiling source; no native action."""
import argparse
import copy
import json
from pathlib import Path
import derive as d

HERE=d.HERE
REVIEW_SHA='3579d777698829fd52a867912342887f64ef1be6fed96a87a1a0390d3a45730a'
SCHEMA='row-owned1d-naive-hp-subphase-operator-source-v1'


def prepared():
    parent,generated,pm=d.packet()
    review_raw=d.read(HERE/'review-v1/manifest.json')
    d.need(d.identity(review_raw)['sha256']==REVIEW_SHA,'Exact approved profiling preview')
    review=json.loads(review_raw)
    for name in ('kernel.csl','layout.csl'):
        d.need(d.identity(d.read(HERE/'review-v1'/name))==review['sources'][name]
               and d.read(HERE/'review-v1'/name)==generated[name.split('.')[0]],'Exact regenerated source '+name)
    tests=d.read(HERE/'tests-v2/result.json');t=json.loads(tests)
    d.need(t['passed'] is True and t['known_terminated'] is True and t['returncode']==0
           and t['failure'] is None,'Updated low16 decoder and source tests passed')
    source=dict(parent)
    source.update({'kernel.csl':generated['kernel'],'layout.csl':generated['layout']})
    d.need({n for n in source if source[n]!=parent[n]}=={'kernel.csl','layout.csl'},'Only reviewed kernel and ABI export changed')
    m=copy.deepcopy(pm)
    m.update(schema=SCHEMA,status='PASS_LOCAL_SOURCE_GENERATION_ONLY',
        source_parent_manifest_sha256=d.PARENT_SHA,source_parent_sources=pm['sources'],
        source_review_manifest_sha256=REVIEW_SHA,sources={n:d.identity(v) for n,v in source.items()},
        changed_source_files=['kernel.csl','layout.csl'],unchanged_source_file_count=1002,
        kernel_template=d.identity(generated['kernel']),generator=d.identity(d.read(Path(__file__))),
        deriver=d.identity(d.read(HERE/'derive.py')),source_tests=d.identity(tests),
        source_test_file=d.identity(d.read(HERE/'test_source.py')),decoder=d.identity(d.read(HERE/'timestamps.py')),
        arithmetic='Per complete CSR row: separately rounded FP32 products and forward naive FP32 additions; increasing permuted column order',
        timing_scope=review['timing_scope'],original_timing_scope=pm['timing_scope'],
        profile_abi=review['profile_abi'],source_payload_floor_bytes=pm['source_payload_floor_bytes']+56,
        exported_array_bytes=pm['exported_array_bytes']+50,
        declared_profile_state_bytes=56,profile_state_excludes_emitted_code_and_alignment=True,
        tsc_enabled_before_input_matrix_validation=True,instrumentation_overhead_measured=False,
        old_neumaier_output_hash_applicable=False,observed_first_native_Hp_replayed=False,
        independent_forward_naive_bitwise_oracle_required=True,complete_runtime_replica_proof=False,
        numerical_thresholds_changed=False,automatic_retry=False)
    m['abi']['profile_words']=dict(bytes=50,dtype='u2',extent=25)
    for k in ('fit_proven','native_execution','numerical_product_qualified','performance_claimed','full_solver_qualified'):
        d.need(m[k] is False,'No unearned claim '+k)
    return pm,source,m


def check(output):
    output=Path(output);pm,source,expected=prepared()
    raw=d.read(output/'manifest.json');m=json.loads(raw)
    d.need(m==expected,'Exact complete candidate metadata')
    extras={'manifest.json','initializer-manifest.json','matrix-arrays.npz','parent-manifest.json','review-manifest.json','changes.diff'}
    paths=list(output.rglob('*'));d.need(not any(p.is_symlink() for p in paths),'No source/evidence links')
    d.need({p.relative_to(output).as_posix() for p in paths if p.is_file()}==extras|{'source/'+n for n in source},'Closed candidate inventory')
    for n,v in source.items():d.need(d.read(output/'source'/n)==v,'Exact source '+n)
    for n,key in [('initializer-manifest.json','initializer_manifest'),('matrix-arrays.npz','matrix_array_archive')]:
        d.need(d.identity(d.read(output/n))==pm[key],'Exact unchanged matrix '+n)
    for n,p in [('parent-manifest.json',d.PARENT/'manifest.json'),('review-manifest.json',HERE/'review-v1/manifest.json'),('changes.diff',HERE/'review-v1/changes.diff')]:
        d.need(d.read(output/n)==d.read(p),'Exact ancestry/diff '+n)
    return dict(status='PASS_FROZEN_NAIVE_HP_PROFILE_SOURCE_ONLY',manifest=d.identity(raw),source_files=1004,
        changed_source_files=['kernel.csl','layout.csl'],compiler_invocations=0,runtime_sessions=0,numerical_qualification=False)


def generate(output):
    output=Path(output).resolve()
    d.need(output==HERE/'candidate-v1' and not output.exists(),'Exclusive local profiling candidate only')
    test=json.loads(d.read(HERE/'prepare-tests-v1/result.json'))
    d.need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0 and test['failure'] is None,'Freezer tests passed')
    pm,source,m=prepared();output.mkdir()
    blobs={'source/'+n:v for n,v in source.items()}
    for n in ('initializer-manifest.json','matrix-arrays.npz'):blobs[n]=d.read(d.PARENT/n)
    blobs.update({'manifest.json':(json.dumps(m,indent=2,sort_keys=True,allow_nan=False)+'\n').encode(),
        'parent-manifest.json':d.read(d.PARENT/'manifest.json'),
        'review-manifest.json':d.read(HERE/'review-v1/manifest.json'),
        'changes.diff':d.read(HERE/'review-v1/changes.diff')})
    for n,raw in blobs.items():
        path=output/n;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(raw)
    result=check(output);print(json.dumps(result,indent=2));return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);generate(p.parse_args().output)
