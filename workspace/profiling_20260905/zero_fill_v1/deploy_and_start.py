"""Upload once into a fresh namespace and start a file-backed worker."""
import hashlib
from datetime import datetime,timezone
import json
from pathlib import Path
import shlex
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from deploy import SSH

REMOTE=r'''
import hashlib,io,json,pathlib,subprocess,sys,tarfile
root=pathlib.Path('/home/ubuntu/qeq-zero-fill-20260905-v1')
data=sys.stdin.buffer.read()
assert hashlib.sha256(data).hexdigest()==sys.argv[1]
root.mkdir(mode=0o700,exist_ok=False)
with (root/'input-package.tar.gz').open('xb') as f:f.write(data)
with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as archive:
    for member in archive.getmembers():
        rel=pathlib.PurePosixPath(member.name)
        assert member.isfile() and not rel.is_absolute() and '..' not in rel.parts
        dest=root.joinpath(*rel.parts);dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as f:f.write(archive.extractfile(member).read())
manifest=json.loads((root/'package_manifest.json').read_text())
for entry in manifest['files']:
    p=root/entry['path']
    assert p.stat().st_size==entry['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==entry['sha256']
with (root/'launcher.log').open('xb') as log:
    proc=subprocess.Popen([sys.executable,'-u','-B',str(root/'run_zero_fill.py')],cwd=root,
                          stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                          start_new_session=True,close_fds=True)
record={'status':'verified-and-worker-started','root':str(root),'pid':proc.pid,
        'archive_sha256':sys.argv[1],'files':len(manifest['files'])}
with (root/'launch.json').open('x') as f:json.dump(record,f,indent=2)
print(json.dumps(record))
'''


if __name__=='__main__':
    data=(HERE/'package-v1.tar.gz').read_bytes()
    archive_sha=hashlib.sha256(data).hexdigest()
    cmd='python3 -c '+shlex.quote(REMOTE)+' '+archive_sha
    with (HERE/'launch-intent-v1.json').open('x') as f:
        json.dump({'created_utc':datetime.now(timezone.utc).isoformat(),'archive_sha256':archive_sha,
                   'remote_root':'/home/ubuntu/qeq-zero-fill-20260905-v1','automatic_retry':False},f,indent=2)
    try:
        proc=subprocess.run(SSH+[cmd],input=data,capture_output=True,timeout=120)
        record={'returncode':proc.returncode,'stdout':proc.stdout.decode(),'stderr':proc.stderr.decode()}
    except Exception as error:
        record={'returncode':None,'error':repr(error),'remote_launch_state':'unknown; inspect read-only before any action',
                'stdout':(getattr(error,'stdout',None) or b'').decode(errors='replace'),
                'stderr':(getattr(error,'stderr',None) or b'').decode(errors='replace')}
    with (HERE/'deploy-v1.json').open('x') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2))
    raise SystemExit(record['returncode'] if record['returncode'] is not None else 1)
