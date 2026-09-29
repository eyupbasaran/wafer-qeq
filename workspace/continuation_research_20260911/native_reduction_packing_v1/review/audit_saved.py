"""Saved reduction capture audit; never imports the SDK, driver or fixture builder.

Source and producer custody are separate from this numerical/protocol gate.
Parent supplies the frozen fixture digest, and authenticates package/retrieval.
This script independently binds every local epoch capture and operation receipt.
"""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import argparse
import hashlib
import json
from pathlib import Path
import stat
import time
import numpy as np
from binary32 import SIGN, literal, fold_seeded, checked
from reduction_oracle import native_sum_bits, audit_repeats, require, strict_array, U32_EXTENTS, F32_EXTENTS

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parents[2]/'continuation_research_20260910/native192_compensated_v1/host/evidence-v1'
SOURCE_PINS=dict(manifest='09aecea930efa714498ee051c46143e768b63abf1e92cbde154081f559fc3f47',
                 arrays='9a1ba08d3076c099774994467beb814ed9c7b08c318a9ebd5845805d6ee01d18')
SEQUENCE=[(0,'checkpoint_like'),(1,'checkpoint_like'),(2,'checkpoint_like'),
          (1,'association_probe'),(2,'association_probe'),(1,'zero'),(2,'zero'),
          (1,'checkpoint_like'),(2,'checkpoint_like'),(0,'checkpoint_like')]
HOST_POISON=0xa5a5a5a5
STATUS='PASS_NATIVE_REDUCTION_PACKING_PROTOCOL_TEN_EPOCHS'


def sha(path):
    path=Path(path);s=path.lstat()
    require(stat.S_ISREG(s.st_mode) and not path.is_symlink(),'Regular evidence file')
    require(s.st_size <= 32*1024**2,'Bounded evidence file')
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def read_json(path):
    sha(path)
    return json.loads(Path(path).read_bytes())


def load_arrays(path):
    sha(path)
    with np.load(path,allow_pickle=False) as z:
        require(len(z.files)==len(set(z.files)),'Unique NPZ names')
        return {k:z[k].copy() for k in z.files}


def fixture_arrays(source_charge_bits):
    """Reconstruct all fixed tiny inputs by exact literals and independent adds."""
    strict_array(source_charge_bits,'uint32',(192,),'source charges')
    q=[checked(int(v)) for v in source_charge_bits]
    residual=np.asarray([literal(((i%17)-8)*2**-12) for i in range(192)],dtype=np.uint32)
    a=np.zeros((8,8,3),dtype=np.uint32)
    probe=np.zeros_like(a)
    for y in range(8):
        for x in range(8):
            i=24*y+3*x
            # Every residual square is exactly representable; no rounding is hidden.
            squares=[literal((((j%17)-8)**2)*2**-24) for j in range(i,i+3)]
            a[y,x]=[fold_seeded([0]+squares),fold_seeded([0]+q[i:i+3]),
                    fold_seeded([0]+[v & ~SIGN for v in q[i:i+3]])]
            v=(2**24 if x==7 else -2**24 if x==0 else (x+y+1)*.25)*(-1 if y%2 else 1)
            probe[y,x]=[literal(2**24 if x==7 else (x+1)*.5),literal(v),literal(abs(v)+(y+1)*.25)]
    arrays=dict(source_charge_bits=source_charge_bits.copy(),synthetic_residual_bits=residual,
                input_checkpoint_like=a,input_association_probe=probe,input_zero=np.zeros_like(a))
    for name in ('checkpoint_like','association_probe','zero'):
        arrays['expected_'+name]=native_sum_bits(arrays['input_'+name])['result_bits']
    return arrays


