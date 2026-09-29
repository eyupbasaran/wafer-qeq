"""Deferred local selective/exact full-source freeze tool; no compilation or execution."""
import argparse
import copy
import difflib
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import derive
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'full_source_v1/candidate-v1'
PARENT_SHA='e2c84f93a717e5cc4bc9387668dee0431119504046d317900c2f2aa10947bdca'
REVIEW=HERE/'review-v1'
REVIEW_SHA='728275a84fdc6585f521642d980a3b2b46147580b04f6a70c193b489618e471a'
DERIVER_SHA='18636e948e2bf7e8888465e07f11960ea8f3d3c08c79c88a061436289de44770'
SOURCE_TEST_SHA='345ae4e1834bb1b2ac0edd204ca4220f27c4ba44fbfd37bd35e45a4334dad393'
SOURCE_CAPTURE_SHA='fc7fb09a17994bdc395103f98dfacf11afdb4807b10aaa300fe4d950f78fb7cd'
KERNEL_SHA='110300884b0e1361c1386eff0e32cacf69ee72f9d54f24b94bf743c660adb626'
SCHEMA='row-owned1d-resident-P2-selective-exact-full-source-v1'
CLAIMS=('fit_proven','native_execution','numerical_product_qualified','full_solver_qualified',
        'native_fullsolve_accepted','performance_claimed','novel_algorithm_claimed',
        'compiled_transport_qualified','complete_replica_native_proof','sdk_resource_reservations_qualified')


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<16*1024**2,'Regular preserved artifact')
    return path.read_bytes()


def successful(raw,label):
    result=json.loads(raw)
    need(result['passed'] is True and result['known_terminated'] is True and result['returncode']==0
         and result['failure'] is None,label)


def source_tree(root,pins):
    paths=list(root.rglob('*'));need(not root.is_symlink() and not any(p.is_symlink() for p in paths),'No source links')
    need({p.relative_to(root).as_posix() for p in paths if p.is_file()}==set(pins),'Closed source inventory')
    result={n:read(root/n) for n in pins}
    for n,pin in pins.items():need(ident(result[n])==pin,'Pinned preserved source '+n)
    return result


def reviewed():
    need(ident(read(HERE/'derive.py'))['sha256']==DERIVER_SHA,'Pinned selective deriver')
    need(ident(read(HERE/'test_source.py'))['sha256']==SOURCE_TEST_SHA,'Pinned selective tiny tests')
    test=read(HERE/'tests-v2/result.json');need(ident(test)['sha256']==SOURCE_CAPTURE_SHA,'Actual passing toy capture')
    successful(test,'Passing bounded selective source tests')
    raw=read(REVIEW/'manifest.json');need(ident(raw)['sha256']==REVIEW_SHA,'Exact reviewed selective preview')
    review=json.loads(raw)
    for name,pin in review['files'].items():need(ident(read(REVIEW/name))==pin,'Exact review artifact '+name)
    need(review['source_tests']==ident(test),'Review admits actual passing tests-v2')
    _,prior_exact,generated,layout,diff=derive.derive()
    need(generated==read(REVIEW/'kernel.csl') and layout==read(REVIEW/'layout.csl')
         and diff==read(REVIEW/'changes.diff'),'Preview regenerates byte-exactly')
    need(ident(generated)['sha256']==KERNEL_SHA,'Exact selective kernel')
    parent_raw=read(PARENT/'manifest.json');need(ident(parent_raw)['sha256']==PARENT_SHA,'Frozen full P2 SUM parent')
    parent=json.loads(parent_raw);old=source_tree(PARENT/'source',parent['sources'])
    need(parent['schema']=='row-owned1d-resident-P2-full-source-v1' and parent['abi_version']==5,'Frozen full ABI5 parent')
    need(len(old)==1004 and len([n for n in old if n.startswith('matrix/')])==1000,'1000 matrix plus four control/SDK sources')
    need(layout==old['layout.csl'],'Layout byte-identical to complete parent')
    new=dict(old);new['kernel.csl']=generated
    need({n for n in old if old[n]!=new[n]}=={'kernel.csl'},'Only complete kernel changes')
    need(review['unchanged_source_inventory']=={n:pin for n,pin in parent['sources'].items() if n!='kernel.csl'},'Every unchanged source has reviewed provenance')
    for name,key in [('initializer-manifest.json','initializer_manifest'),('matrix-arrays.npz','matrix_array_archive')]:
        need(ident(read(PARENT/name))==parent[key],'Exact frozen matrix artifact '+name)
    original_math=read(PARENT/'solver_math.csl');need(ident(original_math)==parent['solver_math'],'Exact original math fragment')
    fragment=original_math.replace(derive.OLD_COMMENT.encode(),derive.NEW_COMMENT.encode())
    need(original_math.count(derive.OLD_COMMENT.encode())==1,'Only truthful comment in math fragment')
    begin=(derive.MATH_MARKER+'\n').encode();end=b'// RESIDENT-PCG-MATH-FRAGMENT-END'
    need(generated.split(begin,1)[1].split(end,1)[0]==fragment,'Math fragment matches current kernel exactly')
    need(old['kernel.csl'].split(begin,1)[1].replace(derive.OLD_COMMENT.encode(),derive.NEW_COMMENT.encode())
         ==generated.split(begin,1)[1],'All post-marker recurrence, exports and checks unchanged except policy comment')
    for forbidden in ('8545a2e1082f9ab8a90f1ccefc04c35736e9a0a111d167f2b528e4d7fa406b60',
                      '91f299b230956943cda304be160f6c5a0ffda9986e9d772410aa09e43147d5aa'):
        need(forbidden.encode() not in generated,'No expected numerical output or input hash embedded')
    full_diff=''.join(difflib.unified_diff(old['kernel.csl'].decode().splitlines(True),generated.decode().splitlines(True),
        fromfile='frozen-full-P2-SUM/kernel.csl',tofile='full-P2-selective-exact/kernel.csl')).encode()
    extras={'initializer-manifest.json':read(PARENT/'initializer-manifest.json'),'matrix-arrays.npz':read(PARENT/'matrix-arrays.npz'),
        'solver_math.csl':fragment,'changes-from-full-SUM.diff':full_diff,'selective-arithmetic.diff':diff,
        'parent-manifest.json':parent_raw,'source-review-manifest.json':raw,
        'exact-engine-review-manifest.json':read(derive.PARENT/'manifest.json')}
    return parent,new,fragment,review,extras


