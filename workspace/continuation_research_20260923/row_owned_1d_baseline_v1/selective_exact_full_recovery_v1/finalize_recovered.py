"""Local-only final audit adapter for recovered evidence; strict numerical audit is unchanged."""
import argparse
import ast
import json
from pathlib import Path
import sys
import recovered_evidence as e

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parent/'selective_exact_full_runtime_v1'
OUTER_SHA='e314776c227bf088f543753e0c329469b2c73dfb0b735b85b44bf552dd5a7a28'
PREPARE_SHA='8644bfb144218cd88804e328770799a4ceddb530e69039cf3033fb59f625efec'
LOCAL_FINAL_SHA='37c1b49b81a5d46fb138ea9a0d93f859a9d4eb51b42f9ab124cef940efb87b6e'


def once(text,old,new):
    e.need(text.count(old)==1,'Exact final-audit adapter anchor '+old[:90])
    return text.replace(old,new,1)


def load_outer():
    # Qualify every original local input/helper before loading any numerical code.
    prepared_raw=e.read(e.r.ORIGINAL/'preparation.json')
    e.need(e.item(prepared_raw)['sha256']==e.r.PREPARATION_SHA,'Exact original preparation')
    prepared=json.loads(prepared_raw)
    for name,record in prepared['local_qualification'].items():
        e.need(e.item(e.read(record['path']))==record['identity'],'Unchanged original audit qualification '+name)
    for name,pin in [('prepare_outer.py',PREPARE_SHA),('finalize.py',LOCAL_FINAL_SHA),('finalize_outer.py',OUTER_SHA)]:
        e.need(e.item(e.read(TOOLS/name))['sha256']==pin,'Unchanged original final-audit helper '+name)
    # Fail closed on another adapter's same-named imports instead of mixing models.
    for name in ('contract','driver','prepare_fixture','check_session','finalize','prepare_outer'):
        if name in sys.modules:
            e.need(Path(sys.modules[name].__file__).resolve()==(TOOLS/(name+'.py')).resolve(),'Original numerical import identity '+name)
    sys.path.insert(0,str(TOOLS))
    try:return e.load(TOOLS/'finalize_outer.py','unchanged_selective_full_outer_for_recovery',OUTER_SHA)
    finally:sys.path.pop(0)


FAILURE_BRANCH='''        result.update(recovery_provenance=proof['recovery_provenance'],recovery_acknowledgement=recovery_ack,
            original_transport_status='FAIL_TRANSPORT',original_failed_capture_preserved=True,
            recovered_retrieval_status='PASS_RECOVERED_COMPLETE_RETRIEVAL')
        if proof['operation']['status']!=p.RUNTIME_STATUS:
            result.update(status='RECOVERED_ORIGINAL_RUNTIME_FAILURE_ACKNOWLEDGED',
                original_operation_status=proof['operation']['status'],operation_returncode=proof['operation_returncode'],
                runtime_sessions_requested=proof['operation']['runtime_sessions_requested'],
                runtime_receipt_sha256=receipt,compile_receipt_sha256=prepared['compile_receipt_sha256'],
                compile_admission=admission,all_results_acknowledged=True,original_packaged_files_preserved=True,
                scientific_acceptance_evaluated=False,native_endpoint_accepted=False,final_shutdown_requested=False)
            p.write(out/'result.json',result)
            print(json.dumps({k:v for k,v in result.items() if k!='compile_admission'},indent=2))
            return result
'''


def adapter_source():
    raw=e.read(TOOLS/'finalize_outer.py')
    e.need(e.item(raw)['sha256']==OUTER_SHA,'Pinned strict original outer finalizer')
    text=raw.decode();node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='finalize')
    source=ast.get_source_segment(text,node)
    source=once(source,'def finalize():','def finalize(receipt):\n    proof=e.admit(receipt)\n    recovery_ack=e.require_ack(receipt,proof)')
    source=once(source,"out=p.BASE/'selective-exact-full-solve-final-audit-v1'","out=HERE/'final-audit-v1'")
    source=once(source,"attempt=p.OUT/'runtime-v1';retrieved=attempt/'retrieved'","attempt=e.RECOVERY;retrieved=attempt/'retrieved'")
    source=once(source,"retrieval=p.read(attempt/'result.json');receipt=retrieval['receipt_sha256']",
        "retrieval=p.read(attempt/'result.json');p.need(retrieval['receipt_sha256']==receipt,'Explicit recovered receipt')")
    source=once(source,"        ackmod=p.load(p.OUT/'acknowledge_once.py','full_p2_final_ack');proof=ackmod.verify_local(receipt)\n",'')
    source=once(source,"        p.need(proof['operation_returncode']==0 and proof['operation']['status']==p.RUNTIME_STATUS,'Complete terminal readback custody')\n",'')
    source=once(source,"        verify_ack(p.read(p.OUT/'acknowledgement-v1/result.json'),receipt)\n",FAILURE_BRANCH)
    compile(source,'recovered-local-terminal-finalizer','exec')
    return source


def finalize(receipt):
    original=load_outer();source=adapter_source()
    scope=dict(original.__dict__);scope.update(e=e,HERE=HERE)
    exec(compile(source,'recovered-local-terminal-finalizer','exec'),scope)
    return scope['finalize'](receipt)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipt-sha256',required=True)
    result=finalize(parser.parse_args().receipt_sha256)
    raise SystemExit(0 if result['status']=='PASS_NATIVE_ROW_OWNED_SELECTIVE_EXACT_FULL_P2_SOLVE' else 2)
