"""Guarded one-PE packing source compile control. No retries, runtime, cleanup or shutdown."""
import argparse, base64, hashlib, importlib.util, json, subprocess, sys, time
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PRIOR=Path('C:\\Users\\eyupa\\Documents\\Cerebras 2\\continuation_research_20260923\\row_owned_1d_baseline_v1\\packing_tax_runtime_control_v2')
SUPPORT_ROOT=ROOT/'continuation_research_20260923/compensated_arithmetic_probe_v1'
ACK_TEMPLATE=ROOT/'continuation_research_20260923/parallel_checkpoint_screen_v1/runtime_control_v1/acknowledge_once.py'
CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/packing_tax_falsifier_v1/candidate-descriptor-v1'
ORIGINAL=ROOT/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1'
CANDIDATE_SHA='4487047315c012434d74cd558ebb62d7866399005cfc1c29c2f4621a6f8975df'
INITIALIZER_SHA=None
TRANSPORT=ROOT/'continuation_research_20260912/full3000_operator_v1/runtime_once.py'
INITIALIZER_HELPER_SHA='aee81af3d53619d992ac3a626acbb3e697900afb3100e5055e6ef4f4652a3ebd'
TRANSPORT_SHA='dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335'
PRIOR_JOB='qeq-packing-tax1pe-runtime-v2-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-packing-tax1pe-20260923-runtime-v2'
SSH=['C:/Windows/System32/OpenSSH/ssh.exe','-i','C:/Users/eyupa/Desktop/crbrs.pem',
     '-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=13.48.56.68',
     '-o','ConnectionAttempts=1','-o','ConnectTimeout=10','-o','ServerAliveInterval=15',
     '-o','ServerAliveCountMax=2','ubuntu@13.60.34.91','/usr/bin/python3 -B -']

def need(ok,label):
    if not ok:raise ValueError(label)

CUSTODY_SOURCE="\ndef validate_custody(operation, lookup):\n    count=operation['compile_invocations']; sessions=operation['runtime_sessions_requested']\n    need(type(count) is int and count in (0,1) and type(sessions) is int and sessions==0, 'Compile-only bounded counts')\n    stages={'FAIL_PREFLIGHT':0,'FAIL_COMPILE':1,'FAIL_MEMORY':1,'FAIL_INITIALIZERS':1,\n            'FAIL_POSTCOMPILE':1,'PASS_COMPILED_DESCRIPTOR_PACKING_ONE_PE':1}\n    need(operation['status'] in stages and stages[operation['status']]==count, 'Exact compile stage')\n    if count:\n        status=lookup('logs/compile.status.json')\n        need(status['known_terminated'] is True and type(status['returncode']) is int, 'Compiler custody')\n        if operation['status']!='FAIL_COMPILE':\n            need(status['status']=='PASS_COMMAND' and status['returncode']==0\n                 and not any(status[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded',\n                     'hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'))\n                 and status['termination'] is None, 'Later stage requires successful clean compiler')\n"
exec(CUSTODY_SOURCE)

def changed(source,old,new):
    need(source.count(old)==1,'Unique derivation anchor: '+old[:70]);return source.replace(old,new,1)

def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m

raw=TRANSPORT.read_bytes();need(hashlib.sha256(raw).hexdigest()==TRANSPORT_SHA,'Pinned transport')
t=load(TRANSPORT,'micro_transport')
r=load(HERE/'remote.py','micro_remote')
# Retain the original receipt/path/hash verifier, extending only its command-custody check.
start=raw.decode().index('def verify_return(');end=raw.decode().index('\n\ndef launch(',start)
verify=raw.decode()[start:end]
a=verify.index("    need(operation['compile_invocations'] == 0")
b=verify.index('    return dict(',a)
verify=verify[:a]+"    validate_custody(operation,lambda name:json.loads((target/name).read_text()))\n"+\
    "    need(type(manifest['returncode']) is int and manifest['returncode']==(0 if operation['status']=='PASS_COMPILED_DESCRIPTOR_PACKING_ONE_PE' else 2),'Outcome matches operation exit')\n"+\
    "    need(operation['compile_invocations'] or not (target/'logs/compile.status.json').exists(),'No unrecorded compiler')\n"+\
    "    need(operation['runtime_sessions_requested'] or not (target/'logs/runtime.status.json').exists(),'No unrecorded runtime')\n"+verify[b:]
