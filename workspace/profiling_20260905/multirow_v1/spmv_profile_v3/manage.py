"""Exclusive profiling package/deployment and read-only status/retrieval."""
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
PARENT = HERE.parent / 'solve_v1'
REMOTE_ROOT = '/home/ubuntu/qeq-spmv-profile-20260909-v3'
PRIOR_SPMV_ANALYSIS_SHA256 = '745d5d1dceb51e8aaab2bad2dad5274e950d0536707d2281d453b641b420e57e'
PRIOR_SPMV_CHECK_SHA256 = '4cca741008f0f5c3f0575b68f54f0dfd8d09e1eff9c6c9c6b9df8596ae969a11'
SSH = ['ssh', '-i', r'C:\Users\eyupa\Desktop\crbrs.pem', '-o', 'BatchMode=yes',
       '-o', 'ConnectionAttempts=1', '-o', 'ConnectTimeout=15',
       '-o', 'StrictHostKeyChecking=yes', 'ubuntu@13.48.56.68']
RUNS = ['0-r1-off', '1-r3-off', '2-r3-on', '3-r1-on',
        '4-r1-on', '5-r3-on', '6-r3-off', '7-r1-off']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, sort_keys=True)


def relative(name):
    path = PurePosixPath(name)
    assert not path.is_absolute() and '..' not in path.parts and '\\' not in name and ':' not in name
    assert name == path.as_posix()
    return path


def copy(source, destination):
    assert source.is_file() and not source.is_symlink()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with source.open('rb') as src, destination.open('xb') as dst:
        shutil.copyfileobj(src, dst)


def verified_files(root, manifest_name):
    manifest = json.loads((root / manifest_name).read_text())
    seen = set()
    for entry in manifest['files']:
        name = entry['path']
        assert name not in seen
        seen.add(name)
        path = root.joinpath(*relative(name).parts)
        assert path.is_file() and not path.is_symlink()
        assert path.stat().st_size == entry['bytes'] and sha(path) == entry['sha256'], name
    return manifest


