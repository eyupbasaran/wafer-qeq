"""Fresh package/deployment and read-only status/retrieval for probe qualification."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import shlex
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
PROFILE = HERE.parents[1]
PARENT = PROFILE / 'matched_paths_v1/package-v1'
REMOTE_ROOT = '/home/ubuntu/qeq-multirow-device-20260905-v1'
SSH = ['ssh', '-i', r'C:\Users\eyupa\Desktop\crbrs.pem', '-o', 'BatchMode=yes',
       '-o', 'ConnectionAttempts=1', '-o', 'ConnectTimeout=15', 'ubuntu@13.62.104.221']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    with path.open('x', encoding='utf-8') as f:
        json.dump(value, f, indent=2, sort_keys=True)


def package():
    old = json.loads((PARENT / 'package_manifest.json').read_text())
    assert sha(PARENT / 'package_manifest.json') == '6d58216f8d7a7dab458471b58d2a13328d840591781c4d8f1f9c6460da763b1f'
    for entry in old['files']:
        source = PARENT / entry['path']
        assert source.stat().st_size == entry['bytes'] and sha(source) == entry['sha256'], entry['path']
    # This record is created only after offline tests and source-specific review.
    qualification = json.loads((HERE / 'OFFLINE_QUALIFICATION.json').read_text())
    assert qualification['status'] == 'passed' and qualification['stage'] == 'probe-only'
    for name, expected in qualification['source_sha256'].items():
        assert sha(HERE / name) == expected, name
    root = HERE / 'package-v1'
    root.mkdir(exist_ok=False)
    for entry in old['files']:
        if not entry['path'].startswith('repo/'):
            continue
        source, dest = PARENT / entry['path'], root / entry['path']
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
    for name in ('reference.py', 'run_probe.py', 'run_campaign.py', 'test_reference.py',
                 'test_driver.py', 'OFFLINE_QUALIFICATION.json', 'PORT_REVIEW_CHECKLIST.md',
                 'SOURCE_PORT_LEDGER.md'):
        shutil.copyfile(HERE / name, root / name)
    shutil.copyfile(HERE.parent / 'packing.py', root / 'packing.py')
    shutil.copyfile(PROFILE / 'zero_fill_v1/inspect_builds.py', root / 'memory_inspection.py')
    for name in ('pe_multirow_control.csl', 'layout_multirow_control.csl'):
        shutil.copyfile(HERE / name, root / 'repo/experiments/006_cho105_sparse_wse' / name)
    parents = root / 'provenance'
    parents.mkdir()
    shutil.copyfile(PARENT / 'package_manifest.json', parents / 'parent_package_manifest.json')
    metadata = {'schema': 'qeq-multirow-probe-package-v1', 'remote_root': REMOTE_ROOT,
        'operations': ['compile-r1', 'compile-r3', 'probe-r1', 'probe-r3'],
        'sdk_image_sha256': old['sdk_image_sha256'],
        'scope': 'Simulator transfer/gather/SpMV/dot qualification; no full solve or performance claim.',
        'files': [{'path': p.relative_to(root).as_posix(), 'bytes': p.stat().st_size, 'sha256': sha(p)}
                  for p in sorted(root.rglob('*')) if p.is_file()]}
    write_json(root / 'package_manifest.json', metadata)
    archive = HERE / 'package-v1.tar.gz'
    with archive.open('xb') as f:
        with tarfile.open(fileobj=f, mode='w:gz') as tar:
            for p in sorted(root.rglob('*')):
                if p.is_file():
                    tar.add(p, arcname=p.relative_to(root).as_posix(), recursive=False)
    print(json.dumps({'status': 'packaged', 'files': len(metadata['files']),
        'archive_sha256': sha(archive), 'archive_bytes': archive.stat().st_size,
        'manifest_sha256': sha(root / 'package_manifest.json')}))


LAUNCH = r'''
import hashlib,io,json,pathlib,subprocess,sys,tarfile
root=pathlib.Path(sys.argv[1]);data=sys.stdin.buffer.read()
assert root.parent==pathlib.Path('/home/ubuntu') and root.name=='qeq-multirow-device-20260905-v1'
assert hashlib.sha256(data).hexdigest()==sys.argv[2]
root.mkdir(mode=0o700,exist_ok=False)
with (root/'input-package.tar.gz').open('xb') as f:f.write(data)
with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as tar:
    for member in tar.getmembers():
        rel=pathlib.PurePosixPath(member.name)
        assert member.isfile() and not rel.is_absolute() and '..' not in rel.parts and '\\' not in member.name
        dest=root.joinpath(*rel.parts);dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as f:f.write(tar.extractfile(member).read())
manifest=json.loads((root/'package_manifest.json').read_text())
for entry in manifest['files']:
    p=root/entry['path']
    assert p.stat().st_size==entry['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==entry['sha256']
with (root/'launcher.log').open('xb') as log:
    proc=subprocess.Popen([sys.executable,'-u','-B',str(root/'run_campaign.py')],cwd=root,
        stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,close_fds=True)
record={'status':'verified-and-worker-started','root':str(root),'pid':proc.pid,'archive_sha256':sys.argv[2]}
with (root/'launch.json').open('x') as f:json.dump(record,f,indent=2)
print(json.dumps(record))
'''

STATUS = r'''
import json,pathlib,sys
root=pathlib.Path(sys.argv[1]);result={'root':str(root),'exists':root.is_dir()}
for name in ('launch.json','preflight.json','completed.json','failure.json'):
    p=root/name
    if p.is_file():result[name]=json.loads(p.read_text())
for name in ('launcher.log','logs/compile-r1.log','logs/compile-r3.log','logs/probe-r1.log','logs/probe-r3.log'):
    p=root/name
    if p.is_file():result[name]={'bytes':p.stat().st_size,'tail':p.read_text(errors='replace')[-5000:]}
print(json.dumps(result,indent=2))
'''

RETRIEVE = r'''
import hashlib,io,json,pathlib,sys,tarfile
root=pathlib.Path(sys.argv[1]);assert (root/'completed.json').is_file() or (root/'failure.json').is_file()
files=[]
for name in ('captures','logs','builds'):
    folder=root/name
    if folder.is_dir():files.extend(p for p in folder.rglob('*') if p.is_file() and not p.is_symlink())
for p in root.iterdir():
    if p.is_file() and p.name!='input-package.tar.gz':files.append(p)
records=[]
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz') as tar:
    for p in sorted(files):
        data=p.read_bytes();relative=p.relative_to(root).as_posix()
        records.append({'path':relative,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
        info=tarfile.TarInfo(relative);info.size=len(data);tar.addfile(info,io.BytesIO(data))
    data=json.dumps({'root':str(root),'files':records},indent=2).encode()
    info=tarfile.TarInfo('retrieval_manifest.json');info.size=len(data);tar.addfile(info,io.BytesIO(data))
'''


def remote_command(code, *args):
    return SSH + ['python3 -c ' + shlex.quote(code) + ' ' + ' '.join(map(shlex.quote, args))]


def deploy():
    archive = HERE / 'package-v1.tar.gz'
    write_json(HERE / 'launch-intent-v1.json', {'utc': datetime.now(timezone.utc).isoformat(),
        'archive_sha256': sha(archive), 'scope': 'probe-only', 'automatic_retry': False})
    try:
        p = subprocess.run(remote_command(LAUNCH, REMOTE_ROOT, sha(archive)),
                           input=archive.read_bytes(), capture_output=True, timeout=120)
        record = {'returncode': p.returncode, 'stdout': p.stdout.decode(), 'stderr': p.stderr.decode()}
    except Exception as error:
        record = {'returncode': None, 'error': repr(error), 'remote_state': 'unknown; inspect read-only'}
    write_json(HERE / 'deploy-v1.json', record)
    print(json.dumps(record, indent=2))
    if record['returncode'] != 0:
        raise SystemExit(1)


def retrieve():
    archive, root = HERE / 'evidence-v1.tar.gz', HERE / 'evidence-v1'
    assert not root.exists() and not archive.exists(), 'No clobber: evidence already exists'
    with archive.open('xb') as f:
        p = subprocess.run(remote_command(RETRIEVE, REMOTE_ROOT), stdout=f, stderr=subprocess.PIPE, timeout=180)
    if p.returncode:
        raise RuntimeError(p.stderr.decode())
    root.mkdir(exist_ok=False)
    with tarfile.open(archive, 'r:gz') as tar:
        for member in tar.getmembers():
            rel = PurePosixPath(member.name)
            assert member.isfile() and not rel.is_absolute() and '..' not in rel.parts and '\\' not in member.name
            dest = root.joinpath(*rel.parts)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open('xb') as f:
                f.write(tar.extractfile(member).read())
    manifest = json.loads((root / 'retrieval_manifest.json').read_text())
    for entry in manifest['files']:
        p = root / entry['path']
        assert p.stat().st_size == entry['bytes'] and sha(p) == entry['sha256']
    print(json.dumps({'status': 'retrieved-and-verified', 'files': len(manifest['files']), 'archive_sha256': sha(archive)}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['package', 'deploy', 'status', 'retrieve'])
    args = parser.parse_args()
    if args.operation == 'status':
        p = subprocess.run(remote_command(STATUS, REMOTE_ROOT), capture_output=True, timeout=30)
        print(p.stdout.decode(errors='replace'))
        print(p.stderr.decode(errors='replace'), file=sys.stderr)
        raise SystemExit(p.returncode)
    globals()[args.operation]()
