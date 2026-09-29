expected='0e32735a268a978c033f57b3b94f1e021f72eb329a93e0bdd289b5edfcd208b1'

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
root=P('/home/ubuntu/qeq-compensated-arithmetic-probe-20260923-v1')
need(root.is_dir() and not root.is_symlink() and root.stat().st_uid==1000,'Preserved namespace identity')
receipt=root/'retrieval-manifest.json'
need(receipt.is_file() and not receipt.is_symlink() and sha(receipt)==expected,'Exact fully verified receipt')
manifest=json.loads(receipt.read_text())
job='qeq-compensated-arithmetic-probe-v1-20260923'
need(manifest['job']==job and manifest['guard_phase']=='awaiting_results' and manifest['shutdown_armed'] is False,'Exact operation identity')
def verified_record(name):
    p=root/name
    need(p.is_file() and not p.is_symlink() and p.stat().st_size==manifest['files'][name]['bytes']
         and sha(p)==manifest['files'][name]['sha256'],'Preserved custody record')
    return json.loads(p.read_text())
op=verified_record('operation.json')

def validate_custody(operation, lookup):
    count=operation['compile_invocations']; sessions=operation['runtime_sessions_requested']
    need(type(count) is int and count in (0,1) and type(sessions) is int and sessions in (0,1), 'Bounded compile/runtime count')
    stages={'FAIL_PREFLIGHT':(0,0),'FAIL_COMPILE':(1,0),'FAIL_MEMORY':(1,0),
            'FAIL_RUNTIME':(1,1),'FAIL_POSTRUN':(1,1),'PASS_MICROTEST_READBACK_ONLY':(1,1)}
    need(operation['status'] in stages and stages[operation['status']]==(count,sessions), 'Exact stage and command counts')
    def clean(status):
        return (status['status']=='PASS_COMMAND' and status['returncode']==0
            and status['known_terminated'] is True
            and not any(status[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded',
                'hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'))
            and status['termination'] is None)
    if count:
        status=lookup('logs/compile.status.json')
        need(status['known_terminated'] is True and type(status['returncode']) is int, 'Compiler custody')
        if operation['status']!='FAIL_COMPILE':need(clean(status), 'Later stages require successful compile')
    if sessions:
        status=lookup('logs/runtime.status.json')
        need(status['known_terminated'] is True and type(status['returncode']) is int, 'Runtime custody')
        if operation['status']!='FAIL_RUNTIME':need(clean(status), 'Post-runtime stages require successful runtime')
    if operation['status']=='PASS_MICROTEST_READBACK_ONLY':
        need(clean(status), 'Success requires both commands')

validate_custody(op,verified_record)
need(manifest['returncode']==(0 if op['status']=='PASS_MICROTEST_READBACK_ONLY' else 2),'Preserved operation exit matches outcome')
sessions=op['runtime_sessions_requested']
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
need(pending[job]['exit_code']==manifest['returncode'],'Pending guard job matches retrieved operation exit')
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
    acknowledged_operation_status=op['status'],acknowledged_operation_returncode=manifest['returncode'],
    acknowledged_runtime_sessions=sessions,scientific_success_required=False,
    acknowledgement_rearmed_timer=True,shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None)))
