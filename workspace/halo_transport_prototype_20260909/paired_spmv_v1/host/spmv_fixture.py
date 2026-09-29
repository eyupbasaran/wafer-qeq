"""Frozen numerical extension of the passed tiny halo fixture; host only."""
from pathlib import Path
from fractions import Fraction
import hashlib
import json
import numpy as np

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parents[1]/'v1/host/evidence-v1/toy-fixture.json'
SOURCE_SHA='39eea19f09521fd0a6125caac5ffbe560b88a5ac7eb51a7efc4b5e2b2e58e1a2'
FIELDS=('local_history','remote_history','combined_history','csr_order_history')
U=Fraction(1,2**24)


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def normal_or_zero(value):
    x=float(value)
    return np.isfinite(x) and (x==0 or abs(x)>=np.finfo(np.float32).tiny)


def f32_reduce(coefficients,values):
    total=np.float32(0)
    for a,x in zip(coefficients,values):
        product=np.float32(np.float32(a)*np.float32(x))
        total=np.float32(total+product)
        if not normal_or_zero(product) or not normal_or_zero(total):
            raise ValueError('Fixture product/partial sum outside normal-or-zero FP32 contract')
    return total


def exact_reference(coefficients,values,k):
    products=[Fraction.from_float(float(a))*Fraction.from_float(float(x)) for a,x in zip(coefficients,values)]
    real=sum(products,Fraction(0));scale=sum((abs(p) for p in products),Fraction(0))
    ref=float(real)
    ref_error=abs(Fraction.from_float(ref)-real)
    gamma=(k*U)/(1-k*U)
    rational_bound=gamma*scale+ref_error
    # An upward rounding step ensures the published float bound is not below
    # the exact rational expression, including the FP64 reference's own error.
    bound=0.0 if rational_bound==0 else float(np.nextafter(np.float64(float(rational_bound)),np.float64(np.inf)))
    if Fraction.from_float(bound)<rational_bound:raise AssertionError('bound rounded down')
    return ref,float(scale),bound,float(ref_error)


