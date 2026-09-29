"""No-clobber package, one deployment, read-only status and final retrieval."""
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
PARENT = HERE.parent / 'device_v1'
REMOTE_ROOT = '/home/ubuntu/qeq-multirow-solve-20260905-v1'
SSH = ['ssh', '-i', r'C:\Users\eyupa\Desktop\crbrs.pem', '-o', 'BatchMode=yes',
       '-o', 'ConnectionAttempts=1', '-o', 'ConnectTimeout=15', 'ubuntu@13.62.104.221']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, sort_keys=True)


def copy(source, destination):
    assert source.is_file() and not source.is_symlink()
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        assert sha(source) == sha(destination), destination
    else:
        with source.open('rb') as src, destination.open('xb') as dst:
            shutil.copyfileobj(src, dst)


def package():
    package_root, evidence = PARENT / 'package-v1', PARENT / 'evidence-v1'
    assert sha(package_root / 'package_manifest.json') == '4a0a9fa28c5814ce93ceae5bf57a13df81b1ff054152e4f31037b46d79f1ee68'
    assert sha(evidence / 'retrieval_manifest.json') == '9e5ac5235b15c35526c7dbb44bf8d2b54fdfa165d48be14876cf6a25fa8eafda'
    old = json.loads((package_root / 'package_manifest.json').read_text())
    retrieval = json.loads((evidence / 'retrieval_manifest.json').read_text())
    for base, entries in ((package_root, old['files']), (evidence, retrieval['files'])):
        for entry in entries:
            path = base / entry['path']
            assert path.stat().st_size == entry['bytes'] and sha(path) == entry['sha256'], entry['path']
    assert json.loads((evidence / 'completed.json').read_text())['status'] == 'two-geometries-probe-qualified'
    assert sha(PARENT / 'analysis-v1/analysis.json') == '57afe2b9cc5ebb612fab8dc4dad5241671c64e71a3427faa5f1aa1c36b14059f'
    offline = json.loads((HERE / 'OFFLINE_QUALIFICATION.json').read_text())
    assert offline['status'] == 'passed' and offline['stage'] == 'one-update-then-full'
    for name, expected in offline['source_sha256'].items():
        assert sha(HERE / name) == expected, name
    root = HERE / 'package-v1'
    root.mkdir(exist_ok=False)
    qualification = root / 'probe_qualification'
    for entry in old['files']:
        copy(package_root / entry['path'], qualification / entry['path'])
    copy(package_root / 'package_manifest.json', qualification / 'package_manifest.json')
    for name in ('completed.json', 'experiment_builds.json', 'preflight.json'):
        copy(evidence / name, qualification / name)
    for arm in ('r1', 'r3'):
        for path in sorted((evidence / 'captures' / arm).rglob('*')):
            if path.is_file() and 'runtime' not in path.relative_to(evidence / 'captures' / arm).parts:
                copy(path, qualification / path.relative_to(evidence))
        for suffix in ('-qualification.json', '-postload.json'):
            copy(evidence / 'builds' / (arm + suffix), qualification / 'builds' / (arm + suffix))
        post = json.loads((evidence / 'builds' / (arm + '-postload.json')).read_text())['postload_inventory']
        for name, entry in post.items():
            source = evidence / 'builds' / arm / name
            assert source.stat().st_size == entry['bytes'] and sha(source) == entry['sha256']
            copy(source, root / 'builds' / arm / name)
    for name in ('reference.py', 'packing.py', 'run_probe.py'):
        copy(package_root / name, root / name)
    for name in ('reference_solve.py', 'test_reference_solve.py', 'run_solve.py', 'test_driver.py',
                 'run_campaign.py', 'analyze.py', 'PLAN.md', 'OFFLINE_QUALIFICATION.json', 'INDEPENDENT_PRELAUNCH_REVIEW.md'):
        copy(HERE / name, root / name)
    for name in ('tolerance-pilot-v1.json', 'tolerance-pilot-v1.npz', 'tolerance-pilot-local-recheck-v1.json'):
        copy(PARENT / name, root / 'provenance' / name)
    metadata = {'schema': 'qeq-multirow-solve-package-v1', 'remote_root': REMOTE_ROOT,
        'runs': [['one_update', 'r1', 1], ['one_update', 'r3', 3],
                 ['solve', '0-r1', 1], ['solve', '1-r3', 3], ['solve', '2-r3', 3], ['solve', '3-r1', 1]],
        'full_settings': {'rtol': 5e-6, 'atol': 1e-7, 'max_iterations': 128, 'replace_interval': 8, 'total_charge': 0.0},
        'one_update_settings': {'rtol': 0.0, 'atol': 1e-10, 'max_iterations': 1, 'total_charge': 0.0, 'diagnostic_only': True},
        'sdk_image_sha256': old['sdk_image_sha256'],
        'scope': 'Unchanged compiled R1/R3 controls; diagnostic and matched time-to-accuracy simulator captures. No compilation or physical endpoint.',
        'comparison_caveat': 'R1/R3 changes row granularity, PE count, scalar grouping and mesh topology together; no pure communication ablation.',
        'files': [{'path': p.relative_to(root).as_posix(), 'bytes': p.stat().st_size, 'sha256': sha(p)}
                  for p in sorted(root.rglob('*')) if p.is_file()]}
    write_json(root / 'package_manifest.json', metadata)
    archive = HERE / 'package-v1.tar.gz'
    with archive.open('xb') as stream:
        with tarfile.open(fileobj=stream, mode='w:gz') as tar:
            for path in sorted(root.rglob('*')):
                if path.is_file():
                    tar.add(path, arcname=path.relative_to(root).as_posix(), recursive=False)
    print(json.dumps({'status': 'packaged', 'files': len(metadata['files']),
        'archive_sha256': sha(archive), 'archive_bytes': archive.stat().st_size,
        'manifest_sha256': sha(root / 'package_manifest.json')}))


