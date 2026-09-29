"""Independent native input decoding and integer-dyadic oracle validation.

Does not import native_bundle, the official preprocessor, adapter, or SDK.
Uses preserved independent IEEE rounding helpers through a restricted AST load.
"""
from pathlib import Path
from fractions import Fraction
import argparse
import ast
import hashlib
import json
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
WORKSPACE=ROOT.parents[1]
MANIFEST_SHA='4df33cf91273f4834964098411fffcdfcd415b27d2e0f059542274308c0d70f7'
BUNDLE_SHA='165f7744a9caa7070a1bd985b3c4cb632e06d5de36c2d1b44646ddae8bc4a0f0'
SOURCE_SHA='7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'
OLD_SCRIPT_SHA='c3ac806bff6cd6e9da8719cec84a5ddc6f042b5423ccff71f2b6ac64c2d144b5'
DEN=1<<298
GAMMA=Fraction(117,16777099)


def require(ok,message):
    if not ok:raise ValueError(message)


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
    return h.hexdigest()


def independent_helpers():
    path=ROOT.parent/'water_spmv_v1/review/audit_bundle.py'
    require(sha(path)==OLD_SCRIPT_SHA,'Independent helper custody')
    tree=ast.parse(path.read_text())
    selected=[node for node in tree.body if isinstance(node,ast.FunctionDef)
              and node.name in ('decode','rounded')]
    require(len(selected)==2,'Pure helper extraction')
    scope={}
    exec(compile(ast.Module(body=selected,type_ignores=[]),str(path),'exec'),scope)
    return scope['decode'],scope['rounded']


def upper(value):
    answer=float(value)
    if Fraction.from_float(answer)<value:answer=float(np.nextafter(answer,np.inf))
    return answer


