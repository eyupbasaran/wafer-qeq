"""Retrieve diagnostic evidence read-only, then verify every returned file."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import shlex
import subprocess
import tarfile

from deploy import SSH

HERE=Path(__file__).resolve().parent
REMOTE=r'''
import hashlib,io,json,pathlib,sys,tarfile
root=pathlib.Path(sys.argv[1]); completed_only=sys.argv[2]=='1'; files=[]
for name in ('captures','logs','generated','repeat-control-v1'):
    parent=root/name
    if not parent.exists():continue
    if completed_only and name=='captures':
        for capture in parent.iterdir():
            if (capture/'result.json').is_file():
                files.extend(p for p in capture.rglob('*') if p.is_file() and not p.is_symlink())
    elif completed_only and name=='logs':
        for record in parent.glob('*.json'):
            files.append(record)
            log=record.with_suffix('.log')
            if log.is_file():files.append(log)
    else:
        files.extend(p for p in parent.rglob('*') if p.is_file() and not p.is_symlink())
for name in ('package_manifest.json','host-oracle.json','run_profile.py','run_campaign.py'):
    p=root/name
    if p.is_file():files.append(p)
files.extend(p for p in (root/'builds').glob('*/out.json') if p.is_file())
records=[]
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz') as t:
    for p in sorted(files):
        data=p.read_bytes(); rel=p.relative_to(root).as_posix()
        record={'path':rel,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()};records.append(record)
        info=tarfile.TarInfo(rel);info.size=len(data);t.addfile(info,io.BytesIO(data))
    data=json.dumps({'remote_root':str(root),'files':records},indent=2).encode()
    info=tarfile.TarInfo('retrieval_manifest.json');info.size=len(data);t.addfile(info,io.BytesIO(data))
'''

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--version',required=True)
    parser.add_argument('--snapshot');parser.add_argument('--completed-only',action='store_true');args=parser.parse_args()
    assert args.version.isalnum()
    assert args.snapshot is None or args.snapshot.isalnum()
    remote=f'/home/ubuntu/qeq-profile-20260905-{args.version}'
    stem=f'evidence-{args.version}'+(f'-{args.snapshot}' if args.snapshot else '')
    archive=HERE/f'{stem}.tar.gz'
    cmd='python3 -c '+shlex.quote(REMOTE)+' '+shlex.quote(remote)+' '+str(int(args.completed_only))
    with archive.open('xb') as f:
        p=subprocess.run(SSH+[cmd],stdout=f,stderr=subprocess.PIPE,timeout=180)
    if p.returncode:
        raise SystemExit(p.stderr.decode(errors='replace'))
    root=HERE/stem;root.mkdir()
    with tarfile.open(archive,'r:gz') as t:
        for m in t.getmembers():
            rel=Path(m.name)
            assert m.isfile() and not rel.is_absolute() and '..' not in rel.parts
            dest=root/rel;dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as f:f.write(t.extractfile(m).read())
    manifest=json.loads((root/'retrieval_manifest.json').read_text())
    for entry in manifest['files']:
        data=(root/entry['path']).read_bytes()
        assert len(data)==entry['bytes'] and hashlib.sha256(data).hexdigest()==entry['sha256']
    print(json.dumps({'verified_files':len(manifest['files']),'local_root':str(root),'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest()}))
