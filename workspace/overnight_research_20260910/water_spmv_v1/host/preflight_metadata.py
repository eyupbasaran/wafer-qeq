"""Full-source identitySpMV metadata/projection only; no fullfixture generation."""
from pathlib import Path
import collections
import hashlib
import importlib.util
import json
import time
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[2]
COUNTS=WORKSPACE/'water3000_memory_feasibility_20260909/v1/counts-v1/counts.json'
COUNTS_SHA='3261b9aafa9ebde226944be935770d947f9e7a12bedf150470b9ee19064760f1'
SOURCE=WORKSPACE/'water3000_source_qualification_20260909/v1/validation-v1/source_hessian_csr.npz'
SOURCE_SHA='7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'
GENERIC=WORKSPACE/'overnight_research_20260910/generic_spmv_v1/host'


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()


def array_extents(caps,F):
    K,H,O,D,I=(caps[k] for k in ('K_MAX','H_MAX','SEND_GROUP_MAX','SEND_ENTRY_MAX','RECV_GROUP_MAX'))
    inputs={'config':5,'epoch':1,'owned_bits':6,'csr_value_bits':K,'csr_slot_packed':(K+1)//2,'csr_rowptr':4,
        'send_peer_packed':(O+1)//2,'send_group_ptr':O+1,'send_entry':D,'send_phase_ptr':F+1,
        'recv_group_owner_packed':(I+1)//2,'recv_group_start_packed':(I+2)//2,'recv_phase_batches':F}
    outputs={'staged_bits':2*(3+H),'local_history':6,'remote_history':6,'combined_history':6,'csr_order_history':6,
        'status':8,'error_history':8,'spmv_counts':3,'phase_counters':4*F,'config_result':3,'final_collective':3,
        'halo_seen':(H+31)//32,'recv_group_seen':(I+31)//32}
    return inputs,outputs


def scalar_projection(P,N,F,Hcap,E,nnz,halos,peers,deliveries):
    # Formula matches every integer in the current generic192 schema, including
    # repeated descriptive arrays, uniformly paddedinputs andexpectedoutputs.
    ints=P*(11+2*F+E+24+3+2*(3+Hcap)+4*F)+halos+2*nnz+4*peers+deliveries+3*N+40
    return {'integer_scalars':ints,'float_scalars':96*P+1}


def main():
    out=HERE/'metadata-v1';out.mkdir(exist_ok=False)
    assert sha(COUNTS)==COUNTS_SHA and sha(SOURCE)==SOURCE_SHA
    counts=json.loads(COUNTS.read_bytes());record=next(r for r in counts['records'] if r['name']=='identity_r3')
    per=record['per_owner'];P=1000;N=3000;F=20
    caps={key:max(o[name] for o in per) for key,name in
        [('K_MAX','total_nnz'),('H_MAX','halo_inputs'),('SEND_GROUP_MAX','outbound_peers'),('SEND_ENTRY_MAX','outbound_deliveries'),('RECV_GROUP_MAX','source_peers')]}
    h2d,d2h=array_extents(caps,F)
    assert caps=={'K_MAX':1324,'H_MAX':1101,'SEND_GROUP_MAX':454,'SEND_ENTRY_MAX':586,'RECV_GROUP_MAX':454}
    oldpath=GENERIC/'evidence-v1/fixture.json';oldwire=oldpath.read_bytes();old=json.loads(oldwire);counter=collections.Counter()
    def visit(v):
        if isinstance(v,dict):
            for x in v.values():visit(x)
        elif isinstance(v,list):
            for x in v:visit(x)
        elif type(v)is int:counter['integer_scalars']+=1
        elif type(v)is float:counter['float_scalars']+=1
    visit(old)
    old_proj=scalar_projection(64,192,12,102,sum(old['h2d_extents'].values()),7180,2887,1228,2887)
    assert old_proj==dict(counter),(old_proj,counter)
    projected=scalar_projection(P,N,F,caps['H_MAX'],sum(h2d.values()),record['global']['total_nnz'],record['global']['total_halo_inputs'],sum(p['outbound_peers'] for p in per),record['global']['total_outbound_deliveries'])
    factor=sum(projected.values())/sum(counter.values())
    central=len(oldwire)*factor
    # Measure only reference-construction work for three fixed representative
    # owners; no full numerics/JSON is emitted and no solver/device is invoked.
    module_path=GENERIC/'build_fixture.py'
    spec=importlib.util.spec_from_file_location('generic_host_numerical_reference',module_path)
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    matrix=sparse.load_npz(SOURCE).astype(np.float32)
    ids=np.arange(N,dtype=np.int64);s=np.asarray(1+ids/256,dtype=np.float32).view(np.uint32)
    t=np.asarray(np.where(ids%2==0,1,-1)*(2+((37*ids)%257)/128),dtype=np.float32).view(np.uint32)
    probes=[]
    for owner in (0,149,516):
        owned=list(range(3*owner,3*owner+3));start,end=matrix.indptr[owned[0]],matrix.indptr[owned[-1]+1]
        cols=matrix.indices[start:end];halo=np.unique(cols[cols//3!=owner]);slots=owned+halo.tolist();mapping={g:i for i,g in enumerate(slots)}
        entry={'owner':owner,'owned_columns':owned,'halo_columns':halo.tolist(),
            'csr_rowptr':(matrix.indptr[owned[0]:owned[-1]+2]-start).tolist(),
            'csr_combined_slots':[mapping[int(g)] for g in cols],
            'csr_values_fp32_bits':matrix.data[start:end].view(np.uint32).tolist()}
        begin=time.perf_counter();ref=helper.numerical_reference(entry,s,t);elapsed=time.perf_counter()-begin
        assert sum(ref['counts'][:2])==end-start
        probes.append({'owner':owner,'matrix_entries':int(end-start),'host_reference_construction_seconds':elapsed})
    extrapolated=sum(x['host_reference_construction_seconds'] for x in probes)/sum(x['matrix_entries'] for x in probes)*matrix.nnz
    phase_result=json.loads((WORKSPACE/'overnight_research_20260910/concurrent_v1/host/evidence-v1/result.json').read_bytes())
    phase_info=next(r for r in phase_result['water_phase_loads']['records'] if r['name']=='identity_r3')
    named=4*(sum(h2d.values())+sum(d2h.values()))+72
    result={'status':'PASS_METADATA_ONLY_AWAIT_ROOT_GO','source_matrix_sha256':SOURCE_SHA,'counts_sha256':COUNTS_SHA,
        'script_sha256':sha(Path(__file__)),'geometry':{'width':40,'height':25,'owners':P,'rows_per_pe':3,'phases':F,'epoch':1},
        'selection':'Allsource3000rows unchanged;identityownership fixedbeforedeviceoutcome.',
        'inputs':'s[g]=FP32(1+g/256);t[g]=FP32((-1)^g*(2+((37*g)%257)/128)),g0..2999;sourceCSRcoefficientsroundedonceFP32.',
        'capacities':caps,'h2d_extents':h2d,'d2h_extents':d2h,
        'matrix_nnz':record['global']['total_nnz'],'paired_subscriptions':record['global']['total_halo_inputs'],
        'directed_peer_batches':phase_info['directed_peer_batches'],'phase_batch_counts':[p['peer_batches'] for p in phase_info['phases']],
        'named_uniform_array_and_txrx_bytes_per_pe':named,'remaining_before_code_and_other_runtime_bytes':49152-named,
        'size_projection':{'method':'Primitiveentryformula verifiedexactly againstgeneric192schema; scaleitsobservedprettyJSONsize.',
            'full_schema_numeric_scalars':projected,'generic192_numeric_scalars':dict(counter),
            'pretty_json_central_bytes':int(central),'pretty_json_plausible_bytes':[int(.85*central),int(1.25*central)],
            'uncompressed_h2d_arrays_bytes':4*P*sum(h2d.values()),
            'uncompressed_expected_d2h_arrays_bytes':4*P*sum(d2h.values()),
            'additional_fp64_reference_arrays_bytes':8*projected['float_scalars'],
            'recommendation':'CompactmanifestJSON+NPZarrays avoids~hundredsofMBduplicateprettyJSON; sameABI, independenthashboundarrays.'},
        'generation_cpu_projection':{'fixed_probe_owners':probes,'probed_numerical_scalar_outputs':3*24,
            'full_reference_seconds_linear_extrapolation':extrapolated,
            'planning_range_seconds':[max(1,0.5*extrapolated),2*extrapolated+60],
            'caveat':'Hostartifactconstruction only; three-owner linear projection is not device/scientificperformance or completegenerationbenchmark.'},
        'gate':'Do not generatefullfixtureorlaunchuntilrootapproves andgeneric192compiledfootprintsupportsremainingbudget.',
        'claims_boundary':'FullsourcepairedSpMV onquantizedsourceH32, notPCG/QEqcharges,chemicalaccuracy,trajectory,physicalhardwareorprovenpublishableresult.'}
    assert sha(COUNTS)==COUNTS_SHA and sha(SOURCE)==SOURCE_SHA
    result['source_inputs_unchanged']=True
    with (out/'result.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:result[k] for k in ('status','capacities','named_uniform_array_and_txrx_bytes_per_pe','size_projection','generation_cpu_projection')},indent=2))


if __name__=='__main__':main()
