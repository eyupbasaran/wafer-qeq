"""Genuine successful compile and exact initializers; no preserved-failure exception."""
import importlib.util,re
from pathlib import Path
import contract as c
HERE=Path(__file__).resolve().parent
INSPECTOR_SHA='6469be27235e969c7ee21443a29dcc7d7c7d7d2ceaec4bea5a7c10f675dcc26d'
# Set locally by the explicit actual-compile gate, never fabricated source defaults.
RECEIPT_SHA=ACK_SHA=OPERATION_SHA=REPLAY_SHA=None
def verify(root,build,receipt_sha,ack_sha):
    root=Path(root)
    c.need(all(type(x) is str and re.fullmatch('[0-9a-f]{64}',x) for x in (receipt_sha,ack_sha)),'Explicit actual successful compile and ACK identities')
    raw=c.read(root/'retrieval-manifest.json');c.need(c.identity(raw)['sha256']==receipt_sha,'Exact actual successful receipt');receipt=c.closed_json(raw)
    c.need(receipt['job']==c.COMPILE_JOB and type(receipt['returncode']) is int and receipt['returncode']==0,'Successful exact compiler job')
    def record(name):
        raw=c.read(root/name);c.need(c.identity(raw)==receipt['files'][name],'Authenticated compiler evidence '+name)
        return c.closed_json(raw)
    op=record('operation.json');compiler=record('logs/compile.status.json');initialized=record('initialized-memory.json')
    c.need(op['status']==c.COMPILE_STATUS and op['candidate_manifest_sha256']==c.CANDIDATE_SHA
        and op['compile_invocations']==1 and op['runtime_sessions_requested']==0,'Genuine completed compile, not format-failure exception')
    c.need(compiler['known_terminated'] is True and compiler['returncode']==0 and compiler['status']=='PASS_COMMAND'
        and compiler['termination'] is None,'Clean compiler custody')
    for key in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'):
        c.need(not compiler[key],'No compiler failure '+key)
    c.need(c.identity(c.read(HERE/'elf_metadata.py'))['sha256']==INSPECTOR_SHA,'Exact corrected metadata inspector')
    spec=importlib.util.spec_from_file_location('halo_v4_actual_initializer',HERE/'elf_metadata.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    raw=c.read(root/'initializer-manifest.json');c.need(c.identity(raw)['sha256']==c.INITIALIZER_SHA,'Exact authored metadata')
    proof=m.inspect_build(build,c.closed_json(raw));c.need(proof==initialized,'All actual loaded initializer bytes match successful compiler proof')
    wrapper=c.closed_json(c.read(HERE/'initializer-replay.json'))
    c.need(wrapper==dict(status='PASS_ACTUAL_SUCCESSFUL_COMPILE_INITIALIZERS',compile_receipt_sha256=receipt_sha,
        compile_ack_sha256=ack_sha,initializer_proof=proof),'Source-bound successful initializer snapshot')
    return proof,dict(original_status=c.COMPILE_STATUS,original_returncode=0,original_receipt_sha256=receipt_sha,
        format_failure_exception_used=False,actual_initializer_objects_verified=72,original_failure_relabelled=False)