def audit():
    mp=ROOT/'host/evidence-v1/manifest.json';bp=mp.parent/'arrays.npz'
    require(sha(mp)==MANIFEST_SHA and sha(bp)==BUNDLE_SHA and bp.stat().st_size==5807453,'Frozen bundle custody')
    meta=json.loads(mp.read_text())
    with np.load(bp,allow_pickle=False) as z:arrays={name:z[name].copy() for name in z.files}
    require(len(arrays)==21 and set(arrays)==set(meta['arrays']),'Native key set')
    for name,a in arrays.items():
        spec=meta['arrays'][name]
        require(a.dtype.str==spec['dtype'] and list(a.shape)==spec['shape'] and a.nbytes==spec['raw_bytes'],'Native array schema:'+name)
    source=WORKSPACE/'water3000_source_qualification_20260909/v1/validation-v1/source_hessian_csr.npz'
    require(sha(source)==SOURCE_SHA==meta['source_matrix_sha256'],'Source identity')
    h=sparse.load_npz(source)
    require(h.shape==(3000,3000) and h.nnz==1259866 and h.has_canonical_format,'Canonical source')
    decode,rounded=independent_helpers()
    values=h.data.astype(np.float32);bits=values.view(np.uint32)
    for raw,actual in zip(h.data.view(np.uint64),bits):
        raw=int(raw);e=(raw>>52)&2047;m=raw&((1<<52)-1)
        if e:m|=1<<52
        require(rounded(-m if raw>>63 else m,-1074 if e==0 else e-1075)==int(actual),'Native coefficient quantization')
    source_keys=np.repeat(np.arange(3000,dtype=np.int64),np.diff(h.indptr))*3000+h.indices
    decoded_keys=[];decoded_bits=[];maxima=[0,0,0];local_bytes=0
    for y in range(25):
        for x in range(40):
            a={name[6:]:v[y,x] for name,v in arrays.items() if name.startswith('input_') and not name.startswith('input_x_')}
            nnz,nc,nr=(int(a[name][0]) for name in ('local_nnz','local_nnz_cols','local_nnz_rows'))
            require(0<nnz<=2213 and 0<nc<=75 and 0<nr<=120,'Native block counts')
            maxima=[max(old,new) for old,new in zip(maxima,(nnz,nc,nr))]
            rows=a['y_rows_init_buf'][:nr].astype(np.int64)
            cols=a['mat_col_idx_buf'][:nc].astype(np.int64)
            locations=a['mat_col_loc_buf'][:nc].astype(np.int64)
            lengths=a['mat_col_len_buf'][:nc].astype(np.int64)
            require(np.all(np.diff(rows)>0) and rows[-1]<120,'Native row-index order/range')
            require(np.all(np.diff(cols)>0) and cols[-1]<75,'Native column-index order/range')
            require(np.all(lengths>0) and lengths.sum()==nnz,'Native column lengths')
            require(np.array_equal(locations,np.concatenate(([0],np.cumsum(lengths)[:-1]))),'Native column offsets')
            for name,active in (('mat_vals_buf',nnz),('mat_rows_buf',nnz),('mat_col_loc_buf',nc),
                                ('mat_col_len_buf',nc),('mat_col_idx_buf',nc),('y_rows_init_buf',nr)):
                tail=a[name][active:]
                require(np.all(tail.view(np.uint32)==0) if tail.dtype==np.float32 else np.all(tail==0),'Native zero padding:'+name)
            for column,begin,length in zip(cols,locations,lengths):
                positions=a['mat_rows_buf'][begin:begin+length].astype(np.int64)
                require(positions[-1]<nr and np.all(np.diff(positions)>0),'Relative row positions/order')
                decoded_keys.append((rows[positions]+120*y)*3000+(column+75*x))
                decoded_bits.append(a['mat_vals_buf'][begin:begin+length].view(np.uint32))
    keys=np.concatenate(decoded_keys);coefs=np.concatenate(decoded_bits);order=np.argsort(keys)
    require(len(keys)==h.nnz and np.array_equal(keys[order],source_keys),'Native exact coordinate coverage/uniqueness')
    require(np.array_equal(coefs[order],bits),'Native exact coefficient coverage')
    require(maxima==[2213,75,120],'Native global capacities')

    vectors=np.asarray([[1+g/256,(-1)**g*(2+((37*g)%257)/128)] for g in range(3000)],dtype=np.float32)
    require(np.array_equal(arrays['global_rhs_bits'],vectors.view(np.uint32)),'Frozen vector formulas')
    for y in range(25):
        for x in range(40):
            input_ids=np.arange(75*x+3*y,75*x+3*y+3,dtype=np.int32)
            output_ids=np.arange(120*y+3*x,120*y+3*x+3,dtype=np.int32)
            require(np.array_equal(arrays['native_x_global_ids'][y,x],input_ids),'Input ownership')
            require(np.array_equal(arrays['native_y_global_ids'][y,x],output_ids),'Output ownership')
            for rhs,label in enumerate(('s','t')):
                require(np.array_equal(arrays['input_x_'+label][y,x].view(np.uint32),vectors[input_ids,rhs].copy().view(np.uint32)),'Native input placement')

    dv=[[decode(v) for v in vectors[:,rhs].copy().view(np.uint32)] for rhs in range(2)]
    dc=[decode(v) for v in bits]
    min_grid=0;checked=0
    for row in range(3000):
        for rhs in range(2):
            integer=absolute=0;grid=0
            for j in range(int(h.indptr[row]),int(h.indptr[row+1])):
                cm,ce=dc[j];xm,xe=dv[rhs][int(h.indices[j])]
                m,e=cm*xm,ce+xe
                if m:
                    quantum=e+(abs(m)&-abs(m)).bit_length()-1
                    grid=min(grid,quantum)
                    term=m<<(e+298);integer+=term;absolute+=abs(term)
            reported_grid=int(arrays['product_grid_exponents'][row,rhs])
            require(grid==reported_grid and grid>=-126,'Common dyadic grid')
            require(int(arrays['exact_sum_numerators'][row,rhs])<<(grid+298)==integer,'Exact dyadic row sum')
            require(int(arrays['abs_sum_numerators'][row,rhs])<<(grid+298)==absolute,'Exact absolute product sum')
            exact=Fraction(integer,DEN);scale=Fraction(absolute,DEN);ref=float(exact)
            ref_error=abs(Fraction.from_float(ref)-exact)
            require(float(arrays['reference64'][row,rhs])==ref,'Correctly rounded FP64 reference')
            require(float(arrays['scale64'][row,rhs])==upper(scale),'Outward FP64 scale')
            require(float(arrays['reference_rounding64'][row,rhs])==upper(ref_error),'FP64 reference rounding error')
            require(float(arrays['bound64'][row,rhs])==upper(GAMMA*scale+ref_error),'Outward FP64 display bound')
            require(scale*(1+GAMMA)<=Fraction((2**24-1)*2**104),'No-overflow certificate')
            min_grid=min(min_grid,grid);checked+=1
    require(checked==6000 and min_grid==-82,'Numerical reference inventory')
    return dict(status='PASS_INDEPENDENT_NATIVE_BUNDLE',manifest_sha256=MANIFEST_SHA,bundle_sha256=BUNDLE_SHA,
                source_sha256=SOURCE_SHA,source_coefficients_quantized=1259866,decoded_native_entries=len(keys),
                native_blocks=1000,capacities=maxima,vector_scalars_verified=6000,exact_reference_scalars=checked,
                minimum_product_grid_exponent=min_grid,arrays_verified=len(arrays),
                shared_rounding_helper_sha256=OLD_SCRIPT_SHA,
                scope='Independent CPU-only full coordinate/bit/dyadic audit. No SDK or official preprocess execution.')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    out=parser.parse_args().output.resolve()
    require(out.is_relative_to(HERE.resolve()),'Output namespace');out.mkdir(exist_ok=False)
    result=dict(status='FAIL_INDEPENDENT_NATIVE_BUNDLE')
    try:result.update(audit())
    except Exception as exc:result['error']=repr(exc)
    result['audit_script_sha256']=sha(Path(__file__))
    with (out/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2));return 0 if result['status'].startswith('PASS') else 1


if __name__=='__main__':raise SystemExit(main())
