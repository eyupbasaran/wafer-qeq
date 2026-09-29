"""One pinned native192 input qualification; no solver, SDK or transport."""
import time
START=time.perf_counter()
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import traceback
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[2]
OLD=WORKSPACE/'overnight_research_20260910/native192_rowowned_timing_v1/host/evidence-v1'
POLICY=WORKSPACE/'continuation_research_20260910/r1_1000_policy_v1'
SOURCE=WORKSPACE/'water3000_source_qualification_20260909/v1/validation-v1/source_hessian_csr.npz'
OLD_MANIFEST='e8f27666666bda5187c3fd537174b5f166177cdd57b253d45b9e3729237a80f1'
OLD_ARRAYS='b1382067a9099e887de0725f059f4fa509569fcca6a07c3862979a49373df093'
SOURCE_SHA='7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'
Q_RESULT='4a9c07f31500b60d5e18fbdee24a945f2f96fe56b6b262b06a2cdb57621a2d8f'
Q_VECTORS='b8c8176b5ab7855da890fec1ae87437ee307ed2b9c49d8bc4b42b0b306aaef60'
Q_AUDIT='8e05dd02878e74d83ef4f17b38eaab7a9a7af9ee58365d6850fa9f6c32016603'
MATRIX=('mat_vals_buf','mat_rows_buf','mat_col_loc_buf','mat_col_len_buf','mat_col_idx_buf',
        'y_rows_init_buf','local_nnz','local_nnz_cols','local_nnz_rows')
F=np.float32
U=Fraction(1,2**24)
MAX=Fraction((2**24-1)*2**104)
LABELS=('s','t','q')
SEQUENCE=((1,0,0,'s'),(2,1,0,'s'),(3,1,1,'s'),(4,1,0,'t'),(5,1,1,'t'),
          (6,1,0,'q'),(7,1,1,'q'),(8,1,0,'q'),(9,1,1,'q'),(10,0,0,'s'))

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def bind(path,pin):
    need(Path(path).is_file() and not Path(path).is_symlink() and sha(path)==pin,'Pinned input '+str(path))

def guard():need(time.perf_counter()-START<9 and time.process_time()<9,'Nine-second construction guard')

def word(value):
    raw=int(value);sign=-1 if raw>>31 else 1;exponent=(raw>>23)&255;fraction=raw&0x7fffff
    need(exponent!=255 and (exponent or not fraction),'Finite normal-or-zero input')
    if not exponent:return 0,0
    mantissa=fraction|0x800000;zeros=(mantissa&-mantissa).bit_length()-1
    return sign*(mantissa>>zeros),exponent-150+zeros

def dyadic(n,e):return Fraction(n<<e) if e>=0 else Fraction(n,1<<(-e))

def upper(value):
    f=float(value)
    if Fraction.from_float(f)<value:f=float(np.nextafter(np.float64(f),np.float64(np.inf)))
    return f

def decode(a):
    entries=[]
    for y in range(8):
        for x in range(8):
            nz,nc,nr=[int(a['input_'+name][y,x,0]) for name in ('local_nnz','local_nnz_cols','local_nnz_rows')]
            need(nz<=200 and nc<=24 and nr<=24,'Native capacities')
            yr=a['input_y_rows_init_buf'][y,x,:nr].astype(int);xc=a['input_mat_col_idx_buf'][y,x,:nc].astype(int)
            need(np.all(np.diff(yr)>0) and np.all(np.diff(xc)>0) and np.all(yr<24) and np.all(xc<24),'Native index maps')
            end=0
            for k,col in enumerate(xc):
                start=int(a['input_mat_col_loc_buf'][y,x,k]);length=int(a['input_mat_col_len_buf'][y,x,k])
                need(start==end and length>0 and start+length<=nz,'Native column coverage')
                slots=a['input_mat_rows_buf'][y,x,start:start+length].astype(int)
                need(np.all(slots<nr) and np.all(np.diff(slots)>0),'Native row slots')
                for pos,slot in enumerate(slots,start):
                    entries.append((24*y+int(yr[slot]),24*x+int(col),int(a['input_mat_vals_buf'][y,x,pos:pos+1].view('u4')[0])))
                end=start+length
            need(end==nz,'All native entries consumed')
    entries.sort();need(len(entries)==7180 and len({(r,c) for r,c,_ in entries})==7180,'Complete unique matrix')
    return np.asarray(entries,dtype=np.uint32)

