"""Source-informed, owner-first host arithmetic model; no native schedule prediction."""
import hashlib
import importlib.util
from pathlib import Path
import sys
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
PRIMITIVE_PATH=HERE.parent/'parallel_checkpoint_screen_v1/compensation_local_v1/model.py'
PRIMITIVE_SHA='a9b31fa9d2e4d6a6b78ec3c7f3da6e6f5bc9ffb1845e2a10a64616be01322612'
ARMS=('naive','neumaier')
INTERLEAVES=('east_then_west','west_then_east')

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def primitives():
    raw=PRIMITIVE_PATH.read_bytes();need(hashlib.sha256(raw).hexdigest()==PRIMITIVE_SHA,'Pinned FP32 primitives')
    spec=importlib.util.spec_from_file_location('owner_first_fp32_primitives',PRIMITIVE_PATH)
    value=importlib.util.module_from_spec(spec);exec(compile(raw,str(PRIMITIVE_PATH),'exec'),value.__dict__);return value

P=primitives()

def owner_sequence(owner,width,interleave):
    """Origins, not travel directions: east origins arrive on the west-bound train."""
    need(type(owner) is int and type(width) is int and 0<=owner<width,'Valid owning column')
    need(interleave in INTERLEAVES,'Exactly two fixed train-preserving interleaves')
    east=list(range(owner+1,width));west=list(range(owner-1,-1,-1))
    return [owner]+(east+west if interleave=='east_then_west' else west+east)

def local_partials(h,q,arm,width=40,band=75,row_band=120,chunk=3):
    """Own chunk uses the north branch in every case; both arms use identical terms."""
    need(arm in ARMS,'Frozen arithmetic arm');P.validate_matrix(h,q,width,band)
    need(type(row_band) is int and type(chunk) is int and row_band>0 and chunk>0
        and h.shape[0]%row_band==0 and (h.shape[0]//row_band)*chunk==band
        and width*chunk==row_band,'Complete source ownership geometry')
    n=h.shape[0];lengths=np.diff(h.indptr);products=P.mul(h.data,q[h.indices])
    sums={name:np.zeros((n,width),dtype='f4') for name in ('north','south')}
    corrections={name:np.zeros((n,width),dtype='f4') for name in ('north','south')}
    counts={name:np.zeros((n,width),dtype='i4') for name in ('north','south')}
    for direction in ('north','south'):
        for slot in range(int(lengths.max(initial=0))):
            rows=np.flatnonzero(lengths>slot)
            at=h.indptr[rows+1]-1-slot if direction=='north' else h.indptr[rows]+slot
            columns=h.indices[at];north=columns%band >= (rows//row_band)*chunk
            selected=north if direction=='north' else ~north
            rows=rows[selected];at=at[selected];blocks=columns[selected]//band;index=(rows,blocks)
            sums[direction][index],corrections[direction][index]=P.update(sums[direction][index],corrections[direction][index],products[at],arm)
            counts[direction][index]+=1
    expected=np.zeros((n,width),dtype='i4');rows=np.repeat(np.arange(n),lengths)
    np.add.at(expected,(rows,h.indices//band),1)
    need(np.array_equal(counts['north']+counts['south'],expected) and int(expected.sum())==h.nnz,'Every coefficient occurs once')
    if arm=='naive':
        # Ordinary start_reduce has exactly one north+south addition.
        partials=P.add(sums['north'],sums['south'])
    else:
        merged=np.zeros((n,width),dtype='f4');correction=np.zeros_like(merged)
        for value in (sums['north'],corrections['north'],sums['south'],corrections['south']):
            merged,correction=P.update(merged,correction,value,'neumaier')
        partials=P.finish(merged,correction,'neumaier')
    need(np.all(partials[expected==0]==np.float32(0)),'Empty row blocks have no transmitted row')
    return partials,counts,dict(sN=sums['north'],cN=corrections['north'],sS=sums['south'],cS=corrections['south'])

def owner_merge(partials,present,arm,interleave,row_band=120,chunk=3):
    P.regular(partials);need(arm in ARMS and interleave in INTERLEAVES,'Frozen owner arithmetic and interleave')
    need(partials.ndim==2 and present.dtype==np.bool_ and present.shape==partials.shape,'Explicit sparse row-block presence')
    n,width=partials.shape
    need(type(row_band) is int and type(chunk) is int and row_band>0 and chunk>0
        and width*chunk==row_band and n%row_band==0,'Complete output ownership')
    rows=np.arange(n);owners=(rows%row_band)//chunk
    sequence=np.asarray([owner_sequence(owner,width,interleave) for owner in range(width)],dtype=np.int64)
    sums=np.zeros(n,dtype='f4');correction=np.zeros_like(sums);consumed=np.zeros(n,dtype='i4')
    for slot in range(width):
        blocks=sequence[owners,slot];selected=present[rows,blocks];rr=rows[selected];bb=blocks[selected]
        # Source sends only rows present in a block, even when the computed partial is zero.
        sums[rr],correction[rr]=P.update(sums[rr],correction[rr],partials[rr,bb],arm)
        consumed[rr]+=1
    need(np.array_equal(consumed,np.count_nonzero(present,axis=1)),'Each present partial consumed once')
    return P.finish(sums,correction,arm),consumed

def modeled_spmv(h,q,arm,interleave,width=40,band=75,row_band=120,chunk=3):
    partials,counts,states=local_partials(h,q,arm,width,band,row_band,chunk)
    present=(counts['north']+counts['south'])>0
    answer,consumed=owner_merge(partials,present,arm,interleave,row_band,chunk)
    return answer,counts,dict(states,owner_partials_consumed=consumed)
