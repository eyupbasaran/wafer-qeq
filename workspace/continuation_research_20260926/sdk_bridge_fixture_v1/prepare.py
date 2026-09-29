"""Local-only exact q55/q48 SDK bridge mapping and numerical references."""
import argparse
from fractions import Fraction
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import time
import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
F = ROOT/'continuation_research_20260912/full3000_operator_v1'
G = ROOT/'continuation_research_20260926/operator_harness_v1/fixture-v1'
PINS = {
    'matrix': (ROOT/'continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-997/solver-only/h32_csr.npz', '762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'),
    'geometric_manifest': (G/'manifest.json', 'c42a4aabb141ab81247bdc568d766f5694e326624c22f73de4c6623a91dddd14'),
    'geometric_initialization': (G/'initialization.npz', 'a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b'),
    'geometric_inputs': (G/'inputs.npz', '649ca5acf3302269af649b1058ff2e0069e1b0bc06b2e14980ab371479fac137'),
    'geometric_oracle': (G/'oracle-LOCAL-ONLY.npz', '8e635334cad323cd85dbbd475405b4ec8a661c81fc35b0c956abcd47dd7ca1d8'),
    'seed0_permutation': (F/'partition_candidate_v1/permutation.npz', '0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182'),
    'seed0_matrix_arrays': (F/'partition_candidate_v1/input-v1/arrays.npz', '9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1'),
    'checkpoint': (ROOT/'continuation_research_20260923/parallel_checkpoint_screen_v1/numerics/fixture-v1/native-inputs.npz', '96eb21d4a629737b18de104b339ade6f3b5be8739832bfbde7a7f84c4f63f5df'),
    'independent_math': (F/'numerical_oracle.py', 'b055875145bb18517538140ab56be4765cd6860aed9ce3217fbcf02f67445ecc'),
}
DEPTH, DENOM = 117, 2**24-117

def need(ok, text):
    if not bool(ok): raise ValueError(text)

def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())

def arrays(raw):
    with np.load(io.BytesIO(raw), allow_pickle=False) as z:
        return {k:z[k].copy() for k in z.files}

