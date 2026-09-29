"""Freeze a fresh standalone exact-gather source candidate; no compile or runtime."""
import argparse
import copy
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'source_tools/candidate-v1'
PARENT_SHA='3f75ffd76a38a3afec74a645707a559e56523c1ccf3d204736199daa55a6ac98'
PROTO=HERE.parent/'exact_gather_source_v1'
PROTO_SHA='38babd58ae9b9d740eefd70dffb76c4bf851a18a655a61d8800a07e27a6e0cde'
REVIEW_SHA='2699e0ef1690dfbd5d662e9c82a683b097f062db57ef792437d7d857e89565a2'
EVIDENCE={'model.py':'7a9b0d68d58c84e4864b273e1f2ed2c5094fd21276c55e62a3010d5416dfed77',
    'model-v1/result.json':'6ccdc820e67f9327382b04e02132d121382e83a8fbd51fc44ad80d9727e075ff',
    'model-capture-v1/result.json':'8ebec5153f7f45f49abe75922882a10dea8a1bf37a0b811218eb6df9ba8f9409',
    'tests-v1/result.json':'ce091c338a5117340a91916d08b3d0ae5fc8fc353c2f25b340c3ef484c4d4138'}
Q55_SHA='91f299b230956943cda304be160f6c5a0ffda9986e9d772410aa09e43147d5aa'


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<16*1024**2,'Regular preserved source')
    return path.read_bytes()


def replace(text,old,new,count=1):
    need(text.count(old)==count,'Exact standalone adapter anchor '+old[:90]);return text.replace(old,new)


def gate():
    need(ident(read(PROTO/'derive.py'))['sha256']==PROTO_SHA,'Pinned reviewed engine deriver')
    raw=read(PROTO/'review-v1/manifest.json');need(ident(raw)['sha256']==REVIEW_SHA,'Pinned source review manifest')
    review=json.loads(raw)
    for n,v in review['files'].items():need(ident(read(PROTO/'review-v1'/n))==v,'Preserved reviewed artifact '+n)
    for n,pin in EVIDENCE.items():need(ident(read(PROTO/n))['sha256']==pin,'Pinned existing model/test evidence '+n)
    for n in ('tests-v1/result.json','model-capture-v1/result.json'):
        r=json.loads(read(PROTO/n));need(r['passed'] is True and r['known_terminated'] is True and r['returncode']==0 and r['failure'] is None,'Bounded parent local qualification '+n)
    m=json.loads(read(PROTO/'model-v1/result.json'))
    need(m['status']=='PASS_OFFLINE_EXCHANGE_ORDER_MODEL_ONLY' and m['owners']==1000 and m['words_per_owner']==3
        and m['complete_replicas_checked_per_epoch']==1000 and m['words_checked_per_epoch']==3000000,'Complete fixed-geometry model evidence')
    need([v['policy'] for v in m['policies']]==['fifo_send_first','fifo_recv_first','random_17','random_43'],'All four prospective schedules, no selection')
    for v in m['policies']:
        need([e['epoch'] for e in v['epochs']]==[1,2],'Both repeated epochs')
        for e in v['epochs']:need(e['all_owner_bits_equal'] and e['all_owner_tags_equal'] and e['payload_words']==2997000,'Every modeled epoch passed')
    spec=importlib.util.spec_from_file_location('standalone_exact_parent_preview',PROTO/'derive.py')
    p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
    _,_,generated,_,_=p.derive()
    need(generated['kernel.csl']==read(PROTO/'review-v1/kernel.csl'),'Reviewed prototype regenerates byte-exactly')
    return review,generated['kernel.csl'].decode()