t.__dict__['validate_custody']=validate_custody
exec(compile(verify,str(TRANSPORT)+'#micro-custody','exec'),t.__dict__)

PRIOR_EXPECTED_RECEIPT='71cc2252cfa13a5bb92e3885c7078a10ceb28d912d3b6d27516c18d7bc3afe63'
EXPECTED_FINAL_AUDIT_SHA='74e46fd10f4ace5b29191c555aed61be9fc086122d2df736470b626e69428f19'
PRIOR_PINS={'launch_once.py': '004597da882c09b99e2a36f2e2e9d97892b2b4c486d33b647fb85d3abafef6f6', 'remote_once.py': 'd2fadd29c2742a0498269add76bacd2e70f1ace8811dd68d5a87fb0ff2c29935', 'acknowledge_once.py': '04b1fe35b8b0626ed4d4d5a80b3fa0315a3ee6d4b57fb0d7a4437e09f58be0b0'}
FINAL_AUDIT_PATH=HERE.parent/'exact-gather-final-audit-v1/result.json'

def prior(receipt):
    import derive
    return derive.predecessor(receipt)

def bootstrap():
    import derive
    return derive.bootstrap_source()[0]

def verify_sources_contract(candidate,initializer=None):
    need(candidate['schema']=='descriptor-dsd-packing-microkernel-source-v1' and candidate['status']=='PASS_FROZEN_SOURCE_ONLY' and candidate['abi_version']==2,'Exact reviewed descriptor ABI2')
    need(candidate['params']=={'cases': 14, 'capacity': 1276, 'descriptor_capacity': 834} and candidate['geometry']==dict(width=1,height=1),'Exact three parameters')
    need(set(candidate['source_files'])=={'source/kernel.csl','source/layout.csl'} and set(candidate['host_files'])=={'driver.py','contract.py','scalar_contract.py'},'Closed CSL and host source inventories')
    need(candidate['exports']=={'run_config': [8], 'local_masks': [100], 'farther_masks': [104], 'rank_prefix': [26], 'incoming_counts': [25], 'outgoing_counts': [26], 'row_bits': [240], 'rx_bits': [241], 'tx0': [241], 'tx1': [241], 'compact_bits': [2552], 'valid_bits': [40], 'status': [20], 'time_words': [30], 'descriptor_words': [2502], 'descriptor_offsets': [54]} and candidate['export_types']=={'run_config': 'u32', 'local_masks': 'u32', 'farther_masks': 'u32', 'rank_prefix': 'u32', 'incoming_counts': 'u32', 'outgoing_counts': 'u32', 'row_bits': 'u32', 'rx_bits': 'u32', 'tx0': 'u32', 'tx1': 'u32', 'compact_bits': 'u32', 'valid_bits': 'u32', 'status': 'u32', 'time_words': 'u16', 'descriptor_words': 'u16', 'descriptor_offsets': 'u16'},'Exact u16 descriptor/u32 payload ABI')
    need(candidate['entrypoints']==['begin_case','step_band'] and candidate['SDK_calls']==350 and candidate['SDK_sessions']==1 and candidate['H2D_calls']==798 and candidate['D2H_calls']==2352,'Complete future14case envelope')
    need(candidate['maximum_RHS']==2 and candidate['storage_stride']==2 and candidate['added_PE_payload_bytes']==5112,'Exact fixed descriptor capacity')
    need(candidate['fixture']=={'manifest_sha256': '3241d346724e4ec5093660d53e3ff3289f193c0211a4ad2d115ab6f4287a4ef7', 'descriptor_archive_sha256': '296ce0a0e68b726540de8db63fa7eb0885a7c8ad143f58fe2c922568f2db515d', 'scalar_manifest_sha256': '254e0af3a7f6b9b2594fa76acf08972d5fef9d82cf734a786e06b0fede6b9040', 'scalar_input_sha256': 'e6133b4bf9fa2bd1951ca14287c56caced272f910846403a814ba57cbd0d5179'},'Exact future input fixture; no input bytes in compiler package')
    need(all(candidate[k] is False for k in ('oracle_remote','native_execution','compile_qualified','full_solver_fit','performance_qualified')),'No source-only native promotion')


