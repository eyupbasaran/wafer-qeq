"""Independent source reconstruction, packed ABI and exact rounding oracle."""
from pathlib import Path
from fractions import Fraction
import hashlib
import importlib.util
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[2]
OLD=WORKSPACE/'halo_transport_prototype_20260909/paired_spmv_v1/review/test_actual_spmv_outputs.py'
spec=importlib.util.spec_from_file_location('prior_rational_rounding',OLD)
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
SOURCE=WORKSPACE/'water3000_source_qualification_20260909/v1/validation-v1/source_hessian_csr.npz'
SOURCE_SHA='7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'
FIELDS=old.FIELDS

def require(ok,text):
    if not ok:raise ValueError(text)

def phase(s,d):
    for bit in range(6):
        if (s>>bit)&1 != (d>>bit)&1:return bit*2+((s>>bit)&1)
    raise ValueError('self edge')

def packed(values,capacity):
    lanes=list(values)+[65535]*(capacity-len(values))
    if len(lanes)%2:lanes.append(65535)
    return [lanes[i]|(lanes[i+1]<<16) for i in range(0,len(lanes),2)]

def bitmap(n,capacity):
    values=[0]*((capacity+31)//32)
    for bit in range(n):values[bit//32]|=1<<(bit%32)
    return values

def build(fixture):
    require(hashlib.sha256(SOURCE.read_bytes()).hexdigest()==SOURCE_SHA,'Full source hash')
    require(fixture['source']['matrix_sha256']==SOURCE_SHA,'Fixture source hash')
    require(fixture['source']['selected_original_rows']==list(range(192)),'Frozen row selection')
    full=sparse.load_npz(SOURCE);a=full[:192,:192].tocsr()
    require(a.has_canonical_format and a.nnz==7180,'Source slice structure')
    coeff=a.data.astype(np.float32);coeffbits=coeff.view(np.uint32)
    for double,word in zip(a.data,coeffbits):
        require(old.round_bits(Fraction.from_float(float(double)))==int(word),'Coefficient quantization')
    vectors=np.asarray([[1+g/256,(-1)**g*(2+((37*g)%257)/128)] for g in range(192)],dtype=np.float32)
    bits=vectors.view(np.uint32)
    require(fixture['global_rhs_s_bits']==bits[:,0].tolist() and fixture['global_rhs_t_bits']==bits[:,1].tolist(),'Fixed vector values')
    halos=[];columns=[];groups=[];outgoing=[{} for _ in range(64)]
    for owner in range(64):
        own=list(range(3*owner,3*owner+3))
        used=set(map(int,a.indices[a.indptr[3*owner]:a.indptr[3*owner+3]]))
        halo=sorted(used-set(own));halos.append(halo);columns.append(own+halo)
        incoming=sorted({g//3 for g in halo});groups.append(incoming)
        for src in incoming:
            outgoing[src][owner]=[(g%3,3+i) for i,g in enumerate(halo) if g//3==src]
    counts=[dict(n=int(a.indptr[3*i+3]-a.indptr[3*i]),h=len(halos[i]),sg=len(outgoing[i]),
                 se=sum(map(len,outgoing[i].values())),rg=len(groups[i])) for i in range(64)]
    cap={'K_MAX':max(c['n'] for c in counts),'H_MAX':max(c['h'] for c in counts),
         'SEND_GROUP_MAX':max(c['sg'] for c in counts),'SEND_ENTRY_MAX':max(c['se'] for c in counts),
         'RECV_GROUP_MAX':max(c['rg'] for c in counts)}
    require(fixture['capacities']==cap,'Joint global capacities')
    raw={name:np.zeros((64,6),dtype=np.uint32) for name in FIELDS}
    raw.update(staged_bits=np.full((64,210),0xdeadbeef,dtype=np.uint32),halo_seen=np.zeros((64,4),dtype=np.uint32),
               recv_group_seen=np.zeros((64,2),dtype=np.uint32),phase_counters=np.zeros((64,48),dtype=np.uint32),
               status=np.zeros((64,8),dtype=np.uint32),error_history=np.zeros((64,8),dtype=np.uint32),
               spmv_counts=np.zeros((64,3),dtype=np.uint32),config_result=np.tile(np.array([64,0,0],dtype=np.float32),(64,1)),
               final_collective=np.tile(np.array([64,768,0],dtype=np.float32),(64,1)))
    all_inputs=[];checks=0
    for owner in range(64):
        c=counts[owner];saved=fixture['owners'][owner];own=list(range(3*owner,3*owner+3))
        start,end=int(a.indptr[3*owner]),int(a.indptr[3*owner+3])
        ptr=(a.indptr[3*owner:3*owner+4]-start).tolist()
        slots=[columns[owner].index(int(g)) for g in a.indices[start:end]]
        require(saved['owned_columns']==own and saved['halo_columns']==halos[owner],'Ownership/halo order')
        require(saved['csr_rowptr']==ptr and saved['csr_combined_slots']==slots and saved['csr_values_fp32_bits']==coeffbits[start:end].tolist(),'CSR source/remap')
        peers=sorted(outgoing[owner],key=lambda d:(phase(owner,d),d))
        entries=[];sendptr=[0]
        for destination in peers:
            for local,target in outgoing[owner][destination]:entries.append(local|(target<<16))
            sendptr.append(len(entries))
        phaseptr=[sum(phase(owner,d)<p for d in peers) for p in range(13)]
        recvprefix=[0]
        for src in groups[owner]:recvprefix.append(recvprefix[-1]+sum(g//3==src for g in halos[owner]))
        recvphase=[sum(phase(src,owner)==p for src in groups[owner]) for p in range(12)]
        inputs={'config':[c[k] for k in ('n','h','sg','se','rg')],'epoch':[1],'owned_bits':bits[own].ravel().tolist(),
                'csr_rowptr':ptr,'csr_value_bits':coeffbits[start:end].tolist()+[0]*(180-c['n']),
                'csr_slot_packed':packed(slots,180),'send_peer_packed':packed(peers,40),
                'send_group_ptr':sendptr+[0]*(41-len(sendptr)),'send_entry':entries+[0xffffffff]*(75-len(entries)),
                'send_phase_ptr':phaseptr,'recv_group_owner_packed':packed(groups[owner],40),
                'recv_group_start_packed':packed(recvprefix,41),'recv_phase_batches':recvphase}
        require(inputs==saved['device_arrays'],'Packed ABI including all padding: '+str(owner))
        all_inputs.append(inputs)
        raw['staged_bits'][owner,:2*len(columns[owner])]=bits[columns[owner]].ravel()
        raw['halo_seen'][owner]=bitmap(c['h'],102);raw['recv_group_seen'][owner]=bitmap(c['rg'],40)
        raw['status'][owner]=[1,1,12,c['sg'],c['rg'],c['se'],c['h'],0]
        for p in range(12):
            ns,nr=phaseptr[p+1]-phaseptr[p],recvphase[p]
            require(not(ns and nr),'Role disjointness')
            raw['phase_counters'][owner,p*4:p*4+4]=[1 if ns else 2 if nr else 0,ns,nr,nr]
        for row in range(3):
            indices=list(range(int(a.indptr[3*owner+row]),int(a.indptr[3*owner+row+1])))
            local=[i for i in indices if int(a.indices[i]) in own];remote=[i for i in indices if i not in local]
            raw['spmv_counts'][owner]+=np.asarray([len(local),len(remote),len(indices)],dtype=np.uint32)
            for rhs in range(2):
                products={i:old.decode(coeffbits[i])*old.decode(bits[a.indices[i],rhs]) for i in indices}
                rounded={i:old.round_bits(value) for i,value in products.items()}
                def dot(select):
                    acc=0
                    for i in select:acc=old.round_bits(old.decode(acc)+old.decode(rounded[i]))
                    return acc
                left,right=dot(local),dot(remote)
                values=(left,right,old.round_bits(old.decode(left)+old.decode(right)),dot(indices))
                subsets=(local,remote,indices,indices)
                for name,value,select in zip(FIELDS,values,subsets):
                    at=row*2+rhs;raw[name][owner,at]=value
                    real=sum((products[i] for i in select),Fraction(0));scale=sum((abs(products[i]) for i in select),Fraction(0))
                    ref=float(real);referror=abs(Fraction.from_float(ref)-real)
                    k=2*len(select)+(name=='combined_history');u=Fraction(1,2**24)
                    boundexact=k*u/(1-k*u)*scale+referror
                    f=fixture['spmv_reference']
                    require(f['expected_bits'][name][owner][at]==value,'Independent exact FP32 reference')
                    require(f['fp64_reference'][name][owner][at]==ref,'Independent FP64 reference')
                    bound=f['absolute_error_bound'][name][owner][at]
                    require(Fraction.from_float(bound)>=boundexact and bound<=(0.0 if not boundexact else float(np.nextafter(float(boundexact),np.inf))),'Independent exact bound')
                    checks+=1
    for name in FIELDS:raw[name]=raw[name].view(np.float32)
    return raw,all_inputs,{'numerical_scalars_checked':checks,'source_nnz':int(a.nnz),'capacities':cap,
                          'input_array_bytes_per_pe':4*sum(map(len,all_inputs[0].values())),
                          'output_array_bytes_per_pe':4*sum(a.shape[1] for a in raw.values()),
                          'output_words':sum(a.size for a in raw.values()),
                          'source_sha256':SOURCE_SHA}