def derive():
    review,preview=gate();raw=read(PARENT/'manifest.json')
    need(ident(raw)['sha256']==PARENT_SHA,'Exact frozen standalone source parent')
    parent=json.loads(raw);source={}
    paths=list((PARENT/'source').rglob('*'));need(not any(p.is_symlink() for p in paths),'No parent source links')
    need({p.relative_to(PARENT/'source').as_posix() for p in paths if p.is_file()}==set(parent['sources']),'Closed 1004-file parent source tree')
    for name,pin in parent['sources'].items():
        source[name]=read(PARENT/'source'/name);need(ident(source[name])==pin,'Every preserved source '+name)
    need(len(source)==1004,'1000 matrix modules, two SDK sources, layout and kernel')
    for name,key in [('initializer-manifest.json','initializer_manifest'),('matrix-arrays.npz','matrix_array_archive')]:
        need(ident(read(PARENT/name))==parent[key],'Preserved matrix artifact '+name)
    begin='// EXACT-COPY-GATHER-PROTOTYPE-BEGIN';end='// EXACT-COPY-GATHER-PROTOTYPE-END\n'
    engine=begin+preview.split(begin,1)[1].split(end,1)[0]+end
    standalone=replace(engine,'!active or pilot_armed or phase != GATHER','!active or phase != GATHER',2)
    standalone=replace(standalone,'exchange_completed_epochs != operator_lifecycle[1] or exchange_completed_epochs + 1 != run_config[0]',
        'exchange_completed_epochs != 0 or run_config[0] != 1')
    standalone=replace(standalone,'exchange_column_stages != 24 or exchange_completed_epochs + 1 != run_config[0]',
        'exchange_column_stages != 24 or exchange_completed_epochs != 0 or run_config[0] != 1')
    standalone=replace(standalone,'// Both asynchronous streams have retired before any row/pilot DSR use.',
        '// Both asynchronous streams have retired before any row arithmetic DSR use.')
    need('pilot_' not in standalone and 'operator_lifecycle' not in standalone,'Standalone engine contains no resident state')
    old=source['kernel.csl'].decode().replace('\r\n','\n')
    a=old.index('    if (phase == GATHER) {\n',old.index('fn barrier_done()'));b=old.index('    if (phase == DONE) {\n',a)
    branch=old[a:b];need(branch.endswith('        return;\n    }\n'),'Original completion branch')
    body=branch[len('    if (phase == GATHER) {\n'):-len('        return;\n    }\n')]
    completion='fn finish_gather() void {\n'+''.join(line[4:] if line.startswith('    ') else line for line in body.splitlines(True))+'}\n'
    new=replace(old,branch,'    if (phase == GATHER) { error(); return; } // Exact exchange has no scalar completion callback.\n')
    new=replace(new,'        reduce_mod.allreduce(3000, &global_q, reduce_mod.TYPE_BINARY_OP.ADD);','        begin_exact_gather();')
    new=replace(new,'fn begin_done() void {',completion+'\n'+standalone+'\nfn begin_done() void {')
    new=replace(new,'// The measured READY-to-DONE interval includes zero fill, SUM gather, row dots',
        '// The measured READY-to-DONE interval includes zero fill, exact-copy gather, row dots')
    new=replace(new,'// Complete-row baseline: one cold mode0 product, one replicated input vector.',
        '// Standalone exact-copy gather ablation: one cold mode0 product and one replicated input vector.')
    result=dict(source);result['kernel.csl']=new.encode()
    need({n for n in source if source[n]!=result[n]}=={'kernel.csl'},'Only standalone transport kernel changes')
    diff=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='frozen-standalone-SUM/kernel.csl',tofile='standalone-exact-copy/kernel.csl')).encode()
    engine_diff=''.join(difflib.unified_diff(engine.splitlines(True),standalone.splitlines(True),fromfile='reviewed-resident-engine',tofile='standalone-epoch1-engine')).encode()
    return parent,source,result,diff,engine_diff