def check_fixture(meta,arrays,source_meta,source_arrays):
    require(meta['status']=='PASS_OFFLINE_REDUCTION_FIXTURE' and meta['schema']==1 and meta['primitive_only'] is True,
            'Fixed primitive fixture')
    require(meta['source_pins']==SOURCE_PINS,'Prior fixture identities')
    require(meta['source_charge_provenance']==source_meta['charge_input'],'Preserved charge provenance')
    require(meta['geometry']==dict(nrows=192,ncols=192,width=8,height=8,local_vec_sz=3,local_out_vec_sz=3,y_pad_start_row_idx=24),
            'Fixed8x8 geometry')
    require(meta['capacities']==dict(max_local_nnz=200,max_local_nnz_cols=24,max_local_nnz_rows=24),'Fixed source capacity context')
    require(meta['call_sequence']==[dict(epoch=i+1,mode=m,case=c) for i,(m,c) in enumerate(SEQUENCE)],'Prospective ten calls')
    expected=fixture_arrays(strict_array(source_arrays['global_rhs_bits'],'uint32',(192,3),'Preserved RHS')[:,2].copy())
    require(set(arrays)==set(expected)==set(meta['arrays']),'Exact fixture array closure')
    for name,want in expected.items():
        got=strict_array(arrays[name],'uint32',want.shape,name)
        require(np.array_equal(got,want),'Independent fixed fixture bits: '+name)
        require(meta['arrays'][name]==dict(shape=list(got.shape),dtype=got.dtype.str,raw_bytes=got.nbytes),'Array metadata')
    for key,value in dict(entrypoint_calls=10,scalar_mode_calls=4,packed_mode_calls=4,wrapper_mode_calls=2,
                          output_scalars=1536,solver_runs=0,SDK_calls=0).items():
        require(meta[key]==value,'Fixture fixed count: '+key)
    return dict(status='PASS_INDEPENDENT_FIXED_FIXTURE',source_charge_words=192,
                input_words=576,case_count=3,source_matrix_products=0)


def check_capture(output,arrays,capture,result):
    require(capture.get('error') is None and capture.get('stop_error') is None,'No capture/SDK stop failure')
    require(result['status']==STATUS and result['independent_saved_replay_required'] is True,'Completed producer protocol gate')
    for key,value in dict(entrypoint_calls=10,scalar_mode_calls=4,packed_mode_calls=4,wrapper_mode_calls=2,output_scalars=1536).items():
        require(result[key]==value,'Producer fixed count')
    records=capture['records'];require(len(records)==20,'Exactly20 complete captures')
    expected_ops=[];parsed=[];word_count=0;expected_files={'capture.json','result.json'}
    # Driver observation order is fixed independently from the dictionary order.
    observations=['run_config','input_bits','output_bits','input_echo_bits','lane_status','body_status','wrapper_status',
                  'time_words','cumulative_errors','precheck_result','ready_result','done_result',
                  'arithmetic_status','directional_history','owner_arrivals','owner_final_state']
    require(set(observations)==set(U32_EXTENTS)|set(F32_EXTENTS),'Observer ABI')
    for i,(mode,case) in enumerate(SEQUENCE):
        epoch=i+1;label=f'epoch-{epoch:02d}';inputs=arrays['input_'+case]
        for suffix,offset in [('-before',0),('',1)]:
            record=records[2*i+offset];name='raw/'+label+suffix+'.npz'
            require(set(record)=={'label','file','complete','bytes','sha256'},'Raw receipt fields')
            require(record['label']==label+suffix and record['file']==name and record['complete'] is True,'Capture order/completeness')
            path=output/name
            require(path.stat().st_size==record['bytes'] and sha(path)==record['sha256'],'Raw capture custody')
            raw=load_arrays(path);expected_files.add(name)
            word_count+=sum(v.size for v in raw.values())
            if offset==0:
                require(set(raw)=={'run_config','input_bits','output_bits'},'Initial echo fields')
                strict_array(raw['run_config'],'uint32',(8,8,2),'Initial config')
                strict_array(raw['input_bits'],'uint32',(8,8,3),'Initial input')
                strict_array(raw['output_bits'],'uint32',(8,8,3),'Initial poison')
                require(np.all(raw['run_config']==np.asarray([epoch,mode],dtype=np.uint32)),'Initial config bits')
                require(np.array_equal(raw['input_bits'],inputs),'Initial source input bits')
                require(np.all(raw['output_bits']==HOST_POISON),'Fresh host poison')
            else:
                parsed.append((inputs,raw,epoch,mode))
        expected_ops.extend(dict(operation='h2d',symbol=name,status='completed') for name in ('run_config','input_bits','output_bits'))
        expected_ops.extend(dict(operation='d2h',symbol=name,status='completed') for name in ('run_config','input_bits','output_bits'))
        expected_ops.append(dict(operation='launch',symbol='start',epoch=epoch,status='completed'))
        expected_ops.extend(dict(operation='d2h',symbol=name,status='completed') for name in observations)
        expected_files.add(label+'-validation.json')
    require(capture['operations']==expected_ops,'Exact one-session operation receipts')
    observed={p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()}
    require(observed==expected_files,'No missing/extra/partial runtime output')
    epochs=audit_repeats(parsed)
    require(len(capture['epochs'])==len(result['epochs'])==10,'Ten producer verdicts')
    for i,epoch in enumerate(epochs):
        verdict=read_json(output/f'epoch-{i+1:02d}-validation.json')
        require(verdict==capture['epochs'][i]==result['epochs'][i],'Same preserved producer verdict')
        require(verdict['epoch']==epoch['epoch'] and verdict['mode']==epoch['mode'] and verdict['case']==SEQUENCE[i][1], 'Verdict context')
        require(verdict['status']=='PASS_REDUCTION_PROTOCOL_EPOCH' and verdict['output_bits']==epoch['output_bits'], 'Verdict bits')
        require(all(verdict[k]==epoch['root_clock'][k] for k in ('start','end','cycles')),'Independent clock reconstruction')
        require(verdict['source_SUM_calls']==epoch['source_SUM_calls'],'Source SUM count')
    require(word_count==161920,'Complete staging word count')
    return dict(status='PASS_INDEPENDENT_REDUCTION_OUTPUTS',epochs=epochs,raw_records=20,staging_words=word_count,
                numeric_output_words=1536,poison_output_words=384,operation_receipts=len(expected_ops),
                independent_of_producer_expected_bits=True,source_matrix_products=0)