def manifest(parent,source,fragment,review,extras,tests):
    record=copy.deepcopy(parent)
    for name in ('source_review_files','reviewed_diffs','freeze_test_source','pre_generation_tests'):
        record.pop(name,None)
    record.update(schema=SCHEMA,status='PASS_LOCAL_SOURCE_GENERATION_ONLY',
        sources={n:ident(v) for n,v in source.items()},source_parent_sources=parent['sources'],source_parent_manifest_sha256=PARENT_SHA,
        source_review_manifest_sha256=REVIEW_SHA,source_review_files=review['files'],solver_math=ident(fragment),
        changed_source_files=['kernel.csl'],unchanged_source_file_count=1003,
        reviewed_diffs={n:ident(extras[n]) for n in ('changes-from-full-SUM.diff','selective-arithmetic.diff')},
        generator=ident(read(Path(__file__))),deriver=ident(read(HERE/'derive.py')),kernel_template=ident(source['kernel.csl']),
        pre_generation_tests=ident(tests),freeze_test_source=ident(read(HERE/'test_prepare.py')),
        selective_source_test_capture_sha256=SOURCE_CAPTURE_SHA,
        arithmetic='Forward separately rounded full-row FP32: naive Hp (logical0), Neumaier Hq (logical1); physical transport mode0',
        gather='Exact mov32 copies:39 horizontal3-word stages then24 vertical120-word stages; original zero fill and +0 canonicalization',
        logical_Hp_mode=0,logical_Hq_mode=1,physical_transport_mode=0,
        declared_selective_mode_snapshot_bytes=4,exact_gather_engine_byte_identical_to_review=True,
        source_math_byte_identical_except_one_truthful_comment=True,
        parent_payload_floor_excludes_added_exact_gather_and_selective_state=True,
        compiled_memory_requires_independent_measurement=True,
        complete_native_trajectory_replay_available=False,automatic_retry=False,previous_versions_preserved=True)
    record.update({name:False for name in CLAIMS})
    return record


def packet(tests):
    successful(tests,'Bounded candidate-preparation tests pass')
    parent,source,fragment,review,extras=reviewed()
    record=manifest(parent,source,fragment,review,extras,tests)
    files={'source/'+n:raw for n,raw in source.items()}|extras
    files['manifest.json']=(json.dumps(record,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    return record,files


def candidate_check(output):
    output=Path(output);tests=read(HERE/'prepare-tests-v1/result.json');record,files=packet(tests)
    paths=list(output.rglob('*'));need(not output.is_symlink() and not any(p.is_symlink() for p in paths),'No candidate links')
    need({p.relative_to(output).as_posix() for p in paths if p.is_file()}==set(files),'Closed entire candidate inventory')
    for name,raw in files.items():need(read(output/name)==raw,'Exact frozen artifact '+name)
    return dict(status='PASS_FROZEN_SELECTIVE_EXACT_ABI5_SOURCE_ONLY',manifest=ident(files['manifest.json']),
                source_files=1004,changed_from_full_SUM=['kernel.csl'],unchanged_source_files=1003,
                compiler_invocations=0,runtime_sessions=0,native_fullsolve_accepted=False)


def generate(output,review_sha256):
    output=Path(output).resolve()
    need(review_sha256==REVIEW_SHA,'Explicit reviewed-source SHA required')
    need(output.parent==HERE and output.name=='candidate-v1' and not output.exists(),'Fresh direct candidate-v1 only')
    tests=read(HERE/'prepare-tests-v1/result.json');_,files=packet(tests)
    output.mkdir()
    for name,raw in files.items():
        path=output/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as stream:stream.write(raw)
    result=candidate_check(output);print(json.dumps(result,indent=2));return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--review-sha256',required=True)
    args=p.parse_args();generate(args.output,args.review_sha256)
