"""Exact rational domain certificate for separate-FP32 Neumaier, LOCAL ONLY."""
from fractions import Fraction
import argparse
import hashlib
import io
import json
from pathlib import Path
import time
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PINS={
 'matrix':('continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-997/solver-only/h32_csr.npz','762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'),
 'initialization':('continuation_research_20260926/operator_harness_v1/fixture-v1/initialization.npz','a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b'),
 'inputs':('continuation_research_20260926/operator_harness_v1/fixture-v1/inputs.npz','649ca5acf3302269af649b1058ff2e0069e1b0bc06b2e14980ab371479fac137'),
 'fixture_manifest':('continuation_research_20260926/operator_harness_v1/fixture-v1/manifest.json','c42a4aabb141ab81247bdc568d766f5694e326624c22f73de4c6623a91dddd14'),
 'source_manifest':('continuation_research_20260926/prevalidated_executor_v1/candidate-v1/dense/manifest.json','b9a8ccd573dca43f89d588d89d67fba4858eb7baf3fe98af7da8c85b3fccfa57'),
 'kernel':('continuation_research_20260926/prevalidated_executor_v1/candidate-v1/dense/source/kernel.csl','29b5491fbb5d6999825bc4b9df44246a67334cdf0e4257f305dd0298c14ae856')}
U=Fraction(1,1<<24)
QUANTUM=Fraction(1,1<<126)
MAX_FINITE=Fraction((1<<24)-1)*(1<<104)


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def identity(data):return dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())


def read_pin(path,sha):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular pinned file')
    before=path.stat();need(before.st_size<=64*1024**2,'Bounded read')
    data=path.read_bytes();after=path.stat()
    need((before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns),'Stable read')
    need(identity(data)['sha256']==sha,'Exact frozen source identity');return data


def arrays(data):
    with np.load(io.BytesIO(data),allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}


def source_inventory(manifest):
    source=(ROOT/PINS['source_manifest'][0]).parent/'source'
    tree=list(source.rglob('*'))
    need(source.is_dir() and not source.is_symlink() and not any(p.is_symlink() for p in tree),'Closed regular source tree')
    names={p.relative_to(source).as_posix() for p in tree if p.is_file()}
    need(names==set(manifest['sources']) and len(names)==1004,'Closed1004 declared sources')
    for name,pin in manifest['sources'].items():
        need(not Path(name).is_absolute() and '..' not in Path(name).parts and ':' not in name and '\\' not in name,'Safe source name')
        need(identity(read_pin(source/name,pin['sha256']))==pin,'Exact complete source identity')
    return len(names)


def power(e):return Fraction(1<<e) if e>=0 else Fraction(1,1<<-e)


def word_value(word):
    word=int(word);need(0<=word<1<<32,'Word range')
    exp=(word>>23)&255;mant=word&0x7fffff
    need(exp!=255 and (exp!=0 or mant==0),'Finite normal-or-zero operand')
    if exp==0:return Fraction(0)
    value=((1<<23)|mant)*power(exp-150)
    return -value if word>>31 else value


def domain_word(word,ex):
    need(type(ex) is int and -126<=ex<=32,'Nonempty normal dynamic domain')
    value=abs(word_value(word))
    need(value==0 or power(ex)<=value<=power(32),'Dynamic operand outside certified domain')
    return value


def choose_domain(eh):
    need(type(eh) is int and -126<=eh<=127,'Finite normal coefficient exponent')
    ex=max(-126,-80-eh)
    need(ex<=32 and eh+ex-46>=-126,'Nonempty normal product lattice')
    return ex,eh+ex-46