def package_paths():
    raw=t.regular_bytes(CANDIDATE/'manifest.json');need(t.sha(raw)==CANDIDATE_SHA,'Exact reviewed candidate')
    cm=json.loads(raw);verify_sources_contract(cm)
    actual={p.relative_to(CANDIDATE).as_posix() for p in (CANDIDATE/'source').rglob('*') if p.is_file()}
    need(actual==set(cm['source_files']),'Closed two-file source tree')
    paths={}
    for name,pin in cm['source_files'].items():
        t.safe_name(name);p=CANDIDATE/name;need(t.item(t.regular_bytes(p))==pin,'Exact source '+name);paths[name]=p
    paths.update({'candidate-manifest.json':CANDIDATE/'manifest.json','remote.py':HERE/'remote.py',
      'process_support.py':SUPPORT_ROOT/'attempt-v1/retrieved/process_support.py','elf_gate.py':SUPPORT_ROOT/'attempt-v1/retrieved/elf_gate.py'})
    for name,pin in {'process_support.py':'944baa8444c9720a812b8f2f4e4d5f02342df889650df2c22db27e3e2071712d',
      'elf_gate.py':'49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'}.items():need(t.sha(t.regular_bytes(paths[name]))==pin,'Pinned helper '+name)
    need(set(paths)=={'source/kernel.csl','source/layout.csl','candidate-manifest.json','remote.py','process_support.py','elf_gate.py'},'No oracle, fixture, driver or scientific matrix in compile package')
    return paths

def qualification_paths():
    import derive
    return derive.qualification_paths()

def prepare(receipt):
    predecessor=prior(receipt);paths=package_paths();files={n:t.regular_bytes(p) for n,p in paths.items()}
    qualification={n:t.item(t.regular_bytes(p)) for n,p in qualification_paths().items()}
    for name in ('tests-v2/result.json','integration-tests-v1/result.json','candidate-source-tests','candidate-input-tests'):
        v=json.loads(t.regular_bytes(qualification_paths()[name]))
        need(type(v['returncode']) is int and v['returncode']==0 and v['known_terminated'] is True
             and v['passed'] is True and v['failure'] is None,'Local qualification succeeded: '+name)
    # Exact completed and acknowledged q55 predecessor is preserved; this operation only compiles the packing microkernel.
    pins=dict(files={n:t.item(v) for n,v in files.items()},local_qualification=qualification,
        control=t.item(t.regular_bytes(Path(__file__))),candidate_manifest_sha256=CANDIDATE_SHA,
        predecessor=predecessor)
    need(sum(map(len,files.values()))<=64*1024**2,'Bounded source-only compile package')
    bootstrap();t.save(HERE/'preparation.json',pins)
    print(json.dumps(dict(status='PASS_LOCAL_PREPARATION_ONLY',files=len(files),
        bytes=sum(map(len,files.values())),network_connections=0)))

def payload():
    pins=json.loads(t.regular_bytes(HERE/'preparation.json'))
    predecessor=prior(pins['predecessor']['receipt_sha256'])
    need(predecessor==pins['predecessor'],'Frozen predecessor receipt, ACK and custody files')
    need(pins['control']==t.item(t.regular_bytes(Path(__file__))),'Frozen control')
    files={name:t.regular_bytes(path) for name,path in package_paths().items()}
    need({name:t.item(v) for name,v in files.items()}==pins['files'],'Exact package bytes')
    for name,path in qualification_paths().items():
        need(t.item(t.regular_bytes(path))==pins['local_qualification'][name],'Frozen local qualification: '+name)
    return files,predecessor

def launch():
    import lifecycle
    return lifecycle.launch(sys.modules[__name__])

