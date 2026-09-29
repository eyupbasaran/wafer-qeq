"""Read-only retrieval of the completed buffer-fill experiment, including builds."""
import argparse
import hashlib
import io
import json
from pathlib import Path,PurePosixPath
import re
import shlex
import subprocess
import sys
import tarfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from deploy import SSH

REMOTE=r'''
import hashlib,io,json,pathlib,sys,tarfile
root=pathlib.Path('/home/ubuntu/qeq-zero-fill-20260905-v1')
assert (root/'completed.json').is_file() or (root/'failure.json').is_file()
files=[]
for name in ('captures','logs','builds','zero_fill_changes','repeat-control-v1'):
    parent=root/name
    if parent.exists():files.extend(p for p in parent.rglob('*') if p.is_file() and not p.is_symlink())
for name in ('package_manifest.json','experiment_builds.json','prior_profile_completion.json',
             'run_profile.py','run_zero_fill.py','launcher.log','launch.json','completed.json','failure.json'):
    p=root/name
    if p.is_file():files.append(p)
records=[]
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz') as archive:
    for p in sorted(files):
        data=p.read_bytes();rel=p.relative_to(root).as_posix()
        records.append({'path':rel,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
        info=tarfile.TarInfo(rel);info.size=len(data);archive.addfile(info,io.BytesIO(data))
    data=json.dumps({'root':str(root),'files':records},indent=2).encode()
    info=tarfile.TarInfo('retrieval_manifest.json');info.size=len(data);archive.addfile(info,io.BytesIO(data))
'''


def snapshot_name(value):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}',value):
        raise argparse.ArgumentTypeError('Snapshot name must be a safe basename of 1-80 letters, digits, underscores or hyphens')
    if value.upper() in {'CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(1,10)],*[f'LPT{i}' for i in range(1,10)]}:
        raise argparse.ArgumentTypeError('Snapshot name is reserved on Windows')
    return value


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot-name',type=snapshot_name,default='evidence-v1')
    args=parser.parse_args()
    archive=HERE/(args.snapshot_name+'.tar.gz')
    root=HERE/args.snapshot_name
    if archive.exists() or root.exists():
        raise FileExistsError('Snapshot archive or directory already exists; choose a fresh --snapshot-name')
    with archive.open('xb') as f:
        p=subprocess.run(SSH+['python3 -c '+shlex.quote(REMOTE)],stdout=f,stderr=subprocess.PIPE,timeout=180)
    if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace'))
    root.mkdir(exist_ok=False)
    with tarfile.open(archive,'r:gz') as tar:
        for member in tar.getmembers():
            rel=PurePosixPath(member.name)
            assert member.isfile() and not rel.is_absolute() and '..' not in rel.parts and '\\' not in member.name
            dest=root.joinpath(*rel.parts);dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as f:f.write(tar.extractfile(member).read())
    manifest=json.loads((root/'retrieval_manifest.json').read_text())
    for entry in manifest['files']:
        p=root/entry['path']
        assert p.stat().st_size==entry['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==entry['sha256']
    print(json.dumps({'status':'retrieved-and-hash-verified','files':len(manifest['files']),
                      'root':str(root),'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest()}))