def oracle(matrix,global_bits):
    sums=[];scales=[];grids=np.zeros((192,3),dtype=np.int32)
    reference=np.zeros((192,3),dtype=np.float64);scale64=reference.copy();rounding=reference.copy()
    overflow=reference.copy();minproduct=None;maxproduct=Fraction(0)
    coeff=[word(v) for v in matrix.data.view('u4')]
    xv=[[word(v) for v in global_bits[:,j]] for j in range(3)]
    for row in range(192):
        guard();sn=[];an=[]
        for j in range(3):
            terms=[]
            for k in range(matrix.indptr[row],matrix.indptr[row+1]):
                am,ae=coeff[k];xm,xe=xv[j][matrix.indices[k]]
                if am and xm:
                    term=(am*xm,ae+xe);terms.append(term);mag=abs(dyadic(*term))
                    minproduct=mag if minproduct is None else min(minproduct,mag);maxproduct=max(maxproduct,mag)
            exponent=min((e for _,e in terms),default=0)
            need(exponent>=-126,'Common exact-product grid excludes nonzero subnormal arithmetic')
            num=sum(m<<(e-exponent) for m,e in terms);absolute=sum(abs(m)<<(e-exponent) for m,e in terms)
            target=dyadic(num,exponent);scale=dyadic(absolute,exponent)
            # Each Neumaier update maps a bound M for |s|,|c|,|x| to <=8M.
            # <=24 updates per direction, four-way merge, <=8 owner partials,
            # and two final s+c operations bounded by3 each give9*8**36.
            envelope=9*8**36*(1+U)*scale
            need(envelope<=MAX,'Conservative all-intermediate magnitude envelope')
            grids[row,j]=exponent;sn.append(str(num));an.append(str(absolute))
            reference[row,j]=float(target);scale64[row,j]=upper(scale)
            rounding[row,j]=upper(abs(Fraction.from_float(reference[row,j])-target));overflow[row,j]=upper(envelope)
        sums.append(sn);scales.append(an)
    return dict(reference64=reference,scale64=scale64,reference_rounding64=rounding,
        exact_sum_numerators=np.asarray(sums),abs_sum_numerators=np.asarray(scales),
        product_grid_exponents=grids,intermediate_magnitude_envelope64=overflow),dict(
        minimum_product_grid_exponent=int(grids.min()),minimum_nonzero_exact_product=float(minproduct or 0),
        maximum_absolute_exact_product=float(maxproduct),maximum_intermediate_magnitude_envelope=float(overflow.max()),
        max_finite_fp32=float(np.finfo(F).max),normal_or_zero_input_and_intermediate_grid=True,
        envelope_formula='9*8**36*(1+2^-24)*exact_row_absolute_product_sum',
        required_program_contract='At most24 Neumaier product updates/direction, four merged inputs, at most8 owner updates, and two final sum+correction operations; separate FP32 RNE mul/add/sub.',
        limitations='Grid/magnitude argument is conditional on the reviewed program consuming only these values/operations. It is not an output-error or physical-accuracy certificate. Signed zero is replayed bitwise.')

