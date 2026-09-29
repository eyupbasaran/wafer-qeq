"""One read-only identification of the exact process blocking admission."""
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import time

BASE=Path(__file__).resolve().parent
REMOTE=r'''
import hashlib,json,os
from pathlib import Path
assert os.getuid()==1000
assert Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()=='41b13af5-1e8d-451a-95b9-897015cb561b'
p=Path('/proc/5277')
def identity():
    raw=(p/'stat').read_text();v=raw[raw.rfind(')')+2:].split()
    return dict(pid=5277,comm=raw[raw.find('(')+1:raw.rfind(')')],ppid=int(v[1]),pgid=int(v[2]),start_ticks=int(v[19]))
if not p.exists():
    print(json.dumps(dict(status='PROCESS_NO_LONGER_PRESENT',remote_writes=0)))
else:
    first=identity();assert first==dict(pid=5277,comm='squashfuse_ll',ppid=1,pgid=5277,start_ticks=691426)
    argv=(p/'cmdline').read_bytes();assert len(argv)<=8192
    assert hashlib.sha256(argv).hexdigest()=='c79dfd7da731c0fbce5eec173c4a9df7bced11f5059d80369702cecd180018e4'
    fds=sorted((p/'fd').iterdir());assert len(fds)<=64
    links={f.name:os.readlink(f) for f in fds}
    targets={name:os.readlink(p/name) for name in ('exe','cwd','root')}
    mounts=(p/'mountinfo').read_text();assert len(mounts)<=262144
    selected=[line for line in mounts.splitlines() if 'squash' in line or 'fuse' in line]
    assert len(selected)<=64
    second=identity();assert first==second
    print(json.dumps(dict(status='PASS_READ_ONLY_MOUNT_IDENTIFICATION',identity=first,
        argv=[s.decode('utf-8','replace') for s in argv.rstrip(b'\0').split(b'\0')],
        fd_targets=links,process_links=targets,mountinfo=selected,remote_writes=0)))
'''


def main():
    out=BASE/'mount-inspection-v1';out.mkdir(exist_ok=False)
    args=['C:/Windows/System32/OpenSSH/ssh.exe','-i','C:/Users/eyupa/Desktop/crbrs.pem',
        '-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=13.48.56.68',
        '-o','ConnectionAttempts=1','-o','ConnectTimeout=10','ubuntu@13.60.34.91',
        '/usr/bin/python3 -B -c '+shlex.quote(REMOTE)]
    with (out/'intent.json').open('x') as f:json.dump(dict(read_only=True,connections=1,retry=False),f)
    started=time.monotonic();run=subprocess.run(args,capture_output=True,timeout=40)
    for name,raw in [('stdout.txt',run.stdout),('stderr.txt',run.stderr)]:
        with (out/name).open('xb') as f:f.write(raw)
    value=dict(returncode=run.returncode,wall_seconds=time.monotonic()-started)
    if run.returncode==0:value.update(json.loads(run.stdout))
    with (out/'result.json').open('x') as f:json.dump(value,f,indent=2)
    print(json.dumps(value,indent=2));return run.returncode


if __name__=='__main__':raise SystemExit(main())
