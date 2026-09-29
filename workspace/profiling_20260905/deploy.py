"""Upload one verified archive into one fresh profiling namespace."""
import argparse
import hashlib
import json
from pathlib import Path
import shlex
import subprocess

HERE=Path(__file__).resolve().parent
SSH=['ssh','-i',r'C:\Users\eyupa\Desktop\crbrs.pem','-o','BatchMode=yes','-o','ConnectionAttempts=1','-o','ConnectTimeout=15','ubuntu@13.62.104.221']
REMOTE=r'''
import hashlib,io,json,pathlib,sys,tarfile
root=pathlib.Path(sys.argv[1])
assert root.parent==pathlib.Path('/home/ubuntu') and root.name.startswith('qeq-profile-20260905-')
data=sys.stdin.buffer.read()
assert hashlib.sha256(data).hexdigest()==sys.argv[2]
root.mkdir(mode=0o700,exist_ok=False)
with (root/'input-package.tar.gz').open('xb') as f: f.write(data)
with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as t:
    for m in t.getmembers():
        rel=pathlib.PurePosixPath(m.name)
        assert m.isfile() and not rel.is_absolute() and '..' not in rel.parts
        path=root.joinpath(*rel.parts)
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f: f.write(t.extractfile(m).read())
manifest=json.loads((root/'package_manifest.json').read_text())
for entry in manifest['files']:
    p=root/entry['path']
    assert p.stat().st_size==entry['bytes']
    assert hashlib.sha256(p.read_bytes()).hexdigest()==entry['sha256']
print(json.dumps({'status':'verified','root':str(root),'files':len(manifest['files']),'archive_sha256':sys.argv[2]}))
'''

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--version',required=True);args=parser.parse_args()
    assert args.version.isalnum()
    archive=HERE/f'package-{args.version}.tar.gz'
    data=archive.read_bytes(); sha=hashlib.sha256(data).hexdigest()
    root=f'/home/ubuntu/qeq-profile-20260905-{args.version}'
    cmd='python3 -c '+shlex.quote(REMOTE)+' '+shlex.quote(root)+' '+sha
    p=subprocess.run(SSH+[cmd],input=data,capture_output=True,timeout=120)
    result={'returncode':p.returncode,'stdout':p.stdout.decode(),'stderr':p.stderr.decode(),'remote_root':root,'archive_sha256':sha}
    with (HERE/f'deploy-{args.version}.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
    raise SystemExit(p.returncode)