def build(output):
    pins={str(OLD/'manifest.json'):OLD_MANIFEST,str(OLD/'arrays.npz'):OLD_ARRAYS,str(SOURCE):SOURCE_SHA,
        str(POLICY/'case-pairwise-v1/result.json'):Q_RESULT,str(POLICY/'case-pairwise-v1/vectors.npz'):Q_VECTORS,
        str(POLICY/'audit-pairwise-v1/result.json'):Q_AUDIT}
    for path,pin in pins.items():bind(path,pin)
    old=json.loads((OLD/'manifest.json').read_bytes())
    with np.load(OLD/'arrays.npz',allow_pickle=False) as z:a={k:z[k].copy() for k in z.files}
    qresult=json.loads((POLICY/'case-pairwise-v1/result.json').read_bytes())
    qaudit=json.loads((POLICY/'audit-pairwise-v1/result.json').read_bytes())
    need(qresult['status']=='ONLINE_CANDIDATE_RETURNED' and qaudit['status']=='PASS_INDEPENDENT_POLICY_TRACE_AUDIT' and
         qaudit['scientific_gate_pass'] is True and qaudit['case_result_sha256']==Q_RESULT and qaudit['vectors_sha256']==Q_VECTORS,'Fixed accepted q lineage')
    with np.load(POLICY/'case-pairwise-v1/vectors.npz',allow_pickle=False) as z:
        last=z['last_q'].copy();final=z['checkpoint_q_after'][-1].copy()
    need(last.dtype==F and last.shape==(3000,) and last.tobytes()==final.tobytes(),'Exact final charge')
    source=sparse.load_npz(SOURCE);matrix=source[:192,:192].astype(F).tocsr();matrix.sort_indices()
    need(matrix.nnz==7180 and matrix.has_canonical_format,'Frozen principal matrix')
    decoded=decode(a)
    rows=np.repeat(np.arange(192,dtype=np.uint32),np.diff(matrix.indptr))
    expected=np.column_stack((rows,matrix.indices.astype(np.uint32),matrix.data.view('u4')))
    need(np.array_equal(decoded,expected),'Independent native coordinate/value reconstruction')
    global_bits=np.column_stack((a['global_rhs_bits'],last[:192].view('u4'))).astype(np.uint32)
    out={'input_'+name:a['input_'+name].copy() for name in MATRIX}
    out.update(global_rhs_bits=global_bits,native_x_global_ids=a['native_x_global_ids'].copy(),native_y_global_ids=a['native_y_global_ids'].copy(),
        source_rows=decoded[:,0].copy(),source_columns=decoded[:,1].copy(),source_value_bits=decoded[:,2].copy())
    for index,label in enumerate(LABELS):out['input_x_'+label]=global_bits[out['native_x_global_ids'],index].copy().view(F)
    for label in ('s','t'):need(out['input_x_'+label].tobytes()==a['input_x_'+label].tobytes(),'Unchanged old RHS '+label)
    refs,domain=oracle(matrix,global_bits);out.update(refs)
    # Retain complete original reference values for the unchanged inputs.
    for name in ('reference64','scale64','reference_rounding64','exact_sum_numerators','abs_sum_numerators','product_grid_exponents'):
        need(np.array_equal(out[name][:,:2],a[name]),'Old exact reference unchanged '+name)
    for path,pin in pins.items():bind(path,pin)
    guard()
    with (output/'arrays.npz').open('xb') as stream:np.savez_compressed(stream,**out)
    return dict(schema='native192-compensated-input-v1',status='PASS_OFFLINE_NATIVE_COMPENSATED_INPUT',
        source_matrix_sha256=SOURCE_SHA,source_nnz=7180,source_selected_rows=list(range(192)),
        geometry=old['geometry'],capacities=old['capacities'],input_labels=list(LABELS),
        epoch_sequence=[list(v) for v in SEQUENCE],source_pins=pins,
        charge_input=dict(source_case='R1_1000',source_arm='pairwise',source_step=qresult['checkpoints'][-1]['step'],
            selection='Final accepted last_q first192 entries, unchanged FP32 bits, no fitting or rescaling',
            global_q_bits_sha256=hashlib.sha256(global_bits[:,2].copy().tobytes()).hexdigest()),
        decoded_matrix={'coordinates':7180,'bit_exact':True,'all_original_matrix_arrays_copied':True},
        numerical_contract=dict(acceptance='Independent recorded-stage binary32 replay; exact dyadic Hx error reported, no compensation-improvement requirement.',
            exact_encoding='numerator*2**product_grid_exponent; absolute sum shares exponent',
            universal_gamma_bound=None,reference64='Rounded exact dyadic sum; no separate sparse product',domain=domain),
        arrays_file='arrays.npz',arrays_bytes=(output/'arrays.npz').stat().st_size,arrays_sha256=sha(output/'arrays.npz'),
        arrays={k:dict(shape=list(v.shape),dtype=v.dtype.str,raw_bytes=v.nbytes) for k,v in out.items()},
        solver_runs=0,reference_solves=0,SDK_calls=0,
        scope='One old source-derived principal matrix and three fixed arithmetic vectors; not a192-atom physical QEq system or resident stopping test.')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();args.output.mkdir()
    result={'status':'FAIL_OFFLINE_NATIVE_COMPENSATED_INPUT'}
    try:result=build(args.output)
    except Exception as exc:result.update(error=repr(exc),traceback=traceback.format_exc())
    result.update(builder_sha256=sha(__file__),active_wall_seconds=time.perf_counter()-START,process_cpu_seconds=time.process_time())
    with (args.output/'manifest.json').open('x',encoding='utf8',newline='\n') as stream:json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps({k:result.get(k) for k in ('status','error','arrays_sha256','arrays_bytes','active_wall_seconds','process_cpu_seconds')}))
    raise SystemExit(0 if result['status'].startswith('PASS') else 2)
