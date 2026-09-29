"""LOCAL ONLY future q55/-q55 lifecycle feasibility; no new runtime fixture."""
from fractions import Fraction
import hashlib
import io
import json
from pathlib import Path
import time
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PINS = {
    'matrix': ('continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-997/solver-only/h32_csr.npz',
               '762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'),
    'manifest': ('continuation_research_20260926/sdk_bridge_fixture_v1/fixture-v1/manifest.json',
                 '91aebf9ea9e1af965279525bbfef04e0351d4ba6ac6ee3cb2ecca3b075b001c5'),
    'inputs': ('continuation_research_20260926/sdk_bridge_fixture_v1/fixture-v1/inputs.npz',
               'b5e6a2910397064eb90695bfc6c7d7b683fa05468cb451c9df95e81421e3a880'),
    'oracle': ('continuation_research_20260926/sdk_bridge_fixture_v1/fixture-v1/oracle-LOCAL-ONLY.npz',
               '54dcdd815ffb7537ba2c7fbfdc67a2c143f3928c27c4921534787e95f71cc61e')}
DEPTH, DENOM = 117, (1<<24)-117


def need(ok,text):
    if not ok: raise ValueError(text)


def identity(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def arrays(raw):
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:
        return {k:z[k].copy() for k in z.files}


def parts(word):
    """Exact signed odd integer times a power of two; normal/zero only."""
    word = int(word)
    need(0 <= word < (1<<32),'FP32 word range')
    exp,frac = (word>>23)&255,word&0x7fffff
    need(exp != 255 and (exp != 0 or frac == 0),'FP32 finite normal or zero')
    if exp == 0:
        return 0,0
    m = (1<<23)|frac
    shift = (m & -m).bit_length()-1
    m >>= shift
    if word >> 31: m = -m
    return m,exp-150+shift


def dyadic(n,e):
    return Fraction(n << e) if e >= 0 else Fraction(n,1 << -e)


def exact(word):
    return dyadic(*parts(word))


def negate(words):
    need(words.dtype == np.dtype('<u4'),'Bitword dtype')
    for word in words.ravel(): parts(word)
    out = words ^ np.uint32(0x80000000)
    out[(out & np.uint32(0x7fffffff)) == 0] = 0
    return out


def exact_row(coefficient_bits,vector_bits):
    products = []
    for coefficient,value in zip(coefficient_bits,vector_bits):
        a,ae = parts(coefficient); b,be = parts(value)
        if a and b:
            products.append((a*b,ae+be))
    if not products:
        return 0,0,0
    grid = min(e for _,e in products)
    terms = [m << (e-grid) for m,e in products]
    return sum(terms),sum(abs(t) for t in terms),grid


def separation(total,absolute):
    """Strict disjointness of +/- exact-dot gamma117 acceptance intervals."""
    need(absolute >= abs(total),'Absolute product sum bound')
    bound = Fraction(DEPTH,DENOM)*absolute
    return dict(bound=bound,robust_disjoint=abs(total)>bound,
                exact_center_swap_rejects=2*abs(total)>bound,
                gap=2*(abs(total)-bound))


def analyze():
    start = time.monotonic()
    raw = {name:(ROOT/path).read_bytes() for name,(path,_) in PINS.items()}
    for name,(_,sha) in PINS.items():
        need(identity(raw[name])['sha256'] == sha,'Exact frozen input '+name)
    matrix,inputs,oracle = (arrays(raw[name]) for name in ('matrix','inputs','oracle'))
    need(set(matrix) == {'data','indices','indptr','shape','format'} and matrix['format'].item() == b'csr','Frozen CSR archive')
    need(np.array_equal(matrix['shape'],[3000,3000]) and matrix['data'].dtype == np.dtype('<f4') and
         len(matrix['data']) == 1259670 and matrix['indptr'].shape == (3001,), 'Full original matrix ABI')
    ptr,cols,coefficients = matrix['indptr'],matrix['indices'],matrix['data'].view('<u4')
    need(ptr.dtype == cols.dtype == np.dtype('<i4') and ptr[0] == 0 and ptr[-1] == len(cols) and
         np.all(np.diff(ptr) >= 0) and np.all((cols >= 0)&(cols < 3000)), 'CSR bounds')
    for row in range(3000):
        need(np.all(np.diff(cols[ptr[row]:ptr[row+1]]) > 0),'Canonical original row order')
    need(set(inputs) == {'input_bits','run_config'} and inputs['input_bits'].shape == (25,40,6) and
         inputs['input_bits'].dtype == np.dtype('<u4'),'Frozen two-vector SDK input ABI')
    sdk = np.column_stack([inputs['input_bits'][:,:,:3].ravel(),inputs['input_bits'][:,:,3:].ravel()])
    new_old,old_new = oracle['seed_new_to_old'],oracle['seed_old_to_new']
    need(np.array_equal(np.sort(new_old),np.arange(3000)) and np.array_equal(new_old[old_new],np.arange(3000)), 'Seed permutation inverse')
    original = sdk[old_new]
    need(np.array_equal(original,oracle['source_original_raw_bits']) and
         np.array_equal(sdk,oracle['source_sdk_raw_bits']),'Exact current input identity in both layouts')
    q = original[:,0].copy()
    minus = negate(q)
    need(all(exact(b) == -exact(a) for a,b in zip(q,minus)),'All3000 exact sign-negated inputs')
    need(all(parts(w)[0] == 0 or parts(w)[1] >= -126 for w in minus),'Input quantum stays above subnormal boundary')
    positive_reference = oracle['reference64'][:,0].astype('<f4').view('<u4')
    negative_reference = negate(positive_reference)
    max_finite = exact(0x7f7fffff)
    certificate = []
    ratios = []
    counters = dict(robustly_separated_rows=0,exact_center_swap_rejecting_rows=0,
                    rounded_output_swap_rejecting_rows=0,rounded_output_reuse_rejecting_rows=0,
                    interval_not_separated_rows=0,exact_zero_rows=0,current_q55_q48_disjoint_intervals=0)
    minimum_product_grid = 0
    for row in range(3000):
        sl = slice(int(ptr[row]),int(ptr[row+1]))
        n,s,g = exact_row(coefficients[sl],q[cols[sl]])
        nn,ss,gg = exact_row(coefficients[sl],minus[cols[sl]])
        need((nn,ss,gg) == (-n,s,g),'Independently recomputed dot sign symmetry '+str(row))
        total,absolute = dyadic(n,g),dyadic(s,g)
        expected = dyadic(int(oracle['exact_sum_numerators'][row,0]),int(oracle['product_grid_exponents'][row,0]))
        expected_abs = dyadic(int(oracle['abs_sum_numerators'][row,0]),int(oracle['product_grid_exponents'][row,0]))
        need(total == expected and absolute == expected_abs,'Independent exact matrix/oracle row join '+str(row))
        sep = separation(total,absolute); bound = sep['bound']
        need(g >= -126 and absolute*(1+Fraction(DEPTH,DENOM)) < max_finite,'Future product grid/overflow certificate')
        minimum_product_grid = min(minimum_product_grid,g)
        plus_out,minus_out = exact(positive_reference[row]),exact(negative_reference[row])
        need(abs(plus_out-total) <= bound and abs(minus_out+total) <= bound,'Synthetic rounded correct pair passes')
        swap_rejects = abs(minus_out-total)>bound or abs(plus_out+total)>bound
        reuse_rejects = abs(plus_out+total)>bound
        counters['robustly_separated_rows'] += int(sep['robust_disjoint'])
        counters['exact_center_swap_rejecting_rows'] += int(sep['exact_center_swap_rejects'])
        counters['rounded_output_swap_rejecting_rows'] += int(swap_rejects)
        counters['rounded_output_reuse_rejecting_rows'] += int(reuse_rejects)
        counters['interval_not_separated_rows'] += int(not sep['robust_disjoint'])
        counters['exact_zero_rows'] += int(total == 0)
        grid48 = int(oracle['product_grid_exponents'][row,1])
        total48 = dyadic(int(oracle['exact_sum_numerators'][row,1]),grid48)
        bound48 = Fraction(DEPTH,DENOM)*dyadic(int(oracle['abs_sum_numerators'][row,1]),grid48)
        counters['current_q55_q48_disjoint_intervals'] += int(abs(total-total48)>bound+bound48)
        if bound:
            ratios.append((abs(total)/bound,row))
        certificate.append(dict(original_row=row,exact_sum_numerator=str(n),absolute_sum_numerator=str(s),grid_exponent=g,
                                robust_intervals_disjoint=sep['robust_disjoint'],
                                rounded_swap_rejects=swap_rejects,rounded_reuse_rejects=reuse_rejects))
    need(counters['robustly_separated_rows'] > 0,'At least one distinguishing row required for whole-epoch rejection')
    lo,hi = min(ratios),max(ratios)
    for name,(path,_) in PINS.items():
        need((ROOT/path).read_bytes() == raw[name],'Frozen input stable across analysis')
    result = dict(status='PASS_LOCAL_FUTURE_EPOCH_SEPARATION_ANALYSIS_ONLY',native_execution=False,
                  remote_experiment_created=False,current_fixture_or_gate_changed=False,performance_result=None,
                  full_solver_executed=False,QEq_endpoint_screen=False,publication_claim=False,
                  proposed_sequence=['q55','exact-sign-negated-q55'],rows=3000,matrix_nonzeros=1259670,
                  matrix_exact_row_checks=6000,exact_dot_sign_symmetry_all_rows=True,
                  original_q55_zero_words=int(np.count_nonzero((q&0x7fffffff)==0)),
                  original_q55_negative_zero_words=int(np.count_nonzero(q==0x80000000)),
                  proposed_second_negative_zero_words=int(np.count_nonzero(minus==0x80000000)),
                  all_inputs_normal_or_canonical_zero=True,all_products_have_non_subnormal_quantum=True,
                  minimum_product_grid=minimum_product_grid,strict_absolute_sum_overflow_margin_pass=True,
                  all6000_synthetic_rounded_correct_outputs_accepted=True,
                  whole_epoch_swap_guaranteed_rejected_for_any_accepted_outputs=counters['robustly_separated_rows']>0,
                  whole_epoch_reuse_guaranteed_rejected_for_any_accepted_first_output=counters['robustly_separated_rows']>0,
                  separation_rule='Strict disjointness iff |S_i| > gamma117 A_i; an indistinguishable near-zero row is possible in general',
                  gamma_numerator=DEPTH,gamma_denominator=DENOM,
                  minimum_abs_exact_dot_over_bound=float(lo[0]),minimum_ratio_original_row=lo[1],
                  maximum_abs_exact_dot_over_bound=float(hi[0]),maximum_ratio_original_row=hi[1],
                  **counters,
                  input_identities={name:dict(path=path,**identity(raw[name])) for name,(path,_) in PINS.items()},
                  proposed_second_vector_in_memory_identity=identity(minus.tobytes()),
                  producer=identity(Path(__file__).read_bytes()),wall_seconds=time.monotonic()-start,
                  row_certificate=certificate)
    return result


if __name__ == '__main__':
    value = analyze()
    with (HERE/'analysis-v1.json').open('x',encoding='utf8') as out:
        json.dump(value,out,indent=2,allow_nan=False)
    print(json.dumps({k:v for k,v in value.items() if k != 'row_certificate'},indent=2))
