"""Compact frozen primitive inputs and independent binary32 exact oracle."""
import hashlib
import io
import json
from fractions import Fraction
from pathlib import Path
import sys
import zipfile
sys.dont_write_bytecode = True
import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
CPU = Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1')
C, L, F = 8, 32, 7
POISON = 0x7fc0c0de
MASK = 0x7fffffff
SIGN = 0x80000000
PINS = {
    'h32': ('inputs/h32_csr.npz', '762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'),
    'permutation': ('inputs/permutation.npz', '0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182'),
    'vectors': ('output/vectors.npz', 'd0f9f158bb4e3c338fbb9847b2cbb48dd13a567b5dc817d2efefcef1c21886b3'),
}
TRACE_FIELDS = ['product','naive_sum','kahan_sum','kahan_c','neumaier_sum','neumaier_c','neumaier_branch']
FINAL_FIELDS = ['naive_sum','kahan_sum','kahan_c','neumaier_sum','neumaier_c','neumaier_final']


def need(ok, message):
    if not bool(ok):
        raise ValueError(message)


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink() and path.stat().st_size <= 16*1024*1024, 'Bounded regular input')
    return path.read_bytes()


def regular(word):
    word = int(word)
    need(0 <= word < 2**32, 'uint32 word')
    magnitude = word & MASK
    need(magnitude == 0 or 0x00800000 <= magnitude < 0x7f800000, 'Normal finite binary32 or zero')
    return word


def exact(word):
    word = regular(word)
    magnitude = word & MASK
    if magnitude == 0:
        return Fraction(0)
    exponent = ((word >> 23) & 255) - 150
    mantissa = (word & 0x7fffff) | (1 << 23)
    value = Fraction(mantissa << exponent) if exponent >= 0 else Fraction(mantissa, 1 << -exponent)
    return -value if word & SIGN else value


def rounded(value, zero_sign=0):
    """Exact rational -> nearest-even normal binary32; reject unsupported range."""
    value = Fraction(value)
    if not value:
        return SIGN if zero_sign else 0
    sign = SIGN if value < 0 else 0
    value = abs(value); numerator, denominator = value.numerator, value.denominator
    exponent = numerator.bit_length() - denominator.bit_length()
    if ((numerator < (denominator << exponent)) if exponent >= 0
            else ((numerator << -exponent) < denominator)):
        exponent -= 1
    need(-126 <= exponent <= 127, 'Reference intermediate stays normal')
    shift = 23 - exponent
    n, d = (numerator << shift, denominator) if shift >= 0 else (numerator, denominator << -shift)
    mantissa, remainder = divmod(n, d)
    if 2*remainder > d or (2*remainder == d and mantissa & 1):
        mantissa += 1
    if mantissa == 1 << 24:
        mantissa >>= 1; exponent += 1
    need(-126 <= exponent <= 127 and 1 << 23 <= mantissa < 1 << 24, 'Reference rounded range')
    return regular(sign | ((exponent+127) << 23) | (mantissa-(1 << 23)))


def add(a, b):
    a, b = regular(a), regular(b)
    return rounded(exact(a)+exact(b), bool(a & SIGN and b & SIGN))


def sub(a, b):
    return add(a, int(b) ^ SIGN)


def mul(a, b):
    a, b = regular(a), regular(b)
    return rounded(exact(a)*exact(b), bool((a ^ b) & SIGN))


def evaluate(a, b, lengths, numpy=False):
    need(a.shape == b.shape == (C,L) and a.dtype == b.dtype == np.dtype('<u4'), 'Input word ABI')
    need(lengths.shape == (C,) and lengths.dtype == np.dtype('<u4') and np.all(lengths <= L), 'Length ABI')
    if numpy:
        def op(fn, x, y):
            value = fn(np.array(x, dtype='u4').view('f4'), np.array(y, dtype='u4').view('f4'), dtype=np.float32)
            return regular(int(value.view('u4')))
        plus = lambda x,y: op(np.add,x,y)
        minus = lambda x,y: op(np.subtract,x,y)
        times = lambda x,y: op(np.multiply,x,y)
    else:
        plus, minus, times = add, sub, mul
    trace = np.full((C,L,F), POISON, dtype='<u4')
    final = np.zeros((C,6), dtype='<u4')
    for case in range(C):
        naive = ks = kc = ns = nc = 0
        for term in range(int(lengths[case])):
            product = times(int(a[case,term]), int(b[case,term]))
            naive = plus(naive,product)
            adjusted = minus(product,kc); kt = plus(ks,adjusted)
            kc = minus(minus(kt,ks),adjusted); ks = kt
            branch = int((ns & MASK) >= (product & MASK))
            nt = plus(ns,product)
            delta = plus(minus(ns,nt),product) if branch else plus(minus(product,nt),ns)
            nc = plus(nc,delta); ns = nt
            trace[case,term] = [product,naive,ks,kc,ns,nc,branch]
        final[case] = [naive,ks,kc,ns,nc,plus(ns,nc)]
    return dict(trace_bits=trace,final_bits=final)


def write_json(path, value):
    with path.open('x', encoding='utf8', newline='\n') as stream:
        json.dump(value,stream,indent=2,sort_keys=True,allow_nan=False); stream.write('\n')


def write_npz(path, arrays):
    with path.open('xb') as stream:
        with zipfile.ZipFile(stream,'w',compression=zipfile.ZIP_DEFLATED) as zipped:
            for name,value in sorted(arrays.items()):
                buffer=io.BytesIO(); np.save(buffer,value,allow_pickle=False)
                info=zipfile.ZipInfo(name+'.npy',date_time=(1980,1,1,0,0,0)); info.compress_type=zipfile.ZIP_DEFLATED
                zipped.writestr(info,buffer.getvalue())


