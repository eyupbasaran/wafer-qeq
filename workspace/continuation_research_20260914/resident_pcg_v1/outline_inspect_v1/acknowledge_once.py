"""Acknowledge this fully retrieved job once, before user-authorized VM stop."""
import json
from pathlib import Path
import subprocess
import time
import launch_once as launch

HERE=Path(__file__).resolve().parent
RECEIPT='0bf05dc5b13b72827cdbf921483dc2e6a112324137982ef818d97d2e2a91644d'
JOB='resident-outline-inspect-compile-v1-20260914'
REMOTE=r'''
import hashlib,json,os,pathlib,subprocess
P=pathlib.Path
def need(ok,message):
    if not ok: raise RuntimeError(message)
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
need(os.getuid()==1000,'Ubuntu UID')
need(P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830','Exact VM')
guard=P('/opt/waferqeq-vm-guard/v1/guard.py')
need(not guard.is_symlink() and sha(guard)=='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83','Guard identity')
root=P('/home/ubuntu/qeq-resident-pcg-outline-inspect-20260914-compile-v1')
need(root.is_dir() and not root.is_symlink() and root.stat().st_uid==1000,'Preserved namespace identity')
receipt=root/'retrieval-manifest.json'
expected='0bf05dc5b13b72827cdbf921483dc2e6a112324137982ef818d97d2e2a91644d'
need(receipt.is_file() and not receipt.is_symlink() and sha(receipt)==expected,'Exact fully verified receipt')
manifest=json.loads(receipt.read_text())
job='resident-outline-inspect-compile-v1-20260914'
need(manifest['job']==job and manifest['guard_phase']=='awaiting_results','Exact operation identity')
for name in ('operation.json','logs/pilot.status.json'):
    p=root/name
    need(not p.is_symlink() and sha(p)==manifest['files'][name]['sha256'],'Preserved custody record')
op=json.loads((root/'operation.json').read_text()); status=json.loads((root/'logs/pilot.status.json').read_text())
need(op['compile_invocations']==1 and op['compile_labels']==['pilot'] and
     op['runtime_sessions_requested']==op['scientific_entrypoints']==0,'Single compile and no runtime')
need(status['known_terminated'] is True and status['timeout'] is False and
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
after=json.loads(subprocess.check_output(cmd+['received',job,'--receipt',expected],timeout=20))
need(after['state']['jobs'][job]['phase']=='received' and
     after['state']['jobs'][job]['receipt_sha256']==expected,'Exact target acknowledgement')
others=lambda x:{k:v for k,v in x['state']['jobs'].items() if k!=job}
need(others(before)==others(after),'Other job ledger entries unchanged')
need(all(v['phase']=='received' for v in after['state']['jobs'].values()),'All captured jobs delivered')
census(); need(sha(receipt)==expected,'Preserved receipt unchanged')
print(json.dumps(dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=job,receipt_sha256=expected,
    other_jobs_unchanged=True,all_jobs_received=True,live_compiler_linker_container_simulator=[],
    guard_phase=after['state']['phase'],guard_busy=after.get('busy'),
    compile_invocations=0,runtime_sessions=0,shutdown_requested_by_this_script=False)))
'''

def main():
    attempt=HERE/'compile-v1'
    r=json.loads(launch.t.regular_bytes(attempt/'result.json'))
    intended=json.loads(launch.t.regular_bytes(attempt/'intent.json'))['manifest']
    launch.t.need(r['status']=='PASS_COMPLETE_RETRIEVAL' and r['receipt_sha256']==RECEIPT and r['job']==JOB,
                  'Exact successful retrieval before acknowledgment')
    complete=dict(job=JOB,returncode=r['operation_returncode'],guard_phase='awaiting_results',shutdown_armed=False)
    proof=launch.verify_return(attempt/'retrieved',intended,JOB,complete)
    launch.t.need(proof['receipt_sha256']==RECEIPT,'Reverified all local returned files')
    compile(REMOTE,'receipt-only-acknowledgement','exec')
    out=HERE/'acknowledgement-v1';out.mkdir(exist_ok=False)
    with (out/'intent.json').open('x') as f: json.dump(dict(job=JOB,receipt_sha256=RECEIPT,
        ssh_processes=1,retry=False,reason='User requested VM stop after the experiment; acknowledge verified results first'),f,indent=2)
    with (out/'remote-query.py').open('x',encoding='utf8') as f:f.write(REMOTE)
    tick=time.monotonic(); result=dict(status='FAIL_RECEIPT_ACKNOWLEDGEMENT',retry=False)
    try:
        with (out/'stdout.txt').open('xb') as stdout,(out/'stderr.txt').open('xb') as stderr:
            p=subprocess.run(launch.SSH,input=REMOTE.encode(),stdout=stdout,stderr=stderr,timeout=90)
        result['returncode']=p.returncode
        if p.returncode:raise RuntimeError('Acknowledgement failed; no retry or stop bypass')
        result.update(json.loads((out/'stdout.txt').read_text()))
    except BaseException as exc:result['error']=repr(exc)
    result['wall_seconds']=time.monotonic()-tick
    with (out/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' else 2

if __name__=='__main__':raise SystemExit(main())
