"""One offline full-source pairedSpMV bundle; no SDK, remote or solver calls."""
from pathlib import Path
import hashlib
import importlib.util
import json
import time
import numpy as np
from scipy import sparse
from preflight_metadata import array_extents

HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[2]
SOURCE=WORKSPACE/'water3000_source_qualification_20260909/v1/validation-v1'
COUNTS=WORKSPACE/'water3000_memory_feasibility_20260909/v1/counts-v1/counts.json'
MATRIX_SHA='7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'
VALIDATION_SHA='2e893325ccb3611aa297d93c2054667b231277b707056bcd779e9a897b30da97'
COUNTS_SHA='3261b9aafa9ebde226944be935770d947f9e7a12bedf150470b9ee19064760f1'
P=1000;N=3000;F=20;POISON=0xdeadbeef
CAPS={'K_MAX':1324,'H_MAX':1101,'SEND_GROUP_MAX':454,'SEND_ENTRY_MAX':586,'RECV_GROUP_MAX':454}


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1048576),b''):h.update(block)
    return h.hexdigest()


def require(ok,message):
    if not ok:raise ValueError(message)


def phase(s,d):
    require(s!=d,'selfpeer');xor=s^d;bit=(xor&-xor).bit_length()-1
    return 2*bit+((s>>bit)&1)