def ack_query(receipt):
    need(t.sha(t.regular_bytes(ACK_TEMPLATE))=='dcd40cb321072f99c216788dccbdcaae073cb153f55ff42f706beda44f36adcc','Pinned acknowledgement template')
    old=load(ACK_TEMPLATE,'compile_previous_ack').REMOTE
    old=old.replace('qeq-parallel-checkpoint55-runtime-v1-20260923',r.JOB).replace('/home/ubuntu/qeq-parallel-checkpoint55-20260923-runtime-v1',r.NAMESPACE)
    a=old.index("need(type(op['compile_invocations'])")
    b=old.index('def census():',a)
    old=old[:a]+CUSTODY_SOURCE+"\nvalidate_custody(op,verified_record)\nsessions=op['runtime_sessions_requested']\n"+old[b:]
    old=changed(old,"validate_custody(op,verified_record)",
        "validate_custody(op,verified_record)\nneed(manifest['returncode']==(0 if op['status']=='PASS_COMPILED_DESCRIPTOR_PACKING_ONE_PE' else 2),'Preserved operation exit matches outcome')")
    return 'expected='+repr(receipt)+'\n'+old

def acknowledge(receipt,review=False):
    out=HERE/'attempt-v1';result=json.loads(t.regular_bytes(out/'result.json'))
    need(result['status']=='PASS_COMPLETE_RETRIEVAL' and result['receipt_sha256']==receipt,'Exact complete local retrieval')
    manifest=json.loads(t.regular_bytes(out/'intent.json'))['manifest']
    proof=t.verify_return(out/'retrieved',manifest,r.JOB,dict(job=r.JOB,returncode=result['operation_returncode'],guard_phase='awaiting_results',shutdown_armed=False))
    need(proof['receipt_sha256']==receipt,'All returned files reverified')
    query=ack_query(receipt);compile(query,'micro-ack','exec')
    if review:print(json.dumps(dict(status='PASS_LOCAL_ACK_REVIEW',receipt_sha256=receipt)));return 0
    target=HERE/'acknowledgement-v1';target.mkdir()
    t.save(target/'intent.json',dict(receipt_sha256=receipt,command=SSH,retry=False))
    with (target/'remote-query.py').open('x') as f:f.write(query)
    answer=dict(status='FAIL_ACKNOWLEDGEMENT',retry=False)
    try:
        with (target/'stdout.txt').open('xb') as stdout,(target/'stderr.txt').open('xb') as stderr:
            p=subprocess.run(SSH,input=query.encode(),stdout=stdout,stderr=stderr,timeout=100)
        answer.update(returncode=p.returncode,ssh_known_terminated=True);need(p.returncode==0,'No acknowledgement retry')
        got=json.loads((target/'stdout.txt').read_text())
        need(got['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and got['job']==r.JOB and got['receipt_sha256']==receipt
             and got['all_jobs_received'] is True and got['shutdown_timer_cancelled'] is True
             and got['final_shutdown_requested'] is False and got['final_deadline_uptime'] is None,'Exact ACK and cancelled countdown')
        need(got['acknowledged_operation_status']==proof['operation']['status']
             and got['acknowledged_operation_returncode']==proof['operation_returncode'],'Recorded outcome unchanged')
        answer.update(got);answer['remote_completion_confirmed']=True
    except BaseException as exc:answer.update(error=repr(exc),remote_completion_confirmed=False)
    t.save(target/'result.json',answer);print(json.dumps(answer,indent=2))
    return 0 if answer.get('remote_completion_confirmed') else 2

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('prepare','review','launch','collect','progress','ack-review','ack'))
    p.add_argument('--receipt');p.add_argument('--prior-receipt');p.add_argument('--wait-seconds',type=int,default=900)
    a=p.parse_args()
    if a.mode=='prepare':prepare(a.prior_receipt)
    elif a.mode=='review':
        files,_=payload();bootstrap();print(json.dumps(dict(status='PASS_LOCAL_REVIEW',files=len(files),network_connections=0)))
    elif a.mode=='launch':raise SystemExit(launch())
    elif a.mode in ('collect','progress'):
        import lifecycle
        raise SystemExit(lifecycle.collect(sys.modules[__name__],a.wait_seconds,a.mode=='progress'))
    else:raise SystemExit(acknowledge(a.receipt,a.mode=='ack-review'))
