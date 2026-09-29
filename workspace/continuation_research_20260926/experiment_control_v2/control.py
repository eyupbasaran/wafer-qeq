"""Fresh compile dispatch, observation, exact retrieval and explicit acknowledgement."""
import argparse
import base64
import hashlib
import importlib.util
import io
import ipaddress
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tarfile
import time

HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[1]
OLD=WORKSPACE/'continuation_research_20260923'
GUARD_SHA='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
DEADLINE=1790449200 # 2026-09-26 19:00 UTC
BOOT='f8e6ec29-0289-483e-b26e-de0fb325fd54'
HELPERS={
    'process_support.py':(OLD/'compensated_arithmetic_probe_v1/attempt-v1/retrieved/process_support.py','944baa8444c9720a812b8f2f4e4d5f02342df889650df2c22db27e3e2071712d'),
    'elf_gate.py':(OLD/'compensated_arithmetic_probe_v1/attempt-v1/retrieved/elf_gate.py','49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21')}
COLLECTOR=OLD/'row_owned_1d_baseline_v1/concurrent_halo_compile_v3/collector.py'
COLLECTOR_SHA='c9228565fd604ceb637b334d8ef03b130d944f57cafc05c941dad14775309d2a'

def need(ok,message):
    if not ok:raise ValueError(message)

def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def safe(name):
    p=PurePosixPath(name)
    need(name and name!='.' and not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name and p.as_posix()==name,'Safe canonical path')
    return name

def regular(path):
    need(path.is_file() and not path.is_symlink(),'Regular file '+str(path))
    return path.read_bytes()

def save(path,value):
    with path.open('x',encoding='utf8') as f:json.dump(value,f,indent=2,allow_nan=False)

def save_bytes(path,raw):
    with path.open('xb') as f:f.write(raw)

def ssh(ip):
    ipaddress.IPv4Address(ip)
    return ['C:/Windows/System32/OpenSSH/ssh.exe','-i','C:/Users/eyupa/Desktop/crbrs.pem',
        '-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=13.48.56.68',
        '-o','ConnectionAttempts=1','-o','ConnectTimeout=10','-o','ServerAliveInterval=15',
        '-o','ServerAliveCountMax=2','ubuntu@'+ip,'/usr/bin/python3 -B -']

def package(files):
    b=io.BytesIO()
    with tarfile.open(fileobj=b,mode='w:gz') as t:
        for name,raw in sorted(files.items()):
            safe(name);info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o400
            t.addfile(info,io.BytesIO(raw))
    return b.getvalue()

def prepare(candidate,output,ip,version):
    need(re.fullmatch(r'v[1-9][0-9]*',version),'Fresh named version')
    raw=regular(candidate/'manifest.json');cm=json.loads(raw)
    need(cm['arm'] in ('dense','sparse') and cm['params']==dict(pcols=40,prows=25),'Full3000 candidate')
    names=set(cm['sources'])
    expected_matrix={'matrix/pe_%04d.csl'%o for o in range(1000)}
    need({'kernel.csl','layout.csl'}|expected_matrix<=names,'Every logical owner has authored matrix source')
    need({p.relative_to(candidate/'source').as_posix() for p in (candidate/'source').rglob('*') if p.is_file()}==names,'Closed source tree')
    files={'candidate-manifest.json':raw,'remote_compile.py':regular(HERE/'remote_compile.py')}
    for name,pin in cm['sources'].items():
        safe(name);source=regular(candidate/'source'/name);need(ident(source)==pin,'Candidate source hash '+name)
        files['source/'+name]=source
    for name,(path,pin) in HELPERS.items():
        source=regular(path);need(ident(source)['sha256']==pin,'Existing qualified helper '+name);files[name]=source
    arm=cm['arm'];namespace=f'/home/ubuntu/qeq-operator3000-20260926-{arm}-compile-{version}'
    job=f'qeq-operator3000-{arm}-compile-{version}-20260926'
    manifest=dict(schema='operator3000-compile-v1',kind='compile',arm=arm,params=cm['params'],namespace=namespace,job=job,
        instance_id='i-05427334d0e0bf830',boot_id=BOOT,deadline_epoch=DEADLINE,guard_sha256=GUARD_SHA,
        compile_seconds=1200,automatic_retry=False,candidate_manifest_sha256=ident(raw)['sha256'],
        files={n:ident(v) for n,v in files.items()})
    files['package-manifest.json']=json.dumps(manifest,indent=2,allow_nan=False).encode()
    packed=package(files);need(len(packed)<=192*1048576 and sum(map(len,files.values()))<=256*1048576,'Bounded compile package')
    boot=regular(HERE/'bootstrap.py').decode()
    code='manifest='+repr(manifest)+'\npackage_sha='+repr(ident(packed)['sha256'])+'\npackage64='+repr(base64.b64encode(packed).decode())+'\n'+boot
    compile(code,'detached-compile-bootstrap','exec')
    output.mkdir(parents=True,exist_ok=False)
    save_bytes(output/'package.tar.gz',packed);save_bytes(output/'bootstrap.py',code.encode())
    save(output/'preparation.json',dict(manifest=manifest,package=ident(packed),bootstrap=ident(code.encode()),command=ssh(ip),
        controller=ident(regular(Path(__file__))),candidate_path=str(candidate.resolve()),network_connections=0))
    return dict(status='PASS_LOCAL_COMPILE_PREPARATION_ONLY',namespace=namespace,source_files=len(names),package_bytes=len(packed),output=str(output))