def packed16(values,capacity):
    v=np.asarray(values,dtype=np.int64)
    require(v.ndim==1 and len(v)<=capacity and np.all((v>=0)&(v<=65535)),'packed-u16range')
    lanes=np.full(2*((capacity+1)//2),65535,dtype=np.uint32);lanes[:len(v)]=v
    return lanes[::2]|(lanes[1::2]<<np.uint32(16))


def bitmap(count,capacity):
    return np.asarray([(1<<max(0,min(32,count-32*i)))-1 for i in range((capacity+31)//32)],dtype=np.uint32)


def main():
    output=HERE/'evidence-v1';output.mkdir(exist_ok=False)
    began=time.perf_counter()
    result={'schema':'full-water-paired-spmv-binary-v1','status':'FAIL','generator_sha256':sha(Path(__file__)),
            'geometry':{'width':40,'height':25,'owners':P,'rows_per_pe':3,'phases':F,'epoch':1},'capacities':CAPS}
    try:
        paths={'source_matrix':SOURCE/'source_hessian_csr.npz','source_qualification':SOURCE/'validation.json','saved_counts':COUNTS}
        before={k:sha(v) for k,v in paths.items()}
        require(before=={'source_matrix':MATRIX_SHA,'source_qualification':VALIDATION_SHA,'saved_counts':COUNTS_SHA},'frozen source identity')
        validation=json.loads(paths['source_qualification'].read_bytes())
        require(validation['status']=='PASS_SOURCE_FRAME' and not validation['failed_gates'],'source qualification')
        counted=next(r for r in json.loads(COUNTS.read_bytes())['records'] if r['name']=='identity_r3')
        source=sparse.load_npz(paths['source_matrix'])
        require(source.shape==(N,N) and source.nnz==1259866 and source.has_canonical_format,'source CSR shape/structure')
        a=source.astype(np.float32);require(np.isfinite(a.data).all() and np.all(a.data!=0),'FP32 coefficients domain/no dropping')
        helper_path=WORKSPACE/'overnight_research_20260910/generic_spmv_v1/host/build_fixture.py'
        spec=importlib.util.spec_from_file_location('sealed_generic_numerical_helper',helper_path)
        helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
        result['numerical_helper_sha256']=sha(helper_path)
        h2d,extents=array_extents(CAPS,F)
        float_fields=set(helper.FIELDS)|{'config_result','final_collective'}
        d2h={name:[extent,'f4' if name in float_fields else 'u4'] for name,extent in extents.items()}
        arrays={'input_'+name:np.zeros((P,extent),dtype=np.uint32) for name,extent in h2d.items()}
        arrays.update({'expected_'+name:np.zeros((P,extent),dtype=np.uint32) for name,extent in extents.items()})
        for field in helper.FIELDS:
            for prefix in ('reference64_','bound64_','scale64_','reference_rounding64_'):
                arrays[prefix+field]=np.zeros((P,6),dtype=np.float64)
        ids=np.arange(N,dtype=np.int64)
        s=np.asarray(1+ids/256,dtype=np.float32).view(np.uint32)
        t=np.asarray(np.where(ids%2==0,1,-1)*(2+((37*ids)%257)/128),dtype=np.float32).view(np.uint32)
        arrays['global_rhs_s_bits']=s;arrays['global_rhs_t_bits']=t
        # Canonical per-owner halo intervals and reciprocal peer subscriptions.
        halos=[];recv_owners=[];recv_starts=[];send=[{} for _ in range(P)]
        for owner in range(P):
            start,end=a.indptr[3*owner],a.indptr[3*owner+3];columns=a.indices[start:end]
            halo=np.unique(columns[columns//3!=owner]);halos.append(halo)
            sources,counts=np.unique(halo//3,return_counts=True)
            starts=np.concatenate(([0],np.cumsum(counts)));recv_owners.append(sources);recv_starts.append(starts)
            for index,source_owner in enumerate(sources):
                left,right=starts[index:index+2]
                require(1<=right-left<=3,'receive peer batch bound')
                send[int(source_owner)][owner]=[(int(halo[j]%3),int(3+j)) for j in range(left,right)]
        total_peer_batches=0;total_entries=0;phase_batches=np.zeros(F,dtype=np.int64);packet_counts=np.zeros(3,dtype=np.int64)
        observed={name:0 for name in CAPS};reference_time=0.0
        for owner in range(P):
            owned=np.arange(3*owner,3*owner+3);halo=halos[owner];h=len(halo)
            begin,end=a.indptr[3*owner],a.indptr[3*owner+3];nnz=int(end-begin)
            columns=np.concatenate((owned,halo));lookup={int(word):slot for slot,word in enumerate(columns)}
            slots=np.asarray([lookup[int(c)] for c in a.indices[begin:end]],dtype=np.int64)
            ptr=(a.indptr[3*owner:3*owner+4]-begin).astype(np.uint32)
            peers=sorted(send[owner],key=lambda dest:(phase(owner,dest),dest));entries=[];send_ptr=[0]
            for peer in peers:
                group=sorted(send[owner][peer]);require(all(group[j][1]+1==group[j+1][1] and group[j][0]<group[j+1][0] for j in range(len(group)-1)),'send interval order')
                entries.extend([(target<<16)|local for local,target in group]);send_ptr.append(len(entries))
                packet_counts[len(group)-1]+=1;phase_batches[phase(owner,peer)]+=1
            o=len(peers);d=len(entries);i=len(recv_owners[owner]);total_peer_batches+=o;total_entries+=d
            for key,value in [('K_MAX',nnz),('H_MAX',h),('SEND_GROUP_MAX',o),('SEND_ENTRY_MAX',d),('RECV_GROUP_MAX',i)]:observed[key]=max(observed[key],value)
            saved=counted['per_owner'][owner]
            require((nnz,h,o,d,i)==tuple(saved[k] for k in ('total_nnz','halo_inputs','outbound_peers','outbound_deliveries','source_peers')),'saved-count reconciliation')
            def put(name,value):arrays['input_'+name][owner,:len(value)]=value
            put('config',[nnz,h,o,d,i]);put('epoch',[1]);put('owned_bits',np.column_stack((s[owned],t[owned])).ravel())
            put('csr_value_bits',a.data[begin:end].view(np.uint32));put('csr_slot_packed',packed16(slots,CAPS['K_MAX']));put('csr_rowptr',ptr)
            put('send_peer_packed',packed16(peers,CAPS['SEND_GROUP_MAX']));put('send_group_ptr',send_ptr)
            arrays['input_send_entry'][owner]=0xffffffff;put('send_entry',entries)
            send_phase=[sum(phase(owner,p)<q for p in peers) for q in range(F)]+[o]
            recv_phase=[sum(phase(int(source_owner),owner)==q for source_owner in recv_owners[owner]) for q in range(F)]
            put('send_phase_ptr',send_phase);put('recv_phase_batches',recv_phase)
            put('recv_group_owner_packed',packed16(recv_owners[owner],CAPS['RECV_GROUP_MAX']))
            put('recv_group_start_packed',packed16(recv_starts[owner],CAPS['RECV_GROUP_MAX']+1))
            arrays['expected_staged_bits'][owner]=POISON
            arrays['expected_staged_bits'][owner,:2*len(columns)]=np.column_stack((s[columns],t[columns])).ravel()
            arrays['expected_halo_seen'][owner]=bitmap(h,CAPS['H_MAX'])
            arrays['expected_recv_group_seen'][owner]=bitmap(i,CAPS['RECV_GROUP_MAX'])
            arrays['expected_status'][owner]=[1,1,F,o,i,d,h,0]
            arrays['expected_config_result'][owner]=np.asarray([P,0,0],dtype=np.float32).view(np.uint32)
            arrays['expected_final_collective'][owner]=np.asarray([P,P*F,0],dtype=np.float32).view(np.uint32)
            for q in range(F):
                ns=send_phase[q+1]-send_phase[q];nr=recv_phase[q]
                require(not(ns and nr),'mixed source/sink phase')
                arrays['expected_phase_counters'][owner,4*q:4*q+4]=[1 if ns else 2 if nr else 0,ns,nr,nr]
            entry={'owner':owner,'owned_columns':owned.tolist(),'halo_columns':halo.tolist(),'csr_rowptr':ptr.tolist(),
                'csr_combined_slots':slots.tolist(),'csr_values_fp32_bits':a.data[begin:end].view(np.uint32).tolist()}
            start=time.perf_counter();ref=helper.numerical_reference(entry,s,t);reference_time+=time.perf_counter()-start
            arrays['expected_spmv_counts'][owner]=ref['counts']
            for field in helper.FIELDS:
                arrays['expected_'+field][owner]=ref['expected_bits'][field]
                for prefix,key in [('reference64_','fp64_reference'),('bound64_','absolute_error_bound'),('scale64_','scales_abs_product_sum'),('reference_rounding64_','fp64_reference_rounding_error')]:
                    arrays[prefix+field][owner]=ref[key][field]
            if (owner+1)%200==0:print('host owners complete',owner+1,flush=True)
        require(observed==CAPS and total_peer_batches==236136 and total_entries==548660,'frozen full-water totals')
        require(int(arrays['expected_spmv_counts'][:,2].sum())==a.nnz,'numerical entry conservation')
        for name,value in arrays.items():
            require(value.dtype in (np.dtype('uint32'),np.dtype('float64')) and np.isfinite(value).all(),'array type/finite')
        require({k:sha(v) for k,v in paths.items()}==before and sha(helper_path)==result['numerical_helper_sha256'],'input mutation')
        bundle=output/'arrays.npz'
        with bundle.open('xb') as stream:np.savez_compressed(stream,**arrays)
        result.update(status='PASS_OFFLINE_FULL_SOURCE_SPMV_FIXTURE',h2d_extents=h2d,d2h_spec=d2h,
            source={'source_matrix_sha256':MATRIX_SHA,'qualification_sha256':VALIDATION_SHA,'saved_counts_sha256':COUNTS_SHA,
                'source_matrix_path':str(paths['source_matrix']),'selected_original_rows':'all0..2999','ownership':'identity contiguous3rows',
                'source_nnz':a.nnz,'device_nnz':a.nnz,'fp32_quantization_max_abs':float(np.max(np.abs(source.data-a.data.astype(np.float64))))},
            input_definition={'s':'FP32(1+g/256)','t':'FP32((-1)^g*(2+((37*g)%257)/128))','g':'originalrow0..2999','epoch':1},
            packet_coverage={'peer_batches':total_peer_batches,'paired_entries':total_entries,'entry_count_histogram':packet_counts.tolist(),'phase_batch_counts':phase_batches.tolist()},
            numerical_contract={'reference':'exactrationalproducts of H32 andFP32input, correctlyroundedFP64sum',
                'rounding':'binary32RNE separateproduct/add; localremoteCSRsubsetorder; combinedFP32sum; csr_orderoriginalorder',
                'bound':'gamma_(2m)*sum|a*x| +exactFP64reference roundingerror, upwardFP64;combinedgamma_(2m+1)',
                'domain':'allactivecoefficients,inputs,products,partialsums,combinedsums finite normal-or-zero',
                'acceptance':'matchingFP32bits AND declaredabsoluteFP64bound, noadaptiveposthoctolerance'},
            arrays_file='arrays.npz',arrays_sha256=sha(bundle),arrays_bytes=bundle.stat().st_size,
            arrays={name:{'shape':list(value.shape),'dtype':str(value.dtype),'raw_bytes':value.nbytes} for name,value in arrays.items()},
            construction_host_seconds=time.perf_counter()-began,numerical_reference_host_seconds=reference_time,
            source_inputs_unchanged=True,
            claims_boundary=['Offline full-sourcepairedSpMV fixture only; no SDK/remote/device execution.',
                'H32is one-timeFP32quantization ofqualifiedsourceH64; SpMVreference isnotQEqcharge/chemicalaccuracy/PCGconvergence.',
                'Binaryfixture omitsownerJSON; independentreviewmustreconstruct fullsourceownership,CSRremap,groupsandreferences.',
                'Fullwaterremoteexecution remainsgated onpriorgenericcorrectness,compiledmemoryandexplicitrootgo.'])
    except Exception as error:result['error']=f'{type(error).__name__}: {error}'
    with (output/'manifest.json').open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps({k:result.get(k) for k in ('status','arrays_sha256','arrays_bytes','construction_host_seconds','numerical_reference_host_seconds','error')},indent=2),flush=True)
    return 0 if result['status'].startswith('PASS') else 1


if __name__=='__main__':raise SystemExit(main())
