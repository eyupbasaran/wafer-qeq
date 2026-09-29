"""Three fixed ordinary calls in one fresh SDK session. No matrix uploads."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path,PurePosixPath
import re
import numpy as np
HERE=Path(__file__).resolve().parent
STEPS=(55,48,55)
STATUS='PASS_REPEAT_CHECKPOINT_PROTOCOL_ONLY'
CANDIDATE_SHA='8f8033d971a26f51bfbb23bf6ed1dcc7bde3defd17363f017df6882e1d578d7a'
def need(ok,label):
    if not bool(ok):raise ValueError(label)
def sha(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular file')
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
def identity(path):return dict(bytes=Path(path).stat().st_size,sha256=sha(path))
def read(path):
    need(Path(path).stat().st_size<=2*1024**2,'Bounded JSON')
    return json.loads(Path(path).read_bytes())
def write(path,value):
    with Path(path).open('x') as f:json.dump(value,f,indent=2,allow_nan=False)
def helpers():
    meta=read(HERE/'helpers.json');need(meta['schema']=='repeat-driver-helper-derivation-v1','Helper lineage')
    for name,pin in meta['files'].items():need(identity(HERE/name)==pin,'Exact derived helper '+name)
    mods={}
    for name in ('operator_driver.py','input_reader.py','capture_reader.py'):
        need(identity(HERE/name)==meta['files'][name],'Exact derived helper '+name)
        spec=importlib.util.spec_from_file_location('repeat_'+name[:-3],HERE/name)
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);mods[name[:-3]]=m
    need(identity(HERE/'protocol_validation.py')==meta['files']['protocol_validation.py'],'Exact repeat protocol')
    need(mods['operator_driver'].SEQUENCE==((0,'q55'),(0,'q48'),(0,'q55')),'Fixed mode0 sequence')
    return mods,meta
def verify_build(build,receipt_path,receipt_sha,candidate_path,candidate_sha,closed=True):
    need(re.fullmatch('[0-9a-f]{64}',receipt_sha) is not None and re.fullmatch('[0-9a-f]{64}',candidate_sha) is not None,'Explicit actual build hashes')
    need(sha(receipt_path)==receipt_sha and sha(candidate_path)==candidate_sha==CANDIDATE_SHA,'Actual compile and source identities')
    receipt=read(receipt_path);candidate=read(candidate_path)
    need(type(receipt['returncode']) is int and receipt['returncode']==0,'Successful actual compile receipt')
    need(receipt['files']['candidate-manifest.json']==identity(candidate_path),'Receipt-bound repeat source manifest')
    sources={n[7:]:v for n,v in receipt['files'].items() if n.startswith('source/')}
    need(sources==candidate['sources'] and len(sources)==1009,'Exact complete repeated-call source inventory')
    need(candidate['sequence']==[dict(epoch=e,mode=0,input='q'+str(s)) for e,s in enumerate(STEPS,1)]
         and candidate['parent_manifest_sha256']=='e6007810ac7954271b0271b48158315fbec6bda843fadb954386849a8e76f5f7','Repeated-call source lineage/sequence')
    expected={n[6:]:v for n,v in receipt['files'].items() if n.startswith('build/')}
    need(1000<=len(expected)<=2000 and build.is_dir() and not build.is_symlink(),'Complete build inventory')
    for name,pin in expected.items():
        rel=PurePosixPath(name);need(not rel.is_absolute() and '..' not in rel.parts and '\\' not in name,'Safe build path')
        need(all(not build.joinpath(*rel.parts[:i]).is_symlink() for i in range(1,len(rel.parts)+1)),'No build links')
        need(identity(build.joinpath(*rel.parts))==pin,'Receipt-bound compiled member')
    if closed:need({p.relative_to(build).as_posix() for p in build.rglob('*') if p.is_file()}==set(expected),'Closed initial build')
    return dict(receipt_sha256=receipt_sha,candidate_manifest_sha256=candidate_sha,authenticated_original_files=len(expected))
def run(build,matrix_fixture,checkpoint_fixture,fixture_sha,compile_receipt,compile_sha,candidate_manifest,candidate_sha,output,sdk_loader=None):
    modules,meta=helpers();op=modules['operator_driver'];inp=modules['input_reader']
    binding=verify_build(build,compile_receipt,compile_sha,candidate_manifest,candidate_sha)
    vectors=[];fm=None
    for step in STEPS:
        q,fm=inp.load_checkpoint(checkpoint_fixture,fixture_sha,step);vectors.append(q)
    arrays=op.load_fixture(matrix_fixture);arrays['global_rhs_bits']=np.stack(vectors)
    output.mkdir(exist_ok=False)
    intent=dict(schema='compensated-repeat-execution-v1',planned_calls=[dict(epoch=e,mode=0,checkpoint_update=s) for e,s in enumerate(STEPS,1)],
        fixture_manifest_sha256=fixture_sha,compiled_receipt_sha256=compile_sha,candidate_manifest_sha256=candidate_sha,
        input_archive_sha256=fm['input_archive']['sha256'],coordinate_order='permuted',
        driver_sha256=sha(Path(__file__)),helpers_manifest_sha256=sha(HERE/'helpers.json'),
        helper_sha256={n:v['sha256'] for n,v in meta['files'].items()},runtime_sessions_requested=1,
        matrix_h2d_operations=0,automatic_retry=False,native_execution_proven=False,numerical_audit_required=True)
    write(output/'execution-intent.json',intent)
    result=dict(status='FAIL_REPEAT_CHECKPOINT_SESSION',runtime_sessions_requested=1,full_solver_executed=False,performance_claim=False)
    try:
        protocol=op.run_session(build,arrays,output,sdk_loader)
        need(protocol['entrypoint_calls']==3 and protocol['runtime_sessions']==1 and protocol['matrix_h2d_operations']==0,'Exactly three ordinary calls')
        need(verify_build(build,compile_receipt,compile_sha,candidate_manifest,candidate_sha,closed=False)==binding,'Preserved compiled files')
        cases=[]
        for epoch,step in enumerate(STEPS,1):
            with np.load(output/f'raw/call-{epoch}.npz',allow_pickle=False) as z:hq=z['output_bits'].copy().view('<f4').reshape(1,3000)
            out=output/f'epoch-{epoch}-outputs.npz'
            with out.open('xb') as f:np.savez_compressed(f,checkpoint_updates=np.asarray([step],dtype='<i4'),hq_permuted=hq)
            case=dict(epoch=epoch,checkpoint_update=step,fixture_manifest_sha256=fixture_sha,q_input_bits_sha256=fm['vector_bits_sha256']['q'+str(step)],
                compiled_receipt_sha256=compile_sha,candidate_manifest_sha256=candidate_sha,coordinate_order='permuted',
                output_npz_sha256=sha(out),protocol_pass=True,native_execution_proven=False,numerical_audit_required=True)
            write(output/f'epoch-{epoch}-execution.json',case);cases.append(case)
        execution=dict(intent,cases=cases,capture_manifest_sha256=sha(output/'capture.json'),protocol_pass=True,sdk_session_completed=True,original_compiled_files_preserved=True)
        write(output/'execution-manifest.json',execution)
        result.update(status=STATUS,protocol=protocol,build_binding=binding,execution_manifest_sha256=sha(output/'execution-manifest.json'))
    except BaseException as exc:result['error']=repr(exc)
    write(output/'result.json',result);return result
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for arg in ('build','matrix-fixture','checkpoint-fixture','compile-receipt','candidate-manifest','output'):p.add_argument('--'+arg,type=Path,required=True)
    for arg in ('fixture-manifest-sha256','compile-receipt-sha256','candidate-manifest-sha256'):p.add_argument('--'+arg,required=True)
    a=p.parse_args();result=run(a.build,a.matrix_fixture,a.checkpoint_fixture,a.fixture_manifest_sha256,a.compile_receipt,a.compile_receipt_sha256,a.candidate_manifest,a.candidate_manifest_sha256,a.output)
    print(json.dumps(result,indent=2));raise SystemExit(0 if result['status']==STATUS else 2)
