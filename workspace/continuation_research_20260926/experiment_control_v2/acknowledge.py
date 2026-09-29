"""Acknowledge one fully retrieved compile; immediately cancel shutdown arming."""
import argparse
import json
from pathlib import Path
import control as c

REMOTE=r'''
import hashlib,json,os,pathlib,subprocess
P=pathlib.Path
def need(ok,message):
    if not ok:raise ValueError(message)
need(P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()==manifest['instance_id'],'Pinned instance')
need(P('/proc/sys/kernel/random/boot_id').read_text().strip()==manifest['boot_id'],'Pinned boot')
root=P(manifest['namespace']);job=manifest['job']
need(root.is_dir() and not root.is_symlink() and root.stat().st_uid==1000,'Owned namespace')
raw=(root/'retrieval-manifest.json').read_bytes()
need(hashlib.sha256(raw).hexdigest()==receipt_sha,'Exact retrieved remote receipt')
receipt=json.loads(raw);need(receipt['job']==job,'Exact job')
for name in ('bootstrap-owner.json','supervisor-owner.json'):
    owner=json.loads((root/'.transport'/name).read_bytes())
    try:
        s=(P('/proc')/str(owner['pid'])/'stat').read_text();f=s[s.rfind(')')+2:].split()
        need(f[0]=='Z' or int(f[19])!=owner['start_ticks'],'Operation process must be terminal')
    except FileNotFoundError:pass
operation=json.loads((root/'operation.json').read_bytes())
need(operation['runtime_sessions_requested']==0 and operation['compile_invocations'] in (0,1),'Compile-only outcome')
if operation['compile_invocations']:
    need(json.loads((root/'logs/compile.status.json').read_bytes())['known_terminated'] is True,'Compiler terminal')
for p in P('/proc').glob('[0-9]*/comm'):
    try:
        name=p.read_text().strip().lower();s=p.with_name('stat').read_text()
        if s[s.rfind(')')+2:].split()[0]=='Z':continue
    except FileNotFoundError:continue
    need(not any(v in name for v in ('cslc','ld.lld','simfab','simulator','apptainer','singularity','cs_python')),'Conflicting compute work')
g=P('/opt/waferqeq-vm-guard/v1/guard.py')
need(not g.is_symlink() and hashlib.sha256(g.read_bytes()).hexdigest()==manifest['guard_sha256'],'Guard identity')
guard=['sudo','-n','/usr/bin/python3',str(g)]
before=json.loads(subprocess.check_output(guard+['--dry-run','status'],timeout=20))['state']
need(before['jobs'][job]['phase']=='awaiting_results' and before['jobs'][job]['exit_code']==receipt['returncode'],'Exact awaiting result')
need(all(v['phase']=='received' for k,v in before['jobs'].items() if k!=job),'Other jobs closed')
need(before['requested'] is False and before['deadline_uptime'] is None,'Keep-on state before ACK')
received=json.loads(subprocess.check_output(guard+['received',job,'--receipt',receipt_sha],timeout=20))['state']
final=json.loads(subprocess.check_output(guard+['cancel'],timeout=20))['state']
need(final['requested'] is False and final['deadline_uptime'] is None,'Shutdown unarmed after ACK')
need(final['jobs'][job]['phase']=='received' and final['jobs'][job]['receipt_sha256']==receipt_sha,'Exact acknowledgement')
need({k:v for k,v in final['jobs'].items() if k!=job}=={k:v for k,v in before['jobs'].items() if k!=job},'Other jobs unchanged')
print(json.dumps(dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=job,receipt_sha256=receipt_sha,
    shutdown_requested=False,deadline_uptime=None,all_jobs_received=all(v['phase']=='received' for v in final['jobs'].values()),
    remote_evidence_modified=False)))
'''

def verify(output):
    p=c.prepared(output);m=p['manifest'];target=output/'retrieval-v1/retrieved'
    result=json.loads(c.regular(output/'retrieval-v1/result.json'))
    receipt_raw=c.regular(target/'retrieval-manifest.json');receipt=json.loads(receipt_raw)
    c.need(result['status']=='PASS_COMPLETE_RETRIEVAL' and result['job']==m['job']==receipt['job'],'Successful exact retrieval')
    c.need(c.ident(receipt_raw)['sha256']==result['receipt_sha256'],'Preserved local receipt')
    for name,pin in receipt['files'].items():c.safe(name);c.need(c.ident(c.regular(target/name))==pin,'All local evidence retained')
    c.need(json.loads(c.regular(target/'package-manifest.json'))==m,'Package binding')
    for name,pin in m['files'].items():c.need(c.ident(c.regular(target/name))==pin,'Package remained exact')
    operation=json.loads(c.regular(target/'operation.json'))
    c.need(operation==result['operation'] and receipt['returncode']==result['operation_returncode'],'Bounded operation outcome')
    if operation['compile_invocations']:
        c.need(json.loads(c.regular(target/'logs/compile.status.json'))['known_terminated'] is True,'Local compiler termination')
    return p,result

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--verify-only',action='store_true');args=parser.parse_args()
    p,result=verify(args.output)
    if args.verify_only:
        print(json.dumps(dict(status='PASS_LOCAL_ACK_REVIEW_ONLY',receipt_sha256=result['receipt_sha256'])));return
    code='manifest='+repr(p['manifest'])+'\nreceipt_sha='+repr(result['receipt_sha256'])+'\n'+REMOTE
    capture,stdout=c.run_once(args.output,'acknowledgement-v1',p['command'],code,120)
    value=json.loads(stdout)
    c.need(value['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and value['receipt_sha256']==result['receipt_sha256'],'Exact returned ACK')
    c.save(capture/'result.json',value);print(json.dumps(value,indent=2))

if __name__=='__main__':main()
