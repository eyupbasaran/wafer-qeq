"""Bounded new-host deployment helpers; no retries or old-namespace writes."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import io
import os
from pathlib import Path
import shlex
import subprocess
import tarfile
from common import relative, require, sha, verify_package

HERE = Path(__file__).resolve().parent
HOST = 'ubuntu@13.48.56.68'
REMOTE = '/home/ubuntu/qeq-sdk-native-correctness-20260908-v1'
SSH = ['ssh', '-i', r'C:\Users\eyupa\Desktop\crbrs.pem', '-o', 'BatchMode=yes',
       '-o', 'ConnectionAttempts=1', '-o', 'ConnectTimeout=15',
       '-o', 'StrictHostKeyChecking=accept-new', HOST]


def write_json(path, value):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, sort_keys=True)


def ssh_command(code, *args):
    return SSH + ['python3 -c ' + shlex.quote(code) + ' ' + ' '.join(shlex.quote(str(x)) for x in args)]


PROBE = r'''
import hashlib,json,os,pathlib,pwd,shutil,socket
sdk=pathlib.Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
def digest(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
 return h.hexdigest()
items={}
for name in ['cslc','cs_python','sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif']:
 p=sdk/name
 items[name]={'exists':p.is_file(),'resolved':str(p.resolve())}
 if p.is_file():items[name].update(bytes=p.stat().st_size,sha256=digest(p))
active=[]
for p in pathlib.Path('/proc').iterdir():
 if not p.name.isdigit():continue
 try:
  cmd=(p/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
  if int(p.name) in [os.getpid(),os.getppid()]:continue
  if any(x in cmd for x in ['run_campaign.py','run_unroll2.py','run_solve.py','sdkruntime','cslc.bin']):
   active.append({'pid':int(p.name),'executable':(p/'comm').read_text().strip()})
 except (OSError,ProcessLookupError):pass
print(json.dumps({'hostname':socket.gethostname(),'user':pwd.getpwuid(os.getuid()).pw_name,
 'sdk':items,'free_bytes':shutil.disk_usage('/home/ubuntu').free,'matching_processes':active,
 'fresh_namespace_absent':not pathlib.Path('/home/ubuntu/qeq-sdk-native-correctness-20260908-v1').exists()},indent=2))
'''


def probe():
    out = HERE / 'vm-probe-v1.json'
    if out.exists(): raise FileExistsError('Probe capture already exists')
    record = {'host': HOST, 'scope': 'Read-only identity/SDK/disk/process census',
              'utc': datetime.now(timezone.utc).isoformat(), 'automatic_retry': False}
    try:
        p = subprocess.run(ssh_command(PROBE), capture_output=True, timeout=90)
        record.update(returncode=p.returncode, stdout=p.stdout.decode(errors='replace'), stderr=p.stderr.decode(errors='replace'))
    except Exception as error:
        record.update(returncode=None, error=repr(error))
    write_json(out, record)
    print(json.dumps(record, indent=2))
    if record['returncode'] != 0: raise SystemExit(1)


DEPLOY = r'''
import hashlib,io,json,os,pathlib,shutil,subprocess,sys,tarfile
root=pathlib.Path(sys.argv[1]); archive_sha=sys.argv[2]; manifest_sha=sys.argv[3]; expected_size=int(sys.argv[4])
def check(ok,msg):
 if not ok:raise ValueError(msg)
data=sys.stdin.buffer.read(expected_size+1)
check(len(data)==expected_size and hashlib.sha256(data).hexdigest()==archive_sha,'Transport package differs')
check(not root.exists() and not root.is_symlink(),'Namespace exists')
check(shutil.disk_usage(root.parent).free>4*1024**3,'Insufficient free disk')
payload={}
with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as tar:
 for item in tar:
  p=pathlib.PurePosixPath(item.name)
  check(item.isfile() and not p.is_absolute() and '..' not in p.parts and p.parts and p.as_posix()==item.name and '\\' not in item.name and ':' not in item.name,'Unsafe member')
  check(item.name not in payload and item.size<20*1024**2,'Duplicate/oversized member')
  payload[item.name]=tar.extractfile(item).read()
check(hashlib.sha256(payload['package_manifest.json']).hexdigest()==manifest_sha,'Manifest differs')
manifest=json.loads(payload['package_manifest.json'])
check(set(payload)==set(manifest['files'])|{'package_manifest.json'},'Manifest file set differs')
check(manifest['scope']['builds']==1 and manifest['scope']['scalar_calls']==8 and manifest['scope']['physical_endpoint'] is None,'Wrong scope')
for name,record in manifest['files'].items():
 check(len(payload[name])==record['bytes'] and hashlib.sha256(payload[name]).hexdigest()==record['sha256'],'Member differs')
root.mkdir(mode=0o700,exist_ok=False)
with (root/'input-package.tar.gz').open('xb') as f:f.write(data)
for name,content in payload.items():
 p=root/name;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(content)
 os.chmod(p,0o600)
with (root/'launcher.log').open('xb') as log:
 proc=subprocess.Popen(['python3','-u','-B',str(root/'run_campaign.py')],cwd=root,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,close_fds=True)
record={'pid':proc.pid,'root':str(root),'archive_sha256':archive_sha,'manifest_sha256':manifest_sha,'automatic_retry':False}
with (root/'launch.json').open('x') as f:json.dump(record,f,indent=2)
print(json.dumps(record))
'''

STATUS = r'''
import json,pathlib,sys
root=pathlib.Path(sys.argv[1]); result={'root_exists':root.is_dir()}
for name in ['launch.json','preflight.json','logs/compile-candidate.json','build-qualification.json','logs/native-correctness.json','completed.json','failure.json','capture/failure.json']:
 p=root/name
 if p.is_file():
  value=json.loads(p.read_text())
  if name=='build-qualification.json':value={k:value[k] for k in ['status','max_low_address_section_end']}
  result[name]=value
if 'launch.json' in result:
 p=pathlib.Path('/proc')/str(result['launch.json']['pid'])
 result['worker_proc_present']=p.is_dir()
 if p.is_dir():
  try:result['worker_state']=(p/'stat').read_text().split(') ',1)[1].split()[0]
  except OSError:pass
for name in ['launcher.log','logs/compile-candidate.log','logs/native-correctness.log']:
 p=root/name
 if p.is_file():
  with p.open('rb') as f:f.seek(max(0,p.stat().st_size-12000));result[name]=f.read().decode(errors='replace')
print(json.dumps(result,indent=2))
'''

RETRIEVE = r'''
import hashlib,io,json,pathlib,sys,tarfile
root=pathlib.Path(sys.argv[1])
if not ((root/'completed.json').is_file() or (root/'failure.json').is_file()):raise ValueError('Worker has no terminal record')
files={};total=0
for p in sorted(root.rglob('*')):
 rel=p.relative_to(root).as_posix()
 if rel=='input-package.tar.gz' or rel=='tmp' or rel.startswith('tmp/'):continue
 if p.is_symlink():raise ValueError('Symlink in evidence')
 if not p.is_file():continue
 data=p.read_bytes();total+=len(data)
 if len(data)>200*1024**2 or total>500*1024**2:raise ValueError('Evidence size bound exceeded')
 files[rel]=data
records={n:{'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()} for n,b in files.items()}
files['retrieval-manifest.json']=(json.dumps({'files':records,'excluded':['input-package.tar.gz','tmp/**']},indent=2,sort_keys=True)+'\n').encode()
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz') as tar:
 for name,data in files.items():
  item=tarfile.TarInfo(name);item.size=len(data);item.mode=0o600
  tar.addfile(item,io.BytesIO(data))
'''


def deploy():
    intent = HERE/'deploy-intent-v1.json'
    require(not intent.exists(), 'Deploy already entered; no retry')
    report = json.loads((HERE/'package-v1.json').read_text())
    manifest = verify_package(HERE/'package-v1', report['manifest_sha256'])
    archive = HERE/'package-v1.tar.gz'
    require(sha(archive) == report['archive_sha256'] and archive.stat().st_size == report['archive_bytes'], 'Archive changed')
    write_json(intent, {'host':HOST,'root':REMOTE,'package':report,'utc':datetime.now(timezone.utc).isoformat(),'automatic_retry':False})
    result = {'host':HOST,'automatic_retry':False}
    try:
        p = subprocess.run(ssh_command(DEPLOY,REMOTE,report['archive_sha256'],report['manifest_sha256'],report['archive_bytes']),
                           input=archive.read_bytes(),capture_output=True,timeout=90)
        result.update(returncode=p.returncode,stdout=p.stdout.decode(errors='replace'),stderr=p.stderr.decode(errors='replace'))
    except BaseException as error: result.update(returncode=None,error=repr(error))
    write_json(HERE/'deploy-capture-v1.json',result)
    print(json.dumps(result,indent=2))
    if result['returncode'] != 0:raise SystemExit(1)


def status():
    p = subprocess.run(ssh_command(STATUS,REMOTE),capture_output=True,timeout=45)
    result={'returncode':p.returncode,'stdout':p.stdout.decode(errors='replace'),'stderr':p.stderr.decode(errors='replace')}
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    write_json(HERE/('status-'+stamp+'.json'),result)
    print(json.dumps(result,indent=2))
    if p.returncode:raise SystemExit(1)


def retrieve():
    target=HERE/'evidence-v1'; archive=HERE/'evidence-v1.tar.gz'
    require(not target.exists() and not archive.exists() and not (HERE/'retrieve-intent-v1.json').exists(),'Retrieval already entered')
    write_json(HERE/'retrieve-intent-v1.json',{'host':HOST,'root':REMOTE,'automatic_retry':False})
    with archive.open('xb') as out:
        p=subprocess.run(ssh_command(RETRIEVE,REMOTE),stdout=out,stderr=subprocess.PIPE,timeout=120)
        out.flush();os.fsync(out.fileno())
    write_json(HERE/'retrieve-capture-v1.json',{'returncode':p.returncode,'stderr':p.stderr.decode(errors='replace'),
        'archive_bytes':archive.stat().st_size,'archive_sha256':sha(archive)})
    require(p.returncode==0,'Retrieval failed; preserve partial archive')
    payload={}
    with tarfile.open(archive,'r:gz') as tar:
        for item in tar:
            relative(item.name);require(item.isfile() and item.name not in payload,'Unsafe retrieval member')
            payload[item.name]=tar.extractfile(item).read()
    records=json.loads(payload['retrieval-manifest.json'])['files']
    require(set(payload)==set(records)|{'retrieval-manifest.json'},'Retrieval inventory differs')
    for name,record in records.items():
        data=payload[name];require(len(data)==record['bytes'] and hashlib.sha256(data).hexdigest()==record['sha256'],'Retrieved hash differs')
    target.mkdir(exist_ok=False)
    for name,data in payload.items():
        path=target/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as out:out.write(data)
    package=json.loads((HERE/'package-v1.json').read_text())
    verify_package(target,package['manifest_sha256'])
    print(json.dumps({'status':'retrieved-and-hash-verified','files':len(payload),'directory':str(target)}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['probe','deploy','status','retrieve'])
    args = parser.parse_args()
    {'probe':probe,'deploy':deploy,'status':status,'retrieve':retrieve}[args.mode]()
