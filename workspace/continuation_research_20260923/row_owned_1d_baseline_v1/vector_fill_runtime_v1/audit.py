"""Independent saved-output q55 screen; no SDK, runtime custody or timing claim."""
import hashlib
import importlib.util
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
NUMERICS=ROOT/'continuation_research_20260923/parallel_checkpoint_screen_v1/numerics/screen_numerics.py'
NUMERICS_SHA='6d249a375ea4e5d49df224c3c662076baf434d345e1d8cf525167a65f087add6'
FIXTURE_SHA='1ba5b8dda5d74f53513fdbfd36cb39bb5923b9bf1acdf9359d7b57cdb85f9bf4'
INPUT_SHA='96eb21d4a629737b18de104b339ade6f3b5be8739832bfbde7a7f84c4f63f5df'
Q55_SHA='91f299b230956943cda304be160f6c5a0ffda9986e9d772410aa09e43147d5aa'


def need(ok,label):
    if not bool(ok):raise ValueError(label)
def digest(raw):return hashlib.sha256(raw).hexdigest()


def helper():
    need(NUMERICS.is_file() and not NUMERICS.is_symlink(),'Regular frozen numerical helper')
    raw=NUMERICS.read_bytes();need(digest(raw)==NUMERICS_SHA,'Unchanged numerical helper source')
    spec=importlib.util.spec_from_file_location('row_owned_original_numeric_screen',NUMERICS)
    m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
    return m


def bits(a,label,output=False):
    need(isinstance(a,np.ndarray) and a.dtype==np.dtype('<u4') and a.shape in ((25,40,3),(3000,)),label+' exact bit ABI')
    a=a.reshape(3000).copy();magnitude=a&np.uint32(0x7fffffff)
    need(np.all((a&np.uint32(0x7f800000))!=np.uint32(0x7f800000))
         and np.all((magnitude==0)|(magnitude>=np.uint32(0x00800000))),label+' finite normal/zero')
    if output:need(not np.any(a==np.uint32(0xdeadbeef)),'No unfilled output poison')
    return a


def load_fixture(fixture_dir,m):
    root=Path(fixture_dir)
    raw=m.read(root/'native-manifest.json',1024*1024)
    need(digest(raw)==FIXTURE_SHA,'Exact original checkpoint fixture manifest')
    manifest=m.json_load(raw)
    raw=m.read(root/'native-inputs.npz',100000)
    need(digest(raw)==INPUT_SHA and manifest['input_archive']==dict(path='native-inputs.npz',**m.ident(raw)),
         'Exact original input-only archive')
    values=m.archive(raw,40000);need(set(values)=={'q48','q54','q55'},'Closed checkpoint input set')
    q=bits(values['q55'],'q55')
    need(digest(q.tobytes())==Q55_SHA==manifest['vector_bits_sha256']['q55']
         and manifest['coordinate_order']=='permuted' and manifest['numerical_outputs_in_archive'] is False,
         'Exact q55 bits and input-only permuted contract')
    return q


def audit_arrays(problem,output_bits,q_bits,m):
    """Conversion only; all metrics/decisions are the unchanged pinned helper."""
    out=bits(output_bits,'Output',output=True);q=bits(q_bits,'Input')
    need(np.array_equal(q,problem['q'][m.STEPS.index(55)].view('<u4')),'Supplied q is exact selected problem checkpoint')
    result=m.audit_arrays(problem,np.asarray([55],dtype='<i4'),out.view('<f4').reshape(1,3000))
    result.update(operator_mapping='complete-row CSR with replicated vector',checkpoint_update=55,
        q_input_bits_sha256=digest(q.tobytes()),output_bits_sha256=digest(out.tobytes()),
        unchanged_numerical_helper_sha256=NUMERICS_SHA,numerical_thresholds_changed=False,
        complete_gather_verified=False,complete_runtime_matrix_persistence_verified=False,
        external_protocol_receipt_and_ack_required=True)
    return result


def audit_output(output_bits,q_bits,fixture_dir):
    m=helper();expected=load_fixture(fixture_dir,m);q=bits(q_bits,'Input')
    need(np.array_equal(q,expected),'Captured input equals the fixed native q55 fixture')
    problem=m.load_problem()
    result=audit_arrays(problem,output_bits,q,m)
    result.update(fixture_manifest_sha256=FIXTURE_SHA,input_archive_sha256=INPUT_SHA,
                  source_identities=problem['source_identities'])
    return result


def forward_naive(h,q):
    """Independent CSR row traversal: separately rounded products, forward additions."""
    need(h.dtype==np.dtype('f4') and h.has_sorted_indices and h.has_canonical_format,'Canonical FP32 CSR')
    need(q.shape==(h.shape[1],) and q.dtype==np.dtype('f4'),'Exact FP32 input')
    lengths=np.diff(h.indptr);acc=np.zeros(h.shape[0],dtype='f4')
    for slot in range(int(lengths.max(initial=0))):
        rows=np.flatnonzero(lengths>slot);idx=h.indptr[rows]+slot
        product=np.multiply(h.data[idx],q[h.indices[idx]],dtype=np.float32)
        acc[rows]=np.add(acc[rows],product,dtype=np.float32)
    return acc


def audit_profile_product(output_bits,q_bits,fixture_dir):
    m=helper();expected=load_fixture(fixture_dir,m);q=bits(q_bits,'Input')
    need(np.array_equal(q,expected),'Fixed q55 input, not first solver Hp')
    problem=m.load_problem();h=problem['h'][problem['p'],:][:,problem['p']].tocsr();h.sort_indices()
    canonical=q.copy();canonical[(canonical&np.uint32(0x7fffffff))==0]=0
    expected_out=forward_naive(h,canonical.view('f4')).view('u4')
    observed=bits(output_bits,'Output',output=True)
    equal=np.array_equal(observed,expected_out)
    numeric=audit_arrays(problem,observed,q,m)
    # Product-budget rejection is retained descriptively, not hidden by timing success.
    return dict(status='PASS_NAIVE_PROFILE_PRODUCT_BITS' if equal else 'FAIL_NAIVE_PROFILE_PRODUCT_BITS',
        all_3000_words_bitwise_equal=bool(equal),expected_words_sha256=digest(expected_out.tobytes()),
        output_words_sha256=digest(observed.tobytes()),independent_numerical_screen=numeric,
        numerical_screen_pass=bool(numeric['all_cases_pass_screen']),accepted_solver_endpoint=False,
        observed_first_native_Hp_replayed=False,old_neumaier_output_hash_used=False,
        external_receipt_ack_and_raw_protocol_required=True,source_identities=problem['source_identities'])
