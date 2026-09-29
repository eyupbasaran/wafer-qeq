"""Read-only retrieval of failed compile diagnostics; keep all remote files."""
import base64
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import subprocess
import tarfile
from compile_once import SSH, save

HERE=Path(__file__).resolve().parent
CODE=r'''
import hashlib,base64,io,json,pathlib,tarfile
P=pathlib.Path
assert P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
root=P('/home/ubuntu/qeq-full3000-operator-20260912-compile-v1')
files={};excluded={}
for p in sorted(root.rglob('*')):
    assert not p.is_symlink()
    if not p.is_file():continue
    name=p.relative_to(root).as_posix()
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    entry=dict(bytes=p.stat().st_size,sha256=h.hexdigest())
    (excluded if name.startswith('tmp/') else files)[name]=entry
assert sum(e['bytes'] for e in files.values())<8*1024*1024
status=json.loads((root/'logs/compile.status.json').read_text())
assert status['known_terminated'] and status['timeout'] and status['returncode']==143
meta=dict(files=files,excluded_temporary_files=excluded,
          scope='Complete failed-compile source, logs, output metadata. Temporary compiler products hashed and retained remotely.',
          job='compile-v1-full3000-operator',returncode=2)
buf=io.BytesIO()
with tarfile.open(fileobj=buf,mode='w:gz') as tar:
    for name in files:tar.add(root/name,arcname=name,recursive=False)
    raw=json.dumps(meta,indent=2).encode();m=tarfile.TarInfo('retrieval-manifest.json');m.size=len(raw);tar.addfile(m,io.BytesIO(raw))
raw=buf.getvalue()
print(json.dumps(dict(sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode())))
'''


def main():
    target=HERE/'compile-v1/recovery-v1';target.mkdir(exist_ok=False)
    save(target/'intent.json',dict(action='read_only_failed_compile_evidence_retrieval',remote_writes=0,ssh_processes=1))
    p=subprocess.run(SSH,input=CODE.encode(),capture_output=True,timeout=120)
    for name,raw in [('stdout.txt',p.stdout),('stderr.txt',p.stderr)]:
        with (target/name).open('xb') as f:f.write(raw)
    if p.returncode:
        save(target/'result.json',dict(status='FAIL_RECOVERY',returncode=p.returncode));return 2
    frame=json.loads(p.stdout);raw=base64.b64decode(frame['base64'],validate=True)
    assert hashlib.sha256(raw).hexdigest()==frame['sha256']
    with (target/'evidence.tar.gz').open('xb') as f:f.write(raw)
    out=target/'retrieved';out.mkdir()
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as tar:
        members=tar.getmembers();assert len(set(m.name for m in members))==len(members)
        assert sum(m.size for m in members)<16*1024*1024
        for m in members:
            name=PurePosixPath(m.name)
            assert m.isfile() and not name.is_absolute() and '..' not in name.parts and '\\' not in m.name and ':' not in m.name
            path=out/m.name;path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('xb') as f:f.write(tar.extractfile(m).read())
    manifest=json.loads((out/'retrieval-manifest.json').read_text())
    for name,spec in manifest['files'].items():
        b=(out/name).read_bytes();assert len(b)==spec['bytes'] and hashlib.sha256(b).hexdigest()==spec['sha256']
    intended=json.loads((HERE/'compile-v1/intent.json').read_text())['manifest']['files']
    assert all(manifest['files'][n]==spec for n,spec in intended.items())
    record=dict(status='PASS_COMPLETE_RETRIEVAL',job=manifest['job'],
                receipt_sha256=hashlib.sha256((out/'retrieval-manifest.json').read_bytes()).hexdigest(),
                files=len(manifest['files']),temporary_files_retained_remotely=len(manifest['excluded_temporary_files']),
                operation=json.loads((out/'operation.json').read_text()),
                scope=manifest['scope'])
    save(target/'result.json',record);print(json.dumps(record,indent=2));return 0


if __name__=='__main__':raise SystemExit(main())
