"""Acknowledge one verified full-grid compile, then cancel its shutdown countdown."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import time

HERE = Path(__file__).resolve().parent
LAUNCH_SHA = 'ab14a2a2a0f5f3bb8f38f8454cb85d6af9c756a8f0e47c19f1c2ba46cfd40eef'
if hashlib.sha256((HERE / 'launch_once.py').read_bytes()).hexdigest() != LAUNCH_SHA:
    raise ValueError('Preserved launch verifier identity changed')
spec = importlib.util.spec_from_file_location('grid50_ack_launch', HERE / 'launch_once.py')
launch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launch)
JOB = 'resident-clockfix50x30-compile-v1-20260916'

REMOTE = r'''
import copy,hashlib,json,os,pathlib,signal,subprocess
P=pathlib.Path
def need(ok,message):
    if not ok: raise RuntimeError(message)
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
signal.alarm(85)
need(os.getuid()==1000,'Ubuntu UID')
need(P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830','Exact VM')
guard=P('/opt/waferqeq-vm-guard/v1/guard.py')
need(not guard.is_symlink() and sha(guard)=='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83','Guard identity')
root=P('/home/ubuntu/qeq-resident-pcg-clockfix50x30-20260916-compile-v1')
need(root.is_dir() and not root.is_symlink() and root.stat().st_uid==1000,'Preserved namespace identity')
receipt=root/'retrieval-manifest.json'
need(receipt.is_file() and not receipt.is_symlink() and sha(receipt)==expected,'Exact fully verified receipt')
manifest=json.loads(receipt.read_text())
job='resident-clockfix50x30-compile-v1-20260916'
need(manifest['job']==job and manifest['guard_phase']=='awaiting_results' and manifest['shutdown_armed'] is False,'Exact operation identity')
for name in ('operation.json','logs/compile.status.json'):
    p=root/name
    need(p.is_file() and not p.is_symlink() and p.stat().st_size==manifest['files'][name]['bytes']
         and sha(p)==manifest['files'][name]['sha256'],'Preserved custody record')
op=json.loads((root/'operation.json').read_text()); status=json.loads((root/'logs/compile.status.json').read_text())
need(op['compile_invocations']==1 and op['compile_labels']==['compile'] and
     op['runtime_sessions_requested']==op['scientific_entrypoints']==0,'Single compile and no runtime')
need(op['status']=='PASS_COMPILER_EXIT_ONLY_UNQUALIFIED' and op['compile_passed'] is True
     and op['compiler_returncode']==0 and manifest['returncode']==0,'Full-grid compiler exit passed')
need(status['known_terminated'] is True and status['timeout'] is False and status['returncode']==0 and
     status['descendants_after_leader_exit']==[],'Captured compiler custody complete')
def census():
    busy=[]
    for p in P('/proc').glob('[0-9]*/comm'):
        try:
            name=p.read_text().strip().lower(); raw=p.with_name('stat').read_text()
            fields=raw[raw.rfind(')')+2:].split()
        except FileNotFoundError: continue
        if fields[0]!='Z' and any(word in name for word in ('cslc','ld.lld','simfab','simulator','apptainer','singularity')):
            busy.append(dict(pid=int(p.parent.name),name=name))
    need(not busy,'Live compiler/linker/container/simulator prevents acknowledgement: '+repr(busy))
    return busy
census()
cmd=['sudo','-n','/usr/bin/python3',str(guard)]
before=json.loads(subprocess.check_output(cmd+['status'],timeout=20))
pending={k:v for k,v in before['state']['jobs'].items() if v['phase']!='received'}
need(set(pending)=={job} and pending[job]['phase']=='awaiting_results','Only this job awaits delivery')
need(pending[job]['exit_code']==manifest['returncode'],'Guard exit matches fully retrieved compile')
need(before['state']['requested'] is False and before['state']['deadline_uptime'] is None,'Pending job holds shutdown')
expected_jobs=copy.deepcopy(before['state']['jobs'])
expected_jobs[job].update(phase='received',receipt_sha256=expected)
after=json.loads(subprocess.check_output(cmd+['received',job,'--receipt',expected],timeout=20))
need(after['state']['jobs']==expected_jobs,'Only exact received transition changes the job ledger')
need(all(v['phase']=='received' for v in after['state']['jobs'].values()),'All captured jobs delivered')
need(after['state']['requested'] is True,'Acknowledgement rearms installed guard')
cancelled=json.loads(subprocess.check_output(cmd+['cancel'],timeout=20))
need(cancelled['state']['jobs']==expected_jobs,'Cancel preserves complete job ledger')
need(cancelled['state']['requested'] is False and cancelled['state']['deadline_uptime'] is None
     and cancelled['state']['phase']=='idle' and cancelled['would_request_poweroff'] is False,
     'Shutdown countdown cancelled during authorized continuation')
census(); need(sha(receipt)==expected,'Preserved receipt unchanged')
signal.alarm(0)
print(json.dumps(dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=job,receipt_sha256=expected,
    other_jobs_unchanged=True,exact_received_transition_only=True,all_jobs_received=True,
    live_compiler_linker_container_simulator=[],guard_phase=cancelled['state']['phase'],guard_busy=cancelled.get('busy'),
    compile_invocations=0,runtime_sessions=0,explicit_poweroff_invocations=0,
    acknowledgement_rearmed_timer=True,shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None)))
'''


def remote_query(receipt):
    launch.t.need(re.fullmatch(r'[0-9a-f]{64}', receipt) is not None, 'Explicit SHA-256 receipt required')
    query = 'expected=' + repr(receipt) + '\n' + REMOTE
    compile(query, 'receipt-only-acknowledgement', 'exec')
    return query


def verify_local(receipt):
    remote_query(receipt)
    attempt = HERE / 'compile-v1'
    result = json.loads(launch.t.regular_bytes(attempt / 'result.json'))
    intended = json.loads(launch.t.regular_bytes(attempt / 'intent.json'))['manifest']
    launch.t.need(result['status'] == 'PASS_COMPLETE_RETRIEVAL'
                  and result['receipt_sha256'] == receipt and result['job'] == JOB,
                  'Exact successful retrieval before acknowledgment')
    complete = dict(job=JOB, returncode=result['operation_returncode'],
                    guard_phase='awaiting_results', shutdown_armed=False)
    proof = launch.verify_return(attempt / 'retrieved', intended, complete)
    launch.t.need(proof['receipt_sha256'] == receipt, 'Reverified all local returned files')
    op = proof['operation']
    launch.t.need(proof['operation_returncode'] == 0 and op['status'] == 'PASS_COMPILER_EXIT_ONLY_UNQUALIFIED'
                  and op['compile_passed'] is True and op['compile_labels'] == ['compile'],
                  'Exact successful full-grid compile before acknowledgment')
    status = json.loads(launch.t.regular_bytes(attempt / 'retrieved/logs/compile.status.json'))
    launch.t.need(status['known_terminated'] is True and status['timeout'] is False
                  and status['returncode'] == 0 and status['descendants_after_leader_exit'] == [],
                  'Compiler custody complete')
    launch.t.need(launch.SSH[-2] == 'ubuntu@16.171.5.14', 'Exact current VM address')
    return proof


def acknowledge(receipt):
    proof = verify_local(receipt)
    query = remote_query(receipt)
    out = HERE / 'acknowledgement-v1'
    out.mkdir(exist_ok=False)
    launch.t.save(out / 'intent.json', dict(job=JOB, receipt_sha256=receipt, local_verified_files=proof['files'],
        ssh_processes=1, retry=False, command=launch.SSH, timeout_seconds=100,
        reason='Acknowledge exact retrieved compile and cancel countdown during authorized continuation'))
    with (out / 'remote-query.py').open('x', encoding='utf8') as f:
        f.write(query)
    tick = time.monotonic()
    result = dict(status='FAIL_RECEIPT_ACKNOWLEDGEMENT', retry=False, ssh_processes_requested=1)
    try:
        with (out / 'stdout.txt').open('xb') as stdout, (out / 'stderr.txt').open('xb') as stderr:
            process = subprocess.run(launch.SSH, input=query.encode(), stdout=stdout, stderr=stderr, timeout=100)
        result.update(returncode=process.returncode, ssh_known_terminated=True)
        launch.t.need(process.returncode == 0, 'Acknowledgment failed; no retry or bypass')
        answer = json.loads((out / 'stdout.txt').read_text())
        launch.t.need(answer['status'] == 'PASS_EXACT_RECEIPT_ACKNOWLEDGED' and answer['job'] == JOB
                      and answer['receipt_sha256'] == receipt and answer['all_jobs_received'] is True
                      and answer['exact_received_transition_only'] is True
                      and answer['shutdown_timer_cancelled'] is True
                      and answer['final_shutdown_requested'] is False and answer['final_deadline_uptime'] is None,
                      'Exact acknowledgment and cancellation evidence')
        result.update(answer)
    except BaseException as exc:
        result['error'] = repr(exc)
        result['remote_completion_confirmed'] = False
    else:
        result['remote_completion_confirmed'] = True
    result['wall_seconds'] = time.monotonic() - tick
    launch.t.save(out / 'result.json', result)
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == 'PASS_EXACT_RECEIPT_ACKNOWLEDGED' else 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipt-sha256', required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--review', action='store_true')
    mode.add_argument('--acknowledge-approved', action='store_true')
    args = parser.parse_args()
    if args.review:
        proof = verify_local(args.receipt_sha256)
        print(json.dumps(dict(status='PASS_LOCAL_ACKNOWLEDGMENT_REVIEW_ONLY', job=JOB,
            receipt_sha256=args.receipt_sha256, files=proof['files'], network_connections=0), indent=2))
    else:
        raise SystemExit(acknowledge(args.receipt_sha256))