def prepared(output):
    p=json.loads(regular(output/'preparation.json'))
    need(p['controller']==ident(regular(Path(__file__))), 'Frozen controller')
    need(p['command']==ssh('13.49.240.46'),'Pinned current host command')
    need(ident(regular(output/'package.tar.gz'))==p['package'] and ident(regular(output/'bootstrap.py'))==p['bootstrap'],'Frozen prepared package/bootstrap')
    need(p['manifest']['boot_id']==BOOT and p['manifest']['deadline_epoch']==DEADLINE,'This research window')
    return p

def run_once(output,name,command,code,timeout):
    capture=output/name;capture.mkdir()
    save(capture/'intent.json',dict(command=command,source=ident(code.encode()),timeout_seconds=timeout,automatic_retry=False,ssh_processes_requested=1))
    save_bytes(capture/'remote-source.py',code.encode())
    started=time.monotonic();result=dict(automatic_retry=False,ssh_processes_requested=1)
    try:
        with (capture/'stdout.txt').open('xb') as stdout,(capture/'stderr.txt').open('xb') as stderr:
            proc=subprocess.run(command,input=code.encode(),stdout=stdout,stderr=stderr,timeout=timeout)
        result.update(returncode=proc.returncode,ssh_known_terminated=True)
    except BaseException as exc:
        result.update(error=repr(exc),ssh_known_terminated=isinstance(exc,subprocess.TimeoutExpired))
    result['wall_seconds']=time.monotonic()-started;save(capture/'transport-result.json',result)
    need(result.get('returncode')==0,'Transport failed/uncertain; observe, never relaunch automatically')
    return capture,regular(capture/'stdout.txt')

def launch(output):
    p=prepared(output);need(time.time()+1680<DEADLINE,'Bounded compile fits deadline')
    capture,raw=run_once(output,'launch-v1',p['command'],regular(output/'bootstrap.py').decode(),120)
    lines=raw.decode().splitlines();need(len(lines)==1 and lines[0].startswith('DETACHED '),'One detached acknowledgement')
    value=json.loads(lines[0][9:]);m=p['manifest']
    need(value['job']==m['job'] and value['namespace']==m['namespace'] and value['boot_id']==BOOT and value['operation_complete'] is False,'Exact launch join')
    need(type(value['pid']) is int and value['pid']>1,'Created process handle')
    save(capture/'result.json',value)
    return value

def collector():
    raw=regular(COLLECTOR);need(ident(raw)['sha256']==COLLECTOR_SHA,'Pinned read-only collector')
    spec=importlib.util.spec_from_file_location('operator_compile_collector',COLLECTOR)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m

def next_capture(output,prefix):
    index=1
    while (output/(prefix+str(index))).exists():index+=1
    return prefix+str(index)

