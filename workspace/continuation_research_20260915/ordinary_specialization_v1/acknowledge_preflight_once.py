"""Acknowledge exactly one fully retrieved zero-compiler preflight failure."""
import importlib.util
import json
from pathlib import Path
import subprocess
import time

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('ordinary_ack_launch', HERE / 'launch_once.py')
launch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launch)
RECEIPT = '8cddf6254a6f3e7d986abefe6df936bb48cc1d1cb59914d1cdaf17aa31b50ef6'
JOB = 'resident-ordinary-specialized-compile-v1-20260915'
REMOTE = r'''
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
'''


def verify_local():
    attempt = HERE / 'compile-v1'
    result = json.loads(launch.t.regular_bytes(attempt / 'result.json'))
    intended = json.loads(launch.t.regular_bytes(attempt / 'intent.json'))['manifest']
    launch.t.need(result['status'] == 'PASS_COMPLETE_RETRIEVAL'
                  and result['receipt_sha256'] == RECEIPT and result['job'] == JOB,
                  'Exact successful retrieval before acknowledgment')
    complete = dict(job=JOB, returncode=result['operation_returncode'],
                    guard_phase='awaiting_results', shutdown_armed=False)
    proof = launch.verify_return(attempt / 'retrieved', intended, JOB, complete)
    launch.t.need(proof['receipt_sha256'] == RECEIPT and proof['files'] == 1023,
                  'Reverified exact 1023-file zero-compiler retrieval')
    op = proof['operation']
    launch.t.need(op['status'] == 'FAIL_PREFLIGHT' and op['error'] == "ValueError('Resource headroom')"
                  and op['compile_invocations'] == 0 and op['compile_labels'] == []
                  and op['runtime_sessions_requested'] == op['scientific_entrypoints'] == 0,
                  'Exact local zero-compiler resource failure')
    launch.t.need(all(not (attempt / 'retrieved' / n).exists() for n in ('logs', 'tmp', 'objects', 'pilot/build')),
                  'No compiler artifacts in local returned evidence')
    launch.t.need(launch.SSH[-2] == 'ubuntu@13.60.240.29', 'Exact current VM address')
    return proof


def main():
    verify_local()
    compile(REMOTE, 'receipt-only-acknowledgement', 'exec')
    out = HERE / 'acknowledgement-preflight-v1'
    out.mkdir(exist_ok=False)
    with (out / 'intent.json').open('x') as f:
        json.dump(dict(job=JOB, receipt_sha256=RECEIPT, ssh_processes=1, retry=False,
                       command=launch.SSH,
                       reason='Acknowledge preserved zero-compiler disk-headroom failure; no retry or threshold change'), f, indent=2)
    with (out / 'remote-query.py').open('x', encoding='utf8') as f:
        f.write(REMOTE)
    tick = time.monotonic()
    result = dict(status='FAIL_RECEIPT_ACKNOWLEDGEMENT', retry=False)
    try:
        with (out / 'stdout.txt').open('xb') as stdout, (out / 'stderr.txt').open('xb') as stderr:
            process = subprocess.run(launch.SSH, input=REMOTE.encode(), stdout=stdout, stderr=stderr, timeout=90)
        result['returncode'] = process.returncode
        if process.returncode:
            raise RuntimeError('Acknowledgement failed; no retry or bypass')
        result.update(json.loads((out / 'stdout.txt').read_text()))
    except BaseException as exc:
        result['error'] = repr(exc)
    result['wall_seconds'] = time.monotonic() - tick
    with (out / 'result.json').open('x') as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == 'PASS_EXACT_RECEIPT_ACKNOWLEDGED' else 2


if __name__ == '__main__':
    raise SystemExit(main())
