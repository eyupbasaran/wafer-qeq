"""Independent repeated-call raw replay; outer transport and ACK remain separate."""
from pathlib import Path
import importlib.util
import numpy as np
_driver_path=Path(__file__).resolve().with_name('driver.py')
_spec=importlib.util.spec_from_file_location('repeat_driver_for_audit',_driver_path)
d=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(d)

def expected_operations(p):
    ops=[]
    def add(kind,name,**kw):ops.append(dict(operation=kind,symbol=name,complete=True,**kw))
    for name,(extent,_) in p.MATRIX.items():add('d2h',name,extent=min(16,extent))
    for epoch in (1,2,3):
        for name in ('run_config','row_input_bits','q_column_bits','output_bits','native_status'):add('h2d',name,extent=p.SPEC[name][0])
        for name in ('run_config','row_input_bits','q_column_bits','output_bits','native_status'):add('d2h',name,extent=p.SPEC[name][0])
        add('launch','start',epoch=epoch,mode=0)
        for name,(extent,_) in p.SPEC.items():add('d2h',name,extent=extent)
    for name,(extent,_) in p.MATRIX.items():add('d2h',name,extent=min(16,extent))
    return ops

def audit_output(output,build,matrix_fixture,fixture,fixture_sha,compile_receipt,compile_sha,candidate_manifest,candidate_sha):
    output=Path(output);modules,meta=d.helpers();op=modules['operator_driver'];p=op._protocol
    reader=modules['capture_reader'];inp=modules['input_reader']
    binding=d.verify_build(Path(build),Path(compile_receipt),compile_sha,Path(candidate_manifest),candidate_sha,closed=False)
    matrix=op.load_fixture(Path(matrix_fixture));vectors=[];fm=None
    for step in d.STEPS:
        q,fm=inp.load_checkpoint(Path(fixture),fixture_sha,step);vectors.append(q)
    result=d.read(output/'result.json');capture=d.read(output/'capture.json');execution=d.read(output/'execution-manifest.json')
    d.need(result['status']==d.STATUS and result['runtime_sessions_requested']==1 and result['build_binding']==binding,'Successful bound repeated driver')
    protocol=result['protocol']
    d.need(protocol['status']==op.STATUS and protocol['runtime_sessions']==1 and protocol['entrypoint_calls']==3,'One session, three calls')
    for record in (capture,protocol):
        reader.typed(record,dict(matrix_source=op.MATRIX_SOURCE,matrix_echo_scope=op.ECHO_SCOPE,matrix_h2d_operations=0,
            kahan_entrypoint_calls=0,complete_device_matrix_persistence_verified=False),'Matrix scope')
    d.need(capture['primary_error'] is None and capture['stop_error'] is None,'Clean terminated capture')
    d.need(capture['operations']==expected_operations(p),'Exact ordered H2D/D2H and three mode0 calls')
    labels=['initial-matrix-prefix','input-1','call-1','input-2','call-2','input-3','call-3','final-matrix-prefix']
    d.need([r['label'] for r in capture['records']]==labels and [r['path'] for r in capture['records']]==['raw/'+s+'.npz' for s in labels],'Exact complete raw records')
    raw=[reader.load_record(output,r,d) for r in capture['records']]
    reader.matrix_prefix(raw[0],matrix,p);reader.matrix_prefix(raw[-1],matrix,p)
    calls=[];cases=[];words=[]
    d.need(execution['planned_calls']==[dict(epoch=e,mode=0,checkpoint_update=s) for e,s in enumerate(d.STEPS,1)],'Frozen q55/q48/q55 sequence')
    d.need(execution['fixture_manifest_sha256']==fixture_sha and execution['compiled_receipt_sha256']==compile_sha
        and execution['candidate_manifest_sha256']==candidate_sha and execution['input_archive_sha256']==fm['input_archive']['sha256']
        and execution['coordinate_order']=='permuted' and execution['driver_sha256']==d.sha(d.HERE/'driver.py')
        and execution['helpers_manifest_sha256']==d.sha(d.HERE/'helpers.json')
        and execution['helper_sha256']=={n:v['sha256'] for n,v in meta['files'].items()},'Exact source/input/build chain')
    reader.typed(execution,dict(runtime_sessions_requested=1,matrix_h2d_operations=0,automatic_retry=False,native_execution_proven=False,
        numerical_audit_required=True,protocol_pass=True,sdk_session_completed=True,original_compiled_files_preserved=True),'Execution scope')
    additions={'cases','capture_manifest_sha256','protocol_pass','sdk_session_completed','original_compiled_files_preserved'}
    d.need(d.read(output/'execution-intent.json')=={n:v for n,v in execution.items() if n not in additions},'Unchanged intent')
    d.need(execution['capture_manifest_sha256']==d.sha(output/'capture.json') and result['execution_manifest_sha256']==d.sha(output/'execution-manifest.json'),'Capture/result chain')
    for epoch,(step,vector) in enumerate(zip(d.STEPS,vectors),1):
        before,snapshot=raw[2*epoch-1:2*epoch+1]
        d.need(set(before)=={'run_config','row_input_bits','q_column_bits','output_bits','native_status'},'Closed input/poison snapshot')
        d.need(before['run_config'].dtype==np.dtype('u4') and before['run_config'].shape==(25,40,2)
            and before['run_config'].tobytes()==p.broadcast([epoch,0],'u4').tobytes(),'Raw mode0 epoch echo')
        d.need(before['row_input_bits'].dtype==np.dtype('u4') and before['row_input_bits'].shape==(25,40,3)
            and before['row_input_bits'].reshape(-1).tobytes()==vector.tobytes(),'Raw selected input echo')
        for name in ('q_column_bits','output_bits','native_status'):
            d.need(before[name].shape==(25,40,p.SPEC[name][0]) and before[name].dtype==np.dtype('u4') and np.all(before[name]==op.POISON),'Raw prelaunch poison')
        replay=p.validate(snapshot,vector,matrix['input_local_nnz'],epoch);calls.append(replay)
        d.need(d.read(output/f'call-{epoch}-protocol.json')==replay,'Independent per-epoch protocol')
        path=output/f'epoch-{epoch}-outputs.npz';out=reader.load_npz(path,d,{'checkpoint_updates','hq_permuted'})
        d.need(out['checkpoint_updates'].dtype==np.dtype('<i4') and out['checkpoint_updates'].shape==(1,) and out['checkpoint_updates'].tolist()==[step],'Per-epoch selected case')
        hq=out['hq_permuted'];d.need(hq.shape==(1,3000) and hq.dtype==np.dtype('<f4'),'Per-epoch Hq ABI')
        bits=hq.view('u4').reshape(-1).tobytes();words.append(bits)
        d.need(bits==snapshot['output_bits'].reshape(-1).tobytes()==snapshot['y_local_buf'].view('u4').reshape(-1).tobytes(),'Only actual native output exported')
        case=d.read(output/f'epoch-{epoch}-execution.json');cases.append(case)
        d.need(case==dict(epoch=epoch,checkpoint_update=step,fixture_manifest_sha256=fixture_sha,q_input_bits_sha256=fm['vector_bits_sha256']['q'+str(step)],
            compiled_receipt_sha256=compile_sha,candidate_manifest_sha256=candidate_sha,coordinate_order='permuted',output_npz_sha256=d.sha(path),
            protocol_pass=True,native_execution_proven=False,numerical_audit_required=True),'Per-epoch input/build/output binding')
    d.need(calls==capture['calls']==protocol['calls'] and cases==execution['cases'],'Exact three replayed calls/cases')
    expected={'execution-intent.json','execution-manifest.json','capture.json','result.json'}|{'raw/'+s+'.npz' for s in labels}
    for epoch in (1,2,3):expected|={f'call-{epoch}-protocol.json',f'epoch-{epoch}-outputs.npz',f'epoch-{epoch}-execution.json'}
    d.need({p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()}==expected,'Closed output inventory')
    return dict(status='PASS_REPEAT_RAW_PROTOCOL_ONLY',protocol_replayed=True,epochs=[1,2,3],checkpoint_updates=list(d.STEPS),
        runtime_sessions=1,ordinary_calls=3,matrix_h2d_operations=0,native_execution_proven=False,
        q55_repeat_bits_identical=words[0]==words[2],numerical_acceptance_proven=False,performance_claim=False,
        transport_and_ack_required=True,cases=cases)