def module(path):
    spec=importlib.util.spec_from_file_location('sdk_bridge_independent_math', path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m

def bijection(p, inverse):
    for a in (p,inverse):
        need(a.shape==(3000,) and a.dtype==np.dtype('<i8'), 'Permutation ABI')
        need(np.array_equal(np.sort(a),np.arange(3000)), 'Permutation bijection')
    need(np.array_equal(inverse[p],np.arange(3000)), 'Inverse permutation')

def canonical(words):
    a=words.copy();a[(a&np.uint32(0x7fffffff))==0]=0
    return a

def audit_original(bits, oracle, math):
    need(bits.dtype==np.dtype('<u4') and bits.shape==(3000,2), 'Original output ABI')
    math.validate_regular(bits,'Captured output')
    failed=[];maximum=0.0;max_error=0.0
    for row,rhs in np.ndindex(bits.shape):
        grid=int(oracle['product_grid_exponents'][row,rhs])
        numerator=int(oracle['exact_sum_numerators'][row,rhs])
        scale=int(oracle['abs_sum_numerators'][row,rhs])
        need(grid>=-126 and scale>=abs(numerator),'Exact reference encoding')
        factor=Fraction(1<<grid) if grid>=0 else Fraction(1,1<<-grid)
        error=abs(math.exact_fp32(bits[row,rhs])-numerator*factor)
        bound=Fraction(DEPTH,DENOM)*scale*factor
        if error>bound:failed.append([row,rhs])
        max_error=max(max_error,float(error))
        if bound:maximum=max(maximum,float(error/bound))
    return dict(accepted=not failed,entries=6000,failed_entries=failed,
                max_absolute_error=max_error,max_error_over_bound=maximum,
                rule='exact |FP32 output - exact dot| <= 117/(2^24-117) * exact absolute-product sum')

def build(output):
    start=time.monotonic();output=Path(output).resolve()
    need(output.parent==HERE and not output.exists(),'Fresh direct output')
    output.mkdir()
    result=dict(status='FAIL_LOCAL_SDK_BRIDGE_FIXTURE',native_execution=False,
                performance_result=None,full_solver_executed=False)
    try:
        raw={k:p.read_bytes() for k,(p,_) in PINS.items()}
        for k,(_,sha) in PINS.items():need(identity(raw[k])['sha256']==sha,'Pinned '+k)
        math=module(PINS['independent_math'][0]);helper=math.load_helper()
        original=sparse.load_npz(io.BytesIO(raw['matrix']))
        need(original.shape==(3000,3000) and original.nnz==1259670 and
             original.dtype==np.dtype('<f4') and original.has_canonical_format and
             original.has_sorted_indices,'Frozen matrix ABI')
        init=arrays(raw['geometric_initialization']);perm=arrays(raw['seed0_permutation'])
        g,gi=init['permutation_new_to_old'],init['permutation_old_to_new']
        s,si=perm['new_to_old'],perm['old_to_new']
        bijection(g,gi);bijection(s,si)
        need(np.array_equal(s,np.random.default_rng(0).permutation(3000)),'Exact seed0')
        inputs=arrays(raw['geometric_inputs']);checkpoint=arrays(raw['checkpoint'])
        need(set(inputs)=={'input_bits','run_config'} and inputs['input_bits'].shape==(25,40,6)
             and inputs['input_bits'].dtype==np.dtype('<u4'),'Existing input ABI')
        geo=np.column_stack([inputs['input_bits'].reshape(1000,6)[:,3*e:3*e+3].reshape(3000) for e in range(2)])
        original_raw=geo[gi];sdk_raw=original_raw[s]
        need(np.array_equal(sdk_raw,geo[gi[s]]),'Two independent gather expressions')
        need(np.array_equal(sdk_raw,np.column_stack([checkpoint[k] for k in ('q55','q48')])),
             'Recover exact original q55/q48 checkpoint words')
        need(np.array_equal(sdk_raw[si[g]],geo),'SDK-to-geometric roundtrip')
        effective=canonical(original_raw);sdk=effective[s]
        math.validate_regular(original.data.view('<u4'),'Matrix coefficients')
        math.validate_regular(effective,'Effective two vectors')
        seed_matrix=original[s,:][:,s].tocsr();seed_matrix.sort_indices()
        packed=arrays(raw['seed0_matrix_arrays'])
        extents={'mat_vals_buf':(1380,'f4'),'mat_rows_buf':(1380,'u2'),
                 'mat_col_idx_buf':(75,'u2'),'mat_col_loc_buf':(75,'u2'),
                 'mat_col_len_buf':(75,'u2'),'y_rows_init_buf':(120,'u2'),
                 'local_nnz':(1,'u2'),'local_nnz_cols':(1,'u2'),'local_nnz_rows':(1,'u2')}
        need(set(packed)=={'input_'+k for k in extents}|{'global_rhs_bits'},'Packed inventory')
        for k,(extent,kind) in extents.items():
            a=packed['input_'+k]
            need(a.shape==(25,40,extent) and a.dtype==np.dtype(kind),'Packed ABI '+k)
        need(int(packed['input_local_nnz'].max())<=1380,'Current capacity')
        decoded=math.decode_matrix(packed,seed_matrix)
        quantum=min(math.minimum_input_quantum(original.data.view('<u4')),
                    math.minimum_input_quantum(effective))
        oracle=helper.numerical_oracle(original,effective.view('<f4'))
        checks=math.independent_exact_check(original,effective.view('<f4'),oracle)
        print('All 6000 exact dots and absolute sums independently checked.',flush=True)
        reference_check=audit_original(oracle['reference64'].astype('<f4').view('<u4'),oracle,math)
        need(reference_check['accepted'],'Rounded exact-reference self-check')
        geo_expected=arrays(raw['geometric_oracle'])['output_bits'].reshape(1000,6)
        neumaier=np.column_stack([geo_expected[:,3*e:3*e+3].reshape(3000) for e in range(2)])[gi]
        neumaier_check=audit_original(neumaier,oracle,math)
        need(neumaier_check['accepted'],'Pre-existing Neumaier reference meets common quality rule')
        bad=oracle['reference64'].astype('<f4').view('<u4').copy();bad[0,0]=np.uint32(0x7f7fffff)
        need(not audit_original(bad,oracle,math)['accepted'],'Negative numerical mutation rejected')
        words=np.concatenate([sdk[:,e].reshape(25,40,3) for e in range(2)],axis=2)
        config=np.zeros((25,40,2),dtype='<u4');config[:,:,0]=1
        with (output/'inputs.npz').open('xb') as f:np.savez_compressed(f,input_bits=words,run_config=config)
        oracle.update(source_original_raw_bits=original_raw,effective_original_bits=effective,
                      source_sdk_raw_bits=sdk_raw,effective_sdk_bits=sdk,
                      seed_new_to_old=s,seed_old_to_new=si,geometric_new_to_old=g,geometric_old_to_new=gi)
        with (output/'oracle-LOCAL-ONLY.npz').open('xb') as f:np.savez_compressed(f,**oracle)
        for k,(p,_) in PINS.items():need(identity(p.read_bytes())==identity(raw[k]),'Stable source '+k)
        result.update(status='PASS_LOCAL_SDK_BRIDGE_FIXTURE_ONLY',sequence=['q55','q48'],
            geometry=dict(rows=3000,width=40,height=25,owned_rows=3,matrix_capacity=1380),
            source_identities={k:dict(path=str(PINS[k][0]),**identity(v)) for k,v in raw.items()},
            producer=identity(Path(__file__).read_bytes()),helper=math.identity(math.HELPER),
            input_archive=identity((output/'inputs.npz').read_bytes()),
            local_oracle_archive=identity((output/'oracle-LOCAL-ONLY.npz').read_bytes()),
            numerical_rule=dict(depth=DEPTH,numerator=DEPTH,denominator=DENOM,
                reference_order='original frame997 rows',acceptance='exact rational arithmetic'),
            independent_exact_checks=checks,minimum_input_quantum_exponent=quantum,
            minimum_product_quantum_exponent=int(oracle['product_grid_exponents'].min()),
            strict_enlarged_absolute_sum_below_max_finite=True,decoded_seed_matrix=decoded,
            input_mapping_exact_checkpoint_roundtrip=True,signed_zeros_canonicalized=True,
            signed_zero_words_changed=int(np.count_nonzero(original_raw!=effective)),
            rounded_reference_self_check=reference_check,neumaier_reference_common_quality=neumaier_check,
            numerical_mutation_rejected=True,oracle_local_only=True,
            claim_boundary='Input and exact numerical qualification only; new SDK source, compiled fit, custody, protocol, outputs and performance are unqualified.')
    except BaseException as exc:result['error']=repr(exc)
    result['wall_seconds']=time.monotonic()-start
    with (output/'manifest.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:result.get(k) for k in ('status','error','wall_seconds','input_archive','local_oracle_archive')}),flush=True)
    return 0 if result['status']=='PASS_LOCAL_SDK_BRIDGE_FIXTURE_ONLY' else 2

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    raise SystemExit(build(p.parse_args().output))
