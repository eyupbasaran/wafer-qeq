"""Additive controller-only transport-contract correction; no SDK/network."""
import ast,difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'concurrent_halo_runtime_v1'
PINS={'prepare_outer.py':'b5d68e4f2e183f702b36bb888d340cd0d4296c9084cac56709a550a5c661b05b',
      'finalize_outer.py':'caba35f123daf65ca24b71e5d881e3152d73828feb7913bd0979ed85421e83f1'}
def sha(b):return hashlib.sha256(b).hexdigest()
def once(s,a,b):
    if s.count(a)!=1:raise ValueError('Exact correction anchor '+a[:90])
    return s.replace(a,b,1)
INSERT="""
FAILED=BASE/'concurrent_halo_runtime_control_v1'
FAILED_RECEIPT='a71ceaf9ac5ff9859b43e4d7405d37f65d5b2b707d7c39141eef20f3a20e319c'
FAILED_ACK='fc3ea2632f3331d916e2c3610df8aa63e895fa3b6967075faa751a6a83f51d5f'
FAILED_OPERATION='fdace66c9c3a0e9e3b789c53d3251a932d82a978abee254f112e355f541f8f84'
FAILED_ACK_HELPER='97b19494052b0806a37041ed5fdf5f58fd959896540887e5a6627dcd187f8eab'
def failed_prior():
    need(item((FAILED/'acknowledge_once.py').read_bytes())['sha256']==FAILED_ACK_HELPER,'Pinned prior failure verifier')
    a=load(FAILED/'acknowledge_once.py','halo_v1_failure_ack_verifier');proof=a.verify_local(FAILED_RECEIPT)
    need(proof['operation_returncode']==2 and proof['operation']['status']=='FAIL_PREFLIGHT'
        and proof['operation']['runtime_sessions_requested']==0 and proof['operation']['compile_invocations']==0
        and proof['operation']['error']==\"ValueError('Exact source-bound detached transport contract')\",'Exact pre-SDK failure')
    need(item((FAILED/'runtime-v1/retrieved/operation.json').read_bytes())['sha256']==FAILED_OPERATION,'Unchanged original operation')
    ack=read(FAILED/'acknowledgement-v1/result.json');need(item((FAILED/'acknowledgement-v1/result.json').read_bytes())['sha256']==FAILED_ACK,'Exact preserved failure ACK')
    expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256=FAILED_RECEIPT,returncode=0,ssh_known_terminated=True,
        remote_completion_confirmed=True,acknowledged_operation_status='FAIL_PREFLIGHT',acknowledged_operation_returncode=2,
        acknowledged_runtime_sessions=0,all_jobs_received=True,shutdown_timer_cancelled=True,final_shutdown_requested=False,
        final_deadline_uptime=None,live_compiler_linker_container_simulator=[])
    for n,v in expected.items():need(type(ack.get(n)) is type(v) and ack[n]==v,'Closed prior failure '+n)
    return dict(receipt_sha256=FAILED_RECEIPT,original_status='FAIL_PREFLIGHT',runtime_sessions=0,original_failure_preserved=True)
"""
CORRECT="""
    # Correct the remote receiver from the actual launcher contract, not a second literal.
    launch_tree=ast.parse(out['launch_once.py'].decode())
    transport=ast.literal_eval(next(n.value for n in launch_tree.body if isinstance(n,ast.Assign)
        and any(isinstance(t,ast.Name) and t.id=='TRANSPORT_CONTRACT' for t in n.targets)))
    need(transport['outer_seconds']==BOUNDS['outer_seconds']==840,'Exact agreed transport bound')
    s=out['remote_once.py'].decode();s=m.assignment(s,'DETACHED_CONTRACT',transport)
    s=m.assignment(s,'PRIOR_JOB','qeq-concurrent-halo12-runtime-v1-20260923');out['remote_once.py']=s.encode()
    s=out['launch_once.py'].decode()
    s=m.assignment(s,'PRIOR_NAMESPACE','/home/ubuntu/qeq-concurrent-halo12-20260923-runtime-v1')
    s=m.assignment(s,'PRIOR_RECEIPT_SHA',FAILED_RECEIPT)
    s=m.once(s,\"old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/concurrent_halo_compile_v2'\",
        \"old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/concurrent_halo_runtime_control_v1'\")
    s=s.replace(\"old/'attempt-v1/\",\"old/'runtime-v1/\")
    s=m.once(s,\"result['operation']['status']=='FAIL_INITIALIZERS'\",\"result['operation']['status']=='FAIL_PREFLIGHT' and result['operation']['runtime_sessions_requested']==0\")
    out['launch_once.py']=s.encode()
"""
def derive():
    files={}
    for n,h in PINS.items():
        raw=(OLD/n).read_bytes()
        if sha(raw)!=h:raise ValueError('Frozen parent '+n)
        files[n]=raw
    s=files['prepare_outer.py'].decode()
    for a,b in [('concurrent_halo_runtime_control_v1','concurrent_halo_runtime_control_v2'),
        ('qeq-concurrent-halo12-runtime-v1-20260923','qeq-concurrent-halo12-runtime-v2-20260923'),
        ('/home/ubuntu/qeq-concurrent-halo12-20260923-runtime-v1','/home/ubuntu/qeq-concurrent-halo12-20260923-runtime-v2'),
        ('concurrent-halo12-three-entry-runtime-v1','concurrent-halo12-three-entry-runtime-v2')]:s=once(s,a,b)
    s=once(s,'def prepare():',INSERT+'\ndef prepare():')
    s=once(s,"    need(not OUT.exists(),'Fresh runtime controls only');out,ps,files,proof,admission_proof=prospective()",
        "    need(not OUT.exists(),'Fresh runtime controls only');failed=failed_prior();out,ps,files,proof,admission_proof=prospective()")
    s=once(s,'    for n,raw in out.items():compile(raw,n,\'exec\')',CORRECT+"    for n,raw in out.items():compile(raw,n,'exec')")
    # Reuse immutable parent tests as prior coverage; new test executes real manifest admission.
    s=once(s,"    m=parent()\n    for n in m.TEMPLATE_PINS", """    qp.update({'v2-derivation':HERE/'derive.py','v2-regression':HERE/'test_correction.py',
        'v2-tests':HERE/'correction-tests-v1/result.json','prior-failure-receipt':FAILED/'runtime-v1/retrieved/retrieval-manifest.json',
        'prior-failure-ACK':FAILED/'acknowledgement-v1/result.json','prior-failure-operation':FAILED/'runtime-v1/retrieved/operation.json',
        'prior-failure-verifier':FAILED/'acknowledge_once.py'})
    t=read(qp['v2-tests']);need(t['passed'] is True and t['known_terminated'] is True and t['returncode']==0 and t['failure'] is None,'Passed v2 transport integration')
    m=parent()
    for n in m.TEMPLATE_PINS""")
    s=once(s,"outputs={n:item(v) for n,v in out.items()},local_qualification=qualified", "outputs={n:item(v) for n,v in out.items()},closed_prior_failure=failed,local_qualification=qualified")
    files['prepare_outer.py']=s.encode()
    # Finalizer body is byte-identical; its local prepare module resolves v2 controls.
    for n in ('contract.py','driver.py','compile_admission.py','elf_metadata.py','initializer-replay.json','prepare_inputs.py',
              'check_session.py','test_outer.py','test_runtime.py','test_admission.py','PROTOCOL.md'):
        files[n]=(OLD/n).read_bytes()
    for n in ('inputs-v1/inputs.npz','inputs-v1/manifest.json','tests-v2/result.json','admission-tests-v1/result.json','outer-tests-v1/result.json'):
        files[n]=(OLD/n).read_bytes()
    return files
def main():
    files=derive()
    if any((HERE/n).exists() for n in files):raise ValueError('No overwrite of generated source')
    for n,b in files.items():
        p=HERE/n;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(b)
    diff=''.join(difflib.unified_diff((OLD/'prepare_outer.py').read_text().splitlines(True),files['prepare_outer.py'].decode().splitlines(True),fromfile='frozen-v1',tofile='additive-v2'))
    with (HERE/'changes.diff').open('x') as f:f.write(diff)
    value=dict(status='PASS_LOCAL_CONTROLLER_CORRECTION_SOURCE_ONLY',parent=PINS,files={n:dict(bytes=len(b),sha256=sha(b)) for n,b in files.items()},
        input_bytes_copied_unchanged=True,native_core_unchanged=True,original_preflight_failure_preserved=True,network_connections=0)
    with (HERE/'derivation.json').open('x') as f:json.dump(value,f,indent=2)
    print(json.dumps(value,indent=2))
if __name__=='__main__':main()
