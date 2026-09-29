"""Independent full-source binary ABI/oracle audit, exact integer FP32 rounding."""
from pathlib import Path
from fractions import Fraction
import hashlib
import json
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;WORKSPACE=HERE.parents[2]
SOURCE=WORKSPACE/'water3000_source_qualification_20260909/v1/validation-v1/source_hessian_csr.npz'
QUAL=SOURCE.parent/'validation.json'
MANIFEST=ROOT/'host/evidence-v1/manifest.json';BUNDLE=MANIFEST.parent/'arrays.npz'
FIELDS=('local_history','remote_history','combined_history','csr_order_history')
DEN=1<<298

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda:handle.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
def require(ok,message):
    if not ok:raise ValueError(message)
def decode(word):
    word=int(word);e=(word>>23)&255;m=word&0x7fffff
    if e==255:raise ValueError('Nonfinite FP32')
    shift=-149 if e==0 else e-150
    if e:m|=1<<23
    return (-m if word>>31 else m),shift
def rounded(n,shift):
    if n==0:return 0
    sign=0x80000000 if n<0 else 0;n=abs(n)
    top=n.bit_length()-1;exponent=top+shift
    if not -126<=exponent<=127:raise ValueError('Arithmetic outside normal-or-zero FP32 domain')
    remove=top-23
    if remove>0:
        m=n>>remove;remainder=n-(m<<remove);half=1<<(remove-1)
        if remainder>half or (remainder==half and m&1):m+=1
    else:m=n<<(-remove)
    if m==1<<24:m>>=1;exponent+=1
    if exponent>127:raise ValueError('FP32 overflow')
    return sign|((exponent+127)<<23)|(m-(1<<23))
def add(a,b):
    ma,ea=decode(a);mb,eb=decode(b);base=min(ea,eb)
    return rounded((ma<<(ea-base))+(mb<<(eb-base)),base)
def phase(s,d):
    bit=((s^d)&-(s^d)).bit_length()-1
    require(bit>=0,'Self edge')
    return 2*bit+((s>>bit)&1)
def packed(values,capacity):
    lanes=list(values)+[65535]*(capacity-len(values))
    if len(lanes)%2:lanes.append(65535)
    return np.asarray([lanes[i]|(lanes[i+1]<<16) for i in range(0,len(lanes),2)],dtype=np.uint32)