def collect(output,progress):
    p=prepared(output);m=p['manifest'];c=collector()
    manifest_raw=json.dumps(m,indent=2,allow_nan=False).encode()
    code=c.query(m['job'],m['namespace'],ident(manifest_raw)['sha256'],GUARD_SHA,0,progress)
    code="from pathlib import Path\nassert Path('/proc/sys/kernel/random/boot_id').read_text().strip()=="+repr(BOOT)+"\n"+code
    if progress:
        old="receipt_present=(root/'retrieval-manifest.json').is_file(),guard=guard()"
        new="bootstrap_live=(live(records['.transport/bootstrap-owner.json']) if '.transport/bootstrap-owner.json' in records else None),receipt_present=(root/'retrieval-manifest.json').is_file(),guard=guard()"
        need(code.count(old)==1,'Exact progress census anchor');code=code.replace(old,new)
    name=next_capture(output,'progress-v') if progress else 'retrieval-v1'
    capture,stdout=run_once(output,name,p['command'],code,180)
    if progress:
        value=json.loads(stdout);save(capture/'result.json',value)
        return {k:v for k,v in value.items() if k!='guard'}
    frame,done=c.parse(stdout);raw=base64.b64decode(frame['base64'],validate=True)
    need(ident(raw)=={k:frame[k] for k in ('bytes','sha256')},'Exact returned archive')
    save_bytes(capture/'evidence.tar.gz',raw)
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as tar:
        members=tar.getmembers();need(len(members)<=4097 and len({v.name for v in members})==len(members),'Unique evidence members')
        need(sum(v.size for v in members)<=516*1048576,'Bounded evidence')
        for member in members: safe(member.name);need(member.isfile(),'Regular-only evidence')
        by_name={v.name:v for v in members};need('retrieval-manifest.json' in by_name,'Receipt present')
        receipt_raw=tar.extractfile(by_name['retrieval-manifest.json']).read();receipt=json.loads(receipt_raw)
        need(set(by_name)==set(receipt['files'])|{'retrieval-manifest.json'},'Closed returned evidence')
        need(receipt['job']==m['job']==done['job'] and receipt['returncode']==done['returncode'],'Receipt/terminal outcome join')
        target=capture/'retrieved';target.mkdir()
        for member in members:
            data=tar.extractfile(member).read()
            if member.name!='retrieval-manifest.json':need(ident(data)==receipt['files'][member.name],'Receipt file '+member.name)
            path=target/member.name;path.parent.mkdir(parents=True,exist_ok=True);save_bytes(path,data)
    need(regular(target/'package-manifest.json')==manifest_raw,'Original package manifest preserved')
    for name,pin in m['files'].items():need(ident(regular(target/name))==pin,'Preserved packaged file '+name)
    operation=json.loads(regular(target/'operation.json'));count=operation['compile_invocations']
    need(type(count) is int and count in (0,1) and operation['runtime_sessions_requested']==0,'Compile-only custody')
    status=None
    if count:
        status=json.loads(regular(target/'logs/compile.status.json'))
        need(status['known_terminated'] is True and type(status['returncode']) is int,'Known terminated compiler')
    else:need(not (target/'logs/compile.status.json').exists(),'No unrecorded compiler')
    if receipt['returncode']==0:
        need(operation['status']=='PASS_COMPILED_OPERATOR_STATIC_MEMORY_ONLY' and status is not None and status['status']=='PASS_COMMAND' and status['returncode']==0,'Successful compile proof')
        need(operation['static_memory_end']<=48128,'Linked image headroom')
    else:need(receipt['returncode']==2 and operation['status'].startswith('FAIL_'),'Explicit failed outcome')
    value=dict(status='PASS_COMPLETE_RETRIEVAL',job=m['job'],receipt_sha256=ident(receipt_raw)['sha256'],
        operation=operation,operation_returncode=receipt['returncode'],file_count=len(receipt['files']),
        complete_solver_accepted=False,initializer_replay_required=True)
    save(capture/'result.json',value);return value

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','launch','progress','collect'])
    p.add_argument('--output',type=Path,required=True);p.add_argument('--candidate',type=Path)
    p.add_argument('--ip',default='13.49.240.46');p.add_argument('--version',default='v1')
    args=p.parse_args()
    if args.action=='prepare':value=prepare(args.candidate,args.output,args.ip,args.version)
    elif args.action=='launch':value=launch(args.output)
    else:value=collect(args.output,args.action=='progress')
    print(json.dumps(value,indent=2,allow_nan=False))

if __name__=='__main__':
    try:main()
    except Exception as exc:print('FAIL_CLOSED: '+repr(exc),file=sys.stderr);sys.exit(2)
