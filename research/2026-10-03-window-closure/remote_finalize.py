"""Deadline-only closure, never scientific execution. PAYLOAD is local receipt."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import time

P=Path
JOB='openmm-linux-20261003-v1'
ROOT=P('/run/qeq-openmm-20261003-v2')
GUARD=P('/opt/waferqeq-vm-guard/v1/guard.py')
assert time.time()>=dt.datetime(2026,10,3,10,tzinfo=dt.timezone.utc).timestamp()
signal.alarm(110)
assert P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
boot=P('/proc/sys/kernel/random/boot_id').read_text().strip()
assert boot=='f8e6ec29-0289-483e-b26e-de0fb325fd54'
assert hashlib.sha256(GUARD.read_bytes()).hexdigest()=='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
assert PAYLOAD['receipt']['job']==JOB
raw=PAYLOAD['receipt_text'].encode()
receipt_sha=hashlib.sha256(raw).hexdigest()
assert receipt_sha==PAYLOAD['receipt_sha256']
assert json.loads(raw)==PAYLOAD['receipt']

def guard(*args):
    r=subprocess.run(['sudo','-n','python3',str(GUARD),*args],capture_output=True,text=True,timeout=15)
    assert r.returncode==0,(args,r.returncode,r.stderr)
    return json.loads(r.stdout)

before=guard('--dry-run','status')
state=before['state']
assert state['requested'] is False and state['deadline_uptime'] is None
assert state['jobs'][JOB]['phase']=='active','Do not repeat a possibly completed finish/receipt operation'
assert all(v['phase']=='received' for k,v in state['jobs'].items() if k!=JOB)
assert all(x==f'process:{os.getpid()}:python3' for x in before['busy']),before['busy']
for row in PAYLOAD['receipt']['retrieved_stage_identities']:
    identity=row['identity']
    identity_path=ROOT/row['stage']/'identity.json'
    assert hashlib.sha256(identity_path.read_bytes()).hexdigest()==row['identity_sha256']
    assert identity['boot_id']==boot
    p=P('/proc')/str(identity['pid'])/'stat'
    if p.exists():
        fields=p.read_text().split(') ',1)[1].split()
        assert fields[0]=='Z' or fields[19]!=str(identity['start_ticks']),'Recorded science process still active'

assert sum(p.stat().st_size for p in ROOT.rglob('*') if p.is_file())+len(raw)<512*1024**2
dest=ROOT/'window-finalization-v1'
dest.mkdir(mode=0o700,exist_ok=False)
with (dest/'local-preservation-receipt.json').open('xb') as f:
    f.write(raw)
assert hashlib.sha256((dest/'local-preservation-receipt.json').read_bytes()).hexdigest()==receipt_sha
finished=guard('finish',JOB,'--exit-code','0')
assert finished['state']['jobs'][JOB]['phase']=='awaiting_results'
print(json.dumps({'phase':'finished','job':JOB,'receipt_sha256':receipt_sha}),flush=True)
try:
    received=guard('received',JOB,'--receipt',receipt_sha)
finally:
    # A received call arms shutdown; preserve the explicit keep-on policy.
    cancelled=guard('cancel')
final=guard('--dry-run','status')
fstate=final['state']
assert not fstate['requested'] and fstate['deadline_uptime'] is None
assert fstate['jobs'][JOB]['phase']=='received' and fstate['jobs'][JOB]['receipt_sha256']==receipt_sha
assert {k:v for k,v in fstate['jobs'].items() if k!=JOB}=={k:v for k,v in state['jobs'].items() if k!=JOB}
assert all(x==f'process:{os.getpid()}:python3' for x in final['busy']),final['busy']
print(json.dumps({'phase':'FINAL','utc_epoch':time.time(),'job':JOB,'receipt_sha256':receipt_sha,
 'boot_id':boot,'idle_except_this_observer':True,'shutdown_requested':False,
 'deadline_uptime':None,'all_jobs_received':True,'job_count':len(fstate['jobs']),
 'old_jobs_unchanged':True,'new_science_started':False,'machine_stopped':False,
 'evidence_deleted':False,'guard':final}),flush=True)