def write(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(raw)


def check_candidate(output):
    output=Path(output);parent,old,new,diff,engine_diff=derive()
    raw=read(output/'manifest.json');m=json.loads(raw)
    need(m['schema']=='row-owned1d-exact-gather-operator-source-v1' and m['status']=='PASS_LOCAL_SOURCE_GENERATION_ONLY','Source-only standalone candidate')
    need(m['source_parent_manifest_sha256']==PARENT_SHA and m['source_parent_sources']==parent['sources'],'Exact parent provenance')
    need(m['sources']=={n:ident(v) for n,v in new.items()} and m['abi']==parent['abi']
        and m['parameters']==parent['parameters'] and m['geometry']==parent['geometry'],'Complete unchanged mapping/ABI and source identities')
    need(m['arithmetic']==parent['arithmetic'] and m['timing_scope']==parent['timing_scope'],'Unchanged arithmetic/timing scope')
    for key,val in [('epoch',1),('ordinary_mode',0),('external_starts_max',1),('matrix_h2d_operations',0)]:need(type(m[key]) is int and m[key]==val,'One-H policy '+key)
    for key in ('fit_proven','native_execution','numerical_product_qualified','performance_claimed','novel_algorithm_claimed','full_solver_qualified','sdk_resource_reservations_qualified'):
        need(m[key] is False,'No unearned claim '+key)
    extras={'manifest.json','initializer-manifest.json','matrix-arrays.npz','changes-from-SUM.diff','engine-standalone-adaptation.diff','parent-manifest.json','engine-review-manifest.json','offline-model-result.json'}
    paths=list(output.rglob('*'));need(not any(p.is_symlink() for p in paths),'No candidate links')
    need({p.relative_to(output).as_posix() for p in paths if p.is_file()}==extras|{'source/'+n for n in new},'Closed candidate inventory')
    for n,v in new.items():need(read(output/'source'/n)==v,'Exact frozen source '+n)
    for n,key in [('initializer-manifest.json','initializer_manifest'),('matrix-arrays.npz','matrix_array_archive')]:need(ident(read(output/n))==parent[key]==m[key],'Same matrix artifact '+n)
    for n,v in [('changes-from-SUM.diff',diff),('engine-standalone-adaptation.diff',engine_diff),('parent-manifest.json',read(PARENT/'manifest.json')),
                ('engine-review-manifest.json',read(PROTO/'review-v1/manifest.json')),('offline-model-result.json',read(PROTO/'model-v1/result.json'))]:
        need(read(output/n)==v,'Exact review/evidence copy '+n)
    return dict(status='PASS_FROZEN_STANDALONE_EXACT_GATHER_SOURCE_ONLY',manifest=ident(raw),source_files=len(new),
        changed_sources=['kernel.csl'],unchanged_source_files=1003,compiler_invocations=0,runtime_sessions=0)


def generate(output):
    output=Path(output).resolve();need(output.parent==HERE and output.name=='candidate-v1' and not output.exists(),'One fresh local candidate only')
    parent,old,new,diff,engine_diff=derive()
    tests=read(HERE/'tests-v1/result.json');t=json.loads(tests)
    need(t['passed'] is True and t['known_terminated'] is True and t['returncode']==0 and t['failure'] is None,'Source tests passed before freeze')
    m=copy.deepcopy(parent)
    m.update(schema='row-owned1d-exact-gather-operator-source-v1',status='PASS_LOCAL_SOURCE_GENERATION_ONLY',
        sources={n:ident(v) for n,v in new.items()},source_parent_manifest_sha256=PARENT_SHA,source_parent_sources=parent['sources'],
        changed_source_files=['kernel.csl'],unchanged_source_file_count=1003,source_review_manifest_sha256=REVIEW_SHA,
        reviewed_engine_deriver_sha256=PROTO_SHA,existing_offline_model_sha256=EVIDENCE['model-v1/result.json'],
        generator=ident(read(Path(__file__))),kernel_template=ident(new['kernel.csl']),pre_generation_tests=ident(tests),
        source_tests=ident(read(HERE/'test_prepare.py')),gather='Exact mov32 copies:39 horizontal3-word stages then24 vertical120-word stages; unchanged zero fill and +0 canonicalization',
        full_solver_qualified=False,full_solver_implemented=False,sdk_resource_reservations_qualified=False,
        future_matched_q55_words_sha256=Q55_SHA,compiled_transport_qualified=False,complete_replica_native_proof=False,
        model_scope='Source transfer/ownership with atomic rendezvous messages; not compiler/router/flit/native emulation',
        prototype_preserved=True,baseline_preserved=True,automatic_retry=False,
        changed_kernel_memory_not_measured=True,declared_exchange_state_and_descriptors_excluded_from_parent_payload_floor=True)
    output.mkdir()
    for n,v in new.items():write(output/'source'/n,v)
    for n in ('initializer-manifest.json','matrix-arrays.npz'):write(output/n,read(PARENT/n))
    for n,v in [('changes-from-SUM.diff',diff),('engine-standalone-adaptation.diff',engine_diff),('parent-manifest.json',read(PARENT/'manifest.json')),
                ('engine-review-manifest.json',read(PROTO/'review-v1/manifest.json')),('offline-model-result.json',read(PROTO/'model-v1/result.json'))]:write(output/n,v)
    write(output/'manifest.json',(json.dumps(m,indent=2,sort_keys=True,allow_nan=False)+'\n').encode())
    result=check_candidate(output);print(json.dumps(result,indent=2));return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);generate(p.parse_args().output)
