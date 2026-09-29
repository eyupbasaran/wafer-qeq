"""One exact preserved format-check failure with separately verified actual ELF bytes."""
import importlib.util
from pathlib import Path
import contract as c
HERE=Path(__file__).resolve().parent
RECEIPT_SHA='2290b3db41813e110f462a6283590eaf52742da17e6479e92ae0d277bd6d1110'
OPERATION_SHA='d57af8326cb523798a5bf4d795812a6c32b40d771c1392fbcfd7ba0e9539aeba'
ACK_SHA='a83395459582f2dec145b4404a24a79d5421cb998f5031d065931095eab71fb9'
REPLAY_SHA='95746541b8bf9a1c1b8f5932564529e759f70615d4aa2cd49de07da390990132'
INSPECTOR_SHA='6469be27235e969c7ee21443a29dcc7d7c7d7d2ceaec4bea5a7c10f675dcc26d'
def verify(root,build,receipt_sha,ack_sha):
    root=Path(root)
    c.need(receipt_sha==RECEIPT_SHA and ack_sha==ACK_SHA,'Only exact resolved format-check outcome')
    raw=c.read(root/'retrieval-manifest.json');c.need(c.identity(raw)['sha256']==RECEIPT_SHA,'Preserved failed receipt');receipt=c.closed_json(raw)
    c.need(type(receipt['returncode']) is int and receipt['returncode']==2,'Original failure returncode remains2')
    raw=c.read(root/'operation.json');c.need(c.identity(raw)['sha256']==OPERATION_SHA and c.identity(raw)==receipt['files']['operation.json'],'Exact original failure operation')
    op=c.closed_json(raw);c.need(op['status']=='FAIL_INITIALIZERS' and op['error']=="ValueError('NOBITS fully inside PT_LOAD zero-fill tail')"
        and op['candidate_manifest_sha256']==c.CANDIDATE_SHA and op['compile_invocations']==1 and op['runtime_sessions_requested']==0,'Exact format failure, no general bypass')
    raw=c.read(root/'logs/compile.status.json');c.need(c.identity(raw)==receipt['files']['logs/compile.status.json'],'Compiler process evidence')
    compiler=c.closed_json(raw);c.need(compiler['known_terminated'] is True and compiler['returncode']==0 and compiler['status']=='PASS_COMMAND','Actual successful compiler, resolved process')
    for n in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'):
        c.need(not compiler.get(n),'No compiler failure flag '+n)
    raw=c.read(HERE/'initializer-replay.json');c.need(c.identity(raw)['sha256']==REPLAY_SHA,'Separate reviewed saved initializer replay');replay=c.closed_json(raw)
    c.need(replay['status']=='PASS_ADDITIVE_SAVED_ELF_INITIALIZER_REPLAY' and replay['original_operation_status']=='FAIL_INITIALIZERS'
        and replay['original_operation_returncode']==2 and replay['original_receipt_sha256']==RECEIPT_SHA and replay['preserved_failure_relabelled'] is False,'Do not relabel original failure')
    raw=c.read(HERE/'elf_metadata.py');c.need(c.identity(raw)['sha256']==INSPECTOR_SHA,'Exact corrected inspector')
    spec=importlib.util.spec_from_file_location('runtime_halo_initializer',HERE/'elf_metadata.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    raw=c.read(root/'initializer-manifest.json');c.need(c.identity(raw)['sha256']==c.INITIALIZER_SHA,'Exact authored initializer identities')
    proof=m.inspect_build(build,c.closed_json(raw));c.need(proof==replay['initializer_proof'],'All actual compiled file bytes replay identically')
    return proof,dict(original_status='FAIL_INITIALIZERS',original_returncode=2,original_receipt_sha256=RECEIPT_SHA,
        separate_initializer_replay_sha256=REPLAY_SHA,actual_file_backed_NOBITS_bytes_verified=144,original_failure_relabelled=False)