LAUNCH = r'''
import hashlib,io,json,pathlib,subprocess,sys,tarfile
root=pathlib.Path(sys.argv[1]);data=sys.stdin.buffer.read()
assert root.parent==pathlib.Path('/home/ubuntu') and root.name=='qeq-multirow-solve-20260905-v1'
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
    p=root/entry['path'];assert p.stat().st_size==entry['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==entry['sha256']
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
if (root/'logs').is_dir():
    result['command_records']=[json.loads(p.read_text()) for p in sorted((root/'logs').glob('*.json'))]
    logs=sorted((root/'logs').glob('*.log'),key=lambda p:p.stat().st_mtime)
    if logs:
        p=logs[-1];result['latest_log']={'name':p.name,'bytes':p.stat().st_size,'tail':p.read_text(errors='replace')[-4000:]}
print(json.dumps(result,indent=2))
'''

RETRIEVE = r'''
import hashlib,io,json,pathlib,sys,tarfile
root=pathlib.Path(sys.argv[1]);assert (root/'completed.json').is_file() or (root/'failure.json').is_file()
files=[]
for name in ('captures','logs','builds'):
    folder=root/name
    if folder.is_dir():files.extend(p for p in folder.rglob('*') if p.is_file() and not p.is_symlink())
files.extend(p for p in root.iterdir() if p.is_file() and p.name!='input-package.tar.gz')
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
        'archive_sha256': sha(archive), 'scope': 'one-update-then-full', 'automatic_retry': False})
    try:
        p = subprocess.run(remote_command(LAUNCH, REMOTE_ROOT, sha(archive)), input=archive.read_bytes(), capture_output=True, timeout=120)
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
    with archive.open('xb') as stream:
        p = subprocess.run(remote_command(RETRIEVE, REMOTE_ROOT), stdout=stream, stderr=subprocess.PIPE, timeout=180)
    if p.returncode:
        raise RuntimeError(p.stderr.decode())
    root.mkdir(exist_ok=False)
    with tarfile.open(archive, 'r:gz') as tar:
        for member in tar.getmembers():
            rel = PurePosixPath(member.name)
            assert member.isfile() and not rel.is_absolute() and '..' not in rel.parts and '\\' not in member.name
            dest = root.joinpath(*rel.parts);dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open('xb') as stream:
                stream.write(tar.extractfile(member).read())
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
        process = subprocess.run(remote_command(STATUS, REMOTE_ROOT), capture_output=True, timeout=30)
        print(process.stdout.decode(errors='replace'))
        print(process.stderr.decode(errors='replace'), file=sys.stderr)
        raise SystemExit(process.returncode)
    globals()[args.operation]()
