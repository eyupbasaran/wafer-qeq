"""Read-only paired cost extraction from already acknowledged/audited outputs."""
import hashlib
import json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
PAIRS={
 'ordinary':(HERE,'f9aa254bb120277e84ec4fe07072ac2ba0614fac6af87ed573e6f2d7232f25ff',
             'matched_ordinary_candidate_v1','14756e8237099890ecd78241b5acf25587ad8c1799c75640751f6b9245f51b3b'),
 'compensated':(HERE.parent/'compensated_checkpoint_screen_v1','d1d2eabed7a56c4619e3bda3fb4a2cf613dab39ee574b361b7a08bc4f2357af6',
             'compensated_spmv_candidate_v1','e6007810ac7954271b0271b48158315fbec6bda843fadb954386849a8e76f5f7')}

def need(ok,label):
    if not bool(ok):raise ValueError(label)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def js(path):return json.loads(path.read_bytes())
def word_time(words):return sum(int(word)<<(16*i) for i,word in enumerate(words))

def main():
    out=HERE/'paired-comparison-v1.json';need(not out.exists(),'Exclusive comparison record')
    records={};sources={}
    for name,(base,digest,source_name,source_sha) in PAIRS.items():
        root=base/'runtime_control_v1/runtime-v1/retrieved'
        raw=(root/'retrieval-manifest.json').read_bytes();need(ident(raw)['sha256']==digest,'Actual runtime receipt')
        receipt=json.loads(raw)
        def authenticated(relative):
            data=(root/relative).read_bytes();need(ident(data)==receipt['files'][relative],'Receipt-bound '+relative)
            return data
        op=json.loads(authenticated('operation.json'))
        need(receipt['returncode']==0 and op['status']=='PASS_PARALLEL_CHECKPOINT_READBACK_ONLY','Completed native call')
        ack=js(base/'runtime_control_v1/acknowledgement-v1/result.json')
        need(ack['receipt_sha256']==digest and ack['remote_completion_confirmed'] is True
             and ack['shutdown_timer_cancelled'] is True and ack['final_shutdown_requested'] is False,'Exact ACK/VM on')
        final=js(base/'final-audit-v1/result.json')
        need(final['runtime_receipt_sha256']==digest and final['native_protocol_custody_proven'] is True,'Prior independent audit')
        capture=json.loads(authenticated('output/capture.json'))
        protocol=json.loads(authenticated('output/call-1-protocol.json'))
        rawdata=authenticated('output/raw/call-1.npz')
        rec=[r for r in capture['records'] if r['label']=='call-1']
        need(len(rec)==1 and rec[0]['complete'] is True and ident(rawdata)=={k:rec[0][k] for k in ('bytes','sha256')},'Complete raw readback')
        with np.load(root/'output/raw/call-1.npz',allow_pickle=False) as z:
            times=z['time_words'].copy();input_bits=z['row_input_bits'].copy()
        need(times.shape==(25,40,6) and times.dtype==np.dtype('u4') and np.all(times<=65535),'48bit timestamp word representation')
        words=times[24,39].tolist();others=times.copy();others[24,39]=0
        need(np.all(others==0),'Root-only interval')
        elapsed=word_time(words[3:])-word_time(words[:3])
        need(0<elapsed<2**32 and elapsed==protocol['instrumented_cycles'],'Direct timestamps match audited protocol interval')
        source=HERE.parent/source_name/'candidate-v1';manifest_raw=(source/'manifest.json').read_bytes()
        need(ident(manifest_raw)['sha256']==source_sha,'Frozen candidate manifest')
        sources[name]=json.loads(manifest_raw)['sources']
        for n,pin in sources[name].items():need(ident((source/'source'/n).read_bytes())==pin,'Preserved source '+n)
        records[name]=dict(runtime_receipt_sha256=digest,candidate_manifest_sha256=source_sha,
            root_time_words=words,instrumented_cycles=elapsed,input_bits_sha256=ident(input_bits.tobytes())['sha256'],
            metrics=final['metrics'],numerical_screen_accepted=final['numerical_screen_accepted'])
    need(set(sources['ordinary'])==set(sources['compensated']) and len(sources['ordinary'])==1009,'Complete paired source inventories')
    changed=[n for n in sources['ordinary'] if sources['ordinary'][n]!=sources['compensated'][n]]
    need(changed==['hypersparse_spmv/pe.csl'],'Only arithmetic PE source differs')
    a,b=records['ordinary'],records['compensated']
    need(a['input_bits_sha256']==b['input_bits_sha256'],'Identical saved q55 input words')
    result=dict(status='PASS_ONE_MATCHED_OPERATOR_PAIR_EXTRACTION',records=records,
        source_files_changed=changed,unchanged_source_files=1008,
        cycle_increase=b['instrumented_cycles']-a['instrumented_cycles'],
        cycle_increase_percent=100*(b['instrumented_cycles']/a['instrumented_cycles']-1),
        projected_product_error_reduction_factor=a['metrics']['projected_product_error_relative']/b['metrics']['projected_product_error_relative'],
        measured_interval='Same root READY-to-DONE wrapper; includes reset/transpose/collectives, excludes precheck and final DONE broadcast/readback',
        independent_sessions_per_arm=1,statistical_distribution_proven=False,
        pure_arithmetic_cost_isolated=False,full_solver_speedup_proven=False,
        physical_hardware_execution=False,source_and_software_identical_except_arithmetic_PE=True,
        native_online_projection_norm_acceptance_executed=False,
        script_identity=ident(Path(__file__).read_bytes()))
    with out.open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:v for k,v in result.items() if k!='records'},indent=2))

if __name__=='__main__':main()
