"""Additive source preview: product materialization only, no actual-data evaluation."""
import argparse,difflib,hashlib,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'naive_hp_subphase_source_v1/candidate-v1'
PARENT_SHA='f8b1676b7cdabbecae0936ae4f26786a7f35a429f7df3cc4c7518197182caa76'
KERNEL_SHA='85be0a2cc321e40897fee25c3deb5278923cc95c9974ae078728db8b0d2a9af8'
PRIOR=HERE.parent/'chunked_product_source_v1/derive.py'
PRIOR_SHA='0d6288f804e991b07fe387e66da5b1c62aec91defed6451982ad6bad6e792546'
CHUNK=64
def need(v,s):
    if not bool(v):raise ValueError(s)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
raw=PRIOR.read_bytes();need(identity(raw)['sha256']==PRIOR_SHA,'Reviewed chunk-product helper')
spec=importlib.util.spec_from_file_location('preserved_chunk_product',PRIOR);old=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=old;spec.loader.exec_module(old)
STATE_ANCHOR=old.STATE_ANCHOR
STATE=old.STATE
FUNCTION=old.FUNCTION
FUNCTION_ANCHOR=old.FUNCTION_ANCHOR
OLD_LOOP='''        while (k < end) : (k += 1) {
            const product: f32 = fp_mul(csr_values[k], global_q[csr_columns[k]]);
            sum = fp_add(sum, product);
            status[10] += 1;
        }
'''
NEW_LOOP='''        while (k < end) {
            var count: u16 = end - k;
            if (count > PRODUCT_CHUNK) { count = PRODUCT_CHUNK; }
            fill_chunk_products(k, count);
            var j: u16 = 0;
            while (j < count) : (j += 1) {
                const product: f32 = checked(chunk_products[j]);
                sum = fp_add(sum, product);
                status[10] += 1;
            }
            k += count;
        }
'''
def replacements():return [(STATE_ANCHOR,STATE_ANCHOR+STATE),(FUNCTION_ANCHOR,FUNCTION+FUNCTION_ANCHOR),(OLD_LOOP,NEW_LOOP)]
def transform(raw):
    need(identity(raw)['sha256']==KERNEL_SHA,'Exact scalar-naive profile parent')
    s=raw.decode()
    for a,b in replacements():need(s.count(a)==1,'Unique source edit');s=s.replace(a,b,1)
    out=s.encode();need(reverse(out)==raw,'Byte-reversible edits');return out
def reverse(raw):
    s=raw.decode()
    for a,b in reversed(replacements()):need(s.count(b)==1,'Unique inverse edit');s=s.replace(b,a,1)
    return s.encode()
def inputs():
    raw=(PARENT/'manifest.json').read_bytes();need(identity(raw)['sha256']==PARENT_SHA,'Frozen scalar profile manifest')
    m=json.loads(raw);need(len(m['sources'])==1004,'Complete original1004-file inventory')
    for n,pin in m['sources'].items():need(identity((PARENT/'source'/n).read_bytes())==pin,'Frozen source '+n)
    kernel=(PARENT/'source/kernel.csl').read_bytes();need(identity(kernel)['sha256']==KERNEL_SHA,'Pinned scalar kernel')
    return m,kernel
def preview():
    out=HERE/'review-v1';need(not out.exists(),'Fresh source preview only')
    test=json.loads((HERE/'tests-v1/result.json').read_bytes())
    need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0,'Passing bounded source/toy tests')
    m,parent=inputs();kernel=transform(parent)
    diff=''.join(difflib.unified_diff(parent.decode().splitlines(True),kernel.decode().splitlines(True),fromfile='scalar-naive-profile/kernel.csl',tofile='chunk64-naive-profile/kernel.csl')).encode()
    record=dict(status='PASS_LOCAL_NAIVE_CHUNK64_PREVIEW_ONLY',schema='naive-hp-chunk64-source-preview-v1',
        parent_manifest_sha256=PARENT_SHA,parent_kernel=identity(parent),kernel=identity(kernel),source_diff=identity(diff),
        sources_unchanged_except_kernel=1003,profile_markers_and_protocol_unchanged=True,scalar_forward_addition_order_unchanged=True,
        declared_added_product_payload_bytes=256,additional_descriptor_alignment_code_stack_bytes='unmeasured',
        product_chunk_words=64,product_helper_source_sha256=PRIOR_SHA,
        complete_candidate_frozen=False,native_fit_proven=False,native_arithmetic_qualification=False,performance_claimed=False,
        scientific_data_products_evaluated=0,compiler_invocations=0,runtime_sessions=0,network_connections=0,
        local_qualification={n:identity((HERE/n).read_bytes()) for n in ('derive.py','test_source_model.py','PLAN.md','tests-v1/result.json')})
    out.mkdir()
    for n,raw in [('kernel.csl',kernel),('changes.diff',diff),('manifest.json',(json.dumps(record,indent=2)+'\n').encode())]:
        with (out/n).open('xb') as f:f.write(raw)
    print(json.dumps(record,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--preview',action='store_true',required=True);p.parse_args();preview()
