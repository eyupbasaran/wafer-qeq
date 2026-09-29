"""Authenticated192-row principal-CSR diagnostic, compact generic device ABI."""
from pathlib import Path
from fractions import Fraction
import hashlib
import json
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[2]
SOURCE=WORKSPACE/'water3000_source_qualification_20260909/v1/validation-v1'
MATRIX_SHA='7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'
VALIDATION_SHA='2e893325ccb3611aa297d93c2054667b231277b707056bcd779e9a897b30da97'
FIELDS=('local_history','remote_history','combined_history','csr_order_history')
POISON=0xdeadbeef
U=Fraction(1,2**24)


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok,message):
    if not ok:raise ValueError(message)


def phase(source,dest):
    require(source!=dest,'selfpeer')
    xor=source^dest;bit=(xor&-xor).bit_length()-1
    return 2*bit+((source>>bit)&1)


def pack16(values,capacity):
    require(type(capacity)is int and len(values)<=capacity,'packedcapacity')
    require(all(type(x)is int and 0<=x<=65535 for x in values),'u16range')
    lanes=values+[65535]*(2*((capacity+1)//2)-len(values))
    return [lanes[i]|(lanes[i+1]<<16) for i in range(0,len(lanes),2)]


def normal(x):return np.isfinite(x) and (x==0 or abs(x)>=np.finfo(np.float32).tiny)


def sum32(coefficients,values):
    acc=np.float32(0)
    for a,x in zip(coefficients,values):
        require(normal(a) and normal(x),'coefficient/inputarithmeticdomain')
        product=np.float32(a*x);acc=np.float32(acc+product)
        require(normal(product) and normal(acc),'intermediatearithmeticdomain')
    return acc


def rational_reference(coefficients,values,k):
    products=[Fraction(float(a))*Fraction(float(x)) for a,x in zip(coefficients,values)]
    exact=sum(products,Fraction());scale=sum(map(abs,products),Fraction());ref=float(exact)
    ref_error=abs(Fraction(ref)-exact);bound=(k*U/(1-k*U))*scale+ref_error
    upper=0.0 if bound==0 else float(np.nextafter(np.float64(float(bound)),np.inf))
    require(Fraction(upper)>=bound,'boundmustroundup')
    return ref,float(scale),upper,float(ref_error)


def numerical_reference(owner,global_s,global_t):
    coeff=np.asarray(owner['csr_values_fp32_bits'],dtype=np.uint32).view(np.float32)
    slots=np.asarray(owner['csr_combined_slots'],dtype=np.int64);ptr=owner['csr_rowptr']
    cols=owner['owned_columns']+owner['halo_columns']
    vectors=np.column_stack((global_s[cols],global_t[cols])).view(np.float32)
    result={name:{field:[] for field in FIELDS} for name in ('expected_bits','fp64_reference','absolute_error_bound','scales_abs_product_sum','fp64_reference_rounding_error')}
    local_count=0;remote_count=0
    for row in range(3):
        indices=np.arange(ptr[row],ptr[row+1]);local=indices[slots[indices]<3];remote=indices[slots[indices]>=3]
        local_count+=len(local);remote_count+=len(remote)
        for rhs in range(2):
            lv=sum32(coeff[local],vectors[slots[local],rhs]);rv=sum32(coeff[remote],vectors[slots[remote],rhs])
            combined=np.float32(lv+rv);require(normal(combined),'combineddomain')
            full=sum32(coeff[indices],vectors[slots[indices],rhs])
            values={'local_history':lv,'remote_history':rv,'combined_history':combined,'csr_order_history':full}
            for field in FIELDS:
                select=local if field=='local_history' else remote if field=='remote_history' else indices
                ref,scale,bound,rounding=rational_reference(coeff[select],vectors[slots[select],rhs],2*len(select)+(field=='combined_history'))
                value=values[field]
                require(abs(float(value)-ref)<=bound,'FP32oracleexceedsprospectivebound')
                result['expected_bits'][field].append(int(value.view(np.uint32)))
                result['fp64_reference'][field].append(ref);result['absolute_error_bound'][field].append(bound)
                result['scales_abs_product_sum'][field].append(scale);result['fp64_reference_rounding_error'][field].append(rounding)
    result['counts']=[local_count,remote_count,len(coeff)]
    return result


def build():
    paths={'matrix':SOURCE/'source_hessian_csr.npz','validation':SOURCE/'validation.json'}
    before={k:sha(p) for k,p in paths.items()}
    require(before=={'matrix':MATRIX_SHA,'validation':VALIDATION_SHA},'sealedsourcehash')
    validation=json.loads(paths['validation'].read_bytes())
    require(validation['status']=='PASS_SOURCE_FRAME' and not validation['failed_gates'],'sourcequalificationstatus')
    matrix=sparse.load_npz(paths['matrix']);require(matrix.shape==(3000,3000) and matrix.has_canonical_format,'sourceCSR')
    # Freeze the selection independently of matrix or runtime results.
    selected=np.arange(192,dtype=np.int64)
    principal=matrix[selected][:,selected].tocsr();principal.sort_indices()
    a=principal.astype(np.float32);require(a.nnz==principal.nnz and np.all(a.data!=0),'noFP32dropping')
    require(np.isfinite(a.data).all() and (a-a.T).nnz==0,'finite symmetricstoredmatrix')
    owners=[];send=[{} for _ in range(64)]
    for owner in range(64):
        owned=np.arange(3*owner,3*owner+3);start,end=a.indptr[owned[0]],a.indptr[owned[-1]+1]
        used=np.unique(a.indices[start:end]);halo=used[used//3!=owner]
        columns=np.concatenate((owned,halo));mapping={int(g):j for j,g in enumerate(columns)}
        groups=[];group_starts=[0]
        for source_owner in sorted(set((halo//3).tolist())):
            indices=np.flatnonzero(halo//3==source_owner)
            require(np.array_equal(indices,np.arange(indices[0],indices[-1]+1)),'receiveinterval')
            groups.append(source_owner);group_starts.append(int(indices[-1]+1))
            entries=[(int(halo[j]%3),int(3+j)) for j in indices]
            send[source_owner][owner]=entries
        owners.append({'owner':owner,'owned_columns':owned.tolist(),'halo_columns':halo.tolist(),
            'csr_rowptr':(a.indptr[owned[0]:owned[-1]+2]-start).tolist(),
            'csr_combined_slots':[mapping[int(c)] for c in a.indices[start:end]],
            'csr_values_fp32_bits':a.data[start:end].view(np.uint32).tolist(),
            'receive_group_owners':groups,'receive_group_starts':group_starts})
    for owner in owners:
        oid=owner['owner'];peers=sorted(send[oid],key=lambda dest:(phase(oid,dest),dest));entries=[];ptr=[0]
        phase_ptr=[]
        for q in range(12):phase_ptr.append(sum(phase(oid,p)<q for p in peers))
        phase_ptr.append(len(peers))
        for peer in peers:
            group=sorted(send[oid][peer]);require(1<=len(group)<=3,'sendbatchsize')
            require(all(group[k][0]<group[k+1][0] and group[k][1]+1==group[k+1][1] for k in range(len(group)-1)),'sendbatchorder')
            entries.extend([(target<<16)|local for local,target in group]);ptr.append(len(entries))
        owner['send_peer_owners']=peers;owner['send_group_offsets']=ptr;owner['send_entries']=entries;owner['send_phase_offsets']=phase_ptr
        owner['receive_phase_batches']=[sum(phase(s,oid)==q for s in owner['receive_group_owners']) for q in range(12)]
    caps={'K_MAX':max(len(o['csr_combined_slots']) for o in owners),'H_MAX':max(len(o['halo_columns']) for o in owners),
          'SEND_GROUP_MAX':max(len(o['send_peer_owners']) for o in owners),'SEND_ENTRY_MAX':max(len(o['send_entries']) for o in owners),
          'RECV_GROUP_MAX':max(len(o['receive_group_owners']) for o in owners)}
    require(caps=={'K_MAX':180,'H_MAX':102,'SEND_GROUP_MAX':40,'SEND_ENTRY_MAX':75,'RECV_GROUP_MAX':40},'prospectivecapacities')
    ids=np.arange(192,dtype=np.int64)
    s=np.asarray(1+ids/256,dtype=np.float32).view(np.uint32)
    t=np.asarray(np.where(ids%2==0,1,-1)*(2+((37*ids)%257)/128),dtype=np.float32).view(np.uint32)
    h2d={'config':5,'epoch':1,'owned_bits':6,'csr_value_bits':caps['K_MAX'],'csr_slot_packed':(caps['K_MAX']+1)//2,
         'csr_rowptr':4,'send_peer_packed':(caps['SEND_GROUP_MAX']+1)//2,'send_group_ptr':caps['SEND_GROUP_MAX']+1,
         'send_entry':caps['SEND_ENTRY_MAX'],'send_phase_ptr':13,'recv_group_owner_packed':(caps['RECV_GROUP_MAX']+1)//2,
         'recv_group_start_packed':(caps['RECV_GROUP_MAX']+2)//2,'recv_phase_batches':12}
    d2h={'staged_bits':[2*(3+caps['H_MAX']),'u4'],**{name:[6,'f4'] for name in FIELDS},
         'status':[8,'u4'],'error_history':[8,'u4'],'spmv_counts':[3,'u4'],'phase_counters':[48,'u4'],
         'config_result':[3,'f4'],'final_collective':[3,'f4'],
         'halo_seen':[(caps['H_MAX']+31)//32,'u4'],'recv_group_seen':[(caps['RECV_GROUP_MAX']+31)//32,'u4']}
    numerical={name:{field:[] for field in FIELDS} for name in ('expected_bits','fp64_reference','absolute_error_bound','scales_abs_product_sum','fp64_reference_rounding_error')}
    numerical['counts']=[];staged_expected=[];phase_expected=[]
    for owner in owners:
        oid=owner['owner'];n=len(owner['csr_combined_slots']);h=len(owner['halo_columns']);o=len(owner['send_peer_owners']);i=len(owner['receive_group_owners']);d=len(owner['send_entries'])
        arrays={'config':[n,h,o,d,i],'epoch':[1],
            'owned_bits':np.column_stack((s[owner['owned_columns']],t[owner['owned_columns']])).ravel().tolist(),
            'csr_value_bits':owner['csr_values_fp32_bits']+[0]*(caps['K_MAX']-n),
            'csr_slot_packed':pack16(owner['csr_combined_slots'],caps['K_MAX']),'csr_rowptr':owner['csr_rowptr'],
            'send_peer_packed':pack16(owner['send_peer_owners'],caps['SEND_GROUP_MAX']),
            'send_group_ptr':owner['send_group_offsets']+[0]*(caps['SEND_GROUP_MAX']-o),
            'send_entry':owner['send_entries']+[0xffffffff]*(caps['SEND_ENTRY_MAX']-d),
            'send_phase_ptr':owner['send_phase_offsets'],
            'recv_group_owner_packed':pack16(owner['receive_group_owners'],caps['RECV_GROUP_MAX']),
            'recv_group_start_packed':pack16(owner['receive_group_starts'],caps['RECV_GROUP_MAX']+1),
            'recv_phase_batches':owner['receive_phase_batches']}
        require(set(arrays)==set(h2d) and all(len(arrays[k])==h2d[k] for k in h2d),'H2Dextents')
        require(all(type(v)is int and 0<=v<=0xffffffff for arr in arrays.values() for v in arr),'H2Du32range')
        owner['device_arrays']=arrays
        ref=numerical_reference(owner,s,t);numerical['counts'].append(ref.pop('counts'))
        for name in ref:
            for field in FIELDS:numerical[name][field].append(ref[name][field])
        columns=owner['owned_columns']+owner['halo_columns'];bits=np.full((3+caps['H_MAX'],2),POISON,dtype=np.uint32)
        bits[:len(columns)]=np.column_stack((s[columns],t[columns]));staged_expected.append(bits.ravel().tolist())
        phases=[]
        for q in range(12):
            ns=owner['send_phase_offsets'][q+1]-owner['send_phase_offsets'][q];nr=owner['receive_phase_batches'][q]
            require(not(ns and nr),'phaseendpointrole')
            phases.extend([1 if ns else 2 if nr else 0,ns,nr,nr])
        phase_expected.append(phases)
    numerical['contract']={'rounding':'separate binary32 RNE multiply then add, accumulator starts+0; noFMA; local/remote preserveoriginalCSRsubsetorder;combinedoneFP32add;csr_orderoriginalfullorder',
        'reference':'exactrationalproducts of ONCE-FP32-roundedmatrix andFP32inputs, correctlyroundedFP64sum',
        'bound':'gamma_k=sumabsoluteproducts*k*2^-24/(1-k*2^-24) plus exactFP64reference roundingerror; roundbound upward toFP64; k=2m subsets/full,2m+1combined',
        'cancellation':'absolute bound uses sum|a*x|, not |output|; no adaptiveposthoc tolerance',
        'domain':'activecoefficients,inputs,products,partialsum,combinedsum finite normal-or-zero',
        'counts':'local,remote,fullentries once forpair, not twice forRHS',
        'output_order':'owner then localrow thenRHS[s,t], oneepoch1'}
    result={'schema':'generic-paired-spmv-principal192-v1',
        'geometry':{'width':8,'height':8,'owners':64,'rows_per_pe':3,'phases':12,'epoch':1},
        'capacities':caps,'h2d_extents':h2d,'d2h_spec':d2h,
        'source':{'matrix_path':str(paths['matrix']),'matrix_sha256':MATRIX_SHA,'qualification_sha256':VALIDATION_SHA,
            'selected_original_rows':selected.tolist(),'permutation':'identity within fixedselectedrowlist',
            'source_principal_nnz':int(principal.nnz),'device_nnz':int(a.nnz),
            'fp32_coefficient_quantization_max_abs':float(np.max(np.abs(principal.data-a.data.astype(np.float64))))},
        'input_definition':{'s':'FP32(1+g/256)','t':'FP32((-1)^g*(2+((37*g)%257)/128))','g':'selectedoriginalrow0..191','epoch':1},
        'global_rhs_s_bits':s.tolist(),'global_rhs_t_bits':t.tolist(),'owners':owners,
        'spmv_reference':numerical,'expected_staged_bits':staged_expected,'expected_phase_counters':phase_expected,
        'claims_boundary':['Principal192x192 sourceCSR slice is an implementation diagnostic, not an independently exported192atomQEqsystem.',
            'Reference is H32[I,I]x[I], not fullH64x restrictedtoI, and not acharge/force/energy/trajectoryresult.',
            'NoPCG, convergence, physicalhardware or speedupclaim. Actualcompiledfit/runtimecorrectness remainfuturegates.',
            'No fullN or paddedP*r peer schedule; uniformdeclaredcapacities includeallownermaxima.']}
    require({k:sha(p) for k,p in paths.items()}==before,'sourcechanged')
    return result


def main():
    out=HERE/'evidence-v1';out.mkdir(exist_ok=False)
    result={'status':'FAIL','generator_sha256':sha(Path(__file__))}
    try:
        fixture=build();path=out/'fixture.json'
        with path.open('x',encoding='utf8') as f:json.dump(fixture,f,indent=2,allow_nan=False)
        result.update(status='PASS_GENERIC_HOST_FIXTURE',fixture_sha256=sha(path),fixture_bytes=path.stat().st_size,
            capacities=fixture['capacities'],source=fixture['source'],h2d_extents=fixture['h2d_extents'],d2h_spec=fixture['d2h_spec'],
            expected_scalar_outputs=64*6*4,nnz=fixture['source']['device_nnz'])
    except Exception as error:result['error']=f'{type(error).__name__}: {error}'
    with (out/'manifest.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:result.get(k) for k in ('status','fixture_sha256','fixture_bytes','capacities','nnz','expected_scalar_outputs','error')},indent=2))
    return 0 if result['status'].startswith('PASS') else 1


if __name__=='__main__':raise SystemExit(main())
