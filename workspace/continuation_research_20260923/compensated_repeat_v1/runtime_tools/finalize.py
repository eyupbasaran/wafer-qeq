"""Local three-epoch protocol replay and unchanged per-input numerical screens."""
import json
from pathlib import Path
import prepare_runtime as p

def verify_ack(ack,receipt,status):
    p.need(ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['returncode']==0
        and ack['ssh_known_terminated'] is True and ack['remote_completion_confirmed'] is True
        and ack['job']==p.JOB and ack['receipt_sha256']==receipt
        and ack['acknowledged_operation_status']==status and ack['acknowledged_operation_returncode']==0
        and ack['acknowledged_runtime_sessions']==1 and ack['all_jobs_received'] is True
        and ack['shutdown_timer_cancelled'] is True and ack['final_shutdown_requested'] is False
        and ack['final_deadline_uptime'] is None,'Exact completed receipt acknowledgement; VM on')

def summarize(custody,numerical,receipt,compile_receipt):
    p.need(len(numerical)==3 and [v['epoch'] for v in numerical]==[1,2,3],'Every planned epoch retained')
    p.need([v['screen']['cases'][0]['checkpoint_update'] for v in numerical]==[55,48,55]
        and all(len(v['screen']['cases'])==1 for v in numerical),'Every fixed per-epoch input')
    p.need(custody['native_execution_proven'] is True and custody['protocol_replayed'] is True
        and custody['epochs']==[1,2,3] and custody['ordinary_calls']==3,'Actual complete protocol custody')
    accepted=all(v['screen']['all_cases_pass_screen'] is True for v in numerical)
    return dict(status='PASS_REPEAT_THREE_CALL_SCREENS_ONLY' if accepted else 'COMPLETE_REPEAT_SCREENS_WITH_NONACCEPTED_CASES',
        runtime_receipt_sha256=receipt,compile_receipt_sha256=compile_receipt,native_protocol_custody_proven=True,
        numerical_screens_all_accepted=accepted,cases=numerical,q55_repeat_bits_identical=custody['q55_repeat_bits_identical'],
        all_results_acknowledged=True,epochs=[1,2,3],checkpoint_updates=[55,48,55],native_sessions=1,
        ordinary_calls=3,matrix_h2d_operations=0,compiler_calls=0,automatic_retry=False,final_shutdown_requested=False,
        full_solver_qualified=False,new_device_solution_generated=False,actual_device_online_acceptance_proven=False,
        performance_claimed=False,general_spmv_correctness_qualified=False,
        scope='Three native products on saved CPU inputs, with independent raw protocol replay and unchanged per-case host-FP64 screens. q48 remains its original preconverged input; no result is omitted or relabelled.')

def main():
    out=p.BASE/'final-audit-v1';p.need(not out.exists(),'Fresh complete audit; preserve prior results')
    prepared=p.read(p.OUT/'preparation.json')
    for name,pin in prepared['outputs'].items():p.need(p.identity((p.OUT/name).read_bytes())==pin,'Frozen control '+name)
    for name,item in prepared['local_qualification'].items():p.need(p.identity(Path(item['path']).read_bytes())==item['identity'],'Frozen qualification '+name)
    receipt=p.read(p.OUT/'runtime-v1/result.json')['receipt_sha256']
    ackmod=p.load(p.OUT/'acknowledge_once.py','repeat_local_ack_verifier')
    proof=ackmod.verify_local(receipt)  # Read-only; does not connect or acknowledge.
    p.need(proof['operation_returncode']==0 and proof['operation']['status']=='PASS_REPEAT_CHECKPOINT_READBACK_ONLY','Complete repeated native readback')
    verify_ack(p.read(p.OUT/'acknowledgement-v1/result.json'),receipt,proof['operation']['status'])
    audit=p.load(p.DRIVER/'audit_capture.py','repeat_final_protocol_auditor',p.PINS['audit'])
    retrieved=p.OUT/'runtime-v1/retrieved';compiled=prepared['compile_receipt_sha256']
    custody=audit.audit(retrieved,receipt,compiled,p.CANDIDATE_SHA,p.FIXTURE,p.FIXTURE_SHA,p.JOB,p.NAMESPACE)
    path=p.HERE/'screen_numerics.py'
    p.need(path.read_bytes()==p.numeric_source(compiled),'Only the actual receipt differs from frozen numerical parent')
    numeric=p.load(path,'repeat_final_numerics');numerical=[]
    for epoch,step in enumerate([55,48,55],1):
        output=retrieved/f'output/epoch-{epoch}-outputs.npz';execution=retrieved/f'output/epoch-{epoch}-execution.json'
        screen=numeric.audit_output(p.FIXTURE,p.FIXTURE_SHA,output,p.sha(output.read_bytes()),execution)
        p.need(len(screen['cases'])==1 and screen['cases'][0]['checkpoint_update']==step,'Exact unique epoch screen')
        numerical.append(dict(epoch=epoch,screen=screen))
    result=summarize(custody,numerical,receipt,compiled)
    out.mkdir(exist_ok=False)
    for name,value in [('custody.json',custody),('numerical.json',numerical),('result.json',result)]:p.write(out/name,value)
    print(json.dumps(result,indent=2,allow_nan=False))

if __name__=='__main__':main()