def bitmap(n,capacity):
    result=np.zeros((capacity+31)//32,dtype=np.uint32)
    for i in range(n):result[i//32]|=np.uint32(1<<(i%32))
    return result

out=HERE/'bundle-evidence-v1';out.mkdir(exist_ok=False)
record={'status':'FAIL','scope':'Independent local source/packed ABI/integer-exact FP32 oracle audit; no SDK or remote execution.'}
try:
    require(digest(MANIFEST)=='21e83d5dc6ca68521aa9a426ab374d3a2a24cdca48aba37a109c16a1e0132a2c','Manifest identity')
    meta=json.loads(MANIFEST.read_bytes())
    require(digest(BUNDLE)=='33b104fa435d8c75d1be2eefd0adda7bb722a86aab8e8a5d5139fa990c5c39a9' and BUNDLE.stat().st_size==8689570,'Bundle identity')
    require(digest(SOURCE)==meta['source']['source_matrix_sha256'],'Source identity')
    require(digest(QUAL)==meta['source']['qualification_sha256'],'Source qualification identity')
    require(meta['source']['selected_original_rows']=='all0..2999' and meta['source']['ownership']=='identity contiguous3rows','Full source selection')
    with np.load(BUNDLE,allow_pickle=False) as z:arrays={k:z[k].copy() for k in z.files}
    require(set(arrays)==set(meta['arrays']),'Bundle keys')
    for key,value in arrays.items():
        desc=meta['arrays'][key]
        require(list(value.shape)==desc['shape'] and value.dtype==np.dtype(desc['dtype']) and value.nbytes==desc['raw_bytes'],'Array schema:'+key)
    a=sparse.load_npz(SOURCE)
    require(a.shape==(3000,3000) and a.nnz==1259866 and a.has_canonical_format,'Full canonical CSR')
    coefficients=a.data.astype(np.float32);cbits=coefficients.view(np.uint32)
    # Independently verify every source-double -> binary32 quantization.
    for doublebits,singlebits in zip(a.data.view(np.uint64),cbits):
        w=int(doublebits);e=(w>>52)&2047;m=w&((1<<52)-1)
        if e:m|=1<<52
        require(rounded(-m if w>>63 else m,-1074 if e==0 else e-1075)==int(singlebits),'Coefficient quantization')
    vectors=np.asarray([[1+g/256,(-1)**g*(2+((37*g)%257)/128)] for g in range(3000)],dtype=np.float32)
    bits=vectors.view(np.uint32)
    for rhs,key in enumerate(('global_rhs_s_bits','global_rhs_t_bits')):
        require(np.array_equal(arrays[key],bits[:,rhs]),'Fixed full vector')
    vx=[[decode(int(bits[g,rhs])) for rhs in range(2)] for g in range(3000)]
    halos=[];incoming=[];outgoing=[{} for _ in range(1000)]
    for dest in range(1000):
        used=set(map(int,a.indices[a.indptr[3*dest]:a.indptr[3*dest+3]]))
        halo=sorted(used-set(range(3*dest,3*dest+3)));halos.append(halo)
        sources=sorted({g//3 for g in halo});incoming.append(sources)
        for index,g in enumerate(halo):outgoing[g//3].setdefault(dest,[]).append((g%3,index+3))
    counts=[(int(a.indptr[3*i+3]-a.indptr[3*i]),len(halos[i]),len(outgoing[i]),
             sum(map(len,outgoing[i].values())),len(incoming[i])) for i in range(1000)]
    caps={name:max(c[j] for c in counts) for j,name in enumerate(('K_MAX','H_MAX','SEND_GROUP_MAX','SEND_ENTRY_MAX','RECV_GROUP_MAX'))}
    require(caps==meta['capacities'],'Full joint capacities')
    expected={name:np.zeros((1000,extent),dtype=np.uint32) for name,(extent,kind) in meta['d2h_spec'].items()}
    expected['staged_bits'][:]=0xdeadbeef
    expected['config_result'][:]=np.asarray([1000,0,0],dtype=np.float32).view(np.uint32)
    expected['final_collective'][:]=np.asarray([1000,20000,0],dtype=np.float32).view(np.uint32)
    scalar_checks=0;packet_hist=[0,0,0];phase_hist=[0]*20
    for owner in range(1000):
        n,h,sg,se,rg=counts[owner];own=list(range(3*owner,3*owner+3));cols=own+halos[owner]
        remap={g:i for i,g in enumerate(cols)}
        begin,end=int(a.indptr[3*owner]),int(a.indptr[3*owner+3])
        rowptr=(a.indptr[3*owner:3*owner+4]-begin).astype(np.uint32)
        slots=[remap[int(g)] for g in a.indices[begin:end]]
        peers=sorted(outgoing[owner],key=lambda d:(phase(owner,d),d));entries=[];sendptr=[0]
        for dest in peers:
            group=outgoing[owner][dest];packet_hist[len(group)-1]+=1;phase_hist[phase(owner,dest)]+=1
            entries.extend(local|(target<<16) for local,target in group);sendptr.append(len(entries))
        sendphases=[sum(phase(owner,d)<p for d in peers) for p in range(21)]
        recvprefix=[0]
        for src in incoming[owner]:recvprefix.append(recvprefix[-1]+sum(g//3==src for g in halos[owner]))
        recvphases=[sum(phase(src,owner)==p for src in incoming[owner]) for p in range(20)]
        inp={'config':counts[owner],'epoch':[1],'owned_bits':bits[own].ravel(),'csr_rowptr':rowptr,
             'csr_value_bits':np.pad(cbits[begin:end],(0,1324-n)),
             'csr_slot_packed':packed(slots,1324),'send_peer_packed':packed(peers,454),
             'send_group_ptr':sendptr+[0]*(455-len(sendptr)),'send_entry':entries+[0xffffffff]*(586-len(entries)),
             'send_phase_ptr':sendphases,'recv_group_owner_packed':packed(incoming[owner],454),
             'recv_group_start_packed':packed(recvprefix,455),'recv_phase_batches':recvphases}
        for key,value in inp.items():require(np.array_equal(arrays['input_'+key][owner],np.asarray(value,dtype=np.uint32)),'Full packed ABI:'+key+':'+str(owner))
        expected['staged_bits'][owner,:2*len(cols)]=bits[cols].ravel()
        expected['halo_seen'][owner]=bitmap(h,1101);expected['recv_group_seen'][owner]=bitmap(rg,454)
        expected['status'][owner]=[1,1,20,sg,rg,se,h,0]
        for p in range(20):
            ns,nr=sendphases[p+1]-sendphases[p],recvphases[p];require(not(ns and nr),'Mixed role')
            expected['phase_counters'][owner,4*p:4*p+4]=[1 if ns else 2 if nr else 0,ns,nr,nr]
        for row in range(3):
            start,stop=int(a.indptr[3*owner+row]),int(a.indptr[3*owner+row+1])
            data=[(int(a.indices[j]),decode(cbits[j])) for j in range(start,stop)]
            nlocal=sum(g in own for g,c in data);nremote=len(data)-nlocal
            expected['spmv_counts'][owner]+=np.asarray([nlocal,nremote,len(data)],dtype=np.uint32)
            for rhs in range(2):
                local=remote=full=0;real_local=real_remote=scale_local=scale_remote=0
                for g,(mc,ec) in data:
                    mx,ex=vx[g][rhs];m=mc*mx;e=ec+ex;product=rounded(m,e)
                    exact=m<<(e+298)
                    full=add(full,product)
                    if g in own:
                        local=add(local,product);real_local+=exact;scale_local+=abs(exact)
                    else:
                        remote=add(remote,product);real_remote+=exact;scale_remote+=abs(exact)
                values=(local,remote,add(local,remote),full)
                reals=(real_local,real_remote,real_local+real_remote,real_local+real_remote)
                scales=(scale_local,scale_remote,scale_local+scale_remote,scale_local+scale_remote)
                lengths=(nlocal,nremote,len(data),len(data))
                for name,value,integer,scale,m in zip(FIELDS,values,reals,scales,lengths):
                    at=row*2+rhs;expected[name][owner,at]=value
                    real=Fraction(integer,DEN);scale_exact=Fraction(scale,DEN);ref=float(real)
                    referr=abs(Fraction.from_float(ref)-real);k=2*m+(name=='combined_history')
                    bound_exact=Fraction(k,2**24-k)*scale_exact+referr
                    bound=float(arrays['bound64_'+name][owner,at])
                    require(float(arrays['reference64_'+name][owner,at])==ref,'Full exact FP64 reference')
                    require(float(arrays['scale64_'+name][owner,at])==float(scale_exact),'Full exact scale')
                    require(float(arrays['reference_rounding64_'+name][owner,at])==float(referr),'Full FP64 rounding error')
                    require(Fraction.from_float(bound)>=bound_exact and bound<=(0.0 if not bound_exact else float(np.nextafter(float(bound_exact),np.inf))),'Full exact absolute bound')
                    scalar_checks+=1
        if (owner+1)%200==0:print('Independent owners checked:',owner+1,flush=True)
    for name,values in expected.items():require(np.array_equal(values,arrays['expected_'+name]),'Full independent output:'+name)
    require(packet_hist==meta['packet_coverage']['entry_count_histogram'] and phase_hist==meta['packet_coverage']['phase_batch_counts'],'Packet coverage')
    with (out/'independent_expected.npz').open('xb') as handle:np.savez_compressed(handle,**expected)
    record.update(status='PASS_INDEPENDENT_FULL_WATER_BUNDLE',manifest_sha256=digest(MANIFEST),bundle_sha256=digest(BUNDLE),
                  source_sha256=digest(SOURCE),review_script_sha256=digest(Path(__file__)),
                  independent_expected_sha256=digest(out/'independent_expected.npz'),
                  owners_checked=1000,source_nnz=a.nnz,numerical_scalars_checked=scalar_checks,capacities=caps,
                  packed_inputs_checked=13000,output_arrays_checked=len(expected),output_words=sum(v.size for v in expected.values()),
                  input_array_bytes_per_pe=4*sum(meta['h2d_extents'].values()),
                  output_array_bytes_per_pe=4*sum(v[0] for v in meta['d2h_spec'].values()),
                  peer_batches=sum(packet_hist),paired_entries=sum((i+1)*v for i,v in enumerate(packet_hist)),
                  packet_histogram=packet_hist,phase_batches=phase_hist,
                  split_vs_ordered_differences=int(np.count_nonzero(expected['combined_history']!=expected['csr_order_history'])))
except Exception as error:record['error']=repr(error)
with (out/'result.json').open('x',encoding='utf8') as handle:json.dump(record,handle,indent=2,allow_nan=False)
print(json.dumps(record,indent=2))
raise SystemExit(0 if record['status'].startswith('PASS') else 1)
