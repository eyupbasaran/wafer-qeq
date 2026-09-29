expected='b38c08eeff75415801540c42a49d4a0a8fd68303c6412ca373fe0232fdf6a874'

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
