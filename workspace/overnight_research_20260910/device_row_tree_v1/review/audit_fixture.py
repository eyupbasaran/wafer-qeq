"""Read-only reconstruction of the four frozen source rows, no fixture build.

Expected arrays are temporary audit values, never deployment inputs. No solver
or production model/driver is imported.
"""
import time
START=time.perf_counter()
import argparse
import hashlib
import json
from pathlib import Path
import traceback
import numpy as np
from scipy import sparse
from independent_model import row_model, class_counts, need

HERE=Path(__file__).resolve().parents[1]
SOURCE=HERE.parent/'resident_fp32_stopping_v1'
PINS={
 'preparation-v1/solver-only/h32_csr.npz':'824d251cf7d32de89a8e72a0c28b7335859d893336abb515f121e569cca1bce7',
 'preparation-v1/solver-only/manifest.json':'8322ff51aefb96e3954974320bad668c263baa3adf277a0b17d6d37e3f321ed3',
 'batch-v1/batch.json':'b644e1de8ca857af2448fb0e2fa18bcf0727cbfed0b0269fa688542a8a15dbcf',
 'batch-v1/jacobi_pairwise_checkpoint/result.json':'783afe251722212530d55ce58adc3511e6a53f7de020b9cf1f9c8df8d5168439',
 'batch-v1/jacobi_pairwise_checkpoint/vectors.npz':'b936d8a23ebce9ed1a5bdd3d458a49c7fc38c3379706ed69e741f1b085578b62',
 'review/actual-audit-v1/result.json':'c1d3484010d25e7fccba2630f8765ef13edd7bd561f1e235e925aca7c54094fe'}
PLAN_SHA='2bbc4920d3962e6a2a0cf2ab367935025f91cbc430f679620c28791285d5dc65'
EXTENTS=dict(products=512,tree_nodes=1023,prefix=513,status=12)


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()


def read(path):return json.loads(Path(path).read_text(encoding='utf8'))


def equal(a,b,name):
    need(a.dtype==b.dtype and a.shape==b.shape and np.array_equal(a,b),name+' exact bits/schema')