def package():
    if sys.flags.optimize:
        raise RuntimeError('Qualification requires Python assertions enabled')
    old_root, evidence = PARENT / 'package-v1', PARENT / 'evidence-v1'
    assert sha(old_root / 'package_manifest.json') == '56837b5f8b3174d67d8810793a19ed2b79a7126c746eedd5ed43748ed52dc9ad'
    assert sha(evidence / 'retrieval_manifest.json') == 'e6ebfbe050e99d510cb655a6681c951ca1cf5e914ec8eb6e92faabe56ca2f12f'
    old, retrieved = verified_files(old_root, 'package_manifest.json'), verified_files(evidence, 'retrieval_manifest.json')
    assert json.loads((evidence / 'completed.json').read_text())['status'] == 'two-one-update-and-four-full-captures-complete'
    assert sha(PARENT / 'analysis-v1/analysis.json') == '9ef71c08c510a19a6d7460bd40fff04e7768a0f3b450ed0cc69316214c7245ba'
    assert sha(PARENT / 'analysis-v1/independent-recheck-v1.json') == 'ee3b8a833df2a46e7275cb74b350cd7ef9f8c5b0d8939f51c14748c1580df619'
    qualified = json.loads((HERE / 'OFFLINE_QUALIFICATION.json').read_text())
    assert qualified['status'] == 'passed' and qualified['stage'] == 'multirow-raw-spmv-profile'
    for name, expected in qualified['source_sha256'].items():
        assert sha(HERE / name) == expected, name
    root = HERE / 'package-v1'
    root.mkdir(exist_ok=False)
    for base, manifest, dest, manifest_name in (
            (old_root, old, root / 'parent_qualification', 'package_manifest.json'),
            (evidence, retrieved, root / 'parent_evidence', 'retrieval_manifest.json')):
        for entry in manifest['files']:
            copy(base / entry['path'], dest / entry['path'])
        copy(base / manifest_name, dest / manifest_name)
    for name in ('analysis.json', 'independent-recheck-v1.json'):
        copy(PARENT / 'analysis-v1' / name, root / 'parent_analysis' / name)
    copy(PARENT / 'INDEPENDENT_RESULT_REVIEW.md', root / 'parent_analysis/INDEPENDENT_RESULT_REVIEW.md')
    copy(old_root / 'probe_qualification/memory_inspection.py', root / 'memory_inspection.py')
    for path in sorted((HERE / 'generated-v1').rglob('*')):
        if path.is_file():
            copy(path, root / 'generated' / path.relative_to(HERE / 'generated-v1'))
    vendor = old_root / 'probe_qualification/repo/experiments/006_cho105_sparse_wse/third_party'
    for path in sorted(vendor.rglob('*')):
        if path.is_file():
            copy(path, root / 'generated/third_party' / path.relative_to(vendor))
    names = ('build_spmv_profile.py', 'test_build_spmv_profile.py', 'run_spmv_profile.py', 'test_driver.py',
             'spmv_analysis.py', 'test_spmv_analysis.py', 'run_campaign.py', 'test_campaign.py', 'test_launch_guard.py', 'analyze.py',
             'PLAN.md', 'PRELAUNCH_REVIEW.md', 'OFFLINE_QUALIFICATION.json')
    for name in names:
        copy(HERE / name, root / name)
    manifest = {'schema': 'qeq-multirow-spmv-profile-package-v1', 'remote_root': REMOTE_ROOT,
        'runs': RUNS, 'build_arms': ['r1-off', 'r3-off', 'r3-on', 'r1-on'],
        'full_settings': {'rtol': 5e-6, 'atol': 1e-7, 'max_iterations': 128, 'replace_interval': 8, 'total_charge': 0.0},
        'sdk_image_sha256': old['sdk_image_sha256'],
        'interpretation_gates': {'off_original_abs_percent_max': 1.0,
                                 'on_off_abs_percent_max': 5.0,
                                 'r3_r1_slowdown_shift_percentage_points_max': 2.0},
        'parent_package_manifest_sha256': sha(old_root / 'package_manifest.json'),
        'parent_retrieval_manifest_sha256': sha(evidence / 'retrieval_manifest.json'),
        'scope': 'Compiler plus simulator only; 4 matched R1/R3 builds, 8 full captures, no retry, cleanup or physical execution.',
        'files': [{'path': p.relative_to(root).as_posix(), 'bytes': p.stat().st_size, 'sha256': sha(p)}
                  for p in sorted(root.rglob('*')) if p.is_file()]}
    write_json(root / 'package_manifest.json', manifest)
    archive = HERE / 'package-v1.tar.gz'
    with archive.open('xb') as stream:
        with tarfile.open(fileobj=stream, mode='w:gz') as tar:
            for path in sorted(root.rglob('*')):
                if path.is_file():
                    tar.add(path, arcname=path.relative_to(root).as_posix(), recursive=False)
    print(json.dumps({'status': 'packaged', 'files': len(manifest['files']),
        'archive_bytes': archive.stat().st_size, 'archive_sha256': sha(archive),
        'manifest_sha256': sha(root / 'package_manifest.json')}))


