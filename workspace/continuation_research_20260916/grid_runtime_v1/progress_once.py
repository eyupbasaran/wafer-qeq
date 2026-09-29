"""One read-only observation of three files in the exact active runtime namespace."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time

HERE=Path(__file__).resolve().parent
JOB='resident-grid50x30-runtime-v1-20260916'
SSH=['C:/Windows/System32/OpenSSH/ssh.exe','-i','C:/Users/eyupa/Desktop/crbrs.pem',
     '-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=13.48.56.68',
     '-o','ConnectionAttempts=1','-o','ConnectTimeout=10','-o','ServerAliveInterval=5',
     '-o','ServerAliveCountMax=2','ubuntu@16.171.5.14','/usr/bin/python3 -B -']
REMOTE=r'''
import datetime,json,os,pathlib,signal,stat
P=pathlib.Path
TAIL=16*1024
def need(ok,message):
    if not ok:raise ValueError(message)
def tail_record(path):
    if not path.exists():
        need(not path.is_symlink(),'No dangling evidence symlink')
        return dict(exists=False)
    before=path.lstat()
    need(stat.S_ISREG(before.st_mode) and before.st_uid==1000,'Owned regular evidence file')
    offset=max(0,before.st_size-TAIL)
    with path.open('rb') as stream:
        stream.seek(offset)
        raw=stream.read(min(TAIL,before.st_size-offset))
    after=path.lstat()
    return dict(exists=True,size_before=before.st_size,size_after=after.st_size,
        tail_offset=offset,tail_bytes=len(raw),tail_utf8=raw.decode('utf8',errors='replace'),
        observed_stable=before.st_size==after.st_size and before.st_mtime_ns==after.st_mtime_ns
                        and before.st_ino==after.st_ino)
signal.alarm(20)
need(os.getuid()==1000,'Ordinary ubuntu UID')
need(P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830','Pinned VM instance')
root=P('/home/ubuntu/qeq-resident-pcg-grid50x30-20260916-runtime-v1')
need(root.is_dir() and not root.is_symlink() and root.stat().st_uid==1000,'Exact active runtime namespace')
for name in ('logs','output'):
    path=root/name
    need(not path.is_symlink(),'No evidence directory symlink')
    if path.exists():need(path.is_dir() and path.stat().st_uid==1000,'Owned evidence directory')
records={name:tail_record(root/name) for name in ('logs/runtime.stderr','logs/runtime.status.json','output/result.json')}
signal.alarm(0)
print(json.dumps(dict(status='PASS_READ_ONLY_RUNTIME_OBSERVATION',job='resident-grid50x30-runtime-v1-20260916',
    namespace=str(root),utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=records,
    maximum_tail_bytes_per_file=TAIL,remote_writes=0,guard_operations=0,runtime_calls=0,compiler_calls=0,
    scope='Single file observation; active logs may grow and absence is not a failure verdict.')))
'''


def observe():
    compile(REMOTE,'read-only-runtime-progress','exec')
    out=HERE/'progress-v1'
    out.mkdir(exist_ok=False)
    with (out/'intent.json').open('x',encoding='utf8') as stream:
        json.dump(dict(job=JOB,ssh_processes_requested=1,automatic_retry=False,command=SSH,
            remote_query_sha256=hashlib.sha256(REMOTE.encode()).hexdigest(),timeout_seconds=30,
            read_only_paths=['logs/runtime.stderr','logs/runtime.status.json','output/result.json'],
            max_tail_bytes_per_file=16384),stream,indent=2)
    with (out/'remote-query.py').open('x',encoding='utf8') as stream:stream.write(REMOTE)
    result=dict(status='FAIL_READ_ONLY_RUNTIME_OBSERVATION',ssh_processes_requested=1,automatic_retry=False,
                remote_completion_confirmed=False)
    started=time.monotonic()
    try:
        with (out/'stdout.txt').open('xb') as stdout,(out/'stderr.txt').open('xb') as stderr:
            process=subprocess.run(SSH,input=REMOTE.encode(),stdout=stdout,stderr=stderr,timeout=30)
        result.update(returncode=process.returncode,ssh_known_terminated=True)
        if process.returncode!=0:raise RuntimeError('Sole observation failed; no retry')
        answer=json.loads((out/'stdout.txt').read_text())
        if answer['status']!='PASS_READ_ONLY_RUNTIME_OBSERVATION' or answer['job']!=JOB:
            raise ValueError('Exact read-only observation identity required')
        if set(answer['files'])!={'logs/runtime.stderr','logs/runtime.status.json','output/result.json'}:
            raise ValueError('Exact three-file observation only')
        if any(row.get('tail_bytes',0)>16384 for row in answer['files'].values()):
            raise ValueError('Bounded tail exceeded')
        result.update(answer,remote_completion_confirmed=True)
    except BaseException as exc:result['error']=repr(exc)
    result['wall_seconds']=time.monotonic()-started
    with (out/'result.json').open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2)
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS_READ_ONLY_RUNTIME_OBSERVATION' else 2


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--review',action='store_true');mode.add_argument('--observe-approved',action='store_true')
    args=parser.parse_args()
    if args.review:
        compile(REMOTE,'read-only-runtime-progress','exec')
        print(json.dumps(dict(status='PASS_LOCAL_OBSERVATION_REVIEW_ONLY',job=JOB,
            query_sha256=hashlib.sha256(REMOTE.encode()).hexdigest(),network_connections=0),indent=2))
    else:raise SystemExit(observe())
