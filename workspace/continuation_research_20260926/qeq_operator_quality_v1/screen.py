"""Local secondary diagnostic, never a native custody or solver certificate."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NUM=ROOT/'continuation_research_20260923/parallel_checkpoint_screen_v1/numerics/screen_numerics.py'
NUM_SHA='6d249a375ea4e5d49df224c3c662076baf434d345e1d8cf525167a65f087add6'
ORACLE=HERE.parent/'sdk_bridge_fixture_v1/fixture-v1/oracle-LOCAL-ONLY.npz'
ORACLE_SHA='54dcdd815ffb7537ba2c7fbfdc67a2c143f3928c27c4921534787e95f71cc61e'

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular evidence file')
    return path.read_bytes()

def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def columns(bits):
    need(bits.dtype==np.dtype('<u4') and bits.shape==(25,40,6),'All6000 bit ABI')
    a=bits.reshape(1000,6)
    return np.column_stack((a[:,:3].ravel(),a[:,3:].ravel()))

def original_bits(bits,inverse):
    need(inverse.dtype==np.dtype('<i8') and inverse.shape==(3000,) and
         np.array_equal(np.sort(inverse),np.arange(3000)),'Inverse permutation')
    return columns(bits)[inverse]

def load_numerics():
    need(ident(read(NUM))['sha256']==NUM_SHA,'Unchanged frozen residual screen')
    spec=importlib.util.spec_from_file_location('frozen_qeq_residual_screen',NUM)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module
    spec.loader.exec_module(module);return module

def run(arm,retrieved,receipt_sha,output):
    retrieved=Path(retrieved).resolve();output=Path(output).resolve()
    need(output.parent==HERE and not output.exists(),'Exclusive local diagnostic')
    receipt_raw=read(retrieved/'retrieval-manifest.json')
    need(ident(receipt_raw)['sha256']==receipt_sha,'Explicit terminal receipt identity')
    receipt=json.loads(receipt_raw);need(receipt['returncode']==0,'Successful terminal receipt')
    raw={}
    for name in ('output/capture.npz','output/result.json','operation.json','logs/runtime.status.json'):
        raw[name]=read(retrieved/name)
        need(ident(raw[name])==receipt['files'][name],'Receipt-bound terminal file '+name)
    status=json.loads(raw['logs/runtime.status.json']);session=json.loads(raw['output/result.json'])
    need(status['returncode']==0 and status['known_terminated'] is True and status['timeout'] is False,'Known terminal runtime')
    need(session['arm']==arm and session['error'] is None and session['stop_error'] is None and
         session['sdk_stop_returned'] is True and session['readback_complete'] is True,'Completed readback only')
    need({k:session['capture'][k] for k in ('bytes','sha256')}==ident(raw['output/capture.npz']),'Exact aggregate capture')
    numeric=load_numerics();problem=numeric.load_problem()
    need(ident(read(ORACLE))['sha256']==ORACLE_SHA,'Exact coordinate oracle')
    with np.load(ORACLE,allow_pickle=False) as z:oracle={k:z[k].copy() for k in z.files}
    import io
    with np.load(io.BytesIO(raw['output/capture.npz']),allow_pickle=False) as z:capture={k:z[k].copy() for k in z.files}
    inverse=oracle[('seed' if arm=='sdk' else 'geometric')+'_old_to_new']
    inputs=original_bits(capture['final_input_bits'],inverse)
    expected=problem['q_original'][[numeric.STEPS.index(55),numeric.STEPS.index(48)]].T.view('<u4')
    need(np.array_equal(inputs,expected) and np.array_equal(inputs,oracle['source_original_raw_bits']),
         'Actual input words equal exact q55/q48 CPU checkpoints in original order')
    output_key='final_output_history_bits' if arm=='sdk' else 'final_output_bits'
    product=original_bits(capture[output_key],inverse).view('<f4')
    need(np.isfinite(product).all(),'Finite captured products')
    seed_product=product[problem['p']].T.copy()
    report=numeric.audit_arrays(problem,np.array([55,48],dtype='<i4'),seed_product)
    report.update(status='COMPLETE_SECONDARY_QEQ_PRODUCT_QUALITY_DIAGNOSTIC',arm=arm,
        interpretation='Supplied CPU checkpoint charges and captured operator products; no new native solution or stopping decision',
        secondary_analysis=True,primary_operator_gate_changed=False,receipt=ident(receipt_raw),
        capture=ident(raw['output/capture.npz']),input_words_original_sha256=ident(inputs.tobytes())['sha256'],
        output_words_original_sha256=ident(product.view('<u4').tobytes())['sha256'],
        numerical_helper=ident(read(NUM)),coordinate_oracle=ident(read(ORACLE)),producer=ident(read(__file__)),
        source_identities=problem['source_identities'],external_full_native_audit_and_actual_ACK_required=True)
    need(read(retrieved/'retrieval-manifest.json')==receipt_raw,'Receipt stable')
    with output.open('x',encoding='utf8') as out:json.dump(report,out,indent=2,allow_nan=False)
    print(json.dumps(dict(status=report['status'],arm=arm,all_cases_pass_screen=report['all_cases_pass_screen'],
        cases=[{k:c[k] for k in ('checkpoint_update','true_projected_relative_residual','host_fp64_proxy_residual',
              'projected_product_error_relative','decision')} for c in report['cases']]),indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--arm',choices=('dense','sparse','sdk'),required=True)
    p.add_argument('--retrieved',type=Path,required=True);p.add_argument('--receipt-sha256',required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    run(a.arm,a.retrieved,a.receipt_sha256,a.output)