def audit(retrieved,runtime_receipt_sha,compile_sha,candidate_sha,fixture,fixture_sha,expected_job,expected_namespace):
    """Call only after exact transport verification and ACK; neither occurs here."""
    root=Path(retrieved);modules,_=d.helpers();reader=modules['capture_reader']
    d.need(d.sha(root/'retrieval-manifest.json')==runtime_receipt_sha,'Caller-bound runtime receipt')
    receipt=d.read(root/'retrieval-manifest.json')
    reader.typed(receipt,dict(job=expected_job,returncode=0,guard_phase='awaiting_results',shutdown_armed=False),'Runtime custody')
    actual=set()
    for path in root.rglob('*'):
        d.need(not path.is_symlink(),'No returned links')
        if path.is_file():actual.add(path.relative_to(root).as_posix())
    d.need(actual==set(receipt['files'])|{'retrieval-manifest.json'},'Closed returned evidence')
    for name,pin in receipt['files'].items():d.need(d.identity(reader.safe_path(root,name))==pin,'Complete returned hash replay')
    package=d.read(root/'package-manifest.json')
    reader.typed(package,dict(schema='compensated-repeat-screen-v1',remote_namespace=expected_namespace,
        compile_invocations=0,runtime_sessions=1,start_entrypoints_max=3,H_applications_max=3,automatic_retry=False),'Repeat package scope')
    d.need(all(receipt['files'].get(n)==v for n,v in package['files'].items()),'Preserved native package')
    for remote,local in [('simulator_driver.py','driver.py'),('operator_driver.py','operator_driver.py'),
                         ('protocol_validation.py','protocol_validation.py'),('input_reader.py','input_reader.py'),('helpers.json','helpers.json')]:
        d.need(d.sha(root/remote)==d.sha(d.HERE/local),'Executed driver/helper binding')
    runtime=d.read(root/'logs/runtime.status.json')
    reader.typed(runtime,dict(status='PASS_COMMAND',known_terminated=True,returncode=0,timeout=False,trace_limit_exceeded=False,
        simlog_limit_exceeded=False,hostlog_limit_exceeded=False,monitor_error=None,termination=None,spawn_error=None,descendants_after_leader_exit=[]),'Clean SDK process')
    args=['/home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python','-B',expected_namespace+'/simulator_driver.py']
    for flag,value in [('build',expected_namespace+'/build'),('matrix-fixture',expected_namespace+'/fixture'),
        ('checkpoint-fixture',expected_namespace+'/checkpoint'),('compile-receipt',expected_namespace+'/provenance/compile-receipt.json'),
        ('candidate-manifest',expected_namespace+'/candidate-manifest.json'),('output',expected_namespace+'/output'),
        ('fixture-manifest-sha256',fixture_sha),('compile-receipt-sha256',compile_sha),('candidate-manifest-sha256',candidate_sha)]:args+=['--'+flag,value]
    d.need(runtime['args']==args,'Exact one-process CLI')
    operation=d.read(root/'operation.json')
    reader.typed(operation,dict(status='PASS_REPEAT_CHECKPOINT_READBACK_ONLY',compile_invocations=0,runtime_sessions_requested=1,
        start_entrypoints_max=3,H_applications_max=3,automatic_retry=False,known_terminated=True,runtime_returncode=0,
        driver_result_status=d.STATUS),'Exact repeated readback operation')
    result=audit_output(root/'output',root/'build',root/'fixture',fixture,fixture_sha,root/'provenance/compile-receipt.json',compile_sha,root/'candidate-manifest.json',candidate_sha)
    d.need(d.sha(root/'checkpoint/native-manifest.json')==fixture_sha and d.sha(root/'checkpoint/native-inputs.npz')==d.sha(Path(fixture)/'native-inputs.npz'),'Returned inputs match local inputs')
    result.update(status='PASS_REPEAT_NATIVE_PROTOCOL_CUSTODY_ONLY',runtime_receipt_sha256=runtime_receipt_sha,
        compile_receipt_sha256=compile_sha,native_execution_proven=True,acknowledgement_verified_by_this_helper=False)
    return result
