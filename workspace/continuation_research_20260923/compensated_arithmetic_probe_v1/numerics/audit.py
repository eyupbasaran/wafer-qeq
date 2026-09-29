"""Exact primitive-word audit only; caller separately proves native custody."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import zipfile
import numpy as np

HERE=Path(__file__).resolve().parent


def need(ok,message):
    if not bool(ok): raise ValueError(message)


def read(path):
    path=Path(path)
    need(path.is_file() and not path.is_symlink() and path.stat().st_size<=1024*1024,'Bounded regular artifact')
    return path.read_bytes()


def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def pairs(items):
    out={}
    for key,value in items:
        need(key not in out,'Duplicate JSON field');out[key]=value
    return out


def json_read(path):return json.loads(read(path),object_pairs_hook=pairs)


def load_npz(raw,names):
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        files=archive.infolist()
        need(len(files)==len(names) and {x.filename for x in files}=={x+'.npy' for x in names},'Closed NPZ fields')
        need(sum(x.file_size for x in files)<=256*1024,'Bounded expanded capture')
    with np.load(io.BytesIO(raw),allow_pickle=False) as archive:
        return {name:archive[name].copy() for name in names}


def audit(capture_path,capture_sha,fixture_dir,fixture_sha):
    fixture_dir=Path(fixture_dir)
    native_raw=read(fixture_dir/'native-manifest.json')
    need(ident(native_raw)['sha256']==fixture_sha,'Caller-bound native fixture')
    native=json.loads(native_raw,object_pairs_hook=pairs)
    need(native['schema']=='qeq-compensated-arithmetic-input-v1' and native['status']=='PASS_FROZEN_INPUTS_ONLY'
         and native['cases']==8 and native['capacity']==32 and native['repetitions']==2
         and native['padding_sentinel']==0x7fc0c0de and native['expected_outputs_in_archive'] is False,'Frozen input scope')
    local=json_read(fixture_dir/'manifest.json')
    need(local['status']=='PASS_LOCAL_EXACT_BINARY32_REFERENCE' and local['native_manifest']==ident(native_raw)
         and local['numpy32_crosscheck_exact'] is True,'Independent frozen host reference')
    oracle_raw=read(HERE/'fixture.py')
    need(ident(oracle_raw)==local['producer'] and ident(read(HERE/'PROTOCOL.md'))==local['protocol'],'Exact reference implementation/protocol')
    spec=importlib.util.spec_from_file_location('arithmetic_exact_reference',HERE/'fixture.py')
    oracle=importlib.util.module_from_spec(spec);exec(compile(oracle_raw,str(HERE/'fixture.py'),'exec'),oracle.__dict__)
    input_raw=read(fixture_dir/'native-inputs.npz')
    need(native['input_archive']==dict(path='native-inputs.npz',**ident(input_raw)),'Exact frozen inputs')
    inputs=load_npz(input_raw,{'input_a_bits','input_b_bits','input_lengths'})
    for name,value in inputs.items():
        need(native['array_identities'][name]==dict(shape=list(value.shape),dtype=value.dtype.str,raw_sha256=ident(value.tobytes())['sha256']),
             'Input per-array identity '+name)
    expected=oracle.evaluate(inputs['input_a_bits'],inputs['input_b_bits'],inputs['input_lengths'])
    reference_raw=read(fixture_dir/'reference.npz')
    need(ident(reference_raw)==local['reference_archive'],'Frozen local reference archive')
    reference=load_npz(reference_raw,{'trace_bits','final_bits'})
    need(all(np.array_equal(reference[k],expected[k]) for k in reference),'Exact reference replay before output inspection')
    captured=read(capture_path);need(ident(captured)['sha256']==capture_sha,'Caller-bound raw capture')
    fields={'trace_bits','final_bits','status','input_a_bits','input_b_bits','input_lengths'}
    values=load_npz(captured,fields)
    expected_shapes={'trace_bits':(2,8,32,7),'final_bits':(2,8,6),'status':(2,8),
                     'input_a_bits':(2,8,32),'input_b_bits':(2,8,32),'input_lengths':(2,8)}
    for name,shape in expected_shapes.items():
        need(values[name].shape==shape and values[name].dtype==np.dtype('<u4'),'Captured word ABI '+name)
    expected_status=np.array([[launch,8,int(inputs['input_lengths'].sum()),0,1792,48,1,0] for launch in (1,2)],dtype='<u4')
    comparisons={}
    for name in fields:
        desired=expected_status if name=='status' else np.stack([expected[name] if name in expected else inputs[name]]*2)
        mismatch=np.argwhere(values[name]!=desired)
        comparisons[name]=dict(words=int(values[name].size),mismatches=int(len(mismatch)),
            first_mismatches=[dict(index=index.tolist(),actual=f'{int(values[name][tuple(index)]):08x}',
                                  expected=f'{int(desired[tuple(index)]):08x}') for index in mismatch[:12]])
    passed=all(x['mismatches']==0 for x in comparisons.values())
    return dict(status='PASS_EXACT_CAPTURED_ARITHMETIC_WORDS_ONLY' if passed else 'FAIL_EXACT_CAPTURED_ARITHMETIC_WORDS',
        passed=passed,comparisons=comparisons,capture_identity=ident(captured),native_fixture_identity=ident(native_raw),
        reference_identity=ident(reference_raw),oracle_identity=ident(oracle_raw),
        repetitions=2,cases_per_call=8,active_terms_per_call=int(inputs['input_lengths'].sum()),
        expected_rounding='binary32 nearest-even after every primitive; normal-or-zero intermediates; signed zeros exact',
        local_reference_replayed=True,native_custody_proven=False,spmv_qualified=False,
        full_solver_qualified=False,performance_claimed=False,
        scope='Captured arithmetic and reset words only. Caller must separately bind successful SDK/protocol/transport custody.')


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    for name in ('capture','fixture','output'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--capture-sha',required=True);parser.add_argument('--fixture-sha',required=True)
    args=parser.parse_args();result=audit(args.capture,args.capture_sha,args.fixture,args.fixture_sha)
    with args.output.open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2));raise SystemExit(0 if result['passed'] else 2)
