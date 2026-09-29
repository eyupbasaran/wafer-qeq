"""LOCAL ONLY consumer of actual released SDK evidence; never dispatches work."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import numpy as np

HERE=Path(__file__).resolve().parent
W=HERE.parent
PINS={
 'sdk_bridge_native_audit_v1/audit_native.py':'59f0cebdadb34c83098e1f07a32a043683ec2089304403f92788f621a0f6d838',
 'qeq_operator_quality_v1/screen.py':'018eac8e788833e2542c089189d6a0355541725fd1fd2149fea4655844c89217',
 'prevalidated_executor_v1/native_audit/matched-native-pair-v1.json':'c53d7928e659153613aaab822867ed9f63910c5d1a5194b41eee884de9f4cd01',
 'qeq_operator_quality_v1/dense-v1.json':'76aa035ce91c98efeb4edd6d867d127565c13c96ee768638414160bdab0c0801',
 'qeq_operator_quality_v1/sparse-v1.json':'b840aeb4416b435aa9db38a035fe20358e79fcc9c3292cb7bca055370e11620c',
 'sdk_bridge_fixture_v1/fixture-v1/oracle-LOCAL-ONLY.npz':'54dcdd815ffb7537ba2c7fbfdc67a2c143f3928c27c4921534787e95f71cc61e',
 'sdk_bridge_fixture_v1/fixture-v1/manifest.json':'91aebf9ea9e1af965279525bbfef04e0351d4ba6ac6ee3cb2ecca3b075b001c5'}
SOURCE_SHA='4bb015f55c1dbc7337538d6498594f7b77fea10764870241130b9fc4e065b1a8'
INPUT_SHA='b4f1fa23aeaab73594795e1e7345d3f2bf6a6dad65aa275a97cbbd9b1ef1f0dd'
THRESHOLDS=dict(online_residual=5e-7,online_residual_fp32=4.999999987376214e-7,
 endpoint_residual=1e-6,endpoint_charge_max_abs=1e-6,endpoint_scaled_neutrality=5.960464477539063e-8,
 projected_product_screen_budget=5e-7)
MOD=1<<48

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def doc(raw):
    def pairs(items):
        out={}
        for k,v in items:need(k not in out,'Duplicate JSON key');out[k]=v
        return out
    def nonfinite(value):raise ValueError('Nonfinite JSON '+value)
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=nonfinite)

def read(path,pin,evidence):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Required actual file '+str(path))
    before=path.stat();need(before.st_size<=64*1024**2,'Bounded local file')
    raw=path.read_bytes();after=path.stat()
    need((before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns),'Stable file')
    p=ident(raw)
    if isinstance(pin,str):need(re.fullmatch('[0-9a-f]{64}',pin) and p['sha256']==pin,'Explicit reviewed SHA')
    elif pin is not None:need(p==pin,'Exact byte identity')
    evidence[str(path.resolve())]=p
    return raw

def arrays(raw):
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:
        need(len(z.files)==len(set(z.files)),'Unique array names')
        return {k:z[k].copy() for k in z.files}

def exact_fields(value,fields):
    for k,v in fields.items():need(k in value and type(value[k]) is type(v) and value[k]==v,'Exact field '+k)

def validate_release(r,producer):
    need(not r.get('synthetic') and not r.get('synthetic_only'),'No synthetic native release')
    exact_fields(r,dict(status='PASS_SDK_ORDINARY_TWO_H_NATIVE_SIMULATOR_RELEASE',arm='sdk',
        native_simulator_execution_proven=True,actual_receipts_and_ACKs_joined=True,actual_ACK_required=False,
        all_dynamic_numerical_status_and_clock_checks_pass=True,observations=1,physical_wafer_execution=False,
        full_solver_executed=False,publication_claim=False,numerical_epoch_identity_proven=False,
        universal_repeated_call_correctness_proven=False,same_partition_as_geometric_pair=False,
        same_row_arithmetic_as_geometric_pair=False,same_instrumentation_as_geometric_pair=False,
        execution_policy='prevalidated-immutable-static-plan-sdk-ordinary-two-h-v1',
        fault_model='Authenticated immutable matrix and transpose plan; arbitrary post-admission static-memory corruption excluded; all dynamic outputs and lifecycle require independent acceptance'))
    need(r['audit_source']==producer,'Reviewed native-release producer')
    c=r['custody'];need(c['actual_runtime_ACK_joined'] is True and c['actual_runtime_ACK']['actual_ACK_joined'] is True,'Actual final ACK')
    n=r['local_raw_audit']
    exact_fields(n,dict(source_manifest_sha256=SOURCE_SHA,fixture_manifest_sha256=PINS['sdk_bridge_fixture_v1/fixture-v1/manifest.json'],
        all6000_exact_gamma117_accepted=True,entries=6000,bitwise_Neumaier_equivalence_claimed=False))
    need(type(n['root_common_bracket_cycles']) is int and 0<n['root_common_bracket_cycles']<1<<40,'Positive SDK clock')

def validate_quality(q,arm,receipt,capture,producer,oracle):
    exact_fields(q,dict(status='COMPLETE_SECONDARY_QEQ_PRODUCT_QUALITY_DIAGNOSTIC',arm=arm,
        all_cases_pass_screen=True,secondary_analysis=True,primary_operator_gate_changed=False,
        full_solver_qualified=False,actual_device_online_acceptance_proven=False))
    need(q['receipt']==receipt and q['capture']==capture,'Quality is exact terminal capture')
    need(q['producer']==producer and q['coordinate_oracle']==oracle,'Reviewed quality producer and coordinates')
    need(q['input_words_original_sha256']==INPUT_SHA and q['thresholds']==THRESHOLDS,'Frozen inputs and unchanged thresholds')
    need([r['checkpoint_update'] for r in q['cases']]==[55,48],'Exactly q55 then q48')
    for row in q['cases']:
        exact_fields(row,dict(decision='PASS_HOST_FP64_PROXY_NUMERICAL_SCREEN_ONLY',actual_device_online_acceptance_proven=False))
        for k in ('host_fp64_proxy_residual','projected_product_error_relative','true_projected_relative_residual'):
            need(type(row[k]) in (int,float) and np.isfinite(row[k]) and row[k]>=0,'Finite quality metric')
        need(row['projected_product_error_relative']<=THRESHOLDS['projected_product_screen_budget'],'Product screen budget')

def ack_join(root,custody,is_sdk,evidence):
    pin=custody['actual_runtime_ACK']['result'] if is_sdk else custody['acknowledgement']
    actual=doc(read(root/'acknowledgement-v1/result.json',pin,evidence))
    need(actual==doc(read(root/'acknowledgement-v1/stdout.txt',None,evidence)),'ACK captured response equality')
    receipt=custody['runtime_receipt'] if is_sdk else custody['receipt']
    exact_fields(actual,dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=custody['job'],receipt_sha256=receipt['sha256'],
        shutdown_requested=False,deadline_uptime=None,all_jobs_received=True,remote_evidence_modified=False))
    transport=doc(read(root/'acknowledgement-v1/transport-result.json',custody['actual_runtime_ACK']['transport'] if is_sdk else None,evidence))
    exact_fields(transport,dict(automatic_retry=False,ssh_processes_requested=1,returncode=0,ssh_known_terminated=True))

def stamps(a,n):
    need(a.dtype==np.dtype('<u2') and a.shape==(25,40,3*n),'Exact local clock ABI')
    v=a.reshape(1000,n,3).astype('u8')
    return v[:,:,0]+(v[:,:,1]<<16)+(v[:,:,2]<<32)

def span(end,begin):
    v=(int(end)-int(begin))%MOD;need(0<v<1<<40,'Positive bounded same-root interval');return v

def original_inputs(bits,inverse):
    need(bits.dtype==np.dtype('<u4') and bits.shape==(25,40,6),'All 6000 input words')
    need(inverse.dtype==np.dtype('<i8') and inverse.shape==(3000,) and np.array_equal(np.sort(inverse),np.arange(3000)),'Inverse permutation')
    a=bits.reshape(1000,6)
    return np.column_stack((a[:,:3].ravel(),a[:,3:].ravel()))[inverse]

def capture_metrics(root,custody,raw_audit,is_sdk,oracle,evidence):
    target=root/'retrieval-v1/retrieved';receipt_pin=custody['runtime_receipt'] if is_sdk else custody['receipt']
    receipt=doc(read(target/'retrieval-manifest.json',receipt_pin,evidence))
    exact_fields(receipt,dict(job=custody['job'],returncode=0))
    def bound(name):return read(target/name,receipt['files'][name],evidence)
    meta_raw=bound('output/capture.json');meta=doc(meta_raw)
    need(ident(meta_raw)==raw_audit['session_metadata'],'Released raw audit binds metadata')
    session_raw=bound('output/result.json');need(ident(session_raw)==raw_audit['session_result'],'Released raw audit binds session')
    need(meta['result']==doc(session_raw),'Metadata/session equality')
    cap_raw=bound('output/capture.npz');cap=arrays(cap_raw)
    need(ident(cap_raw)=={k:meta['result']['capture'][k] for k in ('bytes','sha256')},'Session binds aggregate')
    records={r['key']:r for r in meta['records']}
    keys=('final_root_time','final_bridge_time_words' if is_sdk else 'final_time_words','final_input_bits')
    for key in keys:
        record=records[key];need(record['path']=='raw/'+key+'.npz' and record['complete'] is True,'Canonical complete raw')
        wire_raw=bound('output/'+record['path']);need(ident(wire_raw)=={k:record[k] for k in ('bytes','sha256')},'Raw record identity')
        z=arrays(wire_raw);wire=z['wire_u32'];need(wire.dtype==np.dtype('<u4') and wire.shape==(1000*record['extent'],),'Wire shape')
        decoded=wire.reshape(25,40,record['extent'],order='F').copy()
        if record['kind']=='u2':decoded=(decoded&65535).astype('<u2')
        need(decoded.dtype==cap[key].dtype and np.array_equal(decoded,z['values']) and np.array_equal(decoded,cap[key]),'Independent raw/aggregate join')
    original=original_inputs(cap['final_input_bits'],oracle[('seed' if is_sdk else 'geometric')+'_old_to_new'])
    need(np.array_equal(original,oracle['source_original_raw_bits']) and ident(original.tobytes())['sha256']==INPUT_SHA,'Exact original-coordinate q55/q48')
    rt=stamps(cap['final_root_time'],2);local=stamps(cap[keys[1]],10)
    need(np.all(rt[:999]==0),'Only root common clocks')
    common=span(rt[999,1],rt[999,0]);need(common==raw_audit['root_common_bracket_cycles'],'Exact released common bracket')
    # Both sources place index2 after SETUP consensus and index3 at epoch1 begin.
    after_setup=span(rt[999,1],local[999,2]);after_entry=span(rt[999,1],local[999,3])
    need(after_entry<after_setup<common,'Root setup/entry ordering')
    ack_join(root,custody,is_sdk,evidence)
    return dict(common_root_cycles=common,post_SETUP_consensus_to_root_DONE_cycles=after_setup,
                first_H_entry_to_root_DONE_cycles=after_entry),receipt_pin,ident(cap_raw)

def ratio(sdk,arm):
    need(type(sdk) is int and type(arm) is int and sdk>0 and arm>0,'Positive integer cycle comparison')
    return dict(sdk_cycles=sdk,arm_cycles=arm,sdk_over_arm=sdk/arm,
                arm_cycle_reduction_relative_to_sdk=(sdk-arm)/sdk,
                arm_fewer_cycles=arm<sdk,interpretation='Observed whole-implementation ratio; no causal attribution')

def run(args):
    output=Path(args.output).resolve();need(output.parent==HERE and not output.exists(),'Exclusive comparison output in owned folder')
    evidence={};fixed={name:read(W/name,pin,evidence) for name,pin in PINS.items()}
    producer=ident(fixed['sdk_bridge_native_audit_v1/audit_native.py']);quality_producer=ident(fixed['qeq_operator_quality_v1/screen.py'])
    oracle_raw=fixed['sdk_bridge_fixture_v1/fixture-v1/oracle-LOCAL-ONLY.npz'];oracle=arrays(oracle_raw)
    release_raw=read(args.sdk_release,args.sdk_release_sha256,evidence);release=doc(release_raw);validate_release(release,producer)
    pair=doc(fixed['prevalidated_executor_v1/native_audit/matched-native-pair-v1.json'])
    exact_fields(pair,dict(status='PASS_MATCHED_PREVALIDATED_NATIVE_SIMULATOR_TWO_H_PAIR',native_simulator_execution_proven=True,
        actual_receipts_and_ACKs_joined=True,observations_per_arm=1,publication_claim=False))
    records={};quality={}
    for arm in ('dense','sparse','sdk'):
        sdk=arm=='sdk';root=Path(args.sdk_runtime_root).resolve() if sdk else W/'prevalidated_executor_v1'/(arm+'_runtime_v1')
        custody=release['custody'] if sdk else pair['custody'][arm]
        audit=release['local_raw_audit'] if sdk else pair['local_pipeline'][arm]
        records[arm],receipt,capture=capture_metrics(root,custody,audit,sdk,oracle,evidence)
        q=doc(read(args.sdk_quality,args.sdk_quality_sha256,evidence)) if sdk else doc(fixed['qeq_operator_quality_v1/'+arm+'-v1.json'])
        validate_quality(q,arm,receipt,capture,quality_producer,ident(oracle_raw))
        quality[arm]={'cases':q['cases'],'all_cases_pass_screen':True,'primary_gate_unchanged':True,'native_solver_stopping_proven':False}
    comparisons={arm:{metric:ratio(records['sdk'][metric],records[arm][metric]) for metric in records['sdk']} for arm in ('dense','sparse')}
    evidence[str(Path(__file__).resolve())]=ident(Path(__file__).read_bytes())
    result=dict(status='PASS_RELEASED_THREE_IMPLEMENTATION_OPERATOR_READOUT',records=records,comparisons=comparisons,
        quality=quality,exact_original_inputs_shared=True,geometry=[40,25],rows=3000,observations_per_arm=1,
        numerical_epoch_identity_proven=False,causal_partition_advantage_proven=False,arithmetic_equivalence_claimed=False,
        full_solver_speedup_proven=False,physical_hardware_execution=False,tuned_SDK_superiority_proven=False,publication_claim=False,
        instrumentation_equivalent=False,SDK_first_history_copy_inside_primary=True,
        interpretation='Fixed two-use instrumented whole implementations; same matrix/input words, different partition and arithmetic.',
        primary_exclusions=['Initial BOOT reduction','Final DONE broadcast delivery tail','Final SDK history copy','Host prevalidation/transfers','Compilation'],
        source_identities=evidence)
    with output.open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(dict(status=result['status'],records=records,comparisons=comparisons),indent=2))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('sdk-release','sdk-release-sha256','sdk-runtime-root','sdk-quality','sdk-quality-sha256','output'):p.add_argument('--'+name,required=True)
    run(p.parse_args())