LAUNCH = r'''
import hashlib,io,json,pathlib,subprocess,sys,tarfile,os,platform,shutil
root=pathlib.Path(sys.argv[1]);data=sys.stdin.buffer.read()
if sys.flags.optimize:raise RuntimeError('Qualification requires Python assertions enabled')
assert str(root)=='/home/ubuntu/qeq-spmv-profile-20260909-v3'
assert platform.node()=='ip-172-31-47-234' and os.getuid()==1000 and pathlib.Path.home()==pathlib.Path('/home/ubuntu')
assert not root.exists() and not root.is_symlink()
assert shutil.disk_usage('/home/ubuntu').free>4*1024**3
processes=subprocess.check_output(['ps','-eo','pid,comm,args'],text=True)
for line in processes.splitlines()[1:]:
    fields=line.strip().split(None,2)
    if len(fields)<3 or int(fields[0])==os.getpid():continue
    assert fields[1] not in ('cslc','cs_python','simfab','simulator','apptainer','singularity'), 'Existing SDK process'
    try: argv=pathlib.Path('/proc/'+fields[0]+'/cmdline').read_bytes().split(b'\0')
    except (FileNotFoundError,PermissionError): continue
    assert not any(arg.endswith(('/'+name).encode()) for arg in argv for name in ('run_campaign.py','run_timeline.py','run_spmv_profile.py','run_profile.py')), 'Existing experiment process'
assert hashlib.sha256(data).hexdigest()==sys.argv[2]
root.mkdir(mode=0o700,exist_ok=False)
with (root/'input-package.tar.gz').open('xb') as f:f.write(data)
with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as tar:
    for member in tar.getmembers():
        rel=pathlib.PurePosixPath(member.name)
        assert member.isfile() and not rel.is_absolute() and '..' not in rel.parts and '\\' not in member.name and ':' not in member.name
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
for name in ('captures','logs','builds','generated'):
    folder=root/name
    if folder.is_dir():files.extend(p for p in folder.rglob('*') if p.is_file() and not p.is_symlink())
files.extend(p for p in root.iterdir() if p.is_file() and p.name!='input-package.tar.gz')
records=[]
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz') as tar:
    for p in sorted(files):
        data=p.read_bytes();rel=p.relative_to(root).as_posix()
        records.append({'path':rel,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
        info=tarfile.TarInfo(rel);info.size=len(data);tar.addfile(info,io.BytesIO(data))
    data=json.dumps({'root':str(root),'files':records},indent=2).encode()
    info=tarfile.TarInfo('retrieval_manifest.json');info.size=len(data);tar.addfile(info,io.BytesIO(data))
'''


def remote(code, *args):
    return SSH + ['python3 -c ' + shlex.quote(code) + ' ' + ' '.join(map(shlex.quote, args))]


def prior_spmv_prerequisite():
    """Read the exact preserved v2 outcome; its attribution failure stays recorded."""
    folder = HERE.parent / 'spmv_profile_v2/analysis-v1'
    records = {}
    for key, filename, expected in (
            ('analysis', 'analysis.json', PRIOR_SPMV_ANALYSIS_SHA256),
            ('check', 'independent-recheck-v1.json', PRIOR_SPMV_CHECK_SHA256)):
        path = folder / filename
        assert path.is_file() and not path.is_symlink(), 'Missing or linked prior SpMV ' + key
        data = path.read_bytes()
        assert hashlib.sha256(data).hexdigest() == expected, 'Prior SpMV ' + key + ' hash differs'
        records[key] = json.loads(data)
    analysis, independent = records['analysis'], records['check']
    assert analysis['status'] == 'eight-captures-validated'
    assert analysis['assessment'] == 'diagnostic-limited'
    assert independent['status'] == 'passed'
    assert independent['analysis_sha256'] == PRIOR_SPMV_ANALYSIS_SHA256
    assert independent['primary_analysis_sha256'] == PRIOR_SPMV_ANALYSIS_SHA256
    expected_gates = {
        'r1_off_vs_original_within_1_percent': True,
        'r1_on_vs_off_within_5_percent': True,
        'r3_off_vs_original_within_1_percent': True,
        'r3_on_vs_off_within_5_percent': True,
        'cross_geometry_slowdown_shift_within_2_percentage_points': False,
    }
    for record in (analysis, independent):
        comparison = record['comparison']
        assert comparison['assessment'] == 'diagnostic-limited'
        assert comparison['all_attribution_gates_pass'] is False
        gates = comparison['attribution_gates']
        assert set(gates) == set(expected_gates)
        assert all(gates[name] is value for name, value in expected_gates.items())
    return {
        'prerequisite_spmv_v2_analysis_sha256': PRIOR_SPMV_ANALYSIS_SHA256,
        'prerequisite_spmv_v2_independent_check_sha256': PRIOR_SPMV_CHECK_SHA256,
        'prerequisite_spmv_v2_assessment': 'diagnostic-limited',
    }