def make_inputs():
    source={}
    for name,(relative,pin) in PINS.items():
        raw=read(CPU/relative); need(identity(raw)['sha256']==pin,'Pinned source '+name); source[name]=raw
    with np.load(io.BytesIO(source['permutation']),allow_pickle=False) as data:
        p=data['new_to_old'].copy(); inverse=data['old_to_new'].copy()
    need(p.shape==inverse.shape==(3000,) and np.array_equal(np.sort(p),np.arange(3000))
         and np.array_equal(inverse[p],np.arange(3000)),'Exact permutation')
    h=sparse.load_npz(io.BytesIO(source['h32'])); h=h[p,:][:,p].tocsr(); h.sort_indices()
    need(h.dtype==np.dtype('f4') and h.has_canonical_format and h.nnz==1259670,'Represented matrix')
    with np.load(io.BytesIO(source['vectors']),allow_pickle=False) as data:
        q=data['last_q'].copy()
        need(np.array_equal(q.view('u4'),data['checkpoint_q_after'][-1].view('u4')),'Exact final checkpoint q55')
    need(q.shape==(3000,) and q.dtype==np.dtype('f4'),'q55 ABI')
    a=np.zeros((C,L),dtype='<u4'); b=np.zeros_like(a); lengths=np.zeros(C,dtype='<u4'); cases=[]
    one=0x3f800000; large=0x4c000000
    fixed=[('positive_cancellation',[large,one,large|SIGN],[one]*3),
           ('negative_cancellation',[large|SIGN,one|SIGN,large],[one]*3),
           ('changed_operand_dominance',[one,large,large|SIGN],[one]*3),
           ('separate_multiplication_and_fusion',[0xbf800000,0x3f800001,0x3eaaaaab,0x40490fdb],
            [one,0x3f7ffffe,0x3eaaaaab,0xbeaaaaab]),
           ('signed_zero',[0,SIGN,SIGN,0],[one,one,one|SIGN,one|SIGN]),
           ('empty_reset',[],[])]
    for i,(name,av,bv) in enumerate(fixed):
        lengths[i]=len(av); a[i,:len(av)]=av; b[i,:len(bv)]=bv
        cases.append(dict(index=i,name=name,length=len(av),kind='synthetic_fixed_bits'))
    for i,(row,block) in enumerate(((0,0),(1499,20)),6):
        begin,end=int(h.indptr[row]),int(h.indptr[row+1]); cols=h.indices[begin:end]
        mask=(cols//75)==block; selected=cols[mask]; av=h.data[begin:end][mask].copy().view('u4'); bv=q[selected].copy().view('u4')
        need(0<len(av)<=L,'Fixed real sample size')
        lengths[i]=len(av); a[i,:len(av)]=av; b[i,:len(av)]=bv
        cases.append(dict(index=i,name=f'q55_row{row}_block{block}',kind='represented_real_terms',length=len(av),
                          permuted_row=row,column_block=block,permuted_columns=selected.tolist()))
    for word in np.r_[a.ravel(),b.ravel()]: regular(word)
    return dict(input_a_bits=a,input_b_bits=b,input_lengths=lengths),cases,{k:identity(v) for k,v in source.items()}


def prepare(output):
    output=Path(output).resolve(); need(output.is_relative_to(HERE) and output!=HERE and not output.exists(),'Fresh owned fixture')
    arrays,cases,sources=make_inputs()
    expected=evaluate(arrays['input_a_bits'],arrays['input_b_bits'],arrays['input_lengths'])
    check=evaluate(arrays['input_a_bits'],arrays['input_b_bits'],arrays['input_lengths'],numpy=True)
    need(all(np.array_equal(expected[k],check[k]) for k in expected),'Independent NumPy32 primitive crosscheck')
    branches=expected['trace_bits'][:,:,6]; need(set(branches[branches!=POISON].tolist())=={0,1},'Both Neumaier branches')
    need(expected['trace_bits'][3,1,0]==0x3f800000 and expected['trace_bits'][3,1,1]==0,'Separate product rounding discriminator')
    output.mkdir(exist_ok=False)
    write_npz(output/'native-inputs.npz',arrays); write_npz(output/'reference.npz',expected)
    native=dict(schema='qeq-compensated-arithmetic-input-v1',status='PASS_FROZEN_INPUTS_ONLY',
        cases=C,capacity=L,trace_fields=TRACE_FIELDS,final_fields=FINAL_FIELDS,padding_sentinel=POISON,
        repetitions=2,completed_terms=int(arrays['input_lengths'].sum()),case_definitions=cases,source_identities=sources,
        input_archive=dict(path='native-inputs.npz',**identity(read(output/'native-inputs.npz'))),
        array_identities={k:dict(shape=list(v.shape),dtype=v.dtype.str,raw_sha256=identity(v.tobytes())['sha256']) for k,v in arrays.items()},
        expected_outputs_in_archive=False,native_execution=False)
    write_json(output/'native-manifest.json',native)
    result=dict(status='PASS_LOCAL_EXACT_BINARY32_REFERENCE',native_manifest=identity(read(output/'native-manifest.json')),
        reference_archive=identity(read(output/'reference.npz')),source_identities=sources,
        producer=identity(read(Path(__file__))),protocol=identity(read(HERE/'PROTOCOL.md')),
        numpy32_crosscheck_exact=True,all_expected_intermediates_normal_or_zero=True,native_execution=False,
        solver_qualified=False,spmv_qualified=False,performance_claimed=False)
    write_json(output/'manifest.json',result)
    print(json.dumps(result,indent=2))
    return result


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    prepare(parser.parse_args().output)