def extend_fixture():
    before=sha(SOURCE)
    if before!=SOURCE_SHA:raise ValueError('Frozen source fixture mismatch')
    fixture=json.loads(SOURCE.read_bytes())
    fixture['base_schema']=fixture['schema'];fixture['schema']='paired-fp32-spmv-toy-v1'
    fixture['source_fixture_sha256']=SOURCE_SHA
    reference={name:{field:[] for field in FIELDS} for name in
               ('expected_bits','fp64_reference','scales_abs_product_sum','absolute_error_bound','fp64_reference_rounding_error')}
    reference['counts']=[]
    reference['contract']={
        'ordering':'owner=x+2*y; each18-element history is epoch-major,local-row-major,RHS(s,t)',
        'fp32':'IEEE binary32 round-to-nearest ties-to-even; each product rounds separately, then each addition rounds separately; no FMA/reassociation; each sequential accumulator starts +0',
        'local':'CSR entries with combined slot<3, preserving their original CSR order',
        'remote':'CSR entries with combined slot>=3, preserving their original CSR order',
        'combined':'One FP32 addition of the independently rounded local and remote subtotals',
        'csr_order':'All entries in original CSR order with one separately rounded multiply and addition per entry',
        'counts':'Per-owner9u32, epoch-major local/remote/full entries processed once for the RHS pair, not doubled for two RHS',
        'unit_roundoff':'u=2^-24',
        'gamma':'gamma_k=(k*u)/(1-k*u)',
        'k':'2m for local/remote/full-order subset withmentries;2m+1 for combined using the total rowm',
        'scale':'S=sum|a_ij*x_j| computed as exact rational values of the stored FP32 coefficients/inputs, then represented as FP64 for reporting',
        'absolute_bound':'next_up_float64(gamma_k*S+|rounded_FP64_reference-exact_real_sum|); exact zero expression uses0',
        'fp64_reference':'Correctly rounded FP64 conversion of the exact rational sum of stored FP32 products',
        'cancellation':'Bound is absolute and depends on sum of absolute products, not the possibly near-zero output',
        'domain':'All active coefficients/inputs/products/partial sums/combined sums must be finite and normal-or-zero; asserted before device output exists',
        'acceptance':'Exact matching FP32 bits AND finite returned output AND absolute error <=declared bound. Failure cannot relax this frozen contract.',
        'scope':'Unchanged12rowtoy,3epochs; no solver, convergence, timing, water3000 execution or physicalhardware claim'}
    differences=[];total_scalar_checks=0
    for owner in fixture['owners']:
        oid=owner['owner'];ptr=owner['csr_rowptr'];slots=np.asarray(owner['csr_combined_slots'],dtype=np.int64)
        coefficients=np.asarray(owner['csr_values_fp32_bits'],dtype=np.uint32).view(np.float32)
        if len(slots)>14 or ptr[0]!=0 or ptr[-1]!=len(slots):raise ValueError('CSR capacity/rowpointer mismatch')
        if not all(normal_or_zero(v) for v in coefficients):raise ValueError('coefficient domain')
        owner['device_arrays']['csr_rowptr']=list(ptr)
        owner['device_arrays']['csr_slots']=slots.tolist()+[65535]*(14-len(slots))
        owner['device_arrays']['csr_value_bits']=owner['csr_values_fp32_bits']+[0]*(14-len(slots))
        per={name:{field:[] for field in FIELDS} for name in reference if name not in ('counts','contract')}
        counts=[]
        for e,epoch in enumerate(fixture['epochs']):
            cols=owner['owned_columns']+owner['halo_columns']
            input_pair=np.column_stack([np.asarray(epoch[key],dtype=np.uint32)[cols] for key in ('global_rhs_s_bits','global_rhs_t_bits')]).view(np.float32)
            if not all(normal_or_zero(v) for v in input_pair.ravel()):raise ValueError('input domain')
            local_count=0;remote_count=0
            for row in range(3):
                indices=np.arange(ptr[row],ptr[row+1]);local=indices[slots[indices]<3];remote=indices[slots[indices]>=3]
                local_count+=len(local);remote_count+=len(remote)
                for rhs in range(2):
                    a=coefficients[indices];x=input_pair[slots[indices],rhs]
                    local_value=f32_reduce(coefficients[local],input_pair[slots[local],rhs])
                    remote_value=f32_reduce(coefficients[remote],input_pair[slots[remote],rhs])
                    combined=np.float32(local_value+remote_value)
                    if not normal_or_zero(combined):raise ValueError('combined domain')
                    ordered=f32_reduce(a,x)
                    values={'local_history':local_value,'remote_history':remote_value,
                            'combined_history':combined,'csr_order_history':ordered}
                    subsets={'local_history':local,'remote_history':remote,'combined_history':indices,'csr_order_history':indices}
                    for field,value in values.items():
                        select=subsets[field];m=len(select);k=2*m+(field=='combined_history')
                        ref,scale,bound,ref_error=exact_reference(coefficients[select],input_pair[slots[select],rhs],k)
                        per['expected_bits'][field].append(int(np.asarray(value).view(np.uint32)))
                        per['fp64_reference'][field].append(ref)
                        per['scales_abs_product_sum'][field].append(scale)
                        per['absolute_error_bound'][field].append(bound)
                        per['fp64_reference_rounding_error'][field].append(ref_error)
                        if abs(float(value)-ref)>bound:raise AssertionError('Frozen FP32 oracle exceeds its prospective error bound')
                        total_scalar_checks+=1
                    cb=int(np.asarray(combined).view(np.uint32));ob=int(np.asarray(ordered).view(np.uint32))
                    if cb!=ob:differences.append({'owner':oid,'epoch':e+1,'row':row,'rhs':rhs,
                                                 'combined_bits':cb,'csr_order_bits':ob,
                                                 'absolute_difference':abs(float(combined)-float(ordered))})
            counts.extend([local_count,remote_count,len(slots)])
        reference['counts'].append(counts)
        for name in per:
            for field in FIELDS:reference[name][field].append(per[name][field])
    reference['order_differences']=differences
    reference['oracle_scalar_checks']=total_scalar_checks
    fixture['spmv_reference']=reference
    if sha(SOURCE)!=before:raise ValueError('Source fixture changed during extension')
    return fixture


def main():
    out=HERE/'evidence-v1';out.mkdir(exist_ok=False)
    result={'status':'FAIL','source_fixture_sha256':SOURCE_SHA,'generator_sha256':sha(Path(__file__))}
    try:
        fixture=extend_fixture()
        path=out/'spmv-fixture.json'
        with path.open('x',encoding='utf8') as f:json.dump(fixture,f,indent=2,allow_nan=False)
        result.update(status='PASS_PROSPECTIVE_NUMERICAL_FIXTURE',fixture_sha256=sha(path),fixture_bytes=path.stat().st_size,
                      scalar_oracles=fixture['spmv_reference']['oracle_scalar_checks'],
                      split_vs_ordered_differences=len(fixture['spmv_reference']['order_differences']),
                      counts=fixture['spmv_reference']['counts'])
    except Exception as error:result['error']=f'{type(error).__name__}: {error}'
    with (out/'manifest.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2));return 0 if result['status'].startswith('PASS') else 1


if __name__=='__main__':raise SystemExit(main())