def deploy():
    if sys.flags.optimize:
        raise RuntimeError('Qualification requires Python assertions enabled')
    # This follow-up requires the completed macro profile and the exact prior
    # SpMV diagnostic outcome. The new namespace preserves that failed gate.
    macro = HERE.parent / 'raw_timeline_v1'
    macro_analysis_path = macro / 'analysis-v1/analysis.json'
    macro_check_path = macro / 'analysis-v1/independent-recheck-v1.json'
    macro_analysis = json.loads(macro_analysis_path.read_text())
    macro_check = json.loads(macro_check_path.read_text())
    assert macro_analysis['status'] == 'eight-captures-validated'
    assert macro_analysis['comparison']['all_attribution_gates_pass'] is True
    assert macro_check['status'] == 'passed'
    assert macro_check['analysis_sha256'] == sha(macro_analysis_path)
    assert macro_check['package_manifest_sha256'] == '4354f9209c34cb56958abee5ccea7bb3376fe96b4ea59e9a3ff5c2fecc268f1f'
    assert macro_check['comparison']['all_attribution_gates_pass'] is True
    prior_spmv = prior_spmv_prerequisite()
    archive = HERE / 'package-v1.tar.gz'
    write_json(HERE / 'launch-intent-v1.json', {'utc': datetime.now(timezone.utc).isoformat(),
        'archive_sha256': sha(archive), 'automatic_retry': False, 'scope': '4-builds-8-matched-spmv-captures',
        'prerequisite_macro_analysis_sha256': sha(macro_analysis_path),
        'prerequisite_macro_independent_check_sha256': sha(macro_check_path), **prior_spmv})
    try:
        process = subprocess.run(remote(LAUNCH, REMOTE_ROOT, sha(archive)), input=archive.read_bytes(), capture_output=True, timeout=120)
        record = {'returncode': process.returncode, 'stdout': process.stdout.decode(), 'stderr': process.stderr.decode()}
    except Exception as error:
        record = {'returncode': None, 'error': repr(error), 'remote_state': 'unknown; inspect read-only'}
    write_json(HERE / 'deploy-v1.json', record)
    print(json.dumps(record, indent=2))
    if record['returncode'] != 0:
        raise SystemExit(1)


def retrieve():
    archive, root = HERE / 'evidence-v1.tar.gz', HERE / 'evidence-v1'
    assert not archive.exists() and not root.exists(), 'No overwrite'
    with archive.open('xb') as stream:
        process = subprocess.run(remote(RETRIEVE, REMOTE_ROOT), stdout=stream, stderr=subprocess.PIPE, timeout=180)
    if process.returncode:
        raise RuntimeError(process.stderr.decode())
    root.mkdir(exist_ok=False)
    with tarfile.open(archive, 'r:gz') as tar:
        for member in tar.getmembers():
            path = relative(member.name)
            assert member.isfile()
            dest = root.joinpath(*path.parts)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open('xb') as stream:
                stream.write(tar.extractfile(member).read())
    manifest = verified_files(root, 'retrieval_manifest.json')
    print(json.dumps({'status': 'retrieved-and-verified', 'files': len(manifest['files']), 'archive_sha256': sha(archive)}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['package', 'deploy', 'status', 'retrieve'])
    args = parser.parse_args()
    if args.operation == 'status':
        result = subprocess.run(remote(STATUS, REMOTE_ROOT), capture_output=True, timeout=30)
        print(result.stdout.decode(errors='replace'))
        print(result.stderr.decode(errors='replace'), file=sys.stderr)
        raise SystemExit(result.returncode)
    globals()[args.operation]()