def audit(evidence_root,fixture_root,fixture_sha256):
    evidence_root=Path(evidence_root);fixture_root=Path(fixture_root)
    require(sha(fixture_root/'manifest.json')==fixture_sha256,'Parent-bound frozen fixture')
    meta=read_json(fixture_root/'manifest.json')
    require(sha(fixture_root/'arrays.npz')==meta['arrays_sha256'] and (fixture_root/'arrays.npz').stat().st_size==meta['arrays_bytes'], 'Fixture archive')
    for name,pin in SOURCE_PINS.items():
        require(sha(SOURCE/(name+'.json' if name=='manifest' else name+'.npz'))==pin,'Pinned earlier source fixture')
    arrays=load_arrays(fixture_root/'arrays.npz')
    fixture=check_fixture(meta,arrays,read_json(SOURCE/'manifest.json'),load_arrays(SOURCE/'arrays.npz'))
    output=evidence_root/'runtime-output'
    numerical=check_capture(output,arrays,read_json(output/'capture.json'),read_json(output/'result.json'))
    return dict(status='PASS_INDEPENDENT_REDUCTION_PACKING_SAVED',fixture_sha256=fixture_sha256,
                fixture=fixture,numerical=numerical,
                custody_scope='Local fixture and full runtime-output closure; parent independently authenticates package, retrieval, operation, trace and ELF evidence',
                scope='Instrumented64PE reduction primitive only; no SpMV, full checkpoint, solver or hardware claim')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--evidence-root',type=Path,required=True);p.add_argument('--fixture-root',type=Path,required=True)
    p.add_argument('--fixture-sha256',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();start=time.perf_counter()
    a.output.mkdir(exist_ok=False)
    try:result=audit(a.evidence_root,a.fixture_root,a.fixture_sha256)
    except BaseException as exc:result=dict(status='FAIL_INDEPENDENT_REDUCTION_PACKING_SAVED',error=repr(exc))
    result.update(wall_seconds=time.perf_counter()-start,cpu_seconds=time.process_time())
    result['auditor_sources']={name:sha(HERE/name) for name in ('audit_saved.py','reduction_oracle.py','binary32.py')}
    with (a.output/'result.json').open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2));raise SystemExit(0 if result['status'].startswith('PASS_') else 2)
