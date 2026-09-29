"""Read back the exact new namespace manifest and files with exclusive local writes."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import PurePosixPath
import shlex
import subprocess
import tarfile
from probe_vm import HERE, HOST, KEY

REMOTE=r'''
import hashlib,json,os,pathlib,platform,sys,tarfile
root=pathlib.Path('/home/ubuntu/qeq-water3000-source-20260909-v1')
if os.getuid()!=1000 or platform.node()!='ip-172-31-47-234' or root.is_symlink() or root.stat().st_uid!=1000:
    raise RuntimeError('Unexpected evidence identity')
m=root/'evidence-manifest.json'
if m.is_symlink(): raise RuntimeError('Unexpected manifest kind')
manifest=json.loads(m.read_text())
members=[]
for name,meta in sorted(manifest.items()):
    rel=pathlib.PurePosixPath(name)
    if rel.is_absolute() or '..' in rel.parts or str(rel)!=name: raise RuntimeError('Unsafe manifest name')
    p=root/name
    if any(parent.is_symlink() for parent in [p,*p.parents] if parent!=root.parent):
        raise RuntimeError('Symlink in evidence path')
    if not p.is_file() or p.stat().st_size!=meta['size']: raise RuntimeError('Evidence size changed '+name)
    with p.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=meta['sha256']: raise RuntimeError('Evidence digest changed '+name)
    members.append((p,name))
members.append((m,'evidence-manifest.json'))
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz') as t:
    for p,name in members: t.add(p,arcname=name,recursive=False)
'''

def digest(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    capture=json.loads((HERE/'launch-capture.json').read_text())
    launch=json.loads(capture['stdout'])
    expected=launch['evidence_manifest']
    expected['evidence-manifest.json']={'sha256':launch['manifest_sha256']}
    with (HERE/'retrieval-intent.json').open('x',encoding='utf8') as f:
        json.dump({'utc':datetime.now(timezone.utc).isoformat(),'host':HOST,
            'scope':'read-only retrieval of the new water source namespace',
            'remote_script_sha256':hashlib.sha256(REMOTE.encode()).hexdigest()},f,indent=2)
    cmd=['ssh','-i',str(KEY),'-o','BatchMode=yes','-o','ConnectionAttempts=1','-o','ConnectTimeout=15',
         '-o','StrictHostKeyChecking=yes',HOST,'python3 -B -c '+shlex.quote(REMOTE)]
    archive=HERE/'retrieved-evidence.tar.gz'
    with archive.open('xb') as output:
        try:
            p=subprocess.run(cmd,stdout=output,stderr=subprocess.PIPE,timeout=180)
            record={'returncode':p.returncode,'stderr':p.stderr.decode('utf8',errors='replace')}
        except subprocess.TimeoutExpired as exc:
            record={'returncode':None,'failure':'retrieval timeout; no retry',
                    'stderr':(exc.stderr or b'').decode('utf8',errors='replace')}
    record.update(archive_size=archive.stat().st_size,archive_sha256=digest(archive))
    with (HERE/'retrieval-capture.json').open('x',encoding='utf8') as f: json.dump(record,f,indent=2)
    if record['returncode']!=0:
        print(json.dumps(record,indent=2)); return 1
    dest=HERE/'retrieved'
    with tarfile.open(archive,'r:gz') as t:
        members=t.getmembers()
        if len(members)!=len(expected) or {m.name for m in members}!=set(expected):
            raise ValueError('Retrieved archive file set mismatch')
        for m in members:
            rel=PurePosixPath(m.name)
            if not m.isfile() or rel.is_absolute() or '..' in rel.parts or str(rel)!=m.name:
                raise ValueError('Unsafe archive member')
            if 'size' in expected[m.name] and m.size!=expected[m.name]['size']:
                raise ValueError('Archive member size mismatch')
        dest.mkdir()
        for m in members:
            path=dest.joinpath(*PurePosixPath(m.name).parts)
            path.parent.mkdir(parents=True,exist_ok=True)
            h=hashlib.sha256()
            with t.extractfile(m) as source, path.open('xb') as out:
                while chunk:=source.read(1024*1024):
                    h.update(chunk); out.write(chunk)
            if h.hexdigest()!=expected[m.name]['sha256']: raise ValueError('Retrieved digest mismatch '+m.name)
    status={'verified':True,'file_count':len(expected),'archive_size':archive.stat().st_size,
            'all_file_sha256_match_launch':True,'retrieved_directory':str(dest)}
    with (HERE/'retrieval-verification.json').open('x',encoding='utf8') as f: json.dump(status,f,indent=2)
    print(json.dumps(status,indent=2)); return 0

if __name__=='__main__': raise SystemExit(main())