def verify(manifest_path,manifest_sha):
    need(sha(manifest_path)==manifest_sha,'frozen manifest')
    m=read(manifest_path);root=Path(manifest_path).parent
    need(m['schema']=='device-row-tree-fixture-v1' and m['status']=='PASS_OFFLINE_ROW_TREE_FIXTURE','fixture status')
    need(m['geometry']==dict(width=2,height=2,owners=4) and m['sequence']==[1,2],'fixed geometry/epochs')
    need(m['h2d_extents']==dict(row_config=4,coefficient_bits=512,q_bits=512),'H2D ABI')
    need(m['d2h_spec']=={k:[v,'u4'] for k,v in EXTENTS.items()},'D2H ABI')
    need(m['source_pins']==PINS and m['source_solves']==0 and m['native_2d_association'] is False and m['full_hq'] is False and m['performance_result'] is None,'scope and source pins')
    need(sha(HERE/'PLAN.md')==PLAN_SHA,'fixed row selection plan')
    for path,pin in m['local_sources'].items():need(sha(HERE/path)==pin,'builder local source')
    for path,pin in PINS.items():need(sha(SOURCE/path)==pin,'source file '+path)
    need(m['arrays_file']=='arrays.npz' and sha(root/'arrays.npz')==m['arrays_sha256'] and (root/'arrays.npz').stat().st_size==m['arrays_bytes'],'array custody')
    with np.load(root/'arrays.npz',allow_pickle=False) as z:a={k:z[k].copy() for k in z.files}
    names={'input_coefficient_bits','input_q_bits','epoch_1_row_config','epoch_2_row_config',
           'expected_products','expected_tree_nodes','expected_prefix','expected_epoch_1_status','expected_epoch_2_status','selected_rows','source_columns'}
    need(set(a)==set(m['arrays'])==names,'exact fixture inventory')
    for k,v in a.items():need(v.dtype.str==m['arrays'][k]['dtype'] and list(v.shape)==m['arrays'][k]['shape'],'declared schema '+k)
    H=sparse.load_npz(SOURCE/'preparation-v1/solver-only/h32_csr.npz')
    need(H.dtype==np.float32 and H.shape==(3000,3000) and H.has_canonical_format and H.has_sorted_indices,'canonical source H')
    with np.load(SOURCE/'batch-v1/jacobi_pairwise_checkpoint/vectors.npz',allow_pickle=False) as z:
        q=z['last_q'].copy();post=z['checkpoint_q_after'][-1].copy();saved_hq=z['checkpoint_Hq32'][-1].copy()
    equal(q.view(np.uint32),post.view(np.uint32),'returned postcheckpoint q')
    source_result=read(SOURCE/'batch-v1/jacobi_pairwise_checkpoint/result.json')
    need(source_result['status']=='ONLINE_CANDIDATE_RETURNED' and source_result['checkpoints'][-1]['step']==58 and source_result['checkpoints'][-1]['online_candidate'] is True,'first returned q58')
    qualification=read(SOURCE/'review/actual-audit-v1/result.json')
    qualified=[c for c in qualification['cases'] if c['case_id']=='jacobi_pairwise_checkpoint']
    need(qualification['status']=='PASS_INDEPENDENT_RESIDENT_FP32_SAVED_AUDIT' and len(qualified)==1 and qualified[0]['first_online_step']==58 and qualified[0]['endpoint_quality']['joint_pass'] is True,'independent parent qualification')
    lengths=np.diff(H.indptr);eligible=np.ones(3000,dtype=bool);eligible[[0,1499,2999]]=False
    candidates=np.flatnonzero(eligible);fourth=int(candidates[np.argmax(lengths[candidates])]);rows=[0,1499,2999,fourth]
    equal(a['selected_rows'],np.asarray(rows,dtype=np.int32),'deterministic source row selection');need(m['selected_rows']==rows,'manifest selected rows')
    expected={k:np.zeros((2,2,v),dtype=np.uint32) for k,v in EXTENTS.items() if k!='status'}
    expected_inputs={k:np.zeros((2,2,512),dtype=np.uint32) for k in ('coefficient_bits','q_bits')}
    configs={e:np.zeros((2,2,4),dtype=np.uint32) for e in (1,2)}
    statuses={e:np.zeros((2,2,12),dtype=np.uint32) for e in (1,2)}
    cols=np.full((4,512),-1,dtype=np.int32);summaries=[]
    for owner,row in enumerate(rows):
        y,x=divmod(owner,2);lo,hi=H.indptr[row:row+2];n=int(hi-lo);w=1<<(n-1).bit_length()
        need(1<=n<=512,'fixed capacity');columns=H.indices[lo:hi];cols[owner,:n]=columns
        expected_inputs['coefficient_bits'][y,x,:n]=H.data[lo:hi].view(np.uint32)
        expected_inputs['q_bits'][y,x,:n]=q[columns].view(np.uint32)
        out=row_model(expected_inputs['coefficient_bits'][y,x],expected_inputs['q_bits'][y,x],n,w)
        for k,v in out.items():expected[k][y,x]=v
        for e in (1,2):
            configs[e][y,x]=[e,row,n,w];statuses[e][y,x]=[1,e,owner,row,n,w,512,w-1,512,2*w-2,0,e]
        rootbits=int(out['tree_nodes'][2*w-2]);sequential=int(out['prefix'][-1]);csr=int((H[row:row+1]@q).view(np.uint32)[0])
        need(rootbits==int(saved_hq[row].view(np.uint32)),'saved full-row checkpoint root')
        summary=dict(owner=owner,row_id=row,active=n,width=w,root_bits=rootbits,sequential_bits=sequential,
                     scipy_csr_bits=csr,sequential_matches_scipy=sequential==csr)
        need(m['row_summaries'][owner]==summary,'row summary without posthoc equality requirement');summaries.append(summary)
    for k,v in expected_inputs.items():equal(a['input_'+k],v,k+' full source gather/padding')
    for k,v in expected.items():equal(a['expected_'+k],v,k+' independent rational oracle')
    for e in (1,2):
        equal(a[f'epoch_{e}_row_config'],configs[e],'epoch config');equal(a[f'expected_epoch_{e}_status'],statuses[e],'status')
    equal(a['source_columns'],cols,'canonical source columns and padding')
    coverage={k:class_counts(v) for k,v in {**expected_inputs,**expected}.items()}
    result=dict(status='PASS_INDEPENDENT_FIXED_ROW_FIXTURE',manifest_sha256=manifest_sha,
        arrays_sha256=m['arrays_sha256'],rows=rows,row_summaries=summaries,
        independent_arithmetic_words=4*(512+1023+513),expected_outputs_per_epoch=8240,
        all_input_words=2*4*512,coverage=coverage,source_solves=0,solver_imports=0,
        source_pins=PINS,comparison_scope='four complete rows; no native2D/global stopping/fullHq')
    return result,dict(inputs=expected_inputs,configs=configs,outputs=expected,statuses=statuses)


def main():
    p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);p.add_argument('--manifest-sha256',required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();args.output.mkdir()
    try:result,_=verify(args.manifest,args.manifest_sha256)
    except BaseException as exc:result=dict(status='FAIL_INDEPENDENT_FIXTURE_AUDIT',error=repr(exc),traceback=traceback.format_exc())
    result.update(auditor_sha256=sha(__file__),model_sha256=sha(Path(__file__).with_name('independent_model.py')),
                  whole_process_cpu_seconds=time.process_time(),wall_seconds=time.perf_counter()-START)
    with (args.output/'result.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2));return 0 if result['status'].startswith('PASS_') else 2

if __name__=='__main__':raise SystemExit(main())