def outward(value):
    """Exact dyadic upward ceiling, not a floating-point numerical operation."""
    need(isinstance(value,Fraction) and value>=0,'Nonnegative rational bound')
    scaled=value/QUANTUM
    return ((scaled.numerator+scaled.denominator-1)//scaled.denominator)*QUANTUM


def rounded_bound(exact_argument_bound):
    need(0<=exact_argument_bound<=MAX_FINITE,'Exact operation argument may overflow')
    bound=outward(Fraction(exact_argument_bound)*(1+U))
    need(bound<=MAX_FINITE,'Rounded operation bound may overflow')
    return bound


def encode(value):
    value=Fraction(value)
    return dict(numerator=str(value.numerator),denominator=str(value.denominator))


def certify_bounds(max_coefficient,row_terms,eh,ex):
    need(isinstance(max_coefficient,Fraction) and max_coefficient>0,'Positive coefficient bound')
    need(type(row_terms) is int and 1<=row_terms<=1327,'Bounded row length')
    need(ex>=-126 and ex<=32 and eh+ex-46>=-126,'Certified product quantum')
    product_exact=max_coefficient*power(32)
    product=rounded_bound(product_exact)
    summed=correction=Fraction(0);steps=[];largest=max(product_exact,product)
    for index in range(1,row_terms+1):
        updated=rounded_bound(summed+product)
        left_difference=rounded_bound(summed+updated)
        left_delta=rounded_bound(left_difference+product)
        right_difference=rounded_bound(product+updated)
        right_delta=rounded_bound(right_difference+summed)
        delta=max(left_delta,right_delta)
        new_correction=rounded_bound(correction+delta)
        final=rounded_bound(updated+new_correction)
        fields=dict(previous_sum=summed,previous_correction=correction,updated_sum=updated,
            left_difference=left_difference,left_delta=left_delta,right_difference=right_difference,
            right_delta=right_delta,correction=new_correction,final_result=final)
        largest=max(largest,*fields.values())
        steps.append(dict(term=index,**{k:encode(v) for k,v in fields.items()}))
        summed,correction=updated,new_correction
    return dict(product_exact_argument_bound=encode(product_exact),rounded_product_bound=encode(product),
        steps=steps,maximum_all_intermediate_bound=encode(largest),final_result_bound=encode(final),
        max_finite=encode(MAX_FINITE),bound_quantum=encode(QUANTUM),unit_roundoff=encode(U),
        every_exact_argument_and_rounded_bound_finite=True)


def matrix_structure(matrix,rows=3000,nnz=1259670):
    need(set(matrix)=={'data','indices','indptr','shape','format'} and matrix['format'].item()==b'csr','Exact CSR archive keys')
    need(np.array_equal(matrix['shape'],[rows,rows]) and matrix['data'].dtype==np.dtype('<f4')
         and matrix['indices'].dtype==matrix['indptr'].dtype==np.dtype('<i4'),'Exact CSR shape/dtype')
    data,cols,ptr=matrix['data'],matrix['indices'],matrix['indptr']
    need(data.ndim==cols.ndim==1 and len(data)==len(cols)==nnz and ptr.shape==(rows+1,), 'Complete coefficient census')
    need(ptr[0]==0 and ptr[-1]==nnz and np.all(np.diff(ptr)>=0)
         and np.all((cols>=0)&(cols<rows)),'CSR bounds')
    bits=data.view('<u4');exp=(bits>>23)&255
    need(np.all((exp>0)&(exp<255)),'Every stored coefficient nonzero finite normal')
    for row in range(rows):need(np.all(np.diff(cols[ptr[row]:ptr[row+1]])>0),'Unique sorted columns')
    return bits,cols,ptr


def join_initialization(matrix,initialization,manifest):
    bits,cols,ptr=matrix_structure(matrix)
    p=initialization['permutation_new_to_old'];inv=initialization['permutation_old_to_new']
    need(p.dtype==inv.dtype==np.dtype('<i8') and p.shape==inv.shape==(3000,)
         and np.array_equal(np.sort(p),np.arange(3000)) and np.array_equal(inv[p],np.arange(3000)), 'Exact inverse permutation')
    data=initialization['csr_values'];indices=initialization['csr_columns_global'];local=initialization['csr_rowptr']
    need(data.shape==(1000,1327) and data.dtype==np.dtype('<f4') and indices.shape==data.shape
         and indices.dtype==np.dtype('<u2') and local.shape==(1000,4) and local.dtype==np.dtype('<u4'), 'Initialized CSR ABI')
    objects={}
    for entry in manifest['initializers']:
        key=(entry['owner'],entry['symbol']);need(key not in objects,'Unique initializer entry');objects[key]=entry
    need(len(objects)==4000,'All4000 source initializer entries')
    terms=0
    for owner in range(1000):
        need(local[owner,0]==0 and np.all(np.diff(local[owner].astype('i8'))>=0)
             and local[owner,3]<=1327,'Local row bounds')
        values={'csr_values':data[owner].tobytes(),'csr_columns':indices[owner].tobytes(),
                'csr_rowptr':local[owner].tobytes(),'owner_tag':int(owner).to_bytes(4,'little')}
        for symbol,value in values.items():
            want=objects[(owner,symbol)]
            need(identity(value)=={k:want[k] for k in ('bytes','sha256')},'Exact source object '+symbol)
        for r in range(3):
            lo,hi=map(int,local[owner,r:r+2]);old=int(p[3*owner+r])
            need(hi-lo==ptr[old+1]-ptr[old],'Every source row coefficient present')
            oldcols=p[indices[owner,lo:hi]];order=np.argsort(oldcols)
            sl=slice(int(ptr[old]),int(ptr[old+1]))
            need(np.array_equal(oldcols[order],cols[sl]) and
                 np.array_equal(data[owner,lo:hi].view('<u4')[order],bits[sl]),'Every original coefficient and coordinate')
            terms+=hi-lo
    need(terms==1259670,'Complete original/initialized coefficient join')


def run(output):
    output=Path(output).resolve();need(output.parent==HERE and not output.exists(),'Fresh exclusive local output')
    output.mkdir();start=time.monotonic()
    raw={key:read_pin(ROOT/path,sha) for key,(path,sha) in PINS.items()}
    matrix,initialization,inputs=(arrays(raw[k]) for k in ('matrix','initialization','inputs'))
    source,fixture=(json.loads(raw[k]) for k in ('source_manifest','fixture_manifest'))
    need(source['sources']['kernel.csl']==identity(raw['kernel']) and source['fixture']==identity(raw['initialization']), 'Exact checked source/initializer binding')
    source_files=source_inventory(source)
    need(fixture['source_inputs']['matrix']['sha256']==PINS['matrix'][1]
         and fixture['artifacts']['inputs.npz']==identity(raw['inputs'])
         and fixture['sequence']==['q55','q48'],'Exact source matrix and checkpoint fixture')
    join_initialization(matrix,initialization,source)
    bits,cols,ptr=matrix_structure(matrix);mag=bits&np.uint32(0x7fffffff)
    eh=int(((mag>>23)&255).min())-127;ex,grid=choose_domain(eh)
    maximum=word_value(int(mag.max()));rowmax=int(np.diff(ptr).max())
    proof=certify_bounds(maximum,rowmax,eh,ex)
    need(set(inputs)=={'input_bits','run_config'} and inputs['input_bits'].dtype==np.dtype('<u4')
         and inputs['input_bits'].shape==(25,40,6),'Existing input-word ABI')
    words=inputs['input_bits'].reshape(1000,6);checks={}
    for name,values in [('q55',words[:,:3]),('q48',words[:,3:])]:
        accepted=[domain_word(int(v),ex) for v in values.ravel()]
        nonzero=[v for v in accepted if v]
        checks[name]=dict(words=len(accepted),inside_domain=True,minimum_nonzero=encode(min(nonzero)),maximum=encode(max(nonzero)))
    for key,(path,sha) in PINS.items():need(read_pin(ROOT/path,sha)==raw[key],'Source stability through certificate')
    need(source_inventory(source)==source_files,'Complete source stability through certificate')
    result=dict(status='PASS_LOCAL_PROSPECTIVE_SEPARATE_FP32_RANGE_FEASIBILITY_ONLY',
        rows=3000,coefficients=1259670,maximum_row_terms=rowmax,
        minimum_coefficient_unbiased_exponent=eh,maximum_coefficient=encode(maximum),
        dynamic_nonzero_min_exponent=ex,dynamic_minimum=encode(power(ex)),dynamic_maximum=encode(power(32)),
        zero_allowed=True,product_lattice_exponent=grid,product_lattice_minimum=encode(power(grid)),
        normal_or_zero_intermediate_induction=True,overflow_bound=proof,
        checked_checkpoint_source_words=checks,source_identities={k:identity(v) for k,v in raw.items()},
        producer=identity(Path(__file__).read_bytes()),all_original_coefficients_joined_to_source_initializers=True,
        complete_source_inventory_verified=True,source_files=source_files,
        native_execution=False,compiler_executed=False,spmv_executed=False,full_solver_executed=False,
        current_kernel_modified=False,unchecked_launch_admitted=False,performance_claimed=False,
        all_future_PCG_inputs_in_domain_proven=False,compiler_separate_operation_semantics_proven=False,
        arbitrary_dynamic_corruption_detection_equivalent=False,
        assumptions=['Each multiply/add/sub is separately correctly rounded IEEE binary32, no contraction/reassociation.',
          'Input and immutable coefficient bits remain unchanged throughout row evaluation.',
          'Every dynamic operand is explicitly domain-checked before arithmetic; failures reject through consensus.',
          'Coefficient provenance, memory bounds and exact-copy transport remain separately authenticated.'],
        limitations=['Sufficient conservative mathematical domain, not emitted-code proof or runtime admission.',
          'Only existing q55/q48 source inputs checked; no claim about all evolving PCG directions.',
          'Transient arithmetic/dynamic-memory faults are outside this range induction.'],
        wall_seconds=time.monotonic()-start)
    with (output/'result.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:result[k] for k in ('status','maximum_row_terms','minimum_coefficient_unbiased_exponent',
        'dynamic_nonzero_min_exponent','product_lattice_exponent','checked_checkpoint_source_words','wall_seconds')},indent=2))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    run(p.parse_args().output)
