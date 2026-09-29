
import hashlib,json,os,pathlib,subprocess
P=pathlib.Path
def need(ok,message):
    if not ok: raise RuntimeError(message)
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
need(os.getuid()==1000,'Ubuntu UID')
need(P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830','Exact VM')
guard=P('/opt/waferqeq-vm-guard/v1/guard.py')
need(not guard.is_symlink() and sha(guard)=='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83','Guard identity')
root=P('/home/ubuntu/qeq-resident-pcg-ordinary-specialized-20260915-compile-v1')
need(root.is_dir() and not root.is_symlink() and root.stat().st_uid==1000,'Preserved namespace identity')
receipt=root/'retrieval-manifest.json'
expected='8cddf6254a6f3e7d986abefe6df936bb48cc1d1cb59914d1cdaf17aa31b50ef6'
need(receipt.is_file() and not receipt.is_symlink() and sha(receipt)==expected,'Exact fully verified receipt')
manifest=json.loads(receipt.read_text())
job='resident-ordinary-specialized-compile-v1-20260915'
need(manifest['job']==job and manifest['guard_phase']=='awaiting_results','Exact operation identity')
for name in ('operation.json','resources.json'):
    p=root/name
    need(not p.is_symlink() and sha(p)==manifest['files'][name]['sha256'],'Preserved preflight custody record')
op=json.loads((root/'operation.json').read_text())
need(op['status']=='FAIL_PREFLIGHT' and op['error']=="ValueError('Resource headroom')" and
     op['compile_invocations']==0 and op['compile_labels']==[] and
     op['runtime_sessions_requested']==op['scientific_entrypoints']==0,'Exact zero-compiler resource preflight failure')
need(all(not (root/n).exists() and not (root/n).is_symlink() for n in ('logs','tmp','objects','pilot/build')),
     'No compiler logs, temporary work, collected objects or build tree')
need(not any(n.startswith(('logs/','tmp/','objects/','pilot/build/')) for n in manifest['files']),
     'Receipt contains no compiler-created evidence')
resources=json.loads((root/'resources.json').read_text())
need(resources==dict(available_memory_bytes=15697305600,disk_free_bytes=3190247424),
     'Exact measured resource failure, without relaxing the threshold')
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
